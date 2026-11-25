import copy, unittest
from eidoryn import runtime as r, domain
from eidoryn.core import RuleError,digest

class ExpeditionConflictTests(unittest.TestCase):
    def setUp(self):
        self.eid='santuario_ultimo_alvorecer'
        self.actor='Guardião autômato de basalto e metal'
        self.name='guardião em forma de dragão de basalto e metal'
        self.fid='cap030_fact_12'
        self.text="Salão visto da antecâmara: arena colossal com colunas, plataformas, canais, guardião em forma de dragão de basalto e metal, núcleo dourado, sinais mensuráveis sem respiração orgânica observada; despertou mas permaneceu além da linha, luz quente na garganta; rota elevada de destino não confirmado."
        self.rs={'facts':{self.fid:{'text':self.text,'classification':'observation','audience':['player']}},'knowledge':{'player':{self.fid:{'classification':'observation','channel':'witness','text':self.text}}},'legendary':{'expeditions':{self.eid:{'phase':'progress','plan':{'actors':[self.actor,'Fauna subterrânea','Adversário apenas planejado']}}}}}
        self.aid=r.expedition_adversary_id(self.eid,self.actor)
    def test_recovered_observation(self):
        result=r.expedition_adversaries(self.rs)
        self.assertEqual(set(result),{self.aid})
        self.assertEqual(result[self.aid]['name'],self.name)
        self.assertNotIn('location',result[self.aid])
    def test_plan_only_not_projected(self):
        self.rs['facts'].clear()
        self.assertEqual(r.expedition_adversaries(self.rs),{})
    def test_wrong_evidence_not_projected(self):
        self.rs['facts'][self.fid]['text']='Não viu o guardião.'
        self.assertEqual(r.expedition_adversaries(self.rs),{})
    def test_no_open_expedition(self):
        self.rs['legendary']['expeditions'].clear()
        with self.assertRaises(RuleError):r.expedition_adversaries(self.rs)
    def test_no_witness(self):
        self.rs['knowledge']['player'].clear()
        with self.assertRaises(RuleError):r.expedition_adversaries(self.rs)
    def test_planned_not_entered(self):
        self.rs['legendary']['expeditions'][self.eid]['phase']='planned'
        with self.assertRaises(RuleError):r.expedition_adversaries(self.rs)
    def test_future_observed_adversary(self):
        self.rs['facts']['future_fact']={'text':'Fauna subterrânea avançou diante de Elion.','classification':'observation','audience':['player'],'expedition_adversary':{'expedition_id':self.eid,'actor_name':'Fauna subterrânea','observed_name':'Fauna subterrânea'}}
        self.rs['knowledge']['player']['future_fact']={'classification':'observation','channel':'witness','text':self.rs['facts']['future_fact']['text']}
        self.assertEqual(set(r.expedition_adversaries(self.rs)),{self.aid,r.expedition_adversary_id(self.eid,'Fauna subterrânea')})
    def test_typed_conflict_uses_witnessed_actor(self):
        state={'actors':{'player':{'name':'Elion'},**r.expedition_adversaries(self.rs)},'institutions':{},'conflicts':{}}
        data={'id':'duel_test','participants':['player',self.aid],'objective':'atravessar','environment':'arena','strategy':'adaptar','outcome':'defesa desligada','consequences':'passagem'}
        domain._conflict(state,data,{'id':'event_test','at':1})
        self.assertIn('duel_test',state['conflicts'])
        for invalid in ('unknown_actor',r.expedition_adversary_id(self.eid,'Adversário apenas planejado')):
            with self.assertRaises(RuleError):domain._conflict(state,{**data,'id':'invalid_test','participants':['player',invalid]},{'id':'invalid_event','at':1})
