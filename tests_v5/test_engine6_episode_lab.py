import unittest
from pathlib import Path
from eidoryn.engine6_episode_lab import evaluate,load
from eidoryn.engine6_operational import authority

ROOT=Path(__file__).resolve().parents[1]
class EpisodeLabTests(unittest.TestCase):
    def test_full_compact_arcs_and_power_coverage(self):
        result=evaluate(ROOT)
        self.assertEqual(len(result["episodes"]),5)
        self.assertTrue(all(x["scenes"]>=2 for x in result["episodes"]))
        self.assertFalse(result["full_length_certified"])
        self.assertFalse(result["production_activated"])
    def test_pinned_cursor(self):
        self.assertEqual(load(ROOT)["base_head"],authority(ROOT)["head_sha256"])
