import unittest
from eidoryn.engine6 import Evidence,EvidenceIndex,text_hash
from eidoryn.engine6_ai import rank
from eidoryn.engine6_indexed import ScopedBM25,terms,pack,retrieve

def index():
    rows=[];src={}
    for i,(s,k,a,t,e) in enumerate([
      ("A hospedagem oferece quartos.","draft",("director",),0,()),
      ("O viajante estava hospedado.","draft",("director",),0,()),
      ("hospedagem hospedagem","draft",("other",),0,()),
      ("hospedagem futura","draft",("director",),99,()),
      ("hospedagem antiga","canonical",("director",),0,("npc",)),
      ("Não pagou 17 moedas.","draft",("director",),0,())]):
        p="p"+str(i);src[p]=s;rows.append(Evidence(p,p,text_hash(s),0,len(s),s,k,"episodic",a,e,t))
    return EvidenceIndex(rows,src)
class IndexedTests(unittest.TestCase):
    def test_exact_matches_legacy(self):
        x=index();y=ScopedBM25(x,"director",0)
        for q in ("hospedagem","viajante hospedado","não 17","inexistente","a o"):
            self.assertEqual(y.ranked(q),rank(x,q,"director",0,10,"bm25"))
    def test_morph_recovers_variant(self):
        y=ScopedBM25(index(),"director",0,mode="morph")
        self.assertIn("p1",[r.id for r in y.ranked("hospedagem")])
    def test_visibility_no_hidden_statistics(self):
        x=index();y=ScopedBM25(x,"director",0)
        self.assertEqual(len(y.rows),4)
        self.assertNotIn("futura",y.idf)
        self.assertNotIn("p2",[r.id for r in y.ranked("hospedagem")])
        self.assertNotIn("p3",[r.id for r in y.ranked("hospedagem")])
    def test_class_and_entity_scope(self):
        y=ScopedBM25(index(),"director",0,kinds=("canonical",),entities=("npc",))
        self.assertEqual([r.id for r in y.ranked("hospedagem")],["p4"])
    def test_literal_evidence_unchanged(self):
        x=index();r=ScopedBM25(x,"director",0,mode="morph").ranked("hospedagem")
        self.assertTrue(all(a in x.visible("director",0) for a in r))
    def test_negation_and_numbers(self):
        self.assertEqual(terms("Não, 17 e jamais","morph"),["nao","17","jamai"])
    def test_budget(self):
        x=ScopedBM25(index(),"director",0);p=pack(x.ranked("hospedagem"),1,30)
        self.assertLessEqual(p["used_characters"],30);self.assertLessEqual(len(p["records"]),1)
    def test_repeat_determinism(self):
        y=ScopedBM25(index(),"director",0,mode="morph")
        self.assertEqual(y.ranked("hospedagem"),y.ranked("hospedagem"))
    def test_hybrid_exact_same_view(self):
        y=ScopedBM25(index(),"director",0);a=retrieve({"exact_line":y,"exact_passage":y},"hospedagem","exact_hybrid")
        self.assertEqual(a["records"],y.ranked("hospedagem"))
if __name__=="__main__":unittest.main()
