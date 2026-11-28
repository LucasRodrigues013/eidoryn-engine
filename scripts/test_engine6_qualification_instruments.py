import unittest,json
from copy import deepcopy
from eidoryn.core import RuleError
from engine6_qualification_instruments import *

H="a"*64;J="b"*64
def s(a,b):return {"source":"synthetic","sha256":H,"start":a,"end":b}
def fixture():
    def c(id,t,gold):
        return {"id":id,"chapter":"cap023","domain":"fact","case_type":t,"at":1,"audience":"director","kinds":["draft"],"entities":[],"query":"synthetic query","gold":gold,"required_claims":[],"prohibited_claims":[],"scope_reason":"Synthetic fixture, no narrative."}
    return {"schema":"eidoryn/private-review-cases/1.0","implementation_commit":PIN,"head_sha256":HEAD,"policy":POLICY,"corpus_sha256":H,"population_sha256":J,"cases":[c("a","multievidence",[s(0,10),s(20,30)]),c("b","negative",[])]}
def outputs():
    def r(id,rs,negative):return {"id":id,"at":1,"audience":"director","kinds":["draft"],"entities":[],"records":[{"span":x,"relevant":y,"judgment_sha256":J} for x,y in rs],"negative_verdict":negative}
    return [r("a",[(s(0,12),True),(s(40,50),False)],None),r("b",[(s(60,70),True)],True)]
def report():
    return {"schema":"eidoryn/qualification-aggregate/1.0","implementation_commit":PIN,"head_sha256":HEAD,"policy":POLICY,"package_sha256":None,"population_sha256":None,"review_attestation_sha256":None,"independent_review_attested":False,"metrics":{},"critical_regressions":None,"unauthorized_promotions":None}
class InstrumentTests(unittest.TestCase):
    def test_seal(self):
        raw=json.dumps(fixture()).encode();self.assertEqual(sealed_package(raw,sha(raw)),fixture())
        with self.assertRaises(RuleError):sealed_package(raw+b" ",sha(raw))
    def test_partition_pin(self):
        for key,value in (("chapter","cap001"),("case_type","other")):
            p=fixture();p["cases"][0][key]=value;raw=json.dumps(p).encode()
            with self.assertRaises(RuleError):sealed_package(raw,sha(raw))
    def test_recall_precision_negative(self):
        a=retrieval_summary(fixture(),outputs());self.assertEqual(a["recall_micro"],.5);self.assertEqual(a["recall_macro"],.5);self.assertAlmostEqual(a["record_precision"],2/3);self.assertEqual(a["counts"]["negative_pass"],1)
        self.assertNotIn("cases",a.keys())
    def test_missing_duplicate_scope(self):
        for op in (lambda r:r.pop(),lambda r:r.append(r[0]),lambda r:r[0].update(at=2),lambda r:r[0]["records"].append(r[0]["records"][0])):
            r=outputs();op(r)
            with self.assertRaises(RuleError):retrieval_summary(fixture(),r)
    def test_budget_and_conflict(self):
        for op in (lambda r:r[0]["records"][0].update(relevant=False),lambda r:r[0]["records"][1].update(span=s(40,13000)),lambda r:r[1].update(negative_verdict=None)):
            r=outputs();op(r)
            with self.assertRaises(RuleError):retrieval_summary(fixture(),r)
    def test_judgments_missing_unresolved(self):
        self.assertIsNone(judgment_counts([],"fact_accuracy"))
        r={"id":"x","metric":"fact_accuracy","verdict":"pass","evidence_sha256":H}
        self.assertEqual(judgment_counts([r],"fact_accuracy"),{"numerator":1,"denominator":1})
        with self.assertRaises(RuleError):judgment_counts([{**r,"verdict":"unknown"}],"fact_accuracy")
    def test_blind_tie(self):
        r={k:H for k in ("task_sha256","source_sha256","baseline_sha256","candidate_sha256","judgment_sha256","allocation_sha256")}
        r.update(id="x",candidate_sha256=J,same_task_source=True,blind_attested=True,preference="tie")
        self.assertEqual(blind_counts([r]),{"numerator":0,"denominator":1})
        with self.assertRaises(RuleError):blind_counts([{**r,"candidate_sha256":H}])
    def test_recurrence(self):
        a=dict(taxonomy_sha256=H,workload_sha256=J,evidence_sha256=H,exposures=100,errors=10)
        self.assertEqual(recurrence_counts(a,{**a,"errors":2}),{"numerator":8,"denominator":10})
        self.assertIsNone(recurrence_counts({**a,"errors":0},a))
        with self.assertRaises(RuleError):recurrence_counts(a,{**a,"exposures":101})
    def test_latency(self):
        a=dict(hardware_sha256=H,workload_sha256=J,contract_sha256=H,evidence_sha256=H,includes_load_build_prepare=True,cold_ns=[100]*5,warm_ns=[10]*5)
        self.assertEqual(latency_counts(a,{**a,"cold_ns":[75]*5})["numerator"],25)
        with self.assertRaises(RuleError):latency_counts(a,{**a,"includes_load_build_prepare":False})
    def test_missing_hold(self):
        a=screen_aggregate(report());self.assertEqual(a["screening"]["status"],"HOLD");self.assertEqual(len(a["screening"]["metrics"]),10)
        self.assertFalse(a["independence_verified_by_tool"])
    def test_no_development_promotion(self):
        a=report();a["metrics"]["retrieval_recall"]={"numerator":36,"denominator":36,"evidence":[H],"population":J}
        with self.assertRaises(RuleError):screen_aggregate(a)
    def test_no_raw_private_data(self):
        a=report();a["questions"]=[]
        with self.assertRaises(RuleError):screen_aggregate(a)
    def test_screen_not_certification(self):
        a=report();a.update(package_sha256=H,population_sha256=J,review_attestation_sha256=H,independent_review_attested=True,critical_regressions=0,unauthorized_promotions=0)
        a["metrics"]={k:{"numerator":100,"denominator":100,"evidence":[H],"population":J} for k in METRICS}
        r=screen_aggregate(a)
        self.assertEqual(r["screening"]["status"],"REVIEW_READY");self.assertFalse(r["screening"]["certified"]);self.assertFalse(r["production_activated"]);self.assertFalse(r["independence_verified_by_tool"])
if __name__=="__main__":unittest.main()
