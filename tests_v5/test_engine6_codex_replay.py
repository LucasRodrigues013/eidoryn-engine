import unittest
from pathlib import Path
from eidoryn.engine6_codex import from_campaign
from eidoryn.engine6_codex_replay import prefix,replay
from eidoryn.core import RuleError
ROOT=Path(__file__).resolve().parents[1]
class CodexReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.c=from_campaign(ROOT)
    def test_all_chapters_have_reviewed_extract(self):
        chapters={x.get("chapter") for p in self.c["characters"].values() for rows in p["fields"].values() for x in rows}
        chapters.update(x.get("chapter") for rows in self.c["collections"].values() for x in rows)
        self.assertEqual({f"cap{i:03}" for i in range(1,34)}-chapters,set())
    def test_early_prefix_no_future(self):
        x=prefix(self.c,{"campaign/confirmed/capitulo_cap001.md","checkpoints/03_ESTADO_DA_HISTORIA.json"},"cap001")
        self.assertNotIn("talia venn",x["characters"])
        self.assertEqual(len(x["literary_coverage"]),1)
    def test_no_main_checkout_replay(self):
        with self.assertRaises(RuleError):replay(ROOT)
    def test_route_and_environment_not_empty(self):
        self.assertTrue(self.c["collections"]["routes"])
        self.assertTrue(self.c["collections"]["environment"])
    def test_custody_not_ownership(self):
        self.assertTrue(any("propriedade não explicitada" in str(x["value"]) for x in self.c["characters"]["serah"]["fields"]["inventory_resources"]))
