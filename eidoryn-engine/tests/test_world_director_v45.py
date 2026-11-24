import pathlib,sys,json,unittest,copy
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'engine'))
from world_director_v45 import *
from observer_v45 import *

R=load_registry()
class DirectorV45Tests(unittest.TestCase):
 def test_registry_schema(self):validate_registry(R)
 def test_checkpoint_alignment(self):
  cp={'revision':1,'checkpoint_sha256':R['base_checkpoint_hash']}
  self.assertEqual(check_registry_against_checkpoint(R,cp)['status'],'MATCH')
 def test_draft_excluded_without_optin(self):
  with self.assertRaises(DirectorError):
   prepare_scene(R,chapter='cap002',location_id='loc_casa_letras',day=18,minute=850,player_intent='Estudar')
 def test_draft_opted_in_for_continuation(self):
  x=prepare_scene(R,chapter='cap003',location_id='loc_casa_letras',day=19,minute=800,player_intent='Estudar',include_drafts=True)
  self.assertTrue(any(n['id']=='npc_iria' for n in x['characters_with_known_connection']))
  self.assertTrue(all(n['evidence']['class']=='draft' for n in x['characters_with_known_connection']))
 def test_public_view_hides_private_goals(self):
  x=prepare_scene(R,chapter='cap003',location_id='loc_dois_sinos',day=19,minute=500,player_intent='Falar com Brena',view='player')
  self.assertTrue(x['characters_with_known_connection'])
  self.assertNotIn('worries',x['characters_with_known_connection'][0])
 def test_deterministic_scene_context(self):
  opts={'chapter':'cap003','location_id':'loc_dois_sinos','day':19,'minute':530,'player_intent':'Descansar','include_drafts':True}
  self.assertEqual(prepare_scene(R,**opts),prepare_scene(R,**opts))
 def test_invalid_location(self):
  with self.assertRaises(DirectorError): prepare_scene(R,chapter='c',location_id='loc_fake',day=18,minute=40,player_intent='a')
 def test_no_time_rewind(self):
  with self.assertRaises(DirectorError): prepare_scene(R,chapter='c',location_id='loc_dois_sinos',day=18,minute=40,player_intent='a',last_scene_minute=45)
 def test_no_empty_player_intent(self):
  with self.assertRaises(DirectorError): prepare_scene(R,chapter='c',location_id='loc_dois_sinos',day=18,minute=40,player_intent=' ')
 def test_no_mutation(self):
  before=content_hash(R);prepare_scene(R,chapter='c',location_id='loc_dois_sinos',day=18,minute=40,player_intent='Dormir')
  self.assertEqual(before,content_hash(R))
 def test_guard_unknown_action(self):
  with self.assertRaises(DirectorError): validate_scene_changes({'player_actions':['Aceitar contrato sem escolha']},player_authorized_actions=['Perguntar preço'],available_npc_ids=set(),world_registry=R)
 def test_guard_nerf(self):
  with self.assertRaises(DirectorError):validate_scene_changes({'power_nerf':True},player_authorized_actions=[],available_npc_ids=set(),world_registry=R)
 def test_guard_xp(self):
  with self.assertRaises(DirectorError): validate_scene_changes({'xp':4},player_authorized_actions=[],available_npc_ids=set(),world_registry=R)
 def test_guard_wiki_edit(self):
  with self.assertRaises(DirectorError): validate_scene_changes({'update_wiki':True},player_authorized_actions=[],available_npc_ids=set(),world_registry=R)
 def test_npc_without_provenance(self):
  with self.assertRaises(DirectorError):validate_scene_changes({'npc_events':[{'actor_id':'npc_brena','description':'Acordou','fact_class':'proposal','source':'','causal_anchor':''}]},player_authorized_actions=[],available_npc_ids={'npc_brena'},world_registry=R)
 def test_world_no_schedules_no_fake_crises(self):self.assertEqual(advance_world_proposals(R,from_minute=0,to_minute=900,eligible_day=19),[])
 def test_world_anchor_due(self):
  r=copy.deepcopy(R);r['scheduled_events']=[{'id':'a','day':19,'minute':600,'actor_id':'npc_brena','location_id':'loc_dois_sinos','action':'fechar contas','source':'história','status':'proposed','causal_anchor':'Brena fecha contas no capítulo 1'}]
  self.assertEqual(len(advance_world_proposals(r,from_minute=500,to_minute=700,eligible_day=19)),1)
  self.assertEqual(len(advance_world_proposals(r,from_minute=500,to_minute=700,eligible_day=19,visited_event_ids={'a'})),0)
 def test_world_no_unanchored_schedule(self):
  r=copy.deepcopy(R);r['scheduled_events']=[{'id':'a','day':19,'minute':600,'actor_id':'npc_brena','location_id':'loc_dois_sinos','action':'reviravolta','source':'?','status':'proposed'}]
  with self.assertRaises(DirectorError):advance_world_proposals(r,from_minute=500,to_minute=700,eligible_day=19)
 def test_world_facts_not_autocommitted(self):
  d=draft_change_ledger(R,{'player_actions':['Observar'], 'npc_events':[]},player_authorized_actions=['Observar'])
  self.assertEqual(d['status'],'PENDING_USER_CLOSURE_AND_VERIFIED_COMMIT')
  self.assertEqual(d['base_revision'],1)
 def test_duplicate_id_rejected(self):
  r=copy.deepcopy(R);r['npcs'].append(copy.deepcopy(r['npcs'][0]))
  with self.assertRaises(DirectorError):validate_registry(r)
 def test_wonder_presents_without_forcing_event(self):
  x=wonder_candidates(R,'loc_arco_antigo')
  self.assertEqual(len(x),1);self.assertTrue(x[0]['required_player_interest'])
 def test_wonder_draft_optin(self):
  self.assertEqual(wonder_candidates(R,'loc_casa_letras'),[])
  self.assertEqual(len(wonder_candidates(R,'loc_casa_letras',include_drafts=True)),1)
 def test_no_private_person_in_player_view(self):
  r=copy.deepcopy(R);r['npcs'][0]['visibility']='director_only'
  x=prepare_scene(r,chapter='c',location_id='loc_tessa_forno',day=17,minute=700,player_intent='Ir',view='player')
  self.assertEqual(x['characters_with_known_connection'],[])

