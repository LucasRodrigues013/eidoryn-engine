"""EIDORYN Observador do Limiar: explicit, no-XP mission ledger with audit trail.

Only records mission offers/status edits as staged deltas. Does not write story,
force decisions, confer powers, narrate scenes or claim cloud persistence.
"""
from __future__ import annotations
import copy
from typing import Any
from experience_v44 import verify_mission, ExperienceRuleError
from world_director_v45 import content_hash

STATES = {'available','accepted','deferred','declined','resolved','expired_causally'}
TRANSITIONS = {
    'available':{'accepted','deferred','declined','expired_causally'},
    'accepted':{'deferred','resolved','declined','expired_causally'},
    'deferred':{'accepted','declined','expired_causally'},
    'declined':set(), 'resolved':set(), 'expired_causally':set(),
}

class ObserverError(ValueError): pass

def validate_offer(mission: dict) -> None:
    try:verify_mission(mission)
    except ExperienceRuleError as exc: raise ObserverError(str(exc)) from exc
    for k in ('source','evidence_class','offered_at','player_free_to_ignore'):
        if k not in mission:raise ObserverError('mission missing '+k)
    if mission['evidence_class'] not in ('canon','draft','lore','rumor','proposal'):
        raise ObserverError('unclassified offer')
    if not mission['source']:raise ObserverError('offer lacks source')
    if mission['player_free_to_ignore'] is not True:raise ObserverError('offer is compulsory')
    if any(mission.get(k) not in (None,False,[],{}) for k in ('xp','reward_xp','level_required','mana_cost','forced')):
        raise ObserverError('XP, forced choices or fabricated cost forbidden')

def offer_mission(ledger: dict, mission: dict) -> dict:
    """Staged, immutable return. Only an explicit scene/commit can make offer canon."""
    validate_offer(mission)
    result=copy.deepcopy(ledger)
    if mission['id'] in result.get('missions',{}):raise ObserverError('mission ID already exists')
    m=copy.deepcopy(mission)
    m['history']=[{'from':None,'to':m['status'],'reason':'proposed by observer','source':m['source']}]
    m['canonical']=False
    result.setdefault('missions',{})[m['id']]=m
    result['ledger_sha256']=content_hash(result['missions'])
    return result

def edit_mission(ledger: dict, mission_id: str, next_state: str, *, reason: str,
                 evidence_source: str, by_player: bool=False, player_approved: bool=False) -> dict:
    """The Observador may edit his offers, not the player's choices or history.

    'accepted' and 'declined' require explicit player choice. 'resolved'
    requires evidence that the goal happened in the narrated world.
    """
    if not reason.strip() or not evidence_source.strip():raise ObserverError('transition requires evidence and reason')
    result=copy.deepcopy(ledger)
    if mission_id not in result.get('missions',{}):raise ObserverError('unknown offer')
    m=result['missions'][mission_id]
    current=m['status']
    if next_state not in STATES or next_state not in TRANSITIONS[current]:
        raise ObserverError(f'illegal mission transition {current} -> {next_state}')
    if next_state in ('accepted','declined') and not (by_player and player_approved):
        raise ObserverError('only the player accepts or declines')
    if next_state == 'resolved' and evidence_source == 'observer_internal':
        raise ObserverError('observer cannot declare resolution without narrative evidence')
    m['status']=next_state
    m['history'].append({'from':current,'to':next_state,'reason':reason,'source':evidence_source,
                         'by_player':bool(by_player),'player_approved':bool(player_approved)})
    result['ledger_sha256']=content_hash(result['missions'])
    return result

def system_brief(ledger: dict, *, player_asked: bool, newly_relevant_ids: set[str] | None=None) -> dict:
    """Explain only the few relevant invitations. Never spam a list of quests."""
    relevant = newly_relevant_ids or set()
    cards=[]
    for id,m in sorted(ledger.get('missions',{}).items()):
        if m['status'] not in ('available','accepted','deferred'):continue
        if not (player_asked or id in relevant):continue
        cards.append({'id':id,'title':m['title'],'status':m['status'],'goal':m['goal'],
                      'source':m['source'],'optional':True})
    return {'entity':'Observador do Limiar','show':bool(cards),'offers':cards[:2],
            'voice':'ironia ácida original, proteção limitada, conhecimento parcial',
            'no_unearned_miracle':True,'no_xp':True,'not_a_player_command':True}
