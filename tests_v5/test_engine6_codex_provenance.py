import unittest
from pathlib import Path
from eidoryn.engine6_codex_provenance import audit,pointer_value
from eidoryn.engine6_codex import from_campaign
ROOT=Path(__file__).resolve().parents[1]
class CodexProvenanceTests(unittest.TestCase):
    def test_full_real_field_and_collection_provenance(self):
        x=audit(ROOT);self.assertEqual(x["groups"],31);self.assertEqual(x["slots"],1240)
        self.assertFalse(x["certified"]);self.assertEqual(x["source_private_motives"],{"EMPTY_PRIVATE_MOTIVES_SOURCE_NOT_ABSENCE":13})
        self.assertEqual(x["field_claim_labels"].get("DIRECTOR_MOTIVE_NOT_KNOWER_FACT",0),0)
        self.assertEqual(x["coverage_comparison"]["previous_unknown"],1014)
        self.assertGreater(x["coverage_comparison"]["newly_evidenced_slots"],0)
    def test_recovered_route_is_not_current(self):
        c=from_campaign(ROOT);p=c["characters"]["laira senn"]
        self.assertTrue(any(x["value"]=="elyriana" and x["classification"]=="HISTORICAL_ROUTE_PENDING_FRAGMENT" for x in p["fields"]["species"]))
        self.assertEqual(p["presence"],"NOT_INFERRED")
    def test_pointer_escape(self):
        self.assertEqual(pointer_value({"a/b":{"~c":[7]}},"/a~1b/~0c/0"),7)

    def test_private_motives_stay_out_of_actor_knowledge(self):
        c=from_campaign(ROOT)
        self.assertTrue(all(not r["pointer"].endswith("/private_motives") for p in c["characters"].values() for r in p["fields"]["knowledge"]))
