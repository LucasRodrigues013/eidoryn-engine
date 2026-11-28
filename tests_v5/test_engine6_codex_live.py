import unittest
from pathlib import Path
from eidoryn.engine6_codex_live import build,field_review
from eidoryn.engine6_codex import FIELDS
from eidoryn.engine6_codex_submission_replay import replay
from eidoryn.core import RuleError
ROOT=Path(__file__).resolve().parents[1]
class LiveCodexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.x=build(ROOT)
    def test_each_profile_all_fields(self):
        self.assertEqual(len(self.x["people"]),31)
        for p in self.x["people"].values():
            self.assertEqual(set(p["fields"]),set(FIELDS))
            for v in p["fields"].values():
                self.assertEqual(v["claims"],len(v["claim_refs"]))
                self.assertEqual(v["claims"]==0,v["status"]=="UNKNOWN")
    def test_unknown_not_absent(self):
        i=self.x["inventory"];self.assertIsNone(i["total_balance"])
        self.assertEqual(len(i["baseline_entries"]),58)
        for id in ("corda","alavanca","escada"):
            self.assertEqual(i["baseline_entries"][id]["current_status"],"LOCATION_UNKNOWN_NOT_LOSS")
            self.assertIsNone(i["baseline_entries"][id]["quantity"])
    def test_separate_deltas_and_stocks(self):
        self.assertEqual(self.x["known_item_deltas"]["value"]["moedas"],-7)
        self.assertIsNone(self.x["inventory"]["total_balance"])
        self.assertFalse(self.x["inventory"]["stock_complete"])
    def test_no_presence_or_relation_inference(self):
        self.assertTrue(all(p["presence"]=="NOT_INFERRED" for p in self.x["people"].values()))
        self.assertEqual(self.x["typed_relations"]["value"],{})
        self.assertEqual(self.x["company"]["value"],{})
        self.assertEqual(self.x["romance"]["value"],{})
    def test_current_cursor_source(self):
        self.assertEqual(self.x["chapter"],"cap033")
        self.assertEqual(self.x["current_cursor"]["pointer"],"/last_scene")
        self.assertEqual(len(self.x["current_locations"]["value"]),45)
        self.assertEqual(len(self.x["current_knowledge"]["value"]["player"]),153)
    def test_replay_reject_primary_checkout(self):
        with self.assertRaises(RuleError):replay(ROOT,ROOT)
