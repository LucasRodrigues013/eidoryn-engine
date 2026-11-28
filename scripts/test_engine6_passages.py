import unittest
from eidoryn.engine6 import Evidence,EvidenceIndex,text_hash
from eidoryn.engine6_passages import passages,retrieve

def example(parts):
    raw="\n\n".join(p[0] for p in parts)
    sha=text_hash(raw);rows=[];start=0
    for i,(s,kind,aud,minute,entities) in enumerate(parts):
        rows.append(Evidence("p"+str(i),"prose",sha,start,start+len(s),s,kind,"episodic",aud,entities,minute))
        start+=len(s)+2
    src={"prose":raw}
    return EvidenceIndex(rows,src),src
def d(s,kind="draft",aud=("director",),minute=0,entities=()):
    return (s,kind,aud,minute,entities)
class PassageTests(unittest.TestCase):
    def test_literal_context_and_hash(self):
        idx,src=example([d("A mulher abriu a porta."),d("Chamava-se Tessa."),d("A sopa estava quente.")])
        w=passages(idx,src,"director",0)
        self.assertTrue(any("porta." in r.text and "Tessa." in r.text for r in w.visible("director",0)))
        for r in w.visible("director",0):
            self.assertEqual(src[r.source][r.start:r.end],r.text)
            self.assertEqual(text_hash(src[r.source]),r.source_sha256)
    def test_no_hidden_or_future_gap(self):
        idx,src=example([d("abertura"),d("segredo",aud=("other",)),d("meio"),d("futuro",minute=9),d("final")])
        rows=passages(idx,src,"director",0).visible("director",0)
        self.assertEqual({r.text for r in rows},{"abertura","meio","final"})
    def test_no_classification_or_entity_merge(self):
        idx,src=example([d("a","canonical"),d("b",entities=("npc",)),d("c")])
        self.assertEqual(len(passages(idx,src,"director",0).visible("director",0)),3)
    def test_boundary(self):
        idx,src=example([d("antes"),d("### Outra cena"),d("depois")])
        self.assertEqual(len(passages(idx,src,"director",0).visible("director",0)),3)
    def test_budget_and_limits(self):
        idx,src=example([d("espada"),d("escudo"),d("armadura")])
        w=passages(idx,src,"director",0)
        out=retrieve(idx,w,"espada escudo","director",0,limit=2,budget=20)
        self.assertLessEqual(out["used_characters"],20)
        self.assertLessEqual(len(out["records"]),2)
        self.assertEqual(out["used_characters"],sum(len(r.text) for r in out["records"]))
    def test_no_cross_source(self):
        a,sa=example([d("espada")]);raw="escudo"
        b=Evidence("b","other",text_hash(raw),0,len(raw),raw,"draft","episodic",("director",),(),0)
        src={**sa,"other":raw};idx=EvidenceIndex((*a.visible("director",0),b),src)
        self.assertEqual(len(passages(idx,src,"director",0).visible("director",0)),2)
    def test_no_truncation_of_long_line(self):
        idx,src=example([d("a"*1300),d("b")])
        rows=passages(idx,src,"director",0).visible("director",0)
        self.assertEqual({r.text for r in rows},{"a"*1300,"b"})
if __name__=="__main__": unittest.main()
