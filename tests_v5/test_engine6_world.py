import unittest
from copy import deepcopy
from eidoryn.core import RuleError
from eidoryn.engine6_world import plan_world,npc_options,front_review

class WorldShadowTests(unittest.TestCase):
    def state(self,mode="synthetic"):
        return {"mode":mode,"time":10,"actors":{"npc":{"goals":["trade"],"location":"port"},"player":{}},
                "institutions":{"guild":{}},"locations":{"port":{}},"agenda":{},"inventory":{},
                "facts":{},"knowledge":{}}
    def add(self,s,i,at,requires=(),delta=None,actor="guild"):
        a={"id":i,"at":at,"actor":actor,"domain":"economy","cause":"production","effect":"trade",
           "requires":list(requires),"status":"pending","source":"source_"+i}
        if delta is not None:a["stock_delta"]={"owner":actor,"item":"grain","delta":delta}
        s["agenda"][i]=a
    def test_dependency_and_resource_reservation(self):
        s=self.state();self.add(s,"a",11,("z",),-1);self.add(s,"z",12,delta=1);before=deepcopy(s)
        r=plan_world(s,12);self.assertEqual([(x["agenda"],x["at"]) for x in r["proposals"]],[("z",12),("a",12)])
        self.assertEqual(r["projected_inventory"]["guild"]["grain"],0);self.assertEqual(s,before)
    def test_competing_stock(self):
        s=self.state();s["inventory"]={"guild":{"grain":1}};self.add(s,"a",11,delta=-1);self.add(s,"b",11,delta=-1)
        r=plan_world(s,12);self.assertEqual(len(r["proposals"]),1);self.assertEqual(r["blocked"],[{"agenda":"b","reasons":["resources"]}])
    def test_unknown_stock_not_zero(self):
        s=self.state("campaign_projection");self.add(s,"a",11,delta=1)
        self.assertEqual(plan_world(s,12)["blocked"][0]["reasons"],["unknown_resources"])
    def test_future_and_overdue(self):
        s=self.state();self.add(s,"a",8);self.add(s,"b",15)
        r=plan_world(s,12);self.assertEqual(r["proposals"][0]["at"],10);self.assertEqual(r["blocked"][0]["reasons"],["time"])
    def test_cycle_rejected(self):
        s=self.state();self.add(s,"a",11,("b",));self.add(s,"b",11,("a",))
        with self.assertRaises(RuleError):plan_world(s,12)
    def test_player_not_autonomous(self):
        s=self.state();self.add(s,"a",11,actor="player")
        with self.assertRaises(RuleError):plan_world(s,12)
    def test_no_time_travel(self):
        with self.assertRaises(RuleError):plan_world(self.state(),9)
    def test_knowledge_not_future(self):
        s=self.state();self.add(s,"a",11,actor="npc");s["agenda"]["a"]["known_facts"]=["f"]
        s["facts"]["f"]={"audience":["npc"]};s["knowledge"]["npc"]={"f":{"at":15}}
        self.assertEqual(plan_world(s,12)["blocked"][0]["reasons"],["knowledge"])
    def test_director_fact_not_actor_knowledge(self):
        s=self.state();self.add(s,"a",11,actor="npc");s["agenda"]["a"]["known_facts"]=["f"]
        s["facts"]["f"]={"audience":["director"]};s["knowledge"]["npc"]={"f":{"at":10}}
        self.assertEqual(plan_world(s,12)["blocked"][0]["reasons"],["knowledge"])
    def option(self,i="a"):
        return {"id":i,"goal":"trade","location":"port","requires":{},"known_facts":[],"duration":2,"risk":1,"urgency":3,"action":"offer trade"}
    def test_npc_ranking_no_selection(self):
        s=self.state();a=self.option();b=self.option("b");b["urgency"]=5
        r=npc_options(s,"npc",[a,b],15);self.assertEqual([x["id"] for x in r["options"]],["b","a"]);self.assertIsNone(r["selected"])
    def test_npc_unknown_stock_and_time(self):
        s=self.state("campaign_projection");a=self.option();a["requires"]={"grain":2}
        self.assertEqual(npc_options(s,"npc",[a],11)["blocked"][0]["reasons"],["time","unknown_resources"])
    def test_npc_goal_location(self):
        s=self.state();a=self.option();a["goal"]="war";s["locations"]["hill"]={};a["location"]="hill"
        self.assertEqual(npc_options(s,"npc",[a],15)["blocked"][0]["reasons"],["goal","location"])
    def test_front_review_no_advancement(self):
        f={"front":{"region_id":"r","actors":["npc"],"total":5}}
        s={"fronts":{"front":{"progress":1,"last_review_day":2,"status":"open"}}};before=deepcopy(s)
        row=front_review(f,s,5)[0];self.assertTrue(row["review_due"]);self.assertIsNone(row["next_effect"]);self.assertEqual(s,before)
    def test_front_invalid_progress(self):
        f={"front":{"region_id":"r","actors":["npc"],"total":5}}
        s={"fronts":{"front":{"progress":6,"last_review_day":2,"status":"open"}}}
        with self.assertRaises(RuleError):front_review(f,s,5)
