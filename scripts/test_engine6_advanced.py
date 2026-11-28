import unittest
from eidoryn.engine6 import Evidence,EvidenceIndex,text_hash
from eidoryn.engine6_advanced import AdvancedView,snow_terms,rrf
from eidoryn.core import RuleError
def sample():
    data=[("A hospedagem possui quartos.","director",0),("O viajante está hospedado.","director",0),("Não pagou 17 moedas.","director",0),("segredo hospedagem","other",0),("futuro hospedagem","director",10)]
    src={};rows=[]
    for i,(s,a,t) in enumerate(data):
        k="p"+str(i);src[k]=s;rows.append(Evidence(k,k,text_hash(s),0,len(s),s,"draft","episodic",(a,),(),t))
    return EvidenceIndex(rows,src)
class AdvancedTests(unittest.TestCase):
    def test_snowball_negation_numbers(self):
        self.assertEqual(snow_terms("Não 17 nem jamais"),["nao","17","nem","jamais"])
    def test_snowball_variant(self):
        self.assertEqual(snow_terms("pagamentos"),snow_terms("pagamento"))
    def test_all_models_only_visible(self):
        x=sample();v=AdvancedView(x,"director",0)
        for m in ("prefix","snow","word","char","lsa"):
            model=v.build(m);self.assertEqual(model.rows,v.rows)
            self.assertTrue(all(r in v.rows for r in model.ranked("hospedagem")))
    def test_empty_view(self):
        v=AdvancedView(sample(),"nobody",0)
        for m in ("word","char","lsa"):
            self.assertEqual(v.build(m).ranked("x"),())
    def test_unknown_query(self):
        v=AdvancedView(sample(),"director",0)
        self.assertEqual(v.build("word").ranked("zzzzzz"),())
    def test_rrf_stability(self):
        v=AdvancedView(sample(),"director",0);a,b,c=v.rows
        self.assertEqual(rrf(((a,b),(b,c)),3)[0],b)
    def test_scope_mismatch(self):
        x=sample();a=AdvancedView(x,"director",0);b=AdvancedView(x,"director",10)
        with self.assertRaises(RuleError):a.retrieve({"prefix":a.build("prefix"),"lsa":b.build("lsa")},"hospedagem","interleave")
    def test_budget_and_literal(self):
        v=AdvancedView(sample(),"director",0);models={m:v.build(m) for m in ("prefix","snow","char","lsa")}
        p=v.retrieve(models,"hospedagem","rrf",limit=2,budget=30)
        self.assertLessEqual(p["used_characters"],30);self.assertLessEqual(len(p["records"]),2)
        self.assertTrue(all(r in v.rows for r in p["records"]))
if __name__=="__main__":unittest.main()
