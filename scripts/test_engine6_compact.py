import unittest
from eidoryn.engine6 import Evidence,EvidenceIndex,text_hash
from eidoryn.engine6_passages import passages
from eidoryn.engine6_structural import StructuralView,overlap
from eidoryn.engine6_compact import CompactView,compact,disjoint,boundary
from eidoryn.core import RuleError

def example():
    texts=["## Cena antiga","Uma porta vermelha.","Ano 843 · 17 de Brotar · 07:20 · Primavera","Ponte pública.","O viajante encontrou uma carta.","segredo invisível","O homem guardou a carta.","***","Outra cena","futuro invisível"]
    raw="\n\n".join(texts);sha=text_hash(raw);rs=[];i=0
    for j,s in enumerate(texts):
        rs.append(Evidence("p"+str(j),"p",sha,i,i+len(s),s,"draft","episodic",("other",) if j==5 else ("director",),(),10 if j==9 else 0));i+=len(s)+2
    src={"p":raw};return EvidenceIndex(rs,src),src,rs
class CompactTests(unittest.TestCase):
    def test_no_boundaries_crossed(self):
        x,s,rs=example();rows=compact(x,s,"director",0).visible("director",0)
        for r in rows:
            self.assertEqual(r.text,s[r.source][r.start:r.end])
            self.assertNotIn("invisível",r.text)
            for a in rs:
                if boundary(a) and a.start>=r.start and a.end<=r.end:self.assertEqual(r,a)
    def test_no_truncation(self):
        x,s,rs=example();rows=compact(x,s,"director",0,cap=3).visible("director",0)
        self.assertEqual(set(rows),set(x.visible("director",0)))
    def test_header_no_previous_scene(self):
        x,s,rs=example();v=CompactView(x,s,"director",0)
        self.assertNotIn("porta",v.headers[rs[2]]);self.assertIn("ponte",v.headers[rs[2]])
        self.assertNotIn("invis",v.headers[rs[2]])
    def test_hidden_gap(self):
        x,s,rs=example();v=CompactView(x,s,"director",0)
        self.assertTrue(all(not (r.start<=rs[5].start<r.end) for r in v.rank.rows))
    def test_disjoint(self):
        x,s,rs=example();rows=compact(x,s,"director",0).visible("director",0)
        p=disjoint(rows,10,500)
        self.assertTrue(all(overlap(a,b)==0 for i,a in enumerate(p["records"]) for b in p["records"][i+1:]))
        self.assertLessEqual(p["used_characters"],500)
    def test_hybrid_scope(self):
        x,s,rs=example();v=CompactView(x,s,"director",0);other=StructuralView(x,passages(x,s,"director",10),s,"director",10)
        with self.assertRaises(RuleError):v.retrieve("carta","hybrid",structural=other)
    def test_modes_budget(self):
        x,s,rs=example();v=CompactView(x,s,"director",0);st=StructuralView(x,passages(x,s,"director",0),s,"director",0)
        for m in ("compact","disjoint","hybrid"):
            p=v.retrieve("carta",""+m,2,100,st)
            self.assertLessEqual(p["used_characters"],100);self.assertLessEqual(len(p["records"]),2)
            self.assertTrue(all(r.text==s[r.source][r.start:r.end] for r in p["records"]))
if __name__=="__main__":unittest.main()
