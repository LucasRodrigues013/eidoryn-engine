import json,copy,tempfile,unittest,sqlite3
from pathlib import Path
from eidoryn.core import RuleError, digest,canonical
from eidoryn.ledger import Ledger
from eidoryn.legacy import recover
from eidoryn.direction import prepare
from eidoryn.domain import initial
from eidoryn.world import propose
from eidoryn.story import literary_review
import test_engine as base

class RC2Tests(unittest.TestCase):
    # Reuse helper methods without importing another TestCase into discovery.
    setUp=base.EngineTests.setUp; evt=base.EngineTests.evt;draft=base.EngineTests.draft;choice=base.EngineTests.choice;commit=base.EngineTests.commit;start=base.EngineTests.start;bad=base.EngineTests.bad;thread=base.EngineTests.thread
    def test_reserved_context(self):
        self.start();self.commit([self.evt('thread',self.thread('latent','secret_arc','director'),private=True),self.evt('thread',self.thread('active','public_arc','player',['secret_arc']))]);v=self.l.resume();self.assertNotIn('secret_arc',json.dumps(v));self.assertNotIn('test_npc',v['hot']['state']['threads']['public_arc']['participants'])
        s=self.l.state();s['locations']['test_a']['secret']='PRIVATE';from eidoryn.context import player_view;self.assertNotIn('PRIVATE',json.dumps(player_view(s)))
    def test_unfunded_and_competing_agendas(self):
        self.start();actor='test_council';self.commit([self.evt('inventory',{'owner':actor,'item':'grain','delta':3},actor)])
        def plan(i,delta,requires=()):return self.evt('schedule',{'id':i,'actor':actor,'at':self.t+10,'domain':'economy','cause':'estoque','effect':'entrega','stock_delta':{'owner':actor,'item':'grain','delta':delta},'requires':list(requires),'duration':10},actor,private=True)
        self.commit([plan('a',-2),plan('b',-2),plan('c',1,('a',))]);h=self.l.head();self.assertEqual([p['data']['agenda_id'] for p in self.l.plan_world(self.t+10)],['a','c']);self.assertEqual(h,self.l.head());self.bad(self.evt('world_effect',{'agenda_id':'c'},actor,self.t+10,True));self.commit([self.evt('world_effect',{'agenda_id':'a'},actor,self.t+10,True),self.evt('world_effect',{'agenda_id':'c'},actor,self.t+10,True)]);self.assertEqual(self.l.state()['inventory'][actor]['grain'],2)
    def test_news_travel(self):
        self.start();self.commit([self.evt('fact',{'id':'news','text':'Fato local','classification':'truth','audience':['test_npc']}),self.evt('learn',{'knower':'test_npc','fact':'news','channel':'witness','classification':'observation','confidence':'high'},'test_npc')]);self.commit([self.evt('move',{'entity':'player','to':'test_b','route':'test_road','means':'walk','depart':self.t,'arrive':self.t+120},'player',self.t+120)]);p={'knower':'player','fact':'news','channel':'report','classification':'rumor','confidence':'medium','from_actor':'test_npc'};self.bad(self.evt('learn',p,'player'));self.bad(self.evt('learn',p|{'delivery':{'route':'test_road','means':'walk','depart':self.t+119}},'player'));self.commit([self.evt('learn',p|{'delivery':{'route':'test_road','means':'walk','depart':self.t}},'player')]);self.assertEqual(self.l.state()['knowledge']['player']['news']['classification'],'rumor')
    def test_storylets_are_selective_and_not_canon(self):
        self.start();h=self.l.head();card={'id':'a','kind':'conversation','location':'test_a','actors':['test_npc'],'known_facts':[],'threads':[],'pitch':'Conversa sobre o reparo','consequences':['ajuda','recusa'],'priority':3};cards=[card,card|{'id':'b','kind':'rest','pitch':'Descanso'}];r=self.l.direct(intent='descansar ou conversar',location='test_a',storylets=cards,recent=['conversation']*4);self.assertEqual([x['id'] for x in r['storylets']],['b','a']);self.assertEqual(r['npc_context']['test_npc']['profile']['voice'],'direta');self.assertEqual(h,self.l.head());self.assertTrue(r['official_campaign_locked']);self.assertRaises(RuleError,self.l.direct,intent='x',location='test_b',storylets=cards)
    def test_storylets_require_known_fact(self):
        self.start();self.commit([self.evt('fact',{'id':'secret','text':'reservado','classification':'secret','audience':['director']},private=True)]);card={'id':'secret_card','kind':'mystery','location':'test_a','actors':[],'known_facts':['secret'],'threads':[],'pitch':'Segredo','consequences':['pista'],'priority':10};self.assertEqual(self.l.direct(intent='investigar',location='test_a',storylets=[card])['storylets'],[])
    def test_hot_projection_tamper(self):
        self.start();s=self.l.state();s['protagonist']['name']='alterado'
        with self.l.connection() as c:c.execute('UPDATE head SET state=?,state_hash=?',(canonical(s),digest(s)))
        self.assertRaises(RuleError,self.l.resume)
    def test_cold_index_tamper(self):
        self.start();self.commit();with_data=self.l.resume(query='remos');self.assertEqual(len(with_data['cold']),2)
        with self.l.connection() as c:c.execute("UPDATE literal_search SET prose='falso remos' WHERE rowid=1")
        self.assertRaises(RuleError,self.l.resume,query='remos')
    def test_original_power_contracts(self):
        p=recover(base.ROOT)['power_contract'];self.assertEqual(len(p['skills']),5);dragon=next(x for x in p['skills'] if x['name']=='DRAGON LORD');self.assertIn('comanda dragões efetivamente',dragon['guarantee']);self.assertIn('ordem dependente de amizade',dragon['never_impose'])
    def test_dragon_lord_full_command(self):
        self.start('DRAGON LORD');p={'skill':'DRAGON LORD','capability':'command','effect':'Dragão recebeu e executou ordem','outcome':'success'};self.commit([self.evt('power_use',p,'player')]);self.bad(self.evt('power_use',p|{'restriction':'amizade obrigatória'},'player'))
    def test_calendar_epoch_matches_legacy(self):
        from eidoryn.chronos import encode,decode,DAY
        origin=encode(843,'Brotar',1)
        self.assertEqual(decode(origin)['weekday'],'Luar')
        self.assertEqual(decode(origin+16*DAY)['weekday'],'Brasa')
        self.assertEqual(decode(origin+365*DAY)['weekday'],'Alva')
    def test_blinded_voice_diagnostic(self):
        from eidoryn.story import voice_probe
        lines=['Aperte a cunha. Agora.','Ora, o verso pede rima.','Minha senhora, o selo exige testemunhas.','Está bem.']
        cues={'artisan':['cunha','aperte'],'poet':['verso','rima'],'clerk':['selo','testemunhas']}
        self.assertEqual(voice_probe(lines,cues)['predictions'],['artisan','poet','clerk',None])
    def test_intent_relevance_without_forced_outcome(self):
        self.start();card={'id':'a','kind':'rest','location':'test_a','actors':[],'known_facts':[],'threads':[],'pitch':'Repouso','consequences':['pausa'],'priority':2,'intent_tags':['descansar']};other=card|{'id':'b','kind':'mystery','intent_tags':['investigar'],'pitch':'Pista','priority':3};r=self.l.direct(intent='Quero descansar',location='test_a',storylets=[other,card]);self.assertEqual(r['storylets'][0]['id'],'a');self.assertTrue(r['policies']['free_action']);self.assertTrue(r['policies']['no_forced_plot'])
    def test_dragon_lord_literary_warning(self):
        self.assertTrue(literary_review('DRAGON LORD só funciona se conquistar amizade.')['flags'])
        self.assertFalse(literary_review('DRAGON LORD convocou e comandou o dragão.')['flags'])
    def test_director_packet_bound_to_head(self):
        self.start();r=self.l.direct(intent='Descansar',location='test_a',storylets=[]);self.assertEqual(r['basis']['hash'],self.l.head()['hash']);self.assertIsNotNone(r['recorded_intent_ref'])
    def test_antagonist_uses_own_knowledge_resources_and_goals(self):
        from eidoryn.conflict import actor_strategies
        self.start();self.commit([self.evt('fact',{'id':'hidden_plan','text':'plano secreto','classification':'secret','audience':['director']},private=True)])
        a={'id':'talk','goal':'repair','location':'test_a','requires':{},'known_facts':[],'duration':10,'risk':0,'urgency':2,'action':'Negociar material'}
        plans=[a,a|{'id':'ambush','known_facts':['hidden_plan'],'urgency':99},a|{'id':'buy','requires':{'coin':1}},a|{'id':'wrong','goal':'conquer'}];h=self.l.head();r=actor_strategies(self.l.state(),'test_npc',plans);self.assertEqual([x['id'] for x in r['strategies']],['talk']);self.assertEqual({x['id']:x['reasons'] for x in r['blocked']},{'ambush':['knowledge'],'buy':['resources'],'wrong':['goal']});self.assertIsNone(r['outcome']);self.assertEqual(h,self.l.head())
    def test_known_npc_location_is_not_witnessed_by_default(self):
        self.start();self.commit([self.evt('relation',{'from':'player','to':'test_npc','change':'conhecido','reason':'encontro anterior'},'player')]);self.assertEqual(self.l.resume()['hot']['state']['local_candidates_not_confirmed_present'],[])
    def test_director_integrates_npc_plan(self):
        self.start();plan={'id':'work','goal':'repair','location':'test_a','requires':{},'known_facts':[],'duration':5,'risk':0,'urgency':1,'action':'Preparar ferramenta'};r=self.l.direct(intent='Descansar',location='test_a',storylets=[],opponent_plans={'test_npc':[plan]});self.assertEqual(r['npc_plans']['test_npc']['strategies'][0]['id'],'work');self.assertIsNone(r['npc_plans']['test_npc']['outcome'])