OFFER={'id':'fio_casa','title':'Um lugar para pertencer','kind':'main_thread','offered_by':'Observador do Limiar',
  'trigger':'Abrigo temporário já encontrado','goal':'Escolher onde desenvolver vínculos','consequences':['vínculos, conhecimento e oportunidades; sem resultado garantido'],
  'status':'available','source':'canon:cap001','evidence_class':'canon','offered_at':'candidato:v4.5','player_free_to_ignore':True}
class ObserverV45Tests(unittest.TestCase):
 def test_create_offer_without_commit(self):
  data=offer_mission({'missions':{}},OFFER)
  self.assertFalse(data['missions']['fio_casa']['canonical'])
 def test_no_force(self):
  x=copy.deepcopy(OFFER);x['forced']=True
  with self.assertRaises(ObserverError):offer_mission({'missions':{}},x)
 def test_no_xp(self):
  x=copy.deepcopy(OFFER);x['xp']=10
  with self.assertRaises(ObserverError):offer_mission({'missions':{}},x)
 def test_duplicate_offer(self):
  x=offer_mission({'missions':{}},OFFER)
  with self.assertRaises(ObserverError):offer_mission(x,OFFER)
 def test_not_accepted_without_player(self):
  x=offer_mission({'missions':{}},OFFER)
  with self.assertRaises(ObserverError):edit_mission(x,'fio_casa','accepted',reason='eu quero',evidence_source='narrativa')
 def test_deferred_does_not_punish(self):
  x=offer_mission({'missions':{}},OFFER)
  y=edit_mission(x,'fio_casa','deferred',reason='outro foco',evidence_source='ooc')
  self.assertEqual(y['missions']['fio_casa']['status'],'deferred')
  self.assertEqual(x['missions']['fio_casa']['status'],'available')
 def test_accept_explicit(self):
  x=offer_mission({'missions':{}},OFFER)
  y=edit_mission(x,'fio_casa','accepted',reason='leitor pediu',evidence_source='jornada:cap002',by_player=True,player_approved=True)
  self.assertTrue(y['missions']['fio_casa']['history'][-1]['player_approved'])
 def test_no_spam(self):
  x=offer_mission({'missions':{}},OFFER)
  self.assertFalse(system_brief(x,player_asked=False)['show'])
  self.assertEqual(len(system_brief(x,player_asked=True)['offers']),1)
 def test_no_resolve_from_system_only(self):
  x=offer_mission({'missions':{}},OFFER)
  x=edit_mission(x,'fio_casa','accepted',reason='escolha',evidence_source='jornada',by_player=True,player_approved=True)
  with self.assertRaises(ObserverError):edit_mission(x,'fio_casa','resolved',reason='decisão sistêmica',evidence_source='observer_internal')
 def test_no_backward_status(self):
  x=offer_mission({'missions':{}},OFFER)
  x=edit_mission(x,'fio_casa','declined',reason='escolha',evidence_source='jornada',by_player=True,player_approved=True)
  with self.assertRaises(ObserverError):edit_mission(x,'fio_casa','accepted',reason='mudou',evidence_source='jornada',by_player=True,player_approved=True)

