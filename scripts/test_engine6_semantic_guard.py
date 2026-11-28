import unittest
from eidoryn.engine6 import Evidence,EvidenceIndex,text_hash
from eidoryn.engine6_ai import Ranker, rank
from eidoryn.engine6_semantic_guard import guarded_rank

class GuardTests(unittest.TestCase):
    def index(self):
        rows=[]; src={}
        for id,text,aud,time in (
          ("a","O viajante guardou a espada.",("director",),0),
          ("b","O refúgio estava aberto.",("director",),0),
          ("c","espada espada espada",("other",),0),
          ("d","espada espada espada",("director",),99)):
            src[id]=text
            rows.append(Evidence(id,id,text_hash(text),0,len(text),text,"draft","episodic",aud,(),time))
        return EvidenceIndex(rows,src)
    def test_degenerate_uses_bm25(self):
        idx=self.index(); m=Ranker((0,0,2,.1),"a"*64,1)
        a=guarded_rank(idx,"espada","director",0,model=m)
        self.assertEqual(a["effective_mode"],"bm25")
        self.assertEqual(a["records"],rank(idx,"espada","director",0,mode="bm25"))
        self.assertEqual([r.id for r in a["records"]],["a"])
        self.assertFalse(a["activated"])
    def test_concept_fallback_preserves_synonym(self):
        a=guarded_rank(self.index(),"abrigo","director",0,model=Ranker((0,0,2,.1),"a"*64,1))
        self.assertEqual(a["effective_mode"],"concept")
        self.assertEqual([r.id for r in a["records"]],["b"])
    def test_healthy_weights_unchanged(self):
        idx=self.index(); m=Ranker((.1,.1,2,.1),"a"*64,1)
        a=guarded_rank(idx,"espada","director",0,model=m)
        self.assertEqual(a["records"],rank(idx,"espada","director",0,mode="learned",model=m))
        self.assertIsNone(a["fallback_reason"])
    def test_explicit_entity_hint_does_not_trigger_heuristic(self):
        a=guarded_rank(self.index(),"abrigo","director",0,model=Ranker((0,0,2,.1),"a"*64,1),hints=("npc",))
        self.assertEqual(a["effective_mode"],"learned")
        self.assertIsNone(a["fallback_reason"])
if __name__=="__main__": unittest.main()
