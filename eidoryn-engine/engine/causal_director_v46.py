"""EIDORYN 4.6 | provenance-first, non-random cause/effect planner.

Output is a proposal for narration, never an automatically committed event.
Protagonist actions always require user approval. NPCs decide their own actions.
"""
from __future__ import annotations
import copy
from collections import defaultdict
from typing import Any

class CausalError(ValueError):pass
FACT_CLASSES={'canon','draft','lore','rumor','proposal'}
IMPACT_AREAS={'material','social','political','economic','ecological','emotional','knowledge','reputation','artistic','institutional','none'}

def validate_event(event:dict, known_event_ids:set[str]|None=None)->None:
    for k in ('id','actor_id','action','source','source_class','causes','observers','world_time','location_id'):
        if k not in event:raise CausalError('event missing '+k)
    if not all(isinstance(event[k],str) and event[k].strip() for k in ('id','actor_id','action','source','location_id')):
        raise CausalError('empty source/actor/action')
    if event['source_class'] not in FACT_CLASSES:raise CausalError('invalid fact class')
    if not isinstance(event['causes'],list) or not isinstance(event['observers'],list):
        raise CausalError('causes/observers must be lists')
    if event['source_class']=='proposal' and not event['causes']:
        raise CausalError('new candidate needs a grounded causal anchor')
    if known_event_ids is not None and any(c not in known_event_ids for c in event['causes']):
        raise CausalError('missing causal predecessor')
    tm=event['world_time']
    if not isinstance(tm,dict) or not isinstance(tm.get('day'),int) or tm['day']<1 or not isinstance(tm.get('minute'),int) or not (0<=tm['minute']<1440):
        raise CausalError('fictional timestamp required')
    if event.get('player_action') and not event.get('player_authorized'):
        raise CausalError('unapproved Elion action')
    if event.get('magical_resource_cost') or event.get('xp') or event.get('level'):
        raise CausalError('artificial power cost or XP')

def validate_event_chain(events:list[dict], external_roots:set[str]|None=None)->dict:
    seen=set(external_roots or set()); times={}
    for e in events:
        if e.get('id') in seen:raise CausalError('duplicate event ID')
        validate_event(e,seen)
        t=(e['world_time']['day'],e['world_time']['minute'])
        for cause in e['causes']:
            if cause in times and times[cause]>t:
                raise CausalError('effect predates cause')
        seen.add(e['id']);times[e['id']]=t
    return {'valid':True,'events_checked':len(events),'next_candidate_only':True}

def consequence_proposal(*, event:dict, observer_id:str, impact_area:str, interpretation:str,
                         reaction:str, evidence_source:str, notice_channel:str,
                         actor_motive:str, effect_time:dict, should_change_world:bool=True)->dict:
    """Reaction may be negative, positive, indifferent or unexpectedly motivated.
    A fact can influence someone only through a witnessed or plausible information channel.
    """
    validate_event(event)
    if impact_area not in IMPACT_AREAS:raise CausalError('invalid impact')
    if not all(isinstance(v,str) and v.strip() for v in (observer_id,interpretation,reaction,evidence_source,notice_channel,actor_motive)):
        raise CausalError('no unfounded reaction')
    if observer_id not in event['observers'] and notice_channel=='direct_witness':
        raise CausalError('cannot see an event without witness')
    if notice_channel not in ('direct_witness','reported_by_named_source','institutional_record','material_trace'):
        raise CausalError('unverifiable transmission channel')
    if notice_channel!='direct_witness' and not evidence_source.strip():
        raise CausalError('indirect communication must be traced')
    if effect_time['day'] < event['world_time']['day'] or (effect_time['day']==event['world_time']['day'] and effect_time['minute']<event['world_time']['minute']):
        raise CausalError('effect before event')
    if event.get('secret_power') and notice_channel not in ('direct_witness','material_trace') and 'known_secret' in reaction:
        raise CausalError('no spontaneous revelation of CREATION')
    return {'schema':'eidoryn/consequence-proposal/4.6','root_event':event['id'],
      'recipient':observer_id,'impact_area':impact_area,'interpreted_as':interpretation,
      'proposed_reaction':reaction,'recipient_motive':actor_motive,'notice_channel':notice_channel,
      'evidence_source':evidence_source,'world_time':copy.deepcopy(effect_time),
      'status':'PROPOSED_NOT_NARRATED','becomes_world_fact':False,'no_moral_or_fate_bias':True,
      'should_change_world':bool(should_change_world)}

def offscreen_candidate(*, actor_id:str, actor_goal:str, established_situation:str,
                        opportunity:str, prior_source:str, place_id:str, fictional_day:int,
                        last_seen_day:int, elion_involved:bool=False)->dict:
    if not all(v.strip() for v in (actor_id,actor_goal,established_situation,opportunity,prior_source,place_id)):
        raise CausalError('unattributed offscreen initiative')
    if fictional_day<last_seen_day:raise CausalError('offscreen action before last encounter')
    return {'actor_id':actor_id,'actor_goal':actor_goal,'cause':established_situation,
      'available_opportunity':opportunity,'source':prior_source,'place_id':place_id,
      'fictional_day':fictional_day,'elion_required':False,'elion_involved':elion_involved,
      'classification':'proposal','status':'OFFSCREEN_CANDIDATE_NOT_FACT',
      'may_resolve_without_elion':True,'do_not_auto_escalate_crisis':True}

def evaluate_proposed_scene(changes:dict,*, authorized_player_actions:list[str],
                            visible_information:list[str])->dict:
    """Gate for structured proposals; prose itself still requires editorial review."""
    allowed=set(authorized_player_actions)
    if any(x not in allowed for x in changes.get('player_actions',[])):
        raise CausalError('player agency violated')
    if changes.get('xp') is not None or changes.get('level') is not None or changes.get('mana_cost') is not None:
        raise CausalError('forbidden artificial progression')
    if changes.get('force_adventure') or changes.get('forced_romance') or changes.get('arbitrary_punishment'):
        raise CausalError('unearned plot or forced relationship')
    if any(info not in set(visible_information) for info in changes.get('new_elion_knowledge',[])):
        raise CausalError('protagonist knowledge leak')
    for x in changes.get('world_effects',[]):
        if not x.get('cause_id') or not x.get('source') or not x.get('responsible_actor'):
            raise CausalError('world change lacks cause/actor/source')
    return {'status':'PROPOSED_SCENE_ACCEPTED_FOR_EDITORIAL_REVIEW','story_committed':False,
            'world_changes_committed':False,'wiki_changed':False}
