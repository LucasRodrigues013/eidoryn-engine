"""EIDORYN 4.6 | practical orchestration: epic adventure FIRST, world simulation SECOND.

Reads baseline + the chain of uncommitted chapters, prepares a causal scene
packet and authored options. It neither writes fiction nor claims to be a
background runtime or a hook attached to ChatGPT messages.
"""
from __future__ import annotations
import copy
import re
from epic_memory_v46 import load_campaign,layered_view,knowledge_boundary,ContinuityError
from social_lives_v46 import seed_social_sheet,public_social_view
from realm_atlas_v46 import base_realms,add_place_index,scene_geography
from epic_observer_v46 import prepare_hooks
from independent_world_v46 import parallel_life_candidates
from adventure_arcs_v46 import read_arcs,connected_arcs
from world_director_v45 import prepare_scene,content_hash,wonder_candidates

ENGINE='4.6.0'
class EpicSceneError(ValueError):pass

# Opportunities are editor candidates anchored to existing things, NOT missions
# already offered or commitments the player must accept.
EPIC_HOOKS=[
 {'id':'epic_arco', 'title':'As marcas que sobrevivem aos reis', 'genre_purpose':'mystery',
  'location_ids':['loc_arco_antigo','loc_casa_letras'],
  'source':'01_MUNDO_E_CANONE.md, Arco Antigo; CAP004_DIA4_SESSAO_V4_5_RASCUNHO.md',
  'evidence_class':'draft','trigger':'Elion visitou o Arco e encontrou interpretações contraditórias',
  'agency':'OPEN_PLAYER_CHOICE','epic_horizon':'Descobrir, se desejar, o que as marcas revelam sobre o passado de Eidoryn; nenhuma solução predeterminada'},
 {'id':'epic_ve yra'.replace(' ',''),'title':'Estradas para além do vale','genre_purpose':'expedition',
  'location_ids':['loc_patio_caravanas','loc_ribeira_ninhos','loc_casa_letras'],
  'source':'CAP003_DIA3_RASCUNHO_20261110.md; CAP004_DIA4_CONTINUIDADE_V4_5.json',
  'evidence_class':'draft','trigger':'Mapas, povoados e rotas reais foram apresentados a Elion',
  'agency':'OPEN_PLAYER_CHOICE','epic_horizon':'Conhecer outras comunidades, culturas e lugares para além de Orvald sem exigir uma viagem agora'},
 {'id':'epic_horta','title':'O poder de construir algo duradouro','genre_purpose':'creation',
  'location_ids':['loc_horta_varzea','loc_oficina_roldanas','loc_ribeira_ninhos'],
  'source':'01_MUNDO_E_CANONE.md; CAP004_DIA4_CONTINUIDADE_V4_5.json',
  'evidence_class':'draft','trigger':'Elion conheceu pessoas e estruturas dependentes de acordos sobre água',
  'agency':'OPEN_PLAYER_CHOICE','epic_horizon':'Se desejar, investigar possibilidades de grande obra com participação e interesses dos moradores'},
 {'id':'epic_musica','title':'Canções que cruzam fronteiras','genre_purpose':'alliance',
  'location_ids':['loc_praca_copas','loc_dois_sinos'],
  'source':'cap001 rev001; CAP003_DIA3_RASCUNHO_20261110.md',
  'evidence_class':'draft','trigger':'Malvi considera companhia artística enquanto Soren é cauteloso',
  'agency':'OPEN_PLAYER_CHOICE','epic_horizon':'Explorar arte, encontros e jornadas culturais sem aceitar automaticamente um contrato'},
]

def genre_pulse(scene_genres:list[str],*, player_intent:str)->dict:
    """Soft recommendation across scenes; NEVER punish rest or force plot."""
    all_genres={'rest','study','conversation','wonder','action','expedition','relationship','creation','conflict','discovery','humor'}
    if any(x not in all_genres for x in scene_genres):raise EpicSceneError('unknown scene-purpose label')
    last=scene_genres[-5:]
    has_only_routine=len(last)>=4 and all(x in ('rest','study','conversation') for x in last)
    return {'narrative_identity':'EPIC_ADVENTURE_NOT_EXPLORATION_SIMULATOR',
       'player_intent':player_intent, 'quiet_scenes_allowed':True,
       'suggestion_if_stagnating':'Consider grounded wonder, meaningful consequence, changing relation or adventure invitation WHEN natural, never force one' if has_only_routine else 'Let the story arise from player intent and causal world',
       'adventure_is_not_a_checklist':True, 'forced_incident':False,
       'meaningful_story_axes':['belonging','wonder','choice','relationship','transformation','discovery','mystery','adventure']}

