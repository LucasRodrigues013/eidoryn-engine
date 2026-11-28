import unittest
from eidoryn.core import RuleError
from eidoryn.engine6 import (Evidence, EvidenceIndex, text_hash, prose_metrics,
                             partition_audit, qualification, feedback_record, METRICS)

class Engine6Tests(unittest.TestCase):
    def record(self, id="a", text="A árvore guarda uma memória.", audience=("player",), minute=0, kind="draft"):
        return Evidence(id, id, text_hash(text), 0, len(text), text, kind, "episodic", audience, ("tree",), minute)

    def test_accent_retrieval(self):
        r = self.record()
        index = EvidenceIndex([r], {r.source:r.text})
        self.assertEqual(index.search("arvore memoria", "player", 0), (r,))

    def test_hidden_future_and_rumor_filters(self):
        rows = [self.record(), self.record("b", audience=("director",)),
                self.record("c", minute=20), self.record("d", kind="rumor")]
        index = EvidenceIndex(rows, {r.source:r.text for r in rows})
        self.assertEqual(index.search("árvore", "player", 0, kinds=("draft",)), (rows[0],))
        self.assertEqual(index.search("árvore", "unknown", 100), ())
        self.assertEqual(index.search("árvore", "player", 0, entities=("other",)), ())

    def test_hidden_cannot_change_ranking(self):
        a = self.record()
        b = self.record("b", audience=("director",))
        self.assertEqual(EvidenceIndex([a,b], {"a":a.text,"b":b.text}).search("árvore","player",0),
                         EvidenceIndex([a], {"a":a.text}).search("árvore","player",0))

    def test_evidence_mismatch_and_duplicate(self):
        r = self.record()
        for rows, sources in (([r], {"a":"altered"}), ([r,r], {"a":r.text})):
            with self.assertRaises(RuleError):
                EvidenceIndex(rows,sources)

    def test_no_implicit_visibility(self):
        with self.assertRaises(RuleError):
            self.record(audience=())

    def test_prose_metrics(self):
        result = prose_metrics("# Título\n\nA árvore.\n— Sim.")
        self.assertEqual(result["words"], 3)
        self.assertEqual(result["characters"], len("A árvore.\n— Sim."))
        self.assertIsNone(result["literary_score"])

    def test_partition_leakage(self):
        a = {"id":"a","partition":"development","lineages":["l1"],"source_hashes":["a"*64]}
        b = {"id":"b","partition":"reserved","lineages":["l2"],"source_hashes":["a"*64]}
        with self.assertRaises(RuleError):
            partition_audit([a,b])
        b["source_hashes"] = ["b"*64]
        self.assertFalse(partition_audit([a,b])["complete"])
        b["lineages"] = ["l1"]
        with self.assertRaises(RuleError):
            partition_audit([a,b])

    def test_complete_partitions(self):
        rows = [{"id":p,"partition":p,"lineages":[p],"source_hashes":[str(i)*64]}
                for i,p in enumerate(("development","validation","reserved"))]
        self.assertTrue(partition_audit(rows)["complete"])

    def test_empty_qualification_holds(self):
        self.assertEqual(qualification({},None,None,False)["status"], "HOLD")

    def test_screening_never_certifies(self):
        metrics = {k:{"numerator":100,"denominator":100,"evidence":["synthetic"],"population":"fixture"}
                   for k in METRICS}
        result = qualification(metrics,0,0,True)
        self.assertEqual(result["status"], "REVIEW_READY")
        self.assertFalse(result["certified"])
        self.assertEqual(qualification(metrics,1,0,True)["status"], "HOLD")
        self.assertEqual(qualification(metrics,0,None,True)["status"], "HOLD")
        self.assertEqual(qualification(metrics,0,0,False)["status"], "HOLD")

    def test_metric_without_denominator_rejected(self):
        with self.assertRaises(RuleError):
            qualification({"fact_accuracy":{"numerator":0,"denominator":0,"evidence":["fixture"],"population":"fixture"}},0,0,False)

    def test_feedback_only_proposes(self):
        r = feedback_record("Aprofundar diálogos","editorial",["synthetic"],"a"*64,"suggestion")
        self.assertFalse(r["policy_changed"])
        self.assertEqual(r["status"], "PROPOSAL_ONLY")
        self.assertEqual(len(r["record_sha256"]),64)
