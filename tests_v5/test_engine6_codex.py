import unittest
from copy import deepcopy
from pathlib import Path
from eidoryn.core import RuleError
from eidoryn.engine6_codex import Codex,FIELDS,validate_profile,validate_transition,from_campaign,summary

ROOT=Path(__file__).resolve().parents[1]
class CodexTests(unittest.TestCase):
    def fixture(self):
        c=Codex();path=c.source({"path":"synthetic.json","sha256":"a"*64},{"people":[{"name":"Nora","id":"n1","eyes":"verdes"}]})
        c.person("Nora",path,["people",0],"DRAFT_NON_CANON");c.finish()
        return c
    def test_40_slots_unknown(self):
        c=self.fixture();p=c.people["nora"];self.assertEqual(len(FIELDS),40);self.assertEqual(len(p["unknown_fields"]),37)
        self.assertEqual(p["presence"],"NOT_INFERRED");self.assertEqual(p["fields"]["eyes"][0]["value"],"verdes")
    def test_source_pointer(self):
        c=self.fixture();p=c.people["nora"];self.assertEqual(p["fields"]["eyes"][0]["pointer"],"/people/0/eyes")
    def test_new_character_slots(self):
        c=self.fixture();old=deepcopy(c.people)
        path=c.source({"path":"other.json","sha256":"b"*64},{"name":"Miro"})
        c.person("Miro",path,[],"DRAFT_NON_CANON");c.finish();self.assertTrue(validate_transition(old,c.people))
        del c.people["miro"]["fields"]["eyes"]
        with self.assertRaises(RuleError):validate_transition(old,c.people)
    def test_old_claim_cannot_disappear(self):
        c=self.fixture();old=deepcopy(c.people);c.people["nora"]["fields"]["eyes"]=[]
        c.finish()
        with self.assertRaises(RuleError):validate_transition(old,c.people)
    def test_conflicting_ids_flagged(self):
        c=self.fixture();p=c.source({"path":"other.json","sha256":"b"*64},{"name":"Nora","id":"n2"})
        c.person("Nora",p,[],"DOSSIER_LORE");c.finish()
        self.assertEqual(c.people["nora"]["identity_status"],"REVIEW_REQUIRED")
    def test_same_id_different_names_not_merged(self):
        c=self.fixture();p=c.source({"path":"other.json","sha256":"b"*64},{"name":"Miro","id":"n1"})
        c.person("Miro",p,[],"DOSSIER_LORE");self.assertIn("n1",c.finish());self.assertEqual(len(c.people),2)
    def test_claim_integrity(self):
        c=self.fixture();p=c.people["nora"];p["fields"]["eyes"][0]["value"]="azuis"
        with self.assertRaises(RuleError):validate_profile(p)
    def test_real_campaign(self):
        c=from_campaign(ROOT);p=c["characters"]["elion"]
        self.assertGreaterEqual(len(c["characters"]),23);self.assertTrue(p["fields"]["inventory_resources"])
        self.assertTrue(c["collections"]["objects"]);self.assertTrue(c["collections"]["relationships"])
        self.assertTrue(c["collections"]["locations"]);self.assertFalse(c["campaign_changed"])
        self.assertTrue(all(len(x["fields"])==40 for x in c["characters"].values()))

    def test_claim_cannot_move_to_another_field(self):
        c=self.fixture();old=deepcopy(c.people);p=c.people["nora"]
        p["fields"]["hair"]=p["fields"]["eyes"];p["fields"]["eyes"]=[]
        c.finish()
        with self.assertRaises(RuleError):validate_transition(old,c.people)
