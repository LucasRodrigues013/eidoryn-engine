import sys, pathlib, json, copy, unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'engine'))
from epic_memory_v46 import load_campaign,layered_view,validate_layered_sources,ContinuityError,knowledge_boundary,read_json,INDEX,CAP004,PROSE004
from causal_director_v46 import validate_event_chain,consequence_proposal,offscreen_candidate,evaluate_proposed_scene,CausalError
from social_lives_v46 import seed_social_sheet,propose_emotional_response,record_social_change,public_social_view,audit_social_diversity,SocialError
from realm_atlas_v46 import base_realms,add_place_index,validate_atlas,propose_route,scene_geography,AtlasError
from epic_observer_v46 import validate_adventure_hook,prepare_hooks,mission_from_hook,stage_system_offer,observer_show,propose_mission_revision,EpicObserverError
from epic_scene_v46 import prepare_adventure_scene,genre_pulse,audit_adventure_text,EPIC_HOOKS,EpicSceneError
from independent_world_v46 import parallel_life_candidates,stage_independent_result,LivingWorldError

C=load_campaign();R=C['registry']; L=layered_view(C)
def event(**kw):
 e={'id':'event_a','actor_id':'npc_brena','action':'assinou hospedagem','source':'cap004 scene02','source_class':'draft','causes':[], 'observers':['npc_brena','Elion'],'world_time':{'day':20,'minute':470},'location_id':'loc_dois_sinos'}
 e.update(kw);return e

class CampaignIntegrity(unittest.TestCase):
 def test_revision_001(self):self.assertEqual(C['integrity']['canonical_revision'],1)
 def test_correct_chain(self):self.assertEqual(C['integrity']['draft_chain'],['cap002','cap003','cap004'])
 def test_new_day_unplayed(self):self.assertTrue(C['integrity']['next_day_not_started'])
 def test_story_classification(self):self.assertTrue(all(x['canonical'] is False for x in L['events_in_draft']))
 def test_last_scene_2047(self):self.assertEqual(C['cap004']['last_scene']['local_time'],'20:47')
 def test_draft_not_promoted(self):self.assertEqual(L['confirmed_chapters'],['cap001'])
 def test_character_encounter_overlay(self):self.assertIn('latest_draft_encounter',L['npc_profiles']['Vesla Rio'])
 def test_registry_unchanged(self):self.assertNotIn('latest_draft_encounter',next(x for x in R['npcs'] if x['name']=='Vesla Rio'))
 def test_missing_draft_chain_rejected(self):
  ind=copy.deepcopy(C['index']);ind['drafts'].pop(1)
  with self.assertRaises(ContinuityError):validate_layered_sources(registry=R,head=C['head'],checkpoint=C['checkpoint'],index=ind,cap004=C['cap004'],cap004_bytes=PROSE004.read_bytes())
 def test_corrupt_story_rejected(self):
  with self.assertRaises(ContinuityError):validate_layered_sources(registry=R,head=C['head'],checkpoint=C['checkpoint'],index=C['index'],cap004=C['cap004'],cap004_bytes=b'changed')
 def test_bad_head_rejected(self):
  h=copy.deepcopy(C['head']);h['revision']=99
  with self.assertRaises(ContinuityError):validate_layered_sources(registry=R,head=h,checkpoint=C['checkpoint'],index=C['index'],cap004=C['cap004'],cap004_bytes=PROSE004.read_bytes())
 def test_spoiler_hidden(self):self.assertFalse(knowledge_boundary(claim='origem segredo',source_class='lore',known_to_elion=False)['usable_in_elion_pov'])
 def test_proposals_not_elion_knowledge(self):self.assertFalse(knowledge_boundary(claim='missão sugerida',source_class='proposal',known_to_elion=True)['usable_in_elion_pov'])

