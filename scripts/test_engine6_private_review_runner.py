import unittest,json,tempfile,os
from pathlib import Path
from copy import deepcopy
from eidoryn.core import RuleError
from engine6_private_review_runner import *
H="a"*64
def fixture():
    lines=["registro público alfa","segredo exclusivo beta","registro público gama","futuro exclusivo delta","*Encerramento narrativo provisório do dia 2.*"]
    raw="\n\n".join(lines);h=text_hash(raw);rows=[];i=0
    for j,t in enumerate(lines):
        rows.append(dict(id="p"+str(j),source="s",start=i,end=i+len(t),kind="draft",layer="episodic",audiences=["guard"] if j==1 else ["director"],entities=["alpha"],minute=2 if j==3 else 0));i+=len(t)+2
    # snapshot supports future availability in records only at its own cursor; case cursor=2,
    # test hidden future by using a separate snapshot with the future source omitted.
    s=dict(id="s0",at=0,scope_receipt_sha256=H,source_ids=["s"],records=[r for r in rows if r["minute"]==0])
    rawc=json.dumps(dict(schema="eidoryn/private-review-corpus/1.0",head_sha256=HEAD,sources=[dict(id="s",text=raw,sha256=h)],scopes=[s])).encode()
    c=dict(id="x",chapter="cap023",domain="fact",case_type="positive",at=0,audience="director",kinds=["draft"],entities=["alpha"],query="registro público segredo futuro encerramento",scope_id="s0",scope_receipt_sha256=H,gold=[dict(source="s",sha256=h,start=0,end=len(lines[0]))],required_claims=[],prohibited_claims=[],scope_reason="Synthetic identifiers, no reserved source.")
    p=dict(schema="eidoryn/private-review-cases/1.0",implementation_commit=PIN,head_sha256=HEAD,policy=POLICY,corpus_sha256=sha(rawc),population_sha256=H,cases=[c])
    return p,rawc
class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.p,self.raw=fixture();self.c=load_corpus(self.raw,sha(self.raw))
    def test_scope_and_literal(self):
        validate_gold(self.p,self.c);r=execute(self.p,self.c)[0]
        self.assertTrue(r["records"])
        self.assertTrue(all(not any(t in x["text"] for t in ("segredo","futuro","Encerramento")) for x in r["records"]))
        self.assertEqual(r,execute(self.p,self.c)[0])
    def test_scope_receipt(self):
        p=deepcopy(self.p);p["cases"][0]["scope_receipt_sha256"]="b"*64
        with self.assertRaises(RuleError):execute(p,self.c)
    def test_gold_hidden(self):
        p=deepcopy(self.p);g=p["cases"][0]["gold"][0];g["end"]+=len("\n\nsegredo exclusivo beta")
        with self.assertRaises(RuleError):validate_gold(p,self.c)
    def test_seals(self):
        with self.assertRaises(RuleError):load_corpus(self.raw+b" ",sha(self.raw))
        x=json.loads(self.raw);x["sources"][0]["text"]+="!";raw=json.dumps(x).encode()
        with self.assertRaises(RuleError):load_corpus(raw,sha(raw))
    def test_future_and_overlap_input(self):
        for mutation in ("future","overlap"):
            x=json.loads(self.raw);r=x["scopes"][0]["records"]
            if mutation=="future":r[0]["minute"]=1
            else:r[1]["start"]=0
            raw=json.dumps(x).encode()
            with self.assertRaises(RuleError):load_corpus(raw,sha(raw))
    def test_labels_not_ranked(self):
        p=deepcopy(self.p);p["cases"][0]["gold"]=[];p["cases"][0]["required_claims"]=["segredo"]
        self.assertEqual(execute(self.p,self.c),execute(p,self.c))
    def test_binding(self):
        out=execute(self.p,self.c);j=deepcopy(out)
        for r in j[0]["records"]:r["relevant"]=True;r["judgment_sha256"]=H
        j[0]["negative_verdict"]=None
        self.assertEqual(bind_judgments(self.p,out,j)["recall_micro"],1)
        j[0]["records"].reverse()
        if len(j[0]["records"])==1:j[0]["records"][0]["span"]["start"]+=1
        with self.assertRaises(RuleError):bind_judgments(self.p,out,j)
    def test_private_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"private.json";h=private_write(f,{"x":1});self.assertEqual(h,sha(f.read_bytes()));self.assertEqual(f.stat().st_mode&0o777,0o600)
            with self.assertRaises(FileExistsError):private_write(f,{"x":2})
if __name__=="__main__":unittest.main()
