import unittest
from eidoryn.engine6 import Evidence,EvidenceIndex,text_hash
from eidoryn.engine6_review_view import ReviewView
from eidoryn.engine6 import qualification,METRICS
from eidoryn.core import RuleError

class ReviewTests(unittest.TestCase):
    def setUp(self):
        texts=["## Cena","O viajante ajudou o homem.","O homem respondeu:","— Siga pela estrada — disse Ana.","*Encerramento narrativo provisório do dia 2.*","segredo da guarda","O viajante partiu.","futuro invisível"]
        raw="\n\n".join(texts);sha=text_hash(raw);rs=[];i=0
        for j,s in enumerate(texts):
            rs.append(Evidence("p"+str(j),"p",sha,i,i+len(s),s,"draft","episodic",("guard",) if j==5 else ("director",),(),10 if j==7 else 0));i+=len(s)+2
        self.src={"p":raw};self.rs=rs;self.index=EvidenceIndex(rs,self.src)
        self.v=ReviewView(self.index,self.src,"director",0)
    def test_literal_and_visibility(self):
        for m in ("round","exact_mix","reserved_mix"):
            p=self.v.retrieve("estrada viajante segredo futuro encerramento",m,10,12000)
            self.assertTrue(all(r.text==self.src[r.source][r.start:r.end] and "segredo" not in r.text and "futuro" not in r.text and "Encerramento" not in r.text for r in p["records"]))
    def test_budget_determinism(self):
        for m in ("round","exact_mix","reserved_mix"):
            for b in (0,25,3000,12000):
                p=self.v.retrieve("viajante estrada",m,3,b)
                self.assertEqual(p,self.v.retrieve("viajante estrada",m,3,b))
                self.assertLessEqual(len(p["records"]),3);self.assertLessEqual(p["used_characters"],b)
    def test_actor_scope(self):
        v=ReviewView(self.index,self.src,"guard",0)
        for m in ("round","exact_mix","reserved_mix"):
            p=v.retrieve("segredo estrada",m,10,12000)
            self.assertTrue(all(r.audiences==("guard",) for r in p["records"]))
    def test_reserved_seed_preservation(self):
        q="viajante estrada";a=self.v.base.retrieve(q,"union_round",8,9000)["records"];p=self.v.retrieve(q,"reserved_mix",10,12000)
        for r in a:
            for line in self.v.base.parts(r):
                self.assertTrue(any(x.source==line.source and x.start<=line.start and x.end>=line.end for x in p["records"]))
    def test_unknown_and_bounds(self):
        with self.assertRaises(RuleError):self.v.retrieve("estrada","unknown")
        with self.assertRaises(RuleError):self.v.retrieve("estrada","round",0,12000)
    def test_missing_gate_not_certification(self):
        a=qualification({},None,None,False);self.assertEqual(a["status"],"HOLD");self.assertFalse(a["certified"]);self.assertEqual(set(a["metrics"]),set(METRICS))
if __name__=="__main__":unittest.main()
