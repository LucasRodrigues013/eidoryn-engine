import copy, unittest
from pathlib import Path
from eidoryn import github_store as g, guardian as q, excellence as e
from eidoryn.core import RuleError,digest
import test_github_store as fixture
ROOT=Path(__file__).resolve().parents[1]

class GuardianTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture.GitHubStoreTests(); self.f.setUp(); self.r=self.f.r
        for p in ('campaign/editorial/DIRETRIZ_NARRATIVA_1_6.json','src/eidoryn/excellence.py','docs/operations/EXCELENCIA_1_6.md',q.PLAN,q.POLICY,q.OPS,q.FRONTS,q.MODULE,q.ENVELOPES):
            g.put(self.r,p,g.read(ROOT,p))
        e.activate(self.r); q.activate(self.r)
        h,_,_,s,_,_=g.load_head(self.r); self.h=h; self.old=s
        self.sub=copy.deepcopy(self.f.sub); self.sub['expected_head_sha256']=h['head_sha256']; self.sub['audit']['editorial_version']='1.6.1'
        self.sub['snapshot']['chapter']['id']='cap025'; self.sub['snapshot']['last_scene']['scene_id']='cap025_scene01'
        self.sub['snapshot']['episode_timing'].update(opening=copy.deepcopy(s['last_scene']),closing=copy.deepcopy(self.sub['snapshot']['last_scene']),day=8,date='24 de Brotar de 843')
        self.sub['prose']='Elion observou a correnteza junto às pedras antigas. A água carregava folhas sob a ponte pública. O viajante permaneceu livre para escolher o caminho. Nenhuma ação real ocorreu nesta amostra sintética.'
        self.quote='Elion observou a correnteza junto às pedras antigas.'
        self.sub['audit']['excellence']={'mode':'IMERSAO','day_slices':[{'day':8,'line':1}],'scenes':[{'title':'Teste','objective':'Observar','change':'Observação','repercussion':'Caminho aberto','mode':'IMERSAO'}],'dimensions':['knowledge'],'plot_threads':[],'stop_kind':'material_choice','module_reviews':{k:'Análise específica da cena de observação e liberdade para '+k for k in e.MODULES},'revision_notes':'Amostra sintética para testar a guarda estrutural.'}
        self.sub['audit']['guardian']={'changes':[],'economy':[],'review_evidence':{k:{'quote':self.quote,'assessment':'Nesta amostra isolada a observação preserva continuidade sem impor decisões ao viajante em '+k} for k in e.MODULES},'front_reviews':[{'front':'front_canais','decision':'held','reason':'Nenhuma nova evidência nesta amostra.'}],'world_events':[],'plot_reviews':[{'node':'main_horizon','stage':'held','change':'Nenhuma evidência nova','consequence':'Horizonte permanece aberto','evidence':self.quote}],'choice_routes':{o['id']:{'layer':'personal','node':'free_local','distinct_objective':o['intent'],'mandatory':False} for o in self.sub['next_menu']['options']},'big_events':[]}
    def tearDown(self): self.f.tearDown()
    def blocked(self,fn):
        s=copy.deepcopy(self.sub); fn(s); before=g.read(self.r,g.HEAD)
        with self.assertRaises((RuleError,KeyError,TypeError,ValueError)): g.apply(self.r,s)
        self.assertEqual(before,g.read(self.r,g.HEAD))
    def test_01_stale(self): self.blocked(lambda s:s.update(expected_head_sha256='0'*64))
    def test_02_person_lost(self): self.blocked(lambda s:s['snapshot'].update(characters=[]))
    def test_03_knowledge_lost(self): self.blocked(lambda s:s['snapshot'].update(new_knowledge=[]))
    def test_04_thread_lost(self): self.blocked(lambda s:s['snapshot'].update(open_threads=[]))
    def test_05_inventory_hash(self): self.blocked(lambda s:s['snapshot']['inventory_and_economy'].update(baseline_inventory_sha256='0'*64))
    def test_06_no_excellence(self): self.blocked(lambda s:s['audit'].pop('excellence'))
    def test_07_day_slice_missing(self):
        self.blocked(lambda s:s['audit']['excellence'].update(day_slices=[]))
    def test_08_promotion(self): self.blocked(lambda s:s.update(canon_promotion=True))
    def test_09_choice(self): self.blocked(lambda s:s['choice'].update(option='invalid'))
    def test_10_inventory_current_erased(self): self.blocked(lambda s:s['snapshot']['inventory_and_economy'].update(retained=[],obtained=[],current_delta={}))
    def test_11_fake_balance(self): self.blocked(lambda s:s['snapshot']['inventory_and_economy'].update(monetary_exact_amounts='100000 moedas confirmadas'))
    def test_12_equipment_lost(self): self.blocked(lambda s:s['snapshot'].update(preferred_equipment={}))
    def test_13_unlearned_teurgia(self): self.blocked(lambda s:s['snapshot'].update(arcane_progress={'teurgia_de_guarda':{'status':'DOMINIO_TOTAL','focus_owned':True}}))
    def test_14_places_lost(self): self.blocked(lambda s:s['snapshot'].update(discovered_locations=[]))
    def test_15_events_lost(self): self.blocked(lambda s:s['snapshot'].update(events=[]))
    def test_16_pending_lost(self): self.blocked(lambda s:s['snapshot'].update(pending=[]))
    def test_17_npc_identity(self): self.blocked(lambda s:s['snapshot']['characters'][1].update(role='rainha de Auren'))
    def test_18_fake_literal_continuation(self):
        def mutate(s):
            s['next_menu'].update(status='CONTINUATION_AUTHORIZED',options=[],authorization_literal='different')
            s['audit']['excellence']['stop_kind']='authorized_continuation'; s['audit']['guardian']['choice_routes']={}
        self.blocked(mutate)
    def test_19_empty_review(self): self.blocked(lambda s:s['audit']['excellence'].update(module_reviews={k:'ok' for k in e.MODULES}))
    def test_20_nerf_override(self):
        def mutate(s):
            s['prose']+=' CREATION entrou em cooldown.'
            s['audit']['reviewed_flags']=['Possível nerf na prosa; leitura obrigatória']
        self.blocked(mutate)
    def test_21_continuation_mismatch(self):
        s=copy.deepcopy(self.sub); s['next_menu'].update(status='CONTINUATION_AUTHORIZED',options=[],authorization_literal=s['choice']['literal']); s['audit']['excellence']['stop_kind']='authorized_continuation'; s['audit']['guardian']['choice_routes']={}
        g.apply(self.r,s)
        h,_,_,old,_,_=g.load_head(self.r)
        self.sub=copy.deepcopy(s); self.sub['expected_head_sha256']=h['head_sha256']; self.sub['chapter']='cap026'; self.sub['snapshot']=copy.deepcopy(old); self.sub['snapshot']['chapter']['id']='cap026'; self.sub['snapshot']['last_scene']['scene_id']='cap026_scene01'; self.sub['choice'].update(option='continue',menu_sha256=h['resume_cursor']['menu']['sha256'],literal='not authorized'); self.sub['snapshot']['episode_timing'].update(opening=copy.deepcopy(old['last_scene']),closing=copy.deepcopy(self.sub['snapshot']['last_scene']))
        self.blocked(lambda s:None)
    def test_valid_short_and_free(self):
        before=g.packet(self.r); g.apply(self.r,self.sub); after=g.packet(self.r)
        self.assertEqual(after['canonical_context'],before['canonical_context']); self.assertEqual(after['inventory_baseline'],before['inventory_baseline'])
        self.assertEqual(after['director']['state']['through_chapter'],'cap025')
        self.assertTrue(after['current_story']['editorial_metrics']['advisories']); self.assertIsNone(after['menu']['selected'])
        self.assertEqual(after['director']['state']['economy_current_balance'],None)
        self.assertEqual(g.verify(self.r)['chapter'],'cap025')
    def test_legitimate_pending_resolution(self):
        s=self.sub; old=s['snapshot']['pending'][0]; s['snapshot']['pending'].remove(old)
        s['audit']['guardian']['changes']=[{'path':'pending/'+digest(old),'before':old,'after':None,'kind':'resolve','reason':'Teste sintético de resolução documentada','evidence':self.quote}]
        g.apply(self.r,s); self.assertEqual(len(g.packet(self.r)['director']['state']['change_history']),1)
    def test_legitimate_npc_update(self):
        s=self.sub; x=s['snapshot']['characters'][1]; old=x['notable_change']; x['notable_change']='Novo acontecimento sintético, não canônico.'
        s['audit']['guardian']['changes']=[{'path':'characters/'+q.norm(x['name'])+'/notable_change','before':old,'after':x['notable_change'],'kind':'update','reason':'Teste sintético de atualização documentada','evidence':self.quote}]
        g.apply(self.r,s)
    def test_legitimate_economy(self):
        s=self.sub; x=s['snapshot']['inventory_and_economy']; x['obtained'].append('uma moeda de teste')
        s['audit']['guardian']['changes']=[{'path':'inventory/obtained','before':self.old['inventory_and_economy']['obtained'],'after':x['obtained'],'kind':'acquisition','reason':'Teste de aquisição','evidence':self.quote}]
        s['audit']['guardian']['economy']=[{'kind':'receive','item':'moeda de teste','quantity':1,'unit':'moeda','party':'NPC de teste','custody':'posse','evidence':self.quote}]
        g.apply(self.r,s); st=g.packet(self.r)['director']['state']; self.assertEqual(st['economy_ledger'][0]['quantity'],1); self.assertIsNone(st['economy_current_balance'])
    def test_fake_evidence(self): self.blocked(lambda s:s['audit']['guardian']['review_evidence']['literary_qa'].update(quote='Texto inexistente que nunca foi narrado.'))
    def test_no_guardian(self): self.blocked(lambda s:s['audit'].pop('guardian'))
    def test_world_independent(self):
        s=self.sub; a=s['audit']['guardian']; a['front_reviews'][0]['decision']='advance'
        a['world_events']=[{'front':'front_canais','actor':'npc_isera_vigia_canais','day':8,'delta':1,'cause':'Teste de avanço independente','effect':'Evento sintético fora de câmera','visibility':'director_only','source':'front_canais','basis':'O aviso já enviado permite revisar o processo independente dos responsáveis locais.','elion_required':False}]
        g.apply(self.r,s); st=g.packet(self.r)['director']['state']; self.assertEqual(st['fronts']['front_canais']['progress'],1); self.assertEqual(st['world_events'][0]['visibility'],'director_only')
    def test_world_forced(self):
        def m(s):
            a=s['audit']['guardian']; a['front_reviews'][0]['decision']='advance'; a['world_events']=[{'front':'front_canais','actor':'npc_isera_vigia_canais','day':8,'delta':1,'cause':'Teste','effect':'Teste','visibility':'observed','evidence':self.quote,'elion_required':True}]
        self.blocked(m)
    def test_world_unreviewed(self): self.blocked(lambda s:s['audit']['guardian'].update(front_reviews=[]))
    def test_world_no_evidence(self):
        def m(s):
            a=s['audit']['guardian']; a['front_reviews'][0]['decision']='advance'; a['world_events']=[{'front':'front_canais','actor':'npc_isera_vigia_canais','day':8,'delta':1,'cause':'Teste','effect':'Teste','visibility':'observed','evidence':'Não existe nesta prosa.','elion_required':False}]
        self.blocked(m)
    def test_main_not_forced(self):
        self.blocked(lambda s:[v.update(node='main_horizon') for v in s['audit']['guardian']['choice_routes'].values()])
    def test_main_unresolved(self): self.blocked(lambda s:s['audit']['guardian']['plot_reviews'][0].update(stage='resolved'))
    def test_memory_provenance(self):
        p=g.packet(self.r)['director']['unified_memory']; names={x['name']:x for x in p['people']}
        self.assertIn('Tessa Varn',names); self.assertTrue(names['Tessa Varn']['active_contact_record']); self.assertFalse(names['Selka Nár']['active_contact_record']); self.assertEqual(len(p['inventory']['baseline']),58); self.assertEqual(len(p['route_conflicts']),4)
    def test_clock_review_due_without_advance(self):
        st=g.packet(self.r)['director']['state']; self.assertEqual(len(q.due_fronts(st,11)),10); self.assertEqual(len(q.due_fronts(st,8)),1); self.assertFalse(st['world_events'])
    def test_activated_state_cannot_be_forged(self): self.blocked(lambda s:s['snapshot'].update(guardian_state={'economy_current_balance':100000}))
    def test_legendary_event_record(self):
        self.sub['audit']['guardian']['big_events']=[{'type':'wonder','node':'ancient_arch','cause':'Teste de registro','outcome':'Amostra sintética','consequence':'Sem fatos canônicos','evidence':self.quote}]
        g.apply(self.r,self.sub); self.assertEqual(g.packet(self.r)['director']['state']['big_events'][0]['type'],'wonder')

    def test_calendar_mismatch(self):
        self.blocked(lambda s:s['snapshot']['chapter'].update(narrative_day_index=9))
    def test_travel_plan_lost(self):
        self.blocked(lambda s:s['snapshot'].update(travel_plan={}))
    def test_duplicate_assessments(self):
        self.blocked(lambda s:[v.update(assessment='Esta avaliação repete as mesmas palavras para todos os componentes sem análise.') for v in s['audit']['guardian']['review_evidence'].values()])
    def test_envelopes_only_preparation(self):
        d=g.packet(self.r)['director']; self.assertEqual(len(d['architecture']['adventure_envelopes']),8); self.assertEqual(len(d['unexplored_envelopes']['unknown_regional_envelopes']),7)
        self.assertTrue(all(x['status']=='DIRECTOR_PREPARATION_ONLY' for x in d['architecture']['adventure_envelopes']))
