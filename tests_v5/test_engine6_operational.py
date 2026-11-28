import unittest
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
from eidoryn.core import RuleError,digest
from eidoryn import engine6_operational as op

ROOT=Path(__file__).resolve().parents[1]
class OperationalTests(unittest.TestCase):
    def test_config_shadow(self):
        self.assertEqual(op.config(ROOT)["mode"],"shadow")
    def test_invalid_activation(self):
        c=op.config(ROOT);c["production_activated"]=True
        with patch.object(op.g,"obj",return_value=c):
            with self.assertRaises(RuleError):op.config(ROOT)
    def test_rollback_only_advisory(self):
        c=op.config(ROOT);c["mode"]="legacy";before={"head_sha256":"a"*64}
        with patch.object(op,"config",return_value=c),patch.object(op,"authority",return_value=before),patch.object(op.memory,"from_campaign") as m:
            r=op.resume(ROOT);m.assert_not_called();self.assertFalse(r["choice_executed"]);self.assertEqual(r["mode"],"legacy")
    def test_preparation_pins(self):
        req={"choice":"literal"};p={"head_sha256":"a"*64,"request_sha256":digest(req)}
        p["preparation_sha256"]=digest(p)
        self.assertEqual(op.match_preparation(req,p,deepcopy(p),"a"*64),p["preparation_sha256"])
    def test_stale_head(self):
        req={"choice":"literal"};p={"head_sha256":"a"*64,"request_sha256":digest(req)}
        p["preparation_sha256"]=digest(p)
        with self.assertRaises(RuleError):op.match_preparation(req,p,p,"b"*64)
    def test_changed_request(self):
        p={"head_sha256":"a"*64,"request_sha256":digest({"choice":"a"})};p["preparation_sha256"]=digest(p)
        with self.assertRaises(RuleError):op.match_preparation({"choice":"b"},p,p,"a"*64)
    def test_changed_preparation(self):
        with self.assertRaises(RuleError):op.match_preparation({},{"x":1},{"x":2},"a"*64)
    def test_hold(self):
        a=op.assessment();self.assertEqual(a["status"],"HOLD");self.assertEqual(len(a["requirements"]),10);self.assertFalse(a["release_authorized"])
    def test_no_request_created(self):
        before=op.authority(ROOT)
        with self.assertRaises((RuleError,FileNotFoundError,OSError)):op.prepared_context(ROOT,"cap999")
        self.assertEqual(op.authority(ROOT),before)
    def test_campaign_authority_unchanged(self):
        a=op.authority(ROOT);self.assertFalse(a["canon_advanced"]);self.assertEqual(a["revision"],1)
