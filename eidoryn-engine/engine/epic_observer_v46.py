"""EIDORYN 4.6 | epic narrative opportunities, not chore quests or XP.

The Observador maintains offers; Elion owns acceptance; NPCs own themselves.
"""
from __future__ import annotations
import copy
from observer_v45 import offer_mission,edit_mission,system_brief,ObserverError

class EpicObserverError(ValueError):pass

def validate_adventure_hook(hook:dict)->None:
    required=('id','title','genre_purpose','source','evidence_class','trigger','agency','epic_horizon')
    missing=[k for k in required if not hook.get(k)]
    if missing:raise EpicObserverError('unanchored hook: '+','.join(missing))
    if hook['evidence_class'] not in ('canon','draft','lore','proposal'):
        raise EpicObserverError('unsupported provenance')
    if hook['agency']!='OPEN_PLAYER_CHOICE':raise EpicObserverError('cannot compel Elion')
    if hook.get('forced') or any(k in hook for k in ('xp','level','mana_cost')):
        raise EpicObserverError('no XP, magic toll or forced quest')
    if hook.get('genre_purpose') not in ('wonder','expedition','discovery','alliance','transformation','conflict_of_values','mystery','creation','rescue_if_grounded'):
        raise EpicObserverError('generic productivity errand is not an epic hook')

def prepare_hooks(*, known_threads:list[dict], player_intent:str,
                  explicit_system_request:bool=False, max_visible:int=2)->dict:
    out=[]
    for h in known_threads:
        validate_adventure_hook(h)
        # An available hook is optional even if it matches the player's interests.
        out.append(copy.deepcopy(h))
    out.sort(key=lambda h:h['id'])
    return {'candidate_hooks':out,'visible_now':out[:max_visible] if explicit_system_request else [],
      'status':'NO_AUTOMATIC_OFFER','player_intent':player_intent,
      'no_random_quest':True,'narrator_must_choose_contextual_moment':True}

def mission_from_hook(hook:dict,*,offered_at:str)->dict:
    validate_adventure_hook(hook)
    return {'id':hook['id'],'title':hook['title'],'kind':'main_thread',
      'offered_by':'Observador do Limiar','trigger':hook['trigger'],
      'goal':hook['epic_horizon'],'consequences':['efeitos sociais/materiais dependem de ações e testemunhas'],
      'status':'available','source':hook['source'],'evidence_class':hook['evidence_class'],
      'offered_at':offered_at,'player_free_to_ignore':True,'forced':False}

def stage_system_offer(ledger:dict,hook:dict,*,offered_at:str)->dict:
    return offer_mission(ledger,mission_from_hook(hook,offered_at=offered_at))

def observer_show(ledger:dict,*,player_asked:bool,relevant_ids:set[str]|None=None)->dict:
    return system_brief(ledger,player_asked=player_asked,newly_relevant_ids=relevant_ids)

def propose_mission_revision(ledger:dict,mission_id:str,*,updated_goal:str,source:str,reason:str)->dict:
    if not updated_goal.strip() or not source.strip() or not reason.strip():
        raise EpicObserverError('an adjustment requires grounds')
    result=copy.deepcopy(ledger)
    m=result.get('missions',{}).get(mission_id)
    if not m:raise EpicObserverError('unknown mission')
    if m['status'] in ('declined','resolved','expired_causally'):
        raise EpicObserverError('cannot rewrite refused/resolved mission')
    previous=m['goal'];m['goal']=updated_goal
    m.setdefault('history',[]).append({'from_goal':previous,'to_goal':updated_goal,
       'reason':reason,'source':source,'edit_type':'OBSERVER_PROPOSAL_NOT_CANON'})
    return result
