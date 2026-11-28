import unittest
from eidoryn.core import RuleError
from eidoryn.engine6 import text_hash
from eidoryn.engine6_context import build_shadow

class ShadowTests(unittest.TestCase):
    def fixture(self):
        text="O dragão dormia.\nO segredo estava na torre."
        docs=[{"path":"draft.md","text":text,"sha256":text_hash(text),"kind":"draft"}]
        facts={"f":{"text":"O dragão dormia.","classification":"observation","audience":["player"],"at":5}}
        knowledge={"player":{"f":{"text":facts["f"]["text"],"classification":"observation","channel":"witness","at":7}}}
        return docs,{"facts":facts,"knowledge":knowledge}
    def make(self, docs, state):
        return build_shadow(docs,state,{"path":"snapshot.json","sha256":"a"*64},10,"b"*64)
    def test_prose_director_only(self):
        docs,state=self.fixture(); c=self.make(docs,state)
        self.assertEqual(len(c.query("segredo","director")),1)
        self.assertEqual(c.query("segredo","player"),[])
        self.assertEqual(c.query("dragão","npc"),[])
    def test_knowledge_time_and_provenance(self):
        docs,state=self.fixture(); c=self.make(docs,state)
        self.assertEqual(c.query("dragão","player",at=6),[])
        r=c.query("dragão","player",at=7)[0]
        self.assertEqual(r["classification"],"draft")
        self.assertEqual(r["provenance"]["type"],"derived_knowledge")
        self.assertEqual(r["provenance"]["sha256"],"a"*64)
        self.assertEqual(r["source_sha256"],text_hash(r["text"]))
        with self.assertRaises(RuleError):
            c.query("dragão","player",at=11)
    def test_director_historical_time_conservative(self):
        docs,state=self.fixture(); c=self.make(docs,state)
        self.assertEqual(c.query("dragão","director",at=9),[])
        self.assertEqual(len(c.query("dragão","director",at=10)),1)
    def test_bad_source_hash(self):
        docs,state=self.fixture(); docs[0]["sha256"]="0"*64
        with self.assertRaises(RuleError): self.make(docs,state)
    def test_director_secret_rejected(self):
        docs,state=self.fixture(); state["facts"]["f"]["audience"]=["director"]
        with self.assertRaises(RuleError): self.make(docs,state)
    def test_forged_knowledge_rejected(self):
        docs,state=self.fixture(); state["knowledge"]["player"]["f"]["text"]="Inventado."
        with self.assertRaises(RuleError): self.make(docs,state)
    def test_rumor_not_fact(self):
        docs,state=self.fixture(); state["knowledge"]["player"]["f"]["classification"]="rumor"
        c=self.make(docs,state)
        self.assertEqual(c.query("dragão","player")[0]["classification"],"rumor")
        self.assertEqual(c.query("dragão","player",kinds=("canonical",)),[])
    def test_unknown_actor_not_witness(self):
        docs,state=self.fixture(); state["knowledge"]["npc"]=state["knowledge"].pop("player")
        with self.assertRaises(RuleError): self.make(docs,state)

    def test_reporter_without_fact_rejected(self):
        docs,state=self.fixture()
        state["knowledge"]["npc"]={}
        state["knowledge"]["player"]["f"].update(channel="report",classification="rumor",from_actor="npc")
        with self.assertRaises(RuleError): self.make(docs,state)
    def test_claim_cannot_be_observation(self):
        docs,state=self.fixture();state["facts"]["f"]["classification"]="rumor"
        with self.assertRaises(RuleError): self.make(docs,state)
