import unittest
from eidoryn.engine6 import Evidence,EvidenceIndex,text_hash
from eidoryn.engine6_passages import passages
from eidoryn.engine6_structural import StructuralView,diverse,overlap,is_time
from eidoryn.core import RuleError
def example():
    texts=["## Cena","Ano 843 · 17 de Brotar · 07:20 · Primavera","Ponte de Orvald, Valemir","O viajante abriu a porta.","segredo invisível","A viajante fechou a janela.","futuro invisível"]
    raw="\n\n".join(texts);sha=text_hash(raw);rs=[];i=0
    for j,s in enumerate(texts):
        rs.append(Evidence("p"+str(j),"p",sha,i,i+len(s),s,"draft","episodic",("other",) if j==4 else ("director",),(),10 if j==6 else 0))
        i+=len(s)+2
    src={"p":raw};idx=EvidenceIndex(rs,src);return idx,src,rs
class StructuralTests(unittest.TestCase):
    def test_temporal_visible(self):
        idx,src,rs=example();v=StructuralView(idx,passages(idx,src,"director",0),src,"director",0)
        self.assertTrue(is_time(rs[1]));self.assertIn(rs[1],v.temporal("Em que data e hora estava na ponte?"))
        self.assertFalse(v.temporal("Qual objeto?"))
    def test_no_hidden_or_future(self):
        idx,src,rs=example();v=StructuralView(idx,passages(idx,src,"director",0),src,"director",0)
        for m in ("baseline","pool","diverse","structure","combined"):
            for r in v.retrieve("data hora viajante janela segredo futuro",m)["records"]:
                self.assertNotIn("invisível",r.text);self.assertEqual(r.text,src[r.source][r.start:r.end])
    def test_gap_resets_metadata(self):
        idx,src,rs=example();v=StructuralView(idx,passages(idx,src,"director",0),src,"director",0)
        self.assertEqual(v.meta[rs[5].id],())
    def test_diverse_budget(self):
        idx,src,rs=example();w=passages(idx,src,"director",0);p=diverse(w.visible("director",0),3,100)
        self.assertLessEqual(p["used_characters"],100);self.assertLessEqual(len(p["records"]),3)
        self.assertTrue(all(overlap(a,b)<.5 for i,a in enumerate(p["records"]) for b in p["records"][i+1:]))
    def test_no_truncate(self):
        idx,src,rs=example();self.assertEqual(diverse((rs[1],),10,3)["records"],())
    def test_reject_incompatible_window(self):
        idx,src,rs=example();bad=Evidence("bad","p",rs[0].source_sha256,rs[3].start,rs[5].end,src["p"][rs[3].start:rs[5].end],"draft","episodic",("director",),(),0)
        with self.assertRaises(RuleError):StructuralView(idx,EvidenceIndex([bad],src),src,"director",0)
    def test_classification_filter(self):
        idx,src,rs=example();v=StructuralView(idx,passages(idx,src,"director",0),src,"director",0,kinds=("canonical",))
        self.assertEqual(v.retrieve("hora","combined")["records"],())
if __name__=="__main__":unittest.main()
