import unittest
from eidoryn.core import RuleError
from eidoryn.engine6 import Evidence,EvidenceIndex,text_hash
from eidoryn.engine6_ai import rank,train,benchmark,context_pack,features
from eidoryn.engine6_ai_benchmark import cases

class AITests(unittest.TestCase):
    def index(self,items):
        records=[];sources={}
        for i,text,audience,at,layer,entities in items:
            sources[i]=text;records.append(Evidence(i,i,text_hash(text),0,len(text),text,"draft",layer,audience,entities,at))
        return EvidenceIndex(records,sources)
    def test_concept_retrieves_synonym(self):
        x=self.index([("a","O refúgio era quente.",("player",),0,"episodic",())])
        self.assertEqual(rank(x,"abrigo","player",0,mode="lexical"),())
        self.assertEqual(rank(x,"abrigo","player",0)[0].id,"a")
    def test_hidden_future_no_score_effect(self):
        a=("a","O refúgio era quente.",("player",),0,"episodic",())
        b=("b","abrigo abrigo",("director",),0,"relational",("npc","other"))
        c=("c","abrigo",("player",),5,"episodic",())
        self.assertEqual(features(self.index([a]),"abrigo","player",0,hints=("npc",)),
                         features(self.index([a,b,c]),"abrigo","player",0,hints=("npc",)))
    def test_explicit_association(self):
        x=self.index([("a","Vínculo estabelecido",("player",),0,"relational",("npc","friend")),
                      ("b","O amigo descansou.",("player",),0,"episodic",("friend",))])
        self.assertTrue(any(r.id=="b" and v[3]>0 for r,v in features(x,"abrigo","player",0,hints=("npc",))))
    def test_no_association_from_prose(self):
        x=self.index([("a","npc friend",("player",),0,"episodic",("npc","friend")),
                      ("b","Descansou.",("player",),0,"episodic",("friend",))])
        self.assertFalse(any(r.id=="b" for r,v in features(x,"abrigo","player",0,hints=("npc",))))
    def test_classification_filter(self):
        x=self.index([("a","refúgio",("player",),0,"episodic",())])
        self.assertEqual(rank(x,"abrigo","player",0,kinds=("canonical",)),())
    def test_determinism(self):
        d=[c for c in cases() if c["partition"]=="development"]
        self.assertEqual(train(d),train(d));self.assertGreater(train(d).examples,0)
    def test_validation_cannot_train(self):
        with self.assertRaises(RuleError):train(cases())
    def test_fallback(self):
        c=cases()[0];args=(c["index"],c["query"],c["audience"],c["at"])
        self.assertEqual(rank(*args,mode="learned"),rank(*args,mode="concept"))
    def test_source_leakage_rejected(self):
        d=cases();d[-1]["index"]=d[0]["index"];d[-1]["relevant"]=d[0]["relevant"]
        with self.assertRaises(RuleError):benchmark(d)
    def test_lineage_leakage_rejected(self):
        d=cases();d[-1]["lineage"]=d[0]["lineage"]
        with self.assertRaises(RuleError):benchmark(d)
    def test_hidden_label_rejected(self):
        d=cases();d[-1]["relevant"]=["missing"]
        with self.assertRaises(RuleError):benchmark(d)
    def test_benchmark_measures_not_certifies(self):
        r=benchmark(cases());self.assertEqual(r["validation_cases"],6)
        self.assertEqual(set(r["results"]),{"lexical","bm25","concept","learned"})
        self.assertFalse(r["certified"]);self.assertFalse(r["independent_blind"])
        self.assertTrue(all(0<=x["recall_at_k"]<=1 for x in r["results"].values()))
    def test_budget_no_truncation(self):
        x=self.index([("a","refúgio",("player",),0,"episodic",()),("b","abrigo",("player",),0,"episodic",())])
        rows=rank(x,"abrigo","player",0);r=context_pack(rows+rows,6)
        self.assertEqual(len(r["records"]),1);self.assertLessEqual(r["used_characters"],6);self.assertFalse(r["truncated_evidence"])
    def test_empty_query_rejected(self):
        with self.assertRaises(RuleError):rank(cases()[0]["index"],"!!!","player",0)

    def test_positive_id_positions_balanced(self):
        val=[c for c in cases() if c["partition"]=="validation"]
        self.assertEqual(sorted(c["relevant"][0].split("_")[-1] for c in val),["0","0","1","1","2","2"])

    def test_rotated_label_points_to_actual_positive_text(self):
        from eidoryn.engine6_ai_benchmark import ROWS
        for case,row in zip(cases(),ROWS):
            actual=[r.text for r in case["index"].visible("player",0) if r.id in case["relevant"]]
            self.assertEqual(actual,[row[3]])