class CausalDirector(unittest.TestCase):
 def test_valid_root(self):self.assertTrue(validate_event_chain([event()])['valid'])
 def test_ordered_effect(self):
  e2=event(id='event_b',causes=['event_a'],world_time={'day':20,'minute':540})
  self.assertTrue(validate_event_chain([event(),e2])['valid'])
 def test_orphan_effect_fails(self):
  with self.assertRaises(CausalError):validate_event_chain([event(id='e2',causes=['missing'])])
 def test_rewind_effect_fails(self):
  with self.assertRaises(CausalError):validate_event_chain([event(),event(id='e2',causes=['event_a'],world_time={'day':20,'minute':400})])
 def test_unapproved_elion_action(self):
  with self.assertRaises(CausalError):validate_event_chain([event(player_action=True,player_authorized=False)])
 def test_no_random_proposal(self):
  with self.assertRaises(CausalError):validate_event_chain([event(source_class='proposal')])
 def test_direct_witness_rejected(self):
  with self.assertRaises(CausalError):consequence_proposal(event=event(),observer_id='npc_iria',impact_area='social',interpretation='Brena assinou',reaction='apoio',evidence_source='cap004',notice_channel='direct_witness',actor_motive='ajudar',effect_time={'day':20,'minute':560})
 def test_causal_interpretations_can_vary(self):
  a=consequence_proposal(event=event(),observer_id='Elion',impact_area='emotional',interpretation='reconhecimento',reaction='gratidão',evidence_source='cap004',notice_channel='direct_witness',actor_motive='pertencer',effect_time={'day':20,'minute':490})
  b=consequence_proposal(event=event(),observer_id='Elion',impact_area='emotional',interpretation='burocracia insuficiente',reaction='frustração',evidence_source='cap004',notice_channel='direct_witness',actor_motive='liberdade',effect_time={'day':20,'minute':490})
  self.assertNotEqual(a['proposed_reaction'],b['proposed_reaction']);self.assertFalse(a['becomes_world_fact'])
 def test_no_xp_effect(self):
  with self.assertRaises(CausalError):evaluate_proposed_scene({'xp':5},authorized_player_actions=[],visible_information=[])
 def test_no_unapproved_effect(self):
  with self.assertRaises(CausalError):evaluate_proposed_scene({'world_effects':[{'source':'a'}]},authorized_player_actions=[],visible_information=[])
 def test_no_player_choice_theft(self):
  with self.assertRaises(CausalError):evaluate_proposed_scene({'player_actions':['aceita casamento']},authorized_player_actions=['perguntar nome'],visible_information=[])
 def test_offscreen_not_fact(self):
  p=offscreen_candidate(actor_id='npc_malvi',actor_goal='companhia',established_situation='ideia no dia 3',opportunity='procurar parceiros',prior_source='cap003',place_id='loc_praca_copas',fictional_day=21,last_seen_day=19)
  self.assertFalse(p['elion_required']);self.assertEqual(p['classification'],'proposal')

