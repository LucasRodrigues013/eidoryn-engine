import unittest
from eidoryn.core import RuleError
from eidoryn.engine6 import text_hash
from eidoryn.engine6_adaptive import feedback,learning_summary,experiment_plan,compare,decision_memory,measured_retrieval,readiness
from eidoryn.engine6_ai_benchmark import cases

class AdaptiveTests(unittest.TestCase):
    def record(self,text="Melhorar o ritmo",case="cap1",kind="criticism",severity="major",cause=None):
        return feedback({"path":case+".json","sha256":text_hash(text)},text,0,len(text),"editorial",kind,"literary",severity,case,"pace",cause)
    def test_dedup(self):
        r=self.record();s=learning_summary([r,r]);self.assertEqual(s["unique_feedback"],1);self.assertEqual(s["duplicates"],1);self.assertFalse(s["issues"][0]["recurring"])
    def test_distinct_case_recurrence(self):
        s=learning_summary([self.record(),self.record(case="cap2")]);self.assertTrue(s["issues"][0]["recurring"])
    def test_praise_not_incident(self):
        s=learning_summary([self.record(kind="praise",severity="positive")]);self.assertEqual(len(s["praise"]),1);self.assertEqual(s["issues"],[])
    def test_tampered_record(self):
        r=self.record();r["issue"]="other"
        with self.assertRaises(RuleError):learning_summary([r])
    def test_conflicting_classification(self):
        a=self.record();b=self.record(severity="critical")
        with self.assertRaises(RuleError):learning_summary([a,b])
    def test_source_hash(self):
        with self.assertRaises(RuleError):feedback({"path":"x","sha256":"a"*64},"texto",0,5,"scope","criticism","memory","major","c1","issue")
    def test_unsupported_cause(self):
        with self.assertRaises(RuleError):self.record(cause={"status":"supported","description":"test","evidence":[]})
    def plan(self):
        return experiment_plan("e1","a"*64,"b"*64,"c"*64,[self.record()["sha256"]],"increase recall","recall",0)
    def obs(self,version,results):
        return {"version_sha256":version*64,"workload_sha256":"c"*64,"case_results":results,"critical_regressions":0,"unauthorized_promotions":0}
    def test_regression_blocks_even_with_gain(self):
        a=self.obs("a",{"x":1,"y":0,"z":0});b=self.obs("b",{"x":0,"y":1,"z":1})
        self.assertEqual(compare(self.plan(),a,b)["status"],"HOLD")
    def test_no_automatic_activation(self):
        p=compare(self.plan(),self.obs("a",{"x":0}),self.obs("b",{"x":1}))
        self.assertEqual(p["status"],"REVIEW_READY");self.assertFalse(p["activated"]);self.assertFalse(p["certified"])
    def test_workload_mismatch(self):
        a=self.obs("a",{"x":0});b=self.obs("b",{"x":1});b["workload_sha256"]="d"*64
        with self.assertRaises(RuleError):compare(self.plan(),a,b)
    def test_critical_incident_blocks(self):
        b=self.obs("b",{"x":1});b["critical_regressions"]=1
        self.assertEqual(compare(self.plan(),self.obs("a",{"x":0}),b)["status"],"HOLD")
    def test_decision_memory_not_authority(self):
        r=self.record();d={"id":"d1","feedback_sha256":r["sha256"],"decision":"approve","authorization":"aprovo teste","source_sha256":"a"*64,"supersedes":None}
        p=decision_memory([r],[d]);self.assertFalse(p["decisions"][0]["applied"]);self.assertFalse(p["decisions"][0]["authority_verified"])
    def test_measured_retrieval(self):
        r=measured_retrieval(cases(),3);self.assertEqual(r["cases"],6)
        self.assertTrue(all(len(v["samples_seconds"])==3 for v in r["results"].values()));self.assertFalse(r["certified"])
    def test_hold_missing_evidence(self):
        self.assertEqual(readiness()["status"],"HOLD")
