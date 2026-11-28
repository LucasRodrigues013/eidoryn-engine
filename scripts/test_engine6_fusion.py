import unittest
from dataclasses import replace
from eidoryn.engine6 import Evidence,EvidenceIndex,text_hash
from eidoryn.engine6_passages import passages
from eidoryn.engine6_structural import StructuralView
from eidoryn.engine6_epistemic import EpistemicView
from eidoryn.engine6_fusion import SelectiveView
from eidoryn.core import RuleError

def example():
    texts=["## Cena","Ano 843 · 17 de Brotar · 07:20 · Primavera","O viajante decidiu sair.","Ela respondeu:","— Talvez eu vá — disse Ana. Não prometo nada.","segredo invisível","— Ouvira falar de um rumor.","## Próximos caminhos","1. Explorar a torre.","Ação livre: decidir.","## Capítulo seguinte","A porta abriu.","*Trecho novo após a abertura*","A chuva caiu.","futuro invisível"]
    raw="\n\n".join(texts);sha=text_hash(raw);rs=[];i=0
    for j,s in enumerate(texts):
        rs.append(Evidence("p"+str(j),"p",sha,i,i+len(s),s,"draft","episodic",("other",) if j==5 else ("director",),(),10 if j==14 else 0));i+=len(s)+2
    src={"p":raw};return EvidenceIndex(rs,src),src,rs
class FusionTests(unittest.TestCase):
    def setUp(self):
        self.x,self.s,self.rs=example();self.e=EpistemicView(self.x,self.s,"director",0);self.st=StructuralView(self.x,passages(self.x,self.s,"director",0),self.s,"director",0);self.v=SelectiveView(self.e,self.st,4)
    def test_parity(self):
        for q in ("porta rumor","data hora primavera","decidiu sair","torre"):
            for a,b in (("linked","lazy_linked"),("linked_compact","lazy_compact")):
                for n in (100,3000,12000):self.assertEqual(self.e.retrieve(q,a,self.st,10,n),self.v.retrieve(q,b,10,n))
    def test_cache_bound(self):
        for r in self.rs:self.v.descriptor(r)
        self.assertLessEqual(len(self.v.cache),4);self.assertGreater(self.v.evictions,0)
        self.assertTrue(all(v is None or all(type(n) is int for n in v) for v in self.v.cache.values()))
    def test_literal_recheck(self):
        r=self.rs[3];self.assertIsNotNone(self.v.descriptor(r))
        self.assertIsNone(self.v.descriptor(replace(r,text="x"*len(r.text))))
    def test_safety(self):
        for m in ("lazy_linked","lazy_compact","rrf","round_robin","coverage"):
            p=self.v.retrieve("torre chuva porta rumor",m)
            self.assertTrue(all(self.e.safe(r) and self.s[r.source][r.start:r.end]==r.text for r in p["records"]))
    def test_budget_trace(self):
        for m in ("rrf","round_robin","coverage"):
            for b in (0,100,3000):
                p=self.v.retrieve("porta chuva rumor",m,2,b,True)
                self.assertLessEqual(p["used_characters"],b);self.assertLessEqual(len(p["records"]),2)
                self.assertEqual(tuple(r for r,s in p["trace"] if s=="selected"),p["records"])
    def test_scope(self):
        st=StructuralView(self.x,passages(self.x,self.s,"director",10),self.s,"director",10)
        with self.assertRaises(RuleError):SelectiveView(self.e,st)
    def test_determinism(self):
        for m in ("rrf","round_robin","coverage"):
            self.assertEqual(self.v.retrieve("porta chuva",m),self.v.retrieve("porta chuva",m))
if __name__=="__main__":unittest.main()