class SocialWorld(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.sheet=seed_social_sheet(R['npcs'][0])
 def test_no_affinity_score(self):self.assertTrue(self.sheet['no_affinity_score'])
 def test_no_invented_romance(self):self.assertEqual(self.sheet['relationship_to_elion']['feelings'],['unknown'])
 def test_proposal_independent(self):
  x=propose_emotional_response(self.sheet,event_id='e',event_source='cap001',noticed_via='direct',known_context='trabalhou no forno',independent_motive='Tessa precisa manter rotina',outward_response='pede espaço')
  self.assertTrue(x['npc_may_refuse_disagree_ignore_or_initiate'])
 def test_reject_untraceable_emotion(self):
  with self.assertRaises(SocialError):propose_emotional_response(self.sheet,event_id='e',event_source='c',noticed_via='magic_omniscience',known_context='x',independent_motive='x',outward_response='x')
 def test_reject_unapproved_elion_action(self):
  with self.assertRaises(SocialError):record_social_change(self.sheet,event_id='e',event_source='cap',observed_behavior='recusou',emotion='disappointed',relation_type='acquaintance',rationale='promessa',npc_author_decision=True,public_to_elion=True,by_elion_action=True,player_authorized=False)
 def test_nonreciprocal_allowed(self):
  changed=record_social_change(self.sheet,event_id='e',event_source='cap',observed_behavior='disse que não está interessada',emotion='indifferent',relation_type='acquaintance',rationale='prioridades próprias',npc_author_decision=True,public_to_elion=True)
  self.assertEqual(changed['relationship_to_elion']['feelings'],['indifferent'])
 def test_private_attraction_not_leaked(self):
  changed=record_social_change(self.sheet,event_id='e',event_source='cap',observed_behavior='guardou a opinião',emotion='attracted',relation_type='romantic_interest',rationale='história de diálogo e interesses compartilhados',npc_author_decision=True,public_to_elion=False)
  self.assertEqual(public_social_view(changed)['relationship_label'],'not_necessarily_known')
 def test_no_love_from_looks(self):
  with self.assertRaises(SocialError):record_social_change(self.sheet,event_id='e',event_source='cap',observed_behavior='a',emotion='in_love',relation_type='romantic_interest',rationale='appearance_only',npc_author_decision=True,public_to_elion=False)
 def test_original_immutable(self):
  changed=record_social_change(self.sheet,event_id='e',event_source='cap',observed_behavior='discordou',emotion='conflicted',relation_type='acquaintance',rationale='valores',npc_author_decision=True,public_to_elion=True)
  self.assertFalse(self.sheet['relationship_to_elion']['interaction_history']);self.assertTrue(changed['relationship_to_elion']['interaction_history'])
 def test_no_forced_conflict_diversity(self):
  x=audit_social_diversity([self.sheet],observed_scene_reactions=[{'tone':'friendly'}]*5)
  self.assertTrue(x['repeated_uniform_tone']);self.assertFalse(x['mandatory_social_drama'])

class Geography(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.atlas=add_place_index(base_realms(),R['places'])
 def test_correct_politics(self):self.assertEqual(scene_geography(self.atlas,'loc_dois_sinos')['hierarchy_near_to_far'][2],'Cidades Livres de Orvald')
 def test_all_locations(self):self.assertEqual(len(self.atlas['hierarchy']),16)
 def test_no_invented_eta(self):
  with self.assertRaises(AtlasError):propose_route(self.atlas,from_place='loc_dois_sinos',to_place='loc_passagem',route_kind='walking',source='cap001',time_minutes=8)
 def test_route_can_remain_unknown(self):
  x=propose_route(self.atlas,from_place='loc_dois_sinos',to_place='loc_passagem',route_kind='walking',source='cap001')
  self.assertIsNone(x['routes'][0]['time_minutes'])
 def test_invalid_jurisdiction(self):
  x=copy.deepcopy(self.atlas);next(z for z in x['hierarchy'] if z['id']=='Orvald')['parent']='Valemir'
  with self.assertRaises(AtlasError):validate_atlas(x)
 def test_cycle(self):
  x=copy.deepcopy(self.atlas);next(z for z in x['hierarchy'] if z['id']=='Ildara')['parent']='Orvald'
  with self.assertRaises(AtlasError):validate_atlas(x)

class EpicObserver(unittest.TestCase):
 def test_hook_roots(self):
  for h in EPIC_HOOKS:validate_adventure_hook(h)
 def test_not_todo(self):
  h=copy.deepcopy(EPIC_HOOKS[0]);h['genre_purpose']='daily_chore'
  with self.assertRaises(EpicObserverError):validate_adventure_hook(h)
 def test_no_xp(self):
  h=copy.deepcopy(EPIC_HOOKS[0]);h['xp']=2
  with self.assertRaises(EpicObserverError):validate_adventure_hook(h)
 def test_not_shown_automatically(self):self.assertEqual(prepare_hooks(known_threads=EPIC_HOOKS,player_intent='olhar')['visible_now'],[])
 def test_visible_on_request_max_two(self):self.assertEqual(len(prepare_hooks(known_threads=EPIC_HOOKS,player_intent='mostrar missões',explicit_system_request=True)['visible_now']),2)
 def test_status_offered_not_accepted(self):
  x=stage_system_offer({'missions':{}},EPIC_HOOKS[0],offered_at='candidate_next_scene');self.assertEqual(x['missions']['epic_arco']['status'],'available');self.assertFalse(x['missions']['epic_arco']['canonical'])
 def test_observer_rewrite_staged(self):
  x=stage_system_offer({'missions':{}},EPIC_HOOKS[0],offered_at='not yet presented')
  y=propose_mission_revision(x,'epic_arco',updated_goal='Investigar se desejar',source='after scene',reason='player question')
  self.assertNotEqual(x['missions']['epic_arco']['goal'],y['missions']['epic_arco']['goal'])

class SceneOrchestration(unittest.TestCase):
 def test_readonly_packet(self):
  x=prepare_adventure_scene(chapter='cap005',location_id='loc_dois_sinos',day=21,minute=450,player_intent='Elion quer observar a cidade')
  self.assertTrue(x['no_story_writes']);self.assertEqual(x['engine'],'4.6.0')
 def test_pov_suppresses_private(self):
  x=prepare_adventure_scene(chapter='cap005',location_id='loc_dois_sinos',day=21,minute=450,player_intent='Elion pergunta por Brena',public_view=True)
  self.assertEqual(x['independent_lives'],{'hidden_from_player':True})
  self.assertEqual(x['possible_epic_horizons']['available_on_request'],1)
 def test_unplayed_day5_guard(self):
  with self.assertRaises(EpicSceneError):prepare_adventure_scene(chapter='cap005',location_id='loc_dois_sinos',day=22,minute=500,player_intent='caminhar')
 def test_no_retroactive_scene(self):
  with self.assertRaises(EpicSceneError):prepare_adventure_scene(chapter='cap004',location_id='loc_dois_sinos',day=20,minute=100,player_intent='voltar')
 def test_epic_not_simulation(self):
  x=genre_pulse(['rest','study','conversation','rest'],player_intent='descansar')
  self.assertEqual(x['narrative_identity'],'EPIC_ADVENTURE_NOT_EXPLORATION_SIMULATOR');self.assertFalse(x['forced_incident'])
 def test_repetitive_tone_soft_warning(self):
  x=audit_adventure_text(('E ele sorriu. '*27));self.assertTrue(x['issues'])
 def test_no_fabricated_mana(self):
  x=prepare_adventure_scene(chapter='cap005',location_id='loc_dois_sinos',day=21,minute=450,player_intent='criar um objeto')
  self.assertTrue(x['causal_contract']['creation_unrestricted_by_arbitrary_costs'])

class Lives(unittest.TestCase):
 def test_candidates_not_events(self):
  x=parallel_life_candidates(R,fictional_day=21,last_observed_day=20,focus_location_id='loc_dois_sinos')
  self.assertTrue(x['suggestions']);self.assertEqual(x['status'],'CANDIDATES_NOT_OCCURRED')
 def test_offscreen_not_elion_centered(self):
  x=parallel_life_candidates(R,fictional_day=21,last_observed_day=20)
  self.assertTrue(all(y['elion_required'] is False for y in x['suggestions']))
 def test_staged_not_canon(self):
  x=parallel_life_candidates(R,fictional_day=21,last_observed_day=20)['suggestions'][0]
  y=stage_independent_result(candidate=x,narrated_scene_source='cap005 scene',factual_description='O NPC trabalhou',observer_context='observado em cena')
  self.assertEqual(y['status'],'NARRATED_DRAFT_NOT_CANON')
 def test_no_fictional_time_rewind(self):
  with self.assertRaises(LivingWorldError):parallel_life_candidates(R,fictional_day=19,last_observed_day=20)

if __name__=='__main__':unittest.main()