def prepare_adventure_scene(*, chapter:str,location_id:str,day:int,minute:int,
                            player_intent:str, scene_genres:list[str]|None=None,
                            public_view:bool=False, campaign:dict|None=None)->dict:
    """Return evidence-scoped preparation for storyteller or reduced public view."""
    campaign=campaign or load_campaign(); layer=layered_view(campaign)
    last=campaign['cap004']['last_scene']; time_marker=last['local_time']
    last_min=int(time_marker[:2])*60+int(time_marker[3:5])
    if day<20 or (day==20 and minute < last_min):
        raise EpicSceneError('cannot rewind before last narrated scene without explicit editorial correction')
    if day>21 and chapter=='cap005':
        raise EpicSceneError('missing scenes in chapter 5; do not skip unplayed time silently')
    if not isinstance(player_intent,str) or not player_intent.strip():raise EpicSceneError('reader intent required')
    reg=campaign['registry']; atlas=add_place_index(base_realms(),reg['places'])
    # The v4.5 caller filters draft vs canon; only the director gets private goals.
    raw=prepare_scene(reg,chapter=chapter,location_id=location_id,day=day,minute=minute,
        player_intent=player_intent,include_drafts=True,view='player' if public_view else 'director')
    geography=scene_geography(atlas,location_id)
    relevant=[h for h in EPIC_HOOKS if location_id in h['location_ids']]
    hooks=prepare_hooks(known_threads=relevant,player_intent=player_intent)
    social=[seed_social_sheet(x) for x in reg['npcs'] if x['location_id']==location_id]
    if public_view:social=[public_social_view(x) for x in social]
    # Include draft narrator memory without implying internal NPC feelings are facts.
    return_data={
      'engine':ENGINE,'mode':'EPIC_STORY_DIRECTOR','genre':'ISEKAI_EPIC_FANTASY_ADVENTURE',
      'time':{'year':843,'month':'Brotar','day':day,'minute':minute,'chapter':chapter},
      'campaign_status':copy.deepcopy(campaign['integrity']),
      'world_location':geography,'source_world_packet':raw,
      'npc_social_context':social,
      'connected_story_arcs':(connected_arcs(read_arcs(),location_id=location_id) if not public_view else {'hidden_from_player':True}),
      'independent_lives':(parallel_life_candidates(registry=reg,fictional_day=day,last_observed_day=20,focus_location_id=location_id) if not public_view else {'hidden_from_player':True}),
      'latest_draft_memory':{'chapter':'cap004','last_scene':copy.deepcopy(last),
           'recent_events':copy.deepcopy(layer['events_in_draft'][-4:]) if not public_view else [],
           'classification':'DRAFT_NON_CANON'},
      'possible_epic_horizons':hooks if not public_view else {'available_on_request':len(relevant)},
      'adventure_pulse':genre_pulse(scene_genres or [],player_intent=player_intent),
      'causal_contract':{
          'no_unearned_event':True,'npc_actions_must_have_motives':True,
          'other_people_may_love_reject_envy_ignore_or_disagree':True,
          'reactions_depend_on_witnessed_actions_and_independent_interests':True,
          'elion_choices_reserved_for_player':True,'creation_unrestricted_by_arbitrary_costs':True,
          'world_clock_advances_only_with_narrated_or_authorized_fictional_time':True},
      'presentation_contract':{
          'chapter_title_then_subtle_location_time':True,
          'third_person_close_to_elion':True,
          'prose_first_not_report':True,'system_when_relevant_not_every_scene':True,
          'no_mandatory_three_options':True,'always_allow_free_action':True},
      'no_story_writes':True,'no_wiki_writes':True,'no_canon_promotion':True}
    return_data['packet_hash']=content_hash(return_data)
    return return_data

def audit_adventure_text(text:str,*,recent_scene_genres:list[str]|None=None)->dict:
    """Advisory warnings for quality, not a censorship or adversarial word ban."""
    if not isinstance(text,str) or not text.strip():raise EpicSceneError('empty prose')
    find=lambda pattern:len(re.findall(pattern,text,flags=re.I))
    issues=[]
    if find(r'\bXP\b|\bpontos de experiência\b|\bsubiu de nível\b'):
        issues.append('A linguagem de progressão parece gamificada; verificar o trecho')
    if find(r'\bmissão concluída\b|\bobjetivo desbloqueado\b')>=3:
        issues.append('Risco de relato em formato de HUD de jogo')
    if find(r'\bmaravilhos[oa]\b|\bextraordinári[oa]\b')>=12:
        issues.append('Metáforas de maravilhamento repetidas em excesso')
    if find(r'\briu\b|\bsorriu\b|\bgargalhou\b')>=25:
        issues.append('Muitas reações cordiais semelhantes; revisar personalidade individual')
    return {'status':'EDITORIAL_REVIEW_NOT_AUTOMATED_LITERARY_GRADE','issues':issues,
            'pulse':genre_pulse(recent_scene_genres or [],player_intent='revise user-intent from source'),
            'not_a_fact_checker':True,'not_a_canon_commit':True}
