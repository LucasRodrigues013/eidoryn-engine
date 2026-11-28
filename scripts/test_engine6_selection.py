import unittest
from dataclasses import replace
from eidoryn.engine6 import Evidence,EvidenceIndex,text_hash
from eidoryn.engine6_passages import passages
from eidoryn.engine6_structural import StructuralView
from eidoryn.engine6_epistemic import EpistemicView
from eidoryn.engine6_fusion import SelectiveView
from eidoryn.engine6_selection import CoverageView,editorial

def example():
    texts=["## Cena","A porta abriu.","O homem falou:","— Talvez eu vá — disse Ana.","O viajante ouviu.","*Encerramento narrativo provisório do dia 2. Rascunho.*","O cão correu.","segredo invisível","O cão voltou.","## Próximos caminhos","1. Explorar a torre.","## Capítulo seguinte","O vento soprou.","futuro invisível"]
    raw="\n\n".join(texts);sha=text_hash(raw);rs=[];i=0
    for j,s in enumerate(texts):
        rs.append(Evidence("p"+str(j),"p",sha,i,i+len(s),s,"draft","episodic",("other",) if j==7 else ("director",),(),10 if j==13 else 0));i+=len(s)+2
    src={"p":raw};return EvidenceIndex(rs,src),src,rs
class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.x,self.s,self.rs=example();self.e=EpistemicView(self.x,self.s,"director",0);self.st=StructuralView(self.x,passages(self.x,self.s,"director",0),self.s,"director",0);self.v=CoverageView(SelectiveView(self.e,self.st))
    def test_editorial(self):
        self.assertTrue(editorial(self.rs[5]));self.assertFalse(editorial(self.rs[4]));self.assertIn(self.rs[5].id,self.v.extra)
        r=self.e.span(self.rs[3:7]);self.assertEqual(self.v.clean_fragments(r),(self.e.span(self.rs[3:5]),self.rs[6]))
    def test_merge_preserves_unique(self):
        a=self.e.span(self.rs[1:3]);b=self.e.span(self.rs[2:5]);self.v.ranked=lambda q,m:(a,b)
        p=self.v.retrieve("porta","union_rrf",1,1000,True)
        self.assertEqual(p["records"],(self.e.span(self.rs[1:5]),));self.assertEqual(p["trace"][-1][1],"merged")
    def test_partial_not_containment(self):
        a=self.e.span(self.rs[1:3]);b=self.e.span(self.rs[2:5]);self.v.ranked=lambda q,m:(a,b)
        p=self.v.retrieve("porta","union_rrf",2,1000)
        self.assertTrue(any(r.end==self.rs[4].end for r in p["records"]))
    def test_contained(self):
        a=self.e.span(self.rs[1:5]);self.v.ranked=lambda q,m:(a,self.rs[2])
        p=self.v.retrieve("porta","union_rrf",2,1000,True)
        self.assertEqual(len(p["records"]),1);self.assertEqual(p["trace"][-1][1],"contained")
    def test_no_crossing(self):
        self.assertIsNone(self.v.join(self.e.span(self.rs[3:6]),self.e.span(self.rs[4:7]),1000))
        self.assertFalse(self.v.parts(self.e.span(self.rs[6:9])))
    def test_bounds_safety(self):
        for m in ("union_rrf","union_round","union_linked","union_relation","union_balanced"):
            for b in (0,50,3000,12000):
                p=self.v.retrieve("porta cão vento torre",m,3,b)
                self.assertLessEqual(p["used_characters"],b);self.assertLessEqual(len(p["records"]),3)
                self.assertEqual(p["used_characters"],sum(len(r.text) for r in p["records"]))
                self.assertTrue(all(self.v.parts(r) and r.text==self.s[r.source][r.start:r.end] for r in p["records"]))
    def test_determinism(self):
        for m in ("union_rrf","union_round","union_linked","union_relation","union_balanced"):
            self.assertEqual(self.v.retrieve("porta cão",m),self.v.retrieve("porta cão",m))
if __name__=="__main__":unittest.main()
