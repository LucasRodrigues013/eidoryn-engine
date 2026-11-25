import copy,unittest
from pathlib import Path
from eidoryn import github_store as g,runtime as r,legendary as l,guardian as q
from eidoryn.core import RuleError,digest
import test_runtime as fixture
ROOT=Path(__file__).resolve().parents[1]

class LegendaryTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture.RuntimeTests();self.f.setUp();self.root=self.f.root
        for p in (l.MODULE,l.POLICY,l.PLAN,l.OPS,l.SCHEMA):g.put(self.root,p,g.read(ROOT,p))
        for path in (r.REQUEST,r.PREP):(self.root/path/'cap025.json').unlink()
        l.activate(self.root)
        self.h,_,_,self.old,self.menu,_=g.load_head(self.root)
        self.s=copy.deepcopy(self.f.s);self.s['expected_head_sha256']=self.h['head_sha256'];self.s['audit']['editorial_version']=l.VERSION
        self.at=q.scene_minute(self.old['last_scene']);self.quote=self.f.quote
        self.s['audit']['legendary']={'reviews':{k:{'status':'held','reason':'Nesta amostra isolada nenhuma realização específica ocorre em '+k} for k in l.MODULES},'records':[]}
        self.prepare()
        g.validate_submission(self.root,self.s)
    def tearDown(self):self.f.tearDown()
    def prepare(self,plans=None):
        req=dict(schema='eidoryn/round-request/1.0',chapter=self.s['chapter'],expected_head_sha256=self.h['head_sha256'],choice=copy.deepcopy(self.s['choice']))
        if plans is not None:req['legendary_plans']=plans
        g.put(self.root,r.REQUEST+self.s['chapter']+'.json',g.encode(req))
        self.assertEqual(len(r.prepare_pending(self.root)),1)
        self.prep=g.obj(self.root,r.PREP+self.s['chapter']+'.json');self.s['audit']['runtime']['preparation_sha256']=self.prep['preparation_sha256']
    def reset_prepare(self,plans):
        for path in (r.REQUEST,r.PREP):(self.root/path/(self.s['chapter']+'.json')).unlink()
        self.prepare(plans)
    def add(self,kind,id,quote=None,**data):
        quote=quote or self.quote
        if quote not in self.s['prose']:self.s['prose']+=' '+quote
        self.s['audit']['legendary']['records'].append(dict(kind=kind,id=id,evidence=quote,basis='Cena de teste isolada, nunca fato oficial.',**data))
    def blocked(self):
        before=g.read(self.root,g.HEAD)
        with self.assertRaises((ValueError,KeyError,TypeError,OSError)):g.validate_submission(self.root,self.s)
        self.assertEqual(g.read(self.root,g.HEAD),before)
    def apply(self):
        g.apply(self.root,self.s);self.assertEqual(g.verify(self.root)['chapter'],self.s['chapter'])
        return g.packet(self.root)['legendary']['state']
    def adult_profile(self,person='Dami Suor',age=26):
        self.add('profile','profile_'+digest(person)[:10],f'{person} disse ter {age} anos e ajeitou os cabelos escuros.',person=person,fields=dict(age_years=age,adult=age>=18,hair='escuro',voice='tranquila',goals=['barco próprio']))
    def interest(self,person='Dami Suor'):
        self.add('romance','interest_'+digest(person)[:10],f'{person} manifestou interesse em conhecê-lo melhor.',person=person,stage='interest',direction='npc')
    def courtship(self,person='Dami Suor',consent=True):
        a=f'{person} declarou que queria sair com Elion.';b='Elion aceitou o convite para um encontro.'
        self.s['prose']+=' '+a+' '+b
        self.add('romance','courtship_'+digest(person)[:10],a,person=person,stage='courtship',mutual_consent=consent,npc_consent=a,player_consent=b,authorization=self.s['choice']['literal'])
    def plan(self):
        return dict(id='forge_test',node='deep_mines',name='Forja experimental',origin='Antiga oficina de teste',access='Entrada conhecida na fixture',geography='Duas câmaras e galeria',actors=['Guardião experimental'],contents=['Registro de fabricação','Ferramenta guardada'],custody='Pertence à oficina',risks=['Piso instável'],approaches=['Pedir acesso','Explorar entrada pública'],consequence='Descoberta sem compromisso')
    def test_activation_preserves(self):
        p=g.packet(self.root);self.assertEqual(p['chapter'],'cap024');self.assertEqual(p['canonical_revision'],1)
        self.assertEqual(p['power_contract'],g.json_ref(self.root,self.h['sources']['power_contract']))
        self.assertEqual(p['legendary']['party_current'],[]);self.assertEqual(p['legendary']['state']['romance'],{})
        self.assertEqual(len(self.prep['brief']['legendary']['required_reviews']),8);self.assertEqual(len(p['legendary']['candidates']),13)
    def test_missing_review(self):
        self.s['audit']['legendary']['reviews'].pop('companion_development');self.blocked()
    def test_missing_legendary(self):
        self.s['audit'].pop('legendary');self.blocked()
    def test_held_valid(self):self.assertEqual(self.apply()['through_chapter'],'cap025')
    def test_applied_without_evidence(self):
        self.s['audit']['legendary']['reviews']['wonder_fantasy']['status']='applied';self.blocked()
    def test_manifest_tamper(self):
        m=g.obj(self.root,g.MOTOR);m['legendary_module']='inexistente';g.put(self.root,g.MOTOR,g.encode(m),True)
        with self.assertRaises(RuleError):g.verify(self.root)
    def test_companion_positive(self):
        self.adult_profile()
        a='Dami aceitou viajar durante a próxima travessia.';b='Elion concordou com a companhia e o acordo.'
        self.s['prose']+=' '+a+' '+b
        self.add('company','join_dami',a,person='Dami Suor',status='joined',goal='barco próprio',boundary='somente próxima travessia',mutual_agreement=True,npc_agreement=a,player_agreement=b,authorization=self.s['choice']['literal'])
        st=self.apply();self.assertEqual(st['company']['dami suor']['status'],'joined');self.assertEqual(st['romance'],{})
    def test_companion_unmet(self):
        self.add('company','join_unknown',person='Maera Dalen',status='joined',goal='arquivo',boundary='livre',mutual_agreement=True,npc_agreement=self.quote,player_agreement=self.quote,authorization=self.s['choice']['literal']);self.blocked()
    def test_companion_no_agreement(self):
        self.add('company','join_dami',person='Dami Suor',status='joined',goal='barco',boundary='livre',mutual_agreement=False,authorization=self.s['choice']['literal']);self.blocked()
    def test_romance_positive(self):
        self.adult_profile();self.interest();self.courtship();st=self.apply()
        self.assertEqual(st['romance']['dami suor']['stage'],'courtship');self.assertEqual(st['company'],{})
    def test_romance_unknown_age(self):
        self.interest();self.blocked()
    def test_romance_minor(self):
        self.adult_profile(age=17);self.interest();self.blocked()
    def test_romance_without_consent(self):
        self.adult_profile();self.interest();self.courtship(consent=False);self.blocked()
    def test_romance_without_progression(self):
        self.adult_profile();self.courtship();self.blocked()
    def test_concurrent_romance_no_agreement(self):
        self.adult_profile();self.interest();self.courtship()
        self.adult_profile('Oriana Vale',27);self.interest('Oriana Vale');self.courtship('Oriana Vale');self.blocked()
    def test_new_character_profile_required(self):
        self.s['snapshot']['characters'].append(dict(name='Pessoa experimental',role='artífice',notable_change='Contato de teste'));self.blocked()
    def test_new_character_profile_valid(self):
        self.s['snapshot']['characters'].append(dict(name='Pessoa experimental',role='artífice',notable_change='Contato de teste'))
        self.add('profile','new_profile','A artífice tinha olhos cinzentos e uma voz grave.',person='Pessoa experimental',fields=dict(age_years=None,adult=None,eyes='cinzentos',voice='grave'))
        self.assertIn('pessoa experimental',self.apply()['profiles'])
    def test_invention_positive(self):
        quote='Elion criou um instrumento de cordas luminoso.'
        self.s['prose']+=' '+quote
        self.s['audit']['runtime']['domain_actions']=[dict(id='power_test',kind='power_use',actor='player',at=self.at,evidence=quote,authorization=self.s['choice']['literal'],data=dict(skill='CREATION',capability='instrument',effect='instrumento luminoso',outcome='success'))]
        self.add('invention','instrument_creation',quote,project_id='instrument_project',name='Instrumento luminoso',phase='created',function='música',consequence='repertório',power_action_id='power_test',authorization=self.s['choice']['literal'])
        self.assertEqual(self.apply()['inventions']['instrument_project']['phase'],'created')
    def test_invention_without_power(self):
        self.add('invention','instrument_creation',project_id='instrument_project',name='Instrumento luminoso',phase='created',function='música',consequence='repertório',authorization=self.s['choice']['literal']);self.blocked()
    def test_invention_idea_not_owned(self):
        self.add('invention','idea_instrument','Elion imaginou um instrumento com cordas luminosas.',project_id='instrument_project',name='Instrumento luminoso',phase='idea',function='música',consequence='possibilidade')
        self.assertEqual(self.apply()['inventions']['instrument_project']['phase'],'idea')
    def test_dungeon_prepared(self):
        self.reset_prepare([self.plan()])
        self.add('expedition','forge_enter','Elion entrou pela porta da forja experimental.',expedition_id='forge_test',phase='entered',outcome='entrada',authorization=self.s['choice']['literal'])
        self.s['audit']['guardian']['big_events']=[dict(type='dungeon',node='deep_mines',cause='exploração',outcome='entrada',consequence='exploração aberta',evidence='Elion entrou pela porta da forja experimental.')]
        self.add('epic_event','forge_event','Elion entrou pela porta da forja experimental.',guardian_index=0,event_type='dungeon',impact='descoberta',expedition_id='forge_test')
        self.assertEqual(self.apply()['expeditions']['forge_test']['phase'],'entered')
    def test_dungeon_unprepared(self):
        self.add('expedition','forge_enter',expedition_id='forge_test',phase='entered',outcome='entrada',authorization=self.s['choice']['literal']);self.blocked()
    def test_big_event_missing_link(self):
        self.s['audit']['guardian']['big_events']=[dict(type='wonder',node='canals',cause='teste',outcome='teste',consequence='teste',evidence=self.quote)];self.blocked()
    def test_wonder_daily_reputation(self):
        self.add('wonder','wonder_test','As águas refletiam um arco de luz dourada.',impact='maravilhamento')
        self.add('daily_life','daily_test','Elion partilhou o pão com os trabalhadores.',impact='convivência')
        self.add('reputation','reputation_test','A artífice contou o feito a seus colegas.',channel='report',witness='artífice',place='Três Moinhos',claim='feito narrado',reaction='curiosidade',source='relato observado',at=self.at)
        st=self.apply();self.assertEqual(len(st['moments']),2);self.assertEqual(len(st['reputation']),1)
    def test_payoff_without_setup(self):
        self.add('payoff','payoff_test',setup_id='missing',result='resolução');self.blocked()
    def test_setup_and_payoff_across_rounds(self):
        self.add('setup','old_promise','Elion guardou a pequena inscrição para estudar.',promise='examinar inscrição')
        self.apply();self.h,_,_,self.old,self.menu,_=g.load_head(self.root)
        s=self.s;s['chapter']='cap026';s['expected_head_sha256']=self.h['head_sha256'];s['choice'].update(menu_sha256=self.h['resume_cursor']['menu']['sha256'],literal='Seguir o estudo experimental',intent='Seguir o estudo experimental')
        s['snapshot']=copy.deepcopy(self.old);s['snapshot']['chapter']['id']='cap026';s['snapshot']['last_scene']['scene_id']='cap026_scene01';s['snapshot']['episode_timing'].update(opening=copy.deepcopy(self.old['last_scene']),closing=copy.deepcopy(s['snapshot']['last_scene']))
        s['audit']['legendary']['records']=[];self.prepare()
        self.add('payoff','payoff_test','Elion reconheceu o mesmo símbolo na inscrição.',setup_id='old_promise',result='reconheceu a conexão')
        self.assertEqual(self.apply()['setups']['old_promise']['status'],'paid_off')
    def test_state_forgery(self):
        self.s['snapshot']['runtime_state']={'legendary':{'company':{'fake':{}}}};self.blocked()

    def test_companion_same_evidence(self):
        self.adult_profile()
        self.add('company','join_dami',person='Dami Suor',status='joined',goal='barco',boundary='livre',mutual_agreement=True,npc_agreement=self.quote,player_agreement=self.quote,authorization=self.s['choice']['literal']);self.blocked()
    def test_romance_same_evidence(self):
        self.adult_profile();self.interest();self.courtship()
        x=self.s['audit']['legendary']['records'][-1];x['player_consent']=x['npc_consent'];self.blocked()

    def test_restore_known_contact_without_reintroduction(self):
        p=g.packet(self.root)
        names={q.norm(x['name']) for x in self.old['characters']}
        restored=next((x for x in p['canonical_context']['player_relationships'] if q.norm(x['name']) not in names),None)
        self.assertIsNotNone(restored)
        self.s['snapshot']['characters'].append(dict(name=restored['name'],role=restored['type'],notable_change='Registro restaurado do checkpoint, sem reencontro.'))
        self.assertEqual(self.apply()['profiles'],{})

    def test_editorial_refinement_in_preparation(self):
        policy=self.prep['brief']['legendary']['policy'];self.assertEqual(policy['editorial_revision'],'1.7.0-r2')
        self.assertEqual(set(policy['editorial_refinement']['priorities']),{'invisible_guardrails','complete_experiences','emotional_life','contrast','creative_realization','recurring_relationships'})
        self.assertIn('sem recrutamento',policy['modules']['companion_development']['direction'])
        self.assertEqual(self.prep['brief']['legendary']['state']['company'],{})
    def test_shared_humor_without_recruitment_or_romance(self):
        quote='Dami riu da brincadeira e ofereceu outra canção ao viajante.'
        self.add('daily_life','shared_humor',quote,impact='Convivência e humor compartilhado sem promessa de companhia.')
        self.s['audit']['legendary']['reviews']['companion_development']=dict(status='applied',reason='Humor compartilhado fortalece contato anterior sem compromisso formal.',evidence=quote)
        st=self.apply();self.assertEqual(st['company'],{});self.assertEqual(st['romance'],{})
        self.assertEqual(st['last_review']['reviews']['companion_development']['status'],'applied')
        self.assertEqual(st['moments'][-1]['kind'],'daily_life')
