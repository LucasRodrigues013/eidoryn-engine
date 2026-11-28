import unittest
from eidoryn.engine6 import Evidence,EvidenceIndex,text_hash
from eidoryn.engine6_passages import passages
from eidoryn.engine6_structural import StructuralView
from eidoryn.engine6_epistemic import EpistemicView
from eidoryn.engine6_convergence import CachedView,clauses
from eidoryn.core import RuleError

def example():
    texts=["## Cena","Ano 843 · 17 de Brotar · 07:20 · Primavera","O viajante decidiu sair.","Ela respondeu:","— Talvez eu vá — disse Ana. Não prometo nada.","segredo invisível","— Ouvira falar de um rumor.","## Próximos caminhos","1. Explorar a torre.","Ação livre: decidir.","## Capítulo seguinte","A porta abriu.","*Trecho novo após a abertura*","A chuva caiu.","futuro invisível"]
    raw="\n\n".join(texts);sha=text_hash(raw);rs=[];i=0
    for j,s in enumerate(texts):
        rs.append(Evidence("p"+str(j),"p",sha,i,i+len(s),s,"draft","episodic",("other",) if j==5 else ("director",),(),10 if j==14 else 0));i+=len(s)+2
    src={"p":raw};return EvidenceIndex(rs,src),src,rs
class ConvergenceTests(unittest.TestCase):
    def setUp(self):
        self.x,self.s,self.rs=example();self.epi=EpistemicView(self.x,self.s,"director",0);self.st=StructuralView(self.x,passages(self.x,self.s,"director",0),self.s,"director",0);self.v=CachedView(self.epi,self.st)
    def test_exact_cache(self):
        for q in ("carta porta","rumor","decidiu sair","data hora primavera"):
            for old,new in (("linked","cached_linked"),("linked_compact","cached_compact")):
                for b in (100,3000,12000):self.assertEqual(self.epi.retrieve(q,old,self.st,10,b),self.v.retrieve(q,new,10,b))
    def test_literal_clause_offsets(self):
        r=self.rs[4];cs=self.v.claims[r.id];self.assertEqual(len(cs),2)
        for c in cs:self.assertTrue(r.start<=c.start<c.end<=r.end)
        self.assertIn("possibility_cue",cs[0].cues);self.assertIn("negation_cue",cs[1].cues)
        self.assertEqual(self.s["p"][cs[0].attribution_start:cs[0].attribution_end],"Ana")
        self.assertIsNone(cs[1].speaker_mention)
    def test_exclusion(self):
        for m in ("cached_linked","cached_compact","balanced","seed_first","scene","converge"):
            p=self.v.retrieve("torre porta rumor chuva",m,10,3000)
            self.assertTrue(all(self.epi.safe(r) and self.s["p"][r.start:r.end]==r.text for r in p["records"]))
            self.assertFalse(any("invisível" in r.text or "Explorar a torre" in r.text for r in p["records"]))
    def test_forward_scope(self):
        for r,x in self.v.forward.items():
            self.assertTrue(self.epi.safe(x));self.assertTrue(x.start<=r.start and x.end>=r.end)
    def test_budget(self):
        for m in ("balanced","seed_first","scene","converge"):
            for b in (0,30,3000,12000):
                p=self.v.retrieve("porta rumor chuva",m,2,b)
                self.assertLessEqual(p["used_characters"],b);self.assertLessEqual(len(p["records"]),2)
    def test_mixed_view(self):
        s=StructuralView(self.x,passages(self.x,self.s,"director",10),self.s,"director",10)
        with self.assertRaises(RuleError):CachedView(self.epi,s)
    def test_menu_claims(self):
        self.assertTrue(all("unexecuted_option" in c.cues for c in self.v.claims[self.rs[8].id]))
if __name__=="__main__":unittest.main()
