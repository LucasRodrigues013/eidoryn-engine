"""Lives that keep moving when fictional time advances. No hidden daemon.

Only *proposed* developments; a narrator may dramatize a justified event,
then a verified session/canon process records it. Elion need not participate.
"""
from __future__ import annotations
from copy import deepcopy
from world_director_v45 import validate_registry
from causal_director_v46 import offscreen_candidate

class LivingWorldError(ValueError):pass

def parallel_life_candidates(registry:dict,*,fictional_day:int,last_observed_day:int,
                             focus_location_id:str|None=None,include_drafts:bool=True)->dict:
    validate_registry(registry)
    if fictional_day < last_observed_day:raise LivingWorldError('time rewind')
    candidates=[]
    for npc in registry['npcs']:
        if npc['evidence']['class']=='draft' and not include_drafts:continue
        if not npc['goals']:continue
        # Do not manufacture deadlines or specific achievements; select open goals.
        if npc['evidence']['class']=='rumor':continue
        source=npc['evidence']['source']
        for goal in npc['goals'][:1]:
            candidate=offscreen_candidate(actor_id=npc['id'],actor_goal=goal,
               established_situation=npc['role']+' — '+(npc['worries'][0] if npc['worries'] else 'rotina profissional'),
               opportunity='continuar ações independentes segundo objetivos já conhecidos',
               prior_source=source,place_id=npc['location_id'],fictional_day=fictional_day,
               last_seen_day=last_observed_day)
            candidate['near_focus']=npc['location_id']==focus_location_id
            candidates.append(candidate)
    # Primary locality first to keep the scene focused; no random pairings.
    candidates.sort(key=lambda c:(not c['near_focus'],c['actor_id']))
    return {'status':'CANDIDATES_NOT_OCCURRED','fictional_day':fictional_day,
            'no_realtime_simulation':True,'other_lives_can_advance_without_elion':True,
            'suggestions':candidates,'do_not_narrate_all':True,
            'not_a_daily_chore_list':True}

def stage_independent_result(*,candidate:dict,narrated_scene_source:str,
                             factual_description:str,observer_context:str,
                             consequence:str|None=None)->dict:
    if candidate.get('status')!='OFFSCREEN_CANDIDATE_NOT_FACT':
        raise LivingWorldError('only genuine candidates may be staged')
    if not narrated_scene_source.strip() or not factual_description.strip() or not observer_context.strip():
        raise LivingWorldError('staged result needs narrated evidence')
    result=deepcopy(candidate)
    result.update({'status':'NARRATED_DRAFT_NOT_CANON', 'narrative_source':narrated_scene_source,
        'narrated_action':factual_description,'witness_or_discovery':observer_context,
        'consequence_if_any':consequence,'elion_choice_added':False})
    return result
