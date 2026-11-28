import unittest
from eidoryn.core import RuleError
from eidoryn.engine6 import text_hash
from eidoryn.engine6_people import living_profiles,directed_relationships

class LivingTests(unittest.TestCase):
    def fixture(self):
        text="A viajante tinha olhos verdes."
        docs={"cap001":{"path":"draft.md","text":text,"sha256":text_hash(text)}}
        h=[{"id":"p1","kind":"profile","person":"Viajante","chapter":"cap001","fields":{"eyes":"verdes"},"evidence":text}]
        expected={"viajante":{"name":"Viajante","fields":{"eyes":"verdes"}}}
        return h,expected,docs
    def test_provenance_unknown_and_presence(self):
        h,e,d=self.fixture(); p=living_profiles(h,e,d)["viajante"]
        self.assertIn("age_years",p["unknown_fields"])
        self.assertFalse(p["romance_eligibility_established"])
        self.assertEqual(p["presence"],"NOT_INFERRED")
        self.assertEqual(p["evidence"]["eyes"]["span"],[0,len(d["cap001"]["text"])])
    def test_change_projection_rejected(self):
        h,e,d=self.fixture();e["viajante"]["fields"]["eyes"]="azuis"
        with self.assertRaises(RuleError):living_profiles(h,e,d)
    def test_missing_literal_rejected(self):
        h,e,d=self.fixture();h[0]["evidence"]="Um trecho que não existe."
        with self.assertRaises(RuleError):living_profiles(h,e,d)
    def test_hash_rejected(self):
        h,e,d=self.fixture();d["cap001"]["sha256"]="0"*64
        with self.assertRaises(RuleError):living_profiles(h,e,d)
    def test_identity_change_requires_correction(self):
        h,e,d=self.fixture();h[0]["fields"]["age_years"]=25
        h.append({**h[0],"id":"p2","fields":{"age_years":26}})
        e["viajante"]["fields"]["age_years"]=26
        with self.assertRaises(RuleError):living_profiles(h,e,d)
    def test_age_conflict(self):
        h,e,d=self.fixture();h[0]["fields"].update(age_years=17,adult=True);e["viajante"]["fields"]=h[0]["fields"]
        with self.assertRaises(RuleError):living_profiles(h,e,d)
    def test_adulthood_is_not_consent(self):
        h,e,d=self.fixture();h[0]["fields"].update(age_years=25,adult=True);e["viajante"]["fields"]=h[0]["fields"]
        p=living_profiles(h,e,d)["viajante"]
        self.assertTrue(p["romance_eligibility_established"]);self.assertNotIn("consent",p)
    def test_directed_not_reciprocal(self):
        r={"from":"a","to":"b","at":4,"change":"respeito","reason":"ajuda","source":"ev1"}
        self.assertEqual(directed_relationships({"a":{"b":[r]}},5),[r])
    def test_future_relation_rejected(self):
        r={"from":"a","to":"b","at":6,"change":"respeito","reason":"ajuda","source":"ev1"}
        with self.assertRaises(RuleError):directed_relationships({"a":{"b":[r]}},5)
    def test_no_profile_history(self):
        self.assertEqual(living_profiles([],{},{}),{})
