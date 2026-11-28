import unittest
from pathlib import Path
from copy import deepcopy
from eidoryn.core import RuleError
from eidoryn.engine6_codex import from_campaign
from eidoryn.engine6_codex_history import transition,process_checked
ROOT=Path(__file__).resolve().parents[1]
class HistoricalCodexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.c=from_campaign(ROOT)
    def test_all_existing_chapters_read(self):
        self.assertEqual([x["chapter"] for x in self.c["literary_coverage"]],[f"cap{i:03}" for i in range(1,34)])
        self.assertTrue(all(x["characters"]>0 for x in self.c["literary_coverage"]))
    def test_early_literal_extraction(self):
        self.assertTrue(any(x.get("quote") and x["value"]=="grisalhos" for x in self.c["characters"]["hadrik tor"]["fields"]["hair"]))
        self.assertGreaterEqual(self.c["curated_extractions"],35)
    def test_mentions_not_encounters(self):
        self.assertTrue(all(x["classification"]=="LITERAL_MENTION_ONLY" for rows in self.c["literal_mentions"].values() for x in rows))
        self.assertEqual(self.c["unresolved_anonymous_candidates"][0]["identity"],"UNESTABLISHED")
    def test_same_head_and_history(self):
        self.assertTrue(transition(self.c,self.c))
    def test_loss_of_real_history_rejected(self):
        b=deepcopy(self.c);b["head_sha256"]="0"*64;b["collections"]["inventory"]=[]
        with self.assertRaises(RuleError):transition(self.c,b)
    def test_original_checkout_not_writer(self):
        with self.assertRaises(RuleError):process_checked(ROOT)

    def test_three_identity_aliases_source_bound(self):
        self.assertEqual(set(self.c["identity_reconciliations"]),{"malvi copa","soren","brena salo"})
        for k,v in self.c["identity_reconciliations"].items():
            p=self.c["characters"][k]
            self.assertEqual(p["canonical_lookup_id"],v["canonical_id"])
            self.assertIn(v["alias"],p["identifiers"])
    def test_individual_knowledge_current_source(self):
        p=self.c["characters"]["elion"]
        refs=[x for x in p["fields"]["knowledge"] if x["source"]["path"].endswith("CAP033_CONTINUIDADE.json") and x["pointer"].startswith("/runtime_state/knowledge/player/")]
        self.assertEqual(len(refs),153)
        self.assertTrue(all(x["value"]["knower"]=="player" for x in refs))