if __name__=='__main__':unittest.main()

from construction_v45 import *
class ConstructionTests(unittest.TestCase):
 def test_player_controls_new_city(self):
  with self.assertRaises(ConstructionRuleError):
   propose_project(project_id='p',title='Cidade',place_id='Orvald',actor_intent='construir',player_authorized=False,source='c',stakeholders=['brena'])
 def test_project_has_real_considerations(self):
  p=propose_project(project_id='p',title='Horta',place_id='loc_horta_varzea',actor_intent='melhorar irrigação',player_authorized=True,source='jornada',stakeholders=['vesla'])
  self.assertIn('CREATION',p['material_power']);self.assertEqual(p['status'],'STAGED_PROJECT_NOT_CANON')
 def test_cannot_skip_phases(self):
  p=propose_project(project_id='p',title='Ponte',place_id='loc_passagem',actor_intent='construir',player_authorized=True,source='jornada',stakeholders=['orvald'])
  with self.assertRaises(ConstructionRuleError):stage_milestone(p,phase='in_use',description='pronta',evidence_source='jornada',player_approved=True)
 def test_no_milestone_without_player(self):
  p=propose_project(project_id='p',title='Ponte',place_id='loc_passagem',actor_intent='construir',player_authorized=True,source='jornada',stakeholders=['orvald'])
  with self.assertRaises(ConstructionRuleError):stage_milestone(p,phase='study',description='análise',evidence_source='jornada',player_approved=False)
 def test_milestone_is_staged(self):
  p=propose_project(project_id='p',title='Ponte',place_id='loc_passagem',actor_intent='construir',player_authorized=True,source='jornada',stakeholders=['orvald'])
  q=stage_milestone(p,phase='study',description='consultas',evidence_source='narrativa',player_approved=True)
  self.assertEqual(p['phase'],'intention');self.assertEqual(q['phase'],'study')

class EverydayLivesTests(unittest.TestCase):
 def test_routine_grounded_no_presence_claim(self):
  x=routine_candidates(R,location_id='loc_dois_sinos',minute=480)
  self.assertTrue(x);self.assertTrue(all(v['presence_confirmed'] is False for v in x))
 def test_routines_not_every_location(self):
  self.assertEqual(routine_candidates(R,location_id='loc_passagem',minute=480),[])
 def test_draft_routines_optin(self):
  self.assertEqual(routine_candidates(R,location_id='loc_casa_letras',minute=600),[])
  self.assertTrue(routine_candidates(R,location_id='loc_casa_letras',minute=600,include_drafts=True))
 def test_absence_suppresses_routine(self):
  self.assertEqual(routine_candidates(R,location_id='loc_dois_sinos',minute=480,blocked_actor_ids={'npc_brena'}),[])
 def test_scene_has_grounded_independent_candidates(self):
  x=prepare_scene(R,chapter='cap003',location_id='loc_dois_sinos',day=19,minute=480,player_intent='Conversar com Brena',include_drafts=True)
  self.assertTrue(x['independent_life_candidates'])
 def test_player_packet_no_private_routine(self):
  x=prepare_scene(R,chapter='cap003',location_id='loc_dois_sinos',day=19,minute=480,player_intent='Conversar',view='player')
  self.assertEqual(x['independent_life_candidates'],[])
