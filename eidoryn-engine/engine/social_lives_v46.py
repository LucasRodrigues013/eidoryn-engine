"""EIDORYN 4.6 | emotional autonomy, no romance minigame or affinity bars.

NPC knowledge/feelings never auto-follow from attention, beauty, skill or gifts.
Relationship states remain qualitatively described and evidence-backed.
"""
from __future__ import annotations
import copy

class SocialError(ValueError):pass
FEELINGS={'unknown','indifferent','curious','respectful','warm','friendly','affectionate',
          'attracted','in_love','disappointed','envious','wary','resentful','antagonistic',
          'grieving','conflicted','detached'}
EXPRESSION={'open','reserved','guarded','private','undetermined'}
RELATION_TYPES={'unformed','acquaintance','professional','friendship','family','rivalry',
                'romantic_interest','romantic_partnership','estranged','mixed'}

def seed_social_sheet(npc:dict)->dict:
    """Start from known source facts without inventing romantic interest or aversion."""
    for k in ('id','name','goals','worries','voice','evidence','location_id'):
        if k not in npc:raise SocialError('NPC lacks '+k)
    return {'id':npc['id'],'name':npc['name'], 'location_context':npc['location_id'],
        'life_outside_elion':{'goals':copy.deepcopy(npc['goals']), 'concerns':copy.deepcopy(npc['worries']),
                             'open_obligations':[], 'other_relationships':[]},
        'voice_baseline':npc['voice'],'personal_boundaries':[],
        'relationship_to_elion':{'type':'unformed','feelings':['unknown'], 'expression':'undetermined',
                                 'what_npc_knows':[], 'what_elion_knows':[], 'interaction_history':[]},
        'private_motives':[], 'source':copy.deepcopy(npc['evidence']),
        'status':'DERIVED_BASELINE_NOT_NEW_CANON','no_affinity_score':True}

def propose_emotional_response(sheet:dict,*, event_id:str, event_source:str, noticed_via:str,
                               known_context:str, independent_motive:str,
                               outward_response:str, inward_hypothesis:str|None=None)->dict:
    if not all(isinstance(x,str) and x.strip() for x in (event_id,event_source,noticed_via,known_context,independent_motive,outward_response)):
        raise SocialError('reaction needs event, source, perception, and motive')
    if noticed_via not in ('direct','told_by_named_person','institutional_record','visible_consequence'):
        raise SocialError('untraceable exposure')
    return {'npc_id':sheet['id'],'event_id':event_id,'event_source':event_source,
        'noticing':noticed_via,'npc_knowledge':known_context,'npc_motive':independent_motive,
        'external_behavior_candidate':outward_response,'possible_inner_state':inward_hypothesis,
        'inner_state_not_established_as_fact':True,'status':'PROPOSED_BEHAVIOR_NOT_NARRATED',
        'npc_may_refuse_disagree_ignore_or_initiate':True,'player_decides_only_elion':True}

def record_social_change(sheet:dict,*, event_id:str, event_source:str, observed_behavior:str,
                         emotion:str, relation_type:str, rationale:str, npc_author_decision:bool,
                         public_to_elion:bool, by_elion_action:bool=False, player_authorized:bool=False)->dict:
    """Creates a staged social change only after a scene-supported fact/choice.

    'in love' is not guaranteed by player action, status, gifts or skill.
    """
    if emotion not in FEELINGS or relation_type not in RELATION_TYPES:
        raise SocialError('unknown qualitative relationship type')
    if not all(isinstance(s,str) and s.strip() for s in (event_id,event_source,observed_behavior,rationale)):
        raise SocialError('empty relationship evidence')
    if not npc_author_decision:raise SocialError('NPC needs independent decision/credible behavior')
    if by_elion_action and not player_authorized:raise SocialError('Elion cannot be assigned new action')
    if emotion in ('attracted','in_love') and 'appearance_only' in rationale:
        raise SocialError('no romance just because of beauty')
    result=copy.deepcopy(sheet)
    state=result['relationship_to_elion']
    state['type']=relation_type
    state['feelings']=[emotion]
    state['expression']='open' if public_to_elion else 'private'
    entry={'event_id':event_id,'source':event_source,'behavior':observed_behavior,
           'rationale':rationale,'emotion':emotion,'relation_type':relation_type,
           'known_to_elion':public_to_elion,'classification':'DRAFT_UNTIL_COMMIT'}
    state['interaction_history'].append(entry)
    result['status']='STAGED_SOCIAL_DELTA_NOT_CANON'
    return result

def public_social_view(sheet:dict)->dict:
    """Elion can know observable behavior, not hidden feelings by default."""
    state=sheet['relationship_to_elion']
    public=[{'event_id':e['event_id'],'behavior':e['behavior'],'source':e['source']}
            for e in state.get('interaction_history',[]) if e.get('known_to_elion')]
    return {'id':sheet['id'],'name':sheet['name'],'observable_encounters':public,
            'relationship_label':state['type'] if state.get('expression')=='open' else 'not_necessarily_known',
            'no_private_motive_leak':True}

def audit_social_diversity(sheets:list[dict],*, observed_scene_reactions:list[dict])->dict:
    types=[r.get('tone') for r in observed_scene_reactions if r.get('tone')]
    # This is a soft editorial signal. Never force someone to be hostile to satisfy a quota.
    repetition=(len(types)>=4 and len(set(types))==1)
    return {'distinct_people':len({x['id'] for x in sheets}),
       'observed_tones':sorted(set(types)),'repeated_uniform_tone':repetition,
       'editorial_suggestion':'Vary based on established personality and independent interests; NEVER force jealousy, romance or refusal' if repetition else 'No forced reaction',
       'mandatory_social_drama':False}
