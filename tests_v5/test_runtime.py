import copy, unittest
from pathlib import Path
from eidoryn import github_store as g, runtime as r, guardian as q, chronos
from eidoryn.core import RuleError,digest
import test_guardian as fixture
ROOT=Path(__file__).resolve().parents[1]

class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture.GuardianTests(); self.f.setUp();self.root=self.f.r
        for p in set(['src/'+m.replace('.','/')+'.py' for m in r.MODULES.values()]+[r.POLICY,r.OPS,'AGENTS.md','.github/workflows/eidoryn-autosave.yml','schemas/runtime-round.example.json']):
            g.put(self.root,p,g.read(ROOT,p),True)
        r.activate(self.root)
        self.h,_,_,self.old,self.menu,_=g.load_head(self.root)
        self.s=copy.deepcopy(self.f.sub);self.s['expected_head_sha256']=self.h['head_sha256'];self.s['audit']['editorial_version']='1.6.2'
        self.s['choice'].update(option='free',literal='TESTE ISOLADO',intent='TESTE ISOLADO')
        self.request=dict(schema='eidoryn/round-request/1.0',chapter=self.s['chapter'],expected_head_sha256=self.h['head_sha256'],choice=self.s['choice'])
        g.put(self.root,r.REQUEST+self.s['chapter']+'.json',g.encode(self.request))
        self.assertEqual(len(r.prepare_pending(self.root)),1);self.assertEqual(r.prepare_pending(self.root),[])
        self.prep=g.obj(self.root,r.PREP+self.s['chapter']+'.json')
        self.s['audit']['runtime']=dict(preparation_sha256=self.prep['preparation_sha256'],review_steps=r.STEPS[11:14],facts=[],moves=[],economy_links=[],world_links=[],agenda_actions=[],domain_actions=[])
        self.at=q.scene_minute(self.old['last_scene'])
        self.quote=self.f.quote
        g.validate_submission(self.root,self.s)
    def tearDown(self):self.f.tearDown()
    def blocked(self,fn):
        s=copy.deepcopy(self.s);fn(s);before=g.read(self.root,g.HEAD)
        with self.assertRaises((ValueError,KeyError,TypeError,OSError)):g.validate_submission(self.root,s)
        self.assertEqual(g.read(self.root,g.HEAD),before)
    def test_manifest_module(self):
        m=g.obj(self.root,g.MOTOR);m['runtime_module']='inexistente';g.put(self.root,g.MOTOR,g.encode(m),True)
        with self.assertRaises(RuleError):g.verify(self.root)
    def test_choice_mismatch(self):
        self.blocked(lambda s:s['choice'].update(option=self.menu['options'][0]['id'],literal='Quero exclusivamente a segunda alternativa.',intent='Fazer outra coisa.'))
        with self.assertRaises(RuleError):r.choice_intent(self.menu,dict(self.s['choice'],option=self.menu['options'][0]['id'],literal='2',intent=self.menu['options'][0]['intent']))
    def test_teleport(self):
        def mutate(s):
            s['snapshot']['last_scene']['location']='Observatório de Asterfall, Névora';s['snapshot']['episode_timing']['closing']=copy.deepcopy(s['snapshot']['last_scene'])
        self.blocked(mutate)
    def test_double_reward(self):
        self.blocked(lambda s:s['audit']['guardian'].update(economy=[dict(kind='receive',item='baú de ouro',quantity=2,unit='baú',party='NPC inventado',custody='posse',evidence=self.quote)]*2))
    def test_role_false_evidence(self):
        def mutate(s):
            n=s['snapshot']['characters'][1];old=n['role'];n['role']='rainha de Auren'
            s['audit']['guardian']['changes']=[dict(path='characters/'+q.norm(n['name'])+'/role',before=old,after=n['role'],kind='update',reason='Alegação sem fundamento',evidence=self.quote)]
        self.blocked(mutate)
    def test_nerf_paraphrase(self):self.blocked(lambda s:s.update(prose=s['prose']+' CREATION deixou de funcionar por sete dias.'))
    def test_duplicate_world(self):
        def mutate(s):
            a=s['audit']['guardian'];a['front_reviews'][0]['decision']='advance'
            x=dict(front='front_canais',actor='npc_isera_vigia_canais',day=8,delta=1,cause='Teste de causa',effect='Mesmo efeito duplicado',visibility='observed',evidence=self.quote,elion_required=False)
            a['world_events']=[x,copy.deepcopy(x)]
            s['audit']['runtime']['world_links']=[dict(id='test_world_'+str(i),index=i,entry_sha256=digest(x),basis='Teste') for i in range(2)]
        self.blocked(mutate)
    def test_disguised_convergence(self):
        def mutate(s):
            for o in s['next_menu']['options']:
                o['intent']='Investigar obrigatoriamente a mesma relíquia por '+o['id'];o['gain']='Acesso à relíquia por '+o['id'];o['risk']='Risco da mesma investigação por '+o['id'];o['consequence']='Aceitar missão da relíquia por '+o['id']
                s['audit']['guardian']['choice_routes'][o['id']]['distinct_objective']=o['intent']
        self.blocked(mutate)
    def test_new_knowledge_unsupported(self):self.blocked(lambda s:s['snapshot']['new_knowledge'].append('Elion sabe que a Sexta Lei é uma arma ancestral e conhece todos os segredos do Observador.'))
    def test_resume_hash(self):
        p=g.obj(self.root,g.RESUME);p['head_sha256']='0'*64;g.put(self.root,g.RESUME,g.encode(p),True)
        with self.assertRaises(RuleError):g.verify(self.root)
    def test_missing_preparation(self):
        (self.root/r.PREP/(self.s['chapter']+'.json')).unlink()
        self.blocked(lambda s:None)
    def test_stale_preparation(self):self.blocked(lambda s:s['audit']['runtime'].update(preparation_sha256='0'*64))
    def test_missing_runtime(self):self.blocked(lambda s:s['audit'].pop('runtime'))
    def test_state_forgery(self):self.blocked(lambda s:s['snapshot'].update(runtime_state={'event_ids':[]}))
    def test_roundtrip(self):
        g.put(self.root,g.INBOX+self.s['chapter']+'.json',g.encode(self.s))
        self.assertEqual(len(g.process(self.root)),1); self.assertEqual(g.process(self.root),[]);self.assertEqual(r.prepare_pending(self.root),[])
        p=g.packet(self.root);receipt=g.obj(self.root,g.RECEIPTS+self.s['chapter']+'.json')
        self.assertEqual(p['last_literal'],self.s['prose']);self.assertEqual(p['runtime']['state']['through_chapter'],self.s['chapter'])
        self.assertEqual(receipt['runtime_execution']['preparation_sha256'],self.prep['preparation_sha256'])
        self.assertEqual(g.verify(self.root)['chapter'],self.s['chapter'])
    def test_legit_knowledge(self):
        s=self.s;text='Observou a correnteza junto às pedras antigas.';i=len(s['snapshot']['new_knowledge']);s['snapshot']['new_knowledge'].append(text)
        s['audit']['runtime']['facts']=[dict(id='fact_test',field='new_knowledge',index=i,text=text,classification='observation',confidence='high',at=self.at,evidence=self.quote,source='observação direta experimental',basis='O trecho descreve a observação.')]
        g.apply(self.root,s);self.assertIn('fact_test',g.packet(self.root)['runtime']['state']['knowledge']['player'])
    def test_legit_movement(self):
        s=self.s;dest='Margem pública de Três Moinhos';s['prose']+=' Elion caminhou até a margem pública de Três Moinhos.'
        s['snapshot']['last_scene'].update(local_time='12:40',location=dest);s['snapshot']['episode_timing']['closing']=copy.deepcopy(s['snapshot']['last_scene']);s['snapshot']['inventory_and_economy']['current_delta']['day']='24 Brotar 843 12:40'
        s['audit']['runtime']['moves']=[dict(id='walk_test',**{'from':self.old['last_scene']['location'],'to':dest},depart=self.at,arrive=self.at+10,means='a pé',source='Cena de teste',route_description='caminho público local',scope='local',metrics=None,evidence='Elion caminhou até a margem pública de Três Moinhos.')]
        g.apply(self.root,s);self.assertEqual(g.packet(self.root)['current_cursor']['location'],dest)
    def test_legit_economy(self):
        s=self.s;inv=s['snapshot']['inventory_and_economy'];inv['obtained'].append('uma moeda de teste');s['prose']+=' O músico recebeu uma moeda de teste.'
        quote='O músico recebeu uma moeda de teste.'
        s['audit']['guardian']['changes']=[dict(path='inventory/obtained',before=self.old['inventory_and_economy']['obtained'],after=inv['obtained'],kind='acquisition',reason='Aquisição de teste',evidence=quote)]
        entry=dict(kind='receive',item='moeda de teste',quantity=1,unit='moeda',party='músico',custody='posse',evidence=quote);s['audit']['guardian']['economy']=[entry]
        s['audit']['runtime']['economy_links']=[dict(id='coin_test',index=0,entry_sha256=digest(entry),basis='Recebimento',item_id='coin_test',path='inventory/obtained')]
        g.apply(self.root,s);self.assertEqual(g.packet(self.root)['runtime']['state']['known_item_deltas']['coin_test'],1)
    def test_legit_world(self):
        s=self.s;a=s['audit']['guardian'];a['front_reviews'][0]['decision']='advance'
        x=dict(front='front_canais',actor='npc_isera_vigia_canais',day=8,delta=1,cause='Teste de aviso',effect='Ação experimental independente',visibility='director_only',source='front_canais',basis='O aviso enviado permite discutir providências locais sem participação do protagonista.',elion_required=False)
        a['world_events']=[x];s['audit']['runtime']['world_links']=[dict(id='world_test',index=0,entry_sha256=digest(x),basis='Cena reservada de teste')]
        g.apply(self.root,s);self.assertEqual(g.packet(self.root)['director']['state']['fronts']['front_canais']['progress'],1)
    def test_legit_power(self):
        s=self.s;s['prose']+=' Elion criou uma pequena esfera de luz.'
        s['audit']['runtime']['domain_actions']=[dict(id='power_test',kind='power_use',actor='player',at=self.at,evidence='Elion criou uma pequena esfera de luz.',authorization=s['choice']['literal'],data=dict(skill='CREATION',capability='light',effect='esfera de luz',outcome='success'))]
        g.apply(self.root,s);self.assertEqual(len(g.packet(self.root)['runtime']['state']['powers']['CREATION']['demonstrations']),1)
    def test_unchosen_power(self):
        def mutate(s):
            s['audit']['runtime']['domain_actions']=[dict(id='power_test',kind='power_use',actor='player',at=self.at,evidence=self.quote,authorization=s['choice']['literal'],data=dict(skill='METEOR',capability='meteor',effect='meteor',outcome='success'))]
        self.blocked(mutate)
    def test_legacy_direction_still_locked(self):
        from eidoryn import direction
        v=r.projection(g.packet(self.root))
        with self.assertRaises(RuleError):direction.prepare(v,intent='teste',location='current',storylets=[])
        self.assertEqual(direction.prepare_campaign_projection(v,intent='teste',location='current',storylets=[])['classification'],'PROPOSTA')

    def test_preparation_not_created_with_inbox(self):
        (self.root/r.PREP/(self.s['chapter']+'.json')).unlink()
        g.put(self.root,g.INBOX+self.s['chapter']+'.json',g.encode(self.s))
        with self.assertRaises(RuleError):r.prepare_pending(self.root)
        self.assertFalse((self.root/r.PREP/(self.s['chapter']+'.json')).exists())
    def test_historical_preparation_tamper(self):
        g.apply(self.root,self.s)
        p=g.obj(self.root,r.PREP+self.s['chapter']+'.json');p['brief']['intent']='alterado'
        g.put(self.root,r.PREP+self.s['chapter']+'.json',g.encode(p),True)
        with self.assertRaises(RuleError):g.verify(self.root)
    def test_agenda_legacy(self):
        s=self.s;actor='npc_isera_vigia_canais'
        s['audit']['runtime']['agenda_actions']=[dict(id='schedule_test',kind='schedule',actor=actor,at=self.at,basis='Providência local experimental',data=dict(id='agenda_test',actor=actor,at=self.at,domain='infrastructure',cause='Aviso',effect='Conferência de registro')),dict(id='effect_test',kind='world_effect',actor=actor,at=self.at,basis='Conclusão sintética',data=dict(agenda_id='agenda_test'))]
        g.apply(self.root,s);self.assertEqual(g.packet(self.root)['runtime']['state']['agenda']['agenda_test']['status'],'done')
    def test_conflict_legacy(self):
        s=self.s;s['prose']+=' Elion afastou o perigo para proteger os trabalhadores.'
        s['audit']['runtime']['domain_actions']=[dict(id='conflict_test',kind='conflict',actor='player',at=self.at,evidence='Elion afastou o perigo para proteger os trabalhadores.',basis='Conflito sintético',demonstrated_advantage=True,strategies=[dict(name='proteger',resources=[],available=[],risk=1,goal_fit=3)],data=dict(id='battle_test',participants=['player','npc_isera_vigia_canais'],objective='proteger',environment='local',strategy='proteger',outcome='proteção',consequences='segurança'))]
        g.apply(self.root,s);self.assertIn('battle_test',g.packet(self.root)['runtime']['state']['conflicts'])
    def test_two_rounds(self):
        g.apply(self.root,self.s);h,_,_,old,menu,_=g.load_head(self.root)
        s=copy.deepcopy(self.s);s['chapter']='cap026';s['expected_head_sha256']=h['head_sha256'];s['choice'].update(menu_sha256=h['resume_cursor']['menu']['sha256'],literal='Ação livre de segunda rodada',intent='Ação livre de segunda rodada')
        s['snapshot']=copy.deepcopy(old);s['snapshot']['chapter']['id']='cap026';s['snapshot']['last_scene']['scene_id']='cap026_scene01';s['snapshot']['episode_timing'].update(opening=copy.deepcopy(old['last_scene']),closing=copy.deepcopy(s['snapshot']['last_scene']))
        req=dict(schema='eidoryn/round-request/1.0',chapter='cap026',expected_head_sha256=h['head_sha256'],choice=s['choice']);g.put(self.root,r.REQUEST+'cap026.json',g.encode(req))
        self.assertEqual(len(r.prepare_pending(self.root)),1);s['audit']['runtime']['preparation_sha256']=g.obj(self.root,r.PREP+'cap026.json')['preparation_sha256']
        g.apply(self.root,s);self.assertEqual(g.verify(self.root)['chapter'],'cap026');self.assertEqual(r.prepare_pending(self.root),[])

    def test_latest_receipt_missing(self):
        g.apply(self.root,self.s)
        (self.root/g.RECEIPTS/(self.s['chapter']+'.json')).unlink()
        with self.assertRaises(RuleError):g.verify(self.root)
    def test_temporary_custody(self):
        s=self.s;s['prose']+=' Tomel emprestou o instrumento de cordas. Elion devolveu o instrumento de cordas.'
        entries=[dict(kind=kind,item='instrumento de cordas',quantity=1,unit='instrumento',party='Tomel',custody=custody,evidence=ev) for kind,custody,ev in [('borrow','temporária','Tomel emprestou o instrumento de cordas.'),('return','devolvido','Elion devolveu o instrumento de cordas.')]]
        s['audit']['guardian']['economy']=entries
        s['audit']['runtime']['economy_links']=[dict(id='custody_'+str(i),index=i,entry_sha256=digest(x),basis='Custódia na mesma cena',item_id='instrumento_test',path='temporary_custody') for i,x in enumerate(entries)]
        g.apply(self.root,s);self.assertEqual(g.packet(self.root)['runtime']['state']['known_item_deltas'],{})
    def test_battle_requires_typed_conflict(self):
        self.blocked(lambda s:s['audit']['guardian'].update(big_events=[dict(type='battle',node='canals',cause='teste',outcome='teste',consequence='teste',evidence=self.quote)]))
