import copy,json,tempfile,unittest,sqlite3,random,concurrent.futures
from pathlib import Path
from eidoryn.core import RuleError,Conflict,digest
from eidoryn.ledger import Ledger
from eidoryn.chronos import encode,decode,DAY
from eidoryn.world import utility_actions
from eidoryn.conflict import candidates
from eidoryn.story import literary_review
from eidoryn.legacy import recover
ROOT=Path(__file__).resolve().parents[1]
SEED=json.loads((ROOT/'fixtures/synthetic.json').read_text())
OPTIONS=[{'id':'a','intent':'Conhecer mercado','consequence':'Contatos'},{'id':'b','intent':'Estudar rotas','consequence':'Descobertas'},{'id':'c','intent':'Descansar','consequence':'Recuperação'}]
REVIEW={'source':'synthetic-test-review','approved':True,'notes':'Fixture: conferência de evento, intenção e evidência; não julgamento literário.'}
PROSE='A água batia nos remos. A pessoa de teste ajeitou a corda. — A maré não espera por ninguém.'
NOTES='Registro de direção sintético: causa, testemunho e efeito confirmados para o teste.'
class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.l=Ledger.create(self.root/'s.sqlite',copy.deepcopy(SEED));self.n=0;self.t=SEED['time']
    def evt(self,kind,data,actor='director',at=None,private=False,intent=None):
        self.n+=1; e={'id':f'e{self.n}','kind':kind,'actor':actor,'at':self.l.head()['time'] if at is None else at,'data':data,'span':[0,20]}
        if private:e['channel']='director'
        if actor=='player':e['intent_ref']=intent or self.l.resume()['hot']['next_intent']['id']
        return e
    def draft(self,events=(),opts=None,id=None,prose=PROSE):
        h=self.l.head();self.n+=1;intent=self.l.resume()['hot']['next_intent'];return {'id':id or f'd{self.n}','project':'eidoryn','base_revision':h['revision'],'base_hash':h['hash'],'classification':'RASCUNHO','prose':prose,'director_prose':NOTES,'events':list(events),'options':copy.deepcopy(OPTIONS if opts is None else opts),'intent_ref':intent['id'] if intent else None}
    def choice(self,option='a',id=None,**kwargs):
        self.n+=1;return {'id':id or f'c{self.n}','source':'synthetic-user-message','literal':'Escolha sintética explícita','option':option,'approve':True}|kwargs
    def commit(self,events=(),opts=None,choice=None):
        d=self.draft(events,opts);self.l.archive(d);return self.l.promote(d['id'],choice or self.choice('continue' if opts==[] else 'a'),REVIEW)
    def start(self,skill='CREATION'):
        self.l.record_initial_intent({'id':'initial','source':'synthetic-message','literal':'Criar personagem de teste com '+skill});self.commit([self.evt('start',{'name':'Pessoa sintética','skill':skill,'location':'test_a','profile':{'age':27,'personality':'curiosa'}},'player')])
    def bad(self,event):
        with self.assertRaises(RuleError):self.l.archive(self.draft([event]))
    def test_01_creation(self):
        self.start(); self.assertEqual(self.l.state()['protagonist']['skill'],'CREATION'); self.assertEqual(self.l.state()['actors']['player']['age'],27)
        self.bad(self.evt('start',{'name':'Outro','skill':'METEOR','location':'test_a'},'player'))
    def test_02_agency(self):
        self.start();self.bad(self.evt('character_change',{'id':'player','field':'personality','value':'cruel','reason':'roteiro'},'test_npc'))
        e=self.evt('inventory',{'owner':'player','item':'bread','delta':-1},'player');e.pop('intent_ref');self.bad(e)
    def test_03_free_action(self):
        self.start();d=self.draft();self.l.archive(d);c=self.choice('free',free_text='Cantar na margem');self.l.promote(d['id'],c,REVIEW);self.assertEqual(self.l.resume()['hot']['next_intent']['intent'],'Cantar na margem')
    def test_04_character_continuity(self):
        self.start();self.commit();self.assertEqual(self.l.state()['actors']['test_npc']['voice'],'direta');self.assertEqual(self.l.state()['actors']['test_npc']['personality'],'reservada')
    def test_05_character_change(self):
        self.start();self.bad(self.evt('character_change',{'id':'test_npc','field':'personality','value':'aberta','reason':''},'test_npc'));self.commit([self.evt('character_change',{'id':'test_npc','field':'personality','value':'mais aberta após convivência','reason':'encontro documentado'},'test_npc')]);self.assertIn('convivência',self.l.state()['actors']['test_npc']['personality'])
    def test_06_secrets(self):
        self.start();f=self.evt('fact',{'id':'secret','text':'SEGREDO_SINTETICO','classification':'secret','audience':['director']},private=True);self.commit([f]);self.bad(self.evt('learn',{'knower':'player','fact':'secret','channel':'witness','classification':'observation','confidence':'high'},'player'));self.assertNotIn('SEGREDO_SINTETICO',json.dumps(self.l.resume()));self.assertIn('SEGREDO_SINTETICO',json.dumps(self.l.resume(director=True)))
    def test_07_rumors(self):
        self.start();f=self.evt('fact',{'id':'rumor','text':'Chuva imaginada','classification':'rumor','audience':['test_npc']});k=self.evt('learn',{'knower':'test_npc','fact':'rumor','channel':'witness','classification':'rumor','confidence':'low'},'test_npc');self.commit([f,k]);self.bad(self.evt('learn',{'knower':'player','fact':'rumor','channel':'witness','classification':'observation','confidence':'high'},'player'));self.commit([self.evt('learn',{'knower':'player','fact':'rumor','channel':'report','classification':'rumor','confidence':'low','from_actor':'test_npc'},'player')]);self.assertEqual(self.l.resume()['hot']['state']['knowledge']['rumor']['classification'],'rumor')
    def test_08_travel(self):
        self.start();p={'entity':'player','to':'test_b','route':'test_road','means':'walk','depart':self.t,'arrive':self.t+1};self.bad(self.evt('move',p,'player',self.t+1));p['arrive']=self.t+120;self.commit([self.evt('move',p,'player',self.t+120)]);self.assertEqual(self.l.state()['actors']['player']['location'],'test_b')
    def test_09_calendar_simultaneous(self):
        self.assertEqual(decode(encode(843,'Véu',5,23,59)+1)['month'],'Brotar');self.assertEqual(decode(encode(843,'Véu',5,23,59)+1)['year'],844)
        self.start();self.commit([self.evt('clock',{},at=self.t+60),self.evt('clock',{},at=self.t+60)]);self.assertEqual(self.l.state()['time'],self.t+60)
    def test_10_relationship(self):
        self.start();self.commit([self.evt('relation',{'from':'test_npc','to':'player','change':'respeito inicial','reason':'ajuda observada'},'test_npc')]);self.assertEqual(len(self.l.state()['relations']['test_npc']['player']),1);self.assertNotIn('player',self.l.state()['relations'])
    def test_11_power(self):
        self.start();p={'skill':'CREATION','capability':'matter','effect':'criou uma pedra','outcome':'success'};self.commit([self.evt('power_use',p,'player')]);self.bad(self.evt('power_use',p|{'restriction':'mana'},'player'));self.bad(self.evt('power_use',p|{'outcome':'failed'},'player'));self.assertEqual(len(self.l.state()['powers']['CREATION']['demonstrations']),1)
    def test_12_intelligent_opponents(self):
        r=candidates('Defender passagem','ponte',[{'name':'retirar','resources':['boat'],'available':[],'risk':1,'goal_fit':9},{'name':'negociar','resources':[],'available':[],'risk':1,'goal_fit':5}],True);self.assertEqual(r['strategies'][0]['name'],'negociar');self.assertIsNone(r['outcome']);self.assertTrue(r['demonstrated_advantage_preserved']);self.assertEqual(utility_actions({'goals':['repair']},[{'id':'repair','goal':'repair','feasible':True,'urgency':2}])[0]['id'],'repair')
    def test_13_world_autonomy(self):
        self.start();p={'id':'agenda','actor':'test_npc','at':self.t+60,'domain':'infrastructure','cause':'madeira chegou','effect':'reparo'};self.commit([self.evt('schedule',p,'test_npc',private=True)]);h=self.l.head();self.assertEqual(self.l.plan_world(self.t+60)[0]['classification'],'PROPOSTA');self.assertEqual(h,self.l.head());self.commit([self.evt('world_effect',{'agenda_id':'agenda'},'test_npc',self.t+60,True)]);self.assertEqual(len(self.l.state()['world_history']),1);self.assertNotIn('world_history',self.l.resume()['hot']['state'])
    def test_14_economy_politics(self):
        self.start();p={'id':'crop','actor':'test_council','at':self.t+DAY,'domain':'economy','cause':'colheita','effect':'estoque aumenta','stock_delta':{'owner':'test_council','item':'grain','delta':4}};self.commit([self.evt('schedule',p,'test_council',private=True),self.evt('institution_change',{'id':'test_council','field':'politics','value':'votação aberta','cause':'assembleia'},'test_council')]);self.commit([self.evt('world_effect',{'agenda_id':'crop'},'test_council',self.t+DAY,True)]);self.assertEqual(self.l.state()['inventory']['test_council']['grain'],4);self.assertEqual(self.l.state()['institutions']['test_council']['politics'],'votação aberta')
    def thread(self,status='active',id='arc',visibility='player',deps=None):return {'id':id,'status':status,'description':'Fio sintético persistente','participants':['test_npc'],'dependencies':deps or [],'visibility':visibility}
    def test_15_threads(self):
        self.start();self.commit([self.evt('thread',self.thread())]);self.commit();self.commit();self.assertIn('arc',self.l.resume()['hot']['state']['threads'])
    def test_16_long_mystery(self):
        self.start();self.commit([self.evt('thread',self.thread('latent','secret_arc','director'),private=True)]);self.commit([self.evt('clock',{},at=self.t+350*DAY)]);self.assertNotIn('secret_arc',self.l.resume()['hot']['state']['threads']);self.assertEqual(self.l.state()['threads']['secret_arc']['status'],'latent')
    def test_17_inventory(self):
        self.start();self.commit([self.evt('inventory',{'owner':'player','item':'bread','delta':2},'player')]);self.commit([self.evt('inventory',{'owner':'player','item':'bread','delta':-1},'player')]);self.assertEqual(self.l.state()['inventory']['player']['bread'],1);self.bad(self.evt('inventory',{'owner':'player','item':'bread','delta':-2},'player'))
    def test_18_no_arc_reopen(self):
        self.start();self.commit([self.evt('thread',self.thread())]);self.commit([self.evt('thread',self.thread('resolved'))]);self.bad(self.evt('thread',self.thread('active')))
    def test_19_rollback(self):
        self.start();d=self.draft();self.l.archive(d);h=self.l.head();c=self.choice();self.assertRaises(RuntimeError,self.l.promote,d['id'],c,REVIEW,inject_failure=True);self.assertEqual(self.l.head(),h);self.assertEqual(self.l.audit()['revision'],1)
    def test_20_resume_fresh_process_equivalent(self):
        self.start();self.commit();self.commit();new=Ledger(self.l.path);r=new.resume(query='remos');self.assertEqual(r['head']['revision'],3);self.assertEqual(r['hot']['last_literal'],PROSE);self.assertEqual(len(r['cold']),3);self.assertEqual(new.audit()['revision'],3)
    def test_21_idempotence(self):
        self.start();d=self.draft();a=self.l.archive(d);self.assertEqual(a['hash'],self.l.archive(d)['hash']);c=self.choice();first=self.l.promote(d['id'],c,REVIEW);again=self.l.promote(d['id'],c,REVIEW);self.assertEqual(first['hash'],again['hash']);self.assertTrue(again['idempotent']);self.assertRaises(RuleError,self.l.promote,d['id'],c|{'literal':'alterada'},REVIEW)
    def test_22_invalid_choice(self):
        self.start();d=self.draft();self.l.archive(d);self.assertRaises(RuleError,self.l.promote,d['id'],self.choice('no'),REVIEW);self.assertRaises(RuleError,self.l.promote,d['id'],self.choice('free'),REVIEW);self.assertEqual(self.l.head()['revision'],1)
    def test_23_archive_not_canon(self):
        self.start();d=self.draft([self.evt('inventory',{'owner':'player','item':'stone','delta':1},'player')]);self.l.archive(d);self.assertNotIn('player',self.l.state()['inventory']);self.assertEqual(self.l.resume()['hot']['pending_drafts'][0]['id'],d['id']);self.l.dispose(d['id'],'REJEITADO','fixture','não aprovado');self.assertRaises(RuleError,self.l.promote,d['id'],self.choice(),REVIEW)
    def test_24_concurrent_revision(self):
        self.start();a,b=self.draft(),self.draft();self.l.archive(a);self.l.archive(b);c1,c2=self.choice(),self.choice()
        def run(arg):
            try:return self.l.promote(arg[0]['id'],arg[1],REVIEW)['status']
            except Conflict:return 'CONFLICT'
        with concurrent.futures.ThreadPoolExecutor(2) as ex:r=list(ex.map(run,[(a,c1),(b,c2)]))
        self.assertCountEqual(r,['COMMIT_LOCAL_VERIFICADO','CONFLICT']);self.assertEqual(self.l.audit()['revision'],2)
    def test_25_restart_after_failure(self):
        self.start();d=self.draft();self.l.archive(d);c=self.choice();self.assertRaises(RuntimeError,self.l.promote,d['id'],c,REVIEW,inject_failure=True);l=Ledger(self.l.path);self.assertEqual(l.promote(d['id'],c,REVIEW)['revision'],2)
    def test_26_deterministic_replay_snapshots(self):
        self.start()
        for _ in range(25):self.commit(opts=[])
        a=self.l.audit();self.assertEqual(a['snapshots'],1);self.assertEqual(a['state_hash'],digest(self.l.state()))
        self.assertEqual(a,Ledger(self.l.path).audit())
    def test_27_backup_restore(self):
        self.start();self.commit();dest=self.root/'backup.sqlite';r=self.l.backup(dest);self.assertEqual(r['audit'],self.l.audit());self.assertEqual(Ledger(dest).resume(),self.l.resume());self.assertRaises(FileExistsError,self.l.backup,dest)
    def test_28_isolation(self):
        for seed in (SEED|{'project':'cronicas'},SEED|{'mode':'official'}):self.assertRaises(RuleError,Ledger.create,self.root/'bad.sqlite',seed)
        self.start();d=self.draft();d['project']='cronicas';self.assertRaises(RuleError,self.l.archive,d)
    def test_29_preserve_legacy(self):
        r=recover(ROOT);self.assertEqual(r['manifest_verified'],179);self.assertEqual(r['entity_count'],306);self.assertEqual(r['head']['revision'],1);self.assertEqual([x['classification'] for x in r['drafts']],['RASCUNHO']*3)
    def test_30_literary_advisory(self):
        self.assertEqual(literary_review(PROSE)['flags'],[]);r=literary_review('O checkpoint era um hash SHA. CREATION ficou sem mana.');self.assertGreaterEqual(len(r['flags']),2);self.assertIsNone(r['grade']);self.assertTrue(r['human_review_required'])
    def test_calendar_random_roundtrip(self):
        rng=random.Random(485);from eidoryn.chronos import MONTHS
        for _ in range(2000):
            year=rng.randint(-5000,5000);m=rng.choice(MONTHS);d=rng.randint(1,5 if m=='Véu' else 30);hour=rng.randrange(24);minute=rng.randrange(60);x=decode(encode(year,m,d,hour,minute));self.assertEqual((x['year'],x['month'],x['day'],x['time']),(year,m,d,f'{hour:02d}:{minute:02d}'))
    def test_tamper_guard(self):
        self.start();with_error=False
        with sqlite3.connect(self.l.path) as c:
            with self.assertRaises(sqlite3.DatabaseError):c.execute('DELETE FROM journal')
            c.execute("UPDATE head SET state_hash='bad'")
        self.assertRaises(RuleError,self.l.audit)
    def test_power_time_stop_rule(self):
        self.start('TIME STOP');p={'skill':'TIME STOP','capability':'stop','effect':'tempo suspenso','outcome':'success'};self.bad(self.evt('power_use',p,'player'));self.commit([self.evt('power_use',p|{'interaction_rule':'objetos tocados podem ser movidos'},'player')]);self.bad(self.evt('power_use',p|{'interaction_rule':'objetos intocáveis'},'player'))
    def test_duplicate_options_and_invalid_evidence(self):
        self.start();d=self.draft();d['options'][1]=d['options'][0];self.assertRaises(RuleError,self.l.archive,d);e=self.evt('clock',{});e['span']=[0,99999];self.bad(e)
    def test_discovery_and_feedback(self):
        self.start();self.bad(self.evt('discover',{'knower':'player','location':'test_hidden'},'player'));self.commit([self.evt('feedback',{'id':'feedback1','category':'preference','text':'mais variedade','scope':'cena sintética','status':'APROVADO'},'player')]);self.assertIn('feedback1',self.l.state()['feedback'])
    def test_no_fabricated_approval(self):
        self.start();d=self.draft();self.l.archive(d);self.assertRaises(RuleError,self.l.promote,d['id'],self.choice(approve=False),REVIEW);self.assertRaises(RuleError,self.l.promote,d['id'],self.choice(),REVIEW|{'approved':False})
    def test_hidden_evidence(self):
        self.start();self.bad(self.evt('fact',{'id':'x','text':'secret','classification':'secret','audience':['director']}))
    def test_observer_invite(self):
        self.start();p={'id':'invite','status':'proposed','description':'Explorar, se quiser'};self.commit([self.evt('observer',p)]);self.assertFalse(self.l.resume()['hot']['state']['observer']);self.commit([self.evt('observer',p|{'status':'offered'})]);self.bad(self.evt('observer',p|{'status':'accepted'}));self.commit([self.evt('observer',p|{'status':'declined'},'player')]);self.assertEqual(self.l.state()['observer']['invite']['status'],'declined')

    def test_overdue_agenda_and_actor(self):
        self.start();p={'id':'late','actor':'test_npc','at':self.t+1,'domain':'economy','cause':'colheita','effect':'entrega'}
        self.bad(self.evt('schedule',p,'test_council',private=True));self.commit([self.evt('schedule',p,'test_npc',private=True)]);self.commit([self.evt('clock',{},at=self.t+10)])
        planned=self.l.plan_world(self.t+10)[0];self.assertTrue(planned['overdue']);self.assertEqual(planned['scheduled_at'],self.t+1);self.commit([self.evt('world_effect',{'agenda_id':'late'},'test_npc',self.t+10,True)])
    def test_uncertain_fact_not_observation(self):
        self.start();self.commit([self.evt('fact',{'id':'rumor','text':'suposição','classification':'rumor','audience':['test_npc']})]);self.bad(self.evt('learn',{'knower':'test_npc','fact':'rumor','channel':'witness','classification':'observation','confidence':'high'},'test_npc'))
    def test_unknown_npc_not_visible(self):
        self.start();self.assertEqual(self.l.resume()['hot']['state']['local_candidates_not_confirmed_present'],[])
    def test_invalid_personality(self):
        self.start();self.bad(self.evt('character_change',{'id':'test_npc','field':'personality','value':None,'reason':'alteração'},'test_npc'))
    def test_disposition_idempotent(self):
        self.start();d=self.draft();self.l.archive(d);self.l.dispose(d['id'],'REJEITADO','fixture','não');self.l.dispose(d['id'],'REJEITADO','fixture','não');self.assertRaises(RuleError,self.l.dispose,d['id'],'SUPERADO','fixture','não')

    def test_literal_index_integrity(self):
        self.start();self.assertEqual(self.l.resume(query='remos')['cold'][0]['revision'],1)
        with sqlite3.connect(self.l.path) as c:c.execute("UPDATE literal_search SET prose='adulterado' WHERE rowid=1")
        self.assertRaises(RuleError,self.l.audit)

if __name__=='__main__':unittest.main()
