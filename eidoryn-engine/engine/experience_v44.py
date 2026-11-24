"""EIDORYN v4.4 - world-first experience policies (not a live/hosted backend).

Pure deterministic checks; narration and Drive persistence happen only on explicit
user request. It never creates events behind the player's back.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any

POLICY_VERSION = '4.4.0-editorial'
ALLOWED_POWER_NAMES = {'METEOR', 'TIME STOP', 'DRAGON LORD', 'CREATION', 'INFINITE TREASURY'}
MANDATORY_MISSION_FIELDS = {'id', 'title', 'kind', 'offered_by', 'trigger', 'goal', 'consequences', 'status'}
MISSION_KINDS = {'main_thread', 'local_opportunity', 'warning', 'discovery', 'construction', 'social'}
MISSION_STATES = {'available', 'accepted', 'declined', 'deferred', 'resolved', 'expired_causally'}
RUMOR_STATES = {'verified_fact', 'observed_event', 'reported_rumor', 'editorial_proposal'}

class ExperienceRuleError(ValueError):
    pass

def verify_proposal(event: dict[str,Any]) -> None:
    """Reject lore leaks, off-screen miracles and fabricated pressure for drama."""
    if event.get('evidence_status') not in RUMOR_STATES:
        raise ExperienceRuleError('event must say whether it is fact, observed, rumor, or proposal')
    if not event.get('source'):
        raise ExperienceRuleError('every event needs provenance')
    if event.get('confirmed') and event['evidence_status'] == 'editorial_proposal':
        raise ExperienceRuleError('a proposal cannot be committed as fact')
    if event.get('threat_intensity') == 'high':
        if not (event.get('causal_anchor') or event.get('player_sought_risk')):
            raise ExperienceRuleError("high danger requires causality or deliberate pursuit")
    if event.get('power_nerf') is True:
        raise ExperienceRuleError('OP power cannot be nerfed to create drama')
    if event.get('xp') is not None or event.get('level') is not None:
        raise ExperienceRuleError('Eidoryn has no XP or level counters')

def verify_mission(mission: dict[str,Any]) -> None:
    missing = MANDATORY_MISSION_FIELDS - mission.keys()
    if missing:
        raise ExperienceRuleError('mission missing fields: ' + ', '.join(sorted(missing)))
    if mission['kind'] not in MISSION_KINDS or mission['status'] not in MISSION_STATES:
        raise ExperienceRuleError('invalid type or status')
    if mission.get('xp') is not None or mission.get('level_required') is not None:
        raise ExperienceRuleError('missions cannot grant XP or level gates')
    if mission.get('forced') is True or mission.get('punishment_for_declining') is True:
        raise ExperienceRuleError('System cannot force missions or punish declining')
    if not mission.get('trigger') or not mission.get('goal'):
        raise ExperienceRuleError('missions need causal anchors and meaningful purpose')
    if not isinstance(mission.get('consequences'), list):
        raise ExperienceRuleError('consequences must be a list')

def build_scene_header(*, chapter:int, title:str, continent:str, region:str,
                       polity:str, settlement:str, place:str, day:int, month:str,
                       year:int, season:str, time_label:str, hero:str='Elion',
                       power:str='CREATION', exposure:str='poder ainda reservado') -> str:
    if power not in ALLOWED_POWER_NAMES: raise ExperienceRuleError('unknown inaugural power')
    if not (1 <= day <= 30): raise ExperienceRuleError('outside normal month; veil days require explicit format')
    if not all((title,continent,region,polity,settlement,place,month,season,time_label,hero)):
        raise ExperienceRuleError('scene HUD lacks known geographical/calendar data')
    return (f'### EIDORYN — Capítulo {chapter} · {title}\n'
            f'{continent} › {region} › {polity} › {settlement} · {place}\n'
            f'{day} de {month} de {year} · {season} · {time_label}\n'
            f'{hero} · {power} · {exposure}')

def system_message(kind: str, body: str, *, player_knew:bool=False,
                   uncertain:bool=False) -> dict[str,Any]:
    if kind not in ('guidance','warning','invitation','dry_humor','world_news','main_thread'):
        raise ExperienceRuleError('unknown System interaction')
    if not body.strip(): raise ExperienceRuleError('empty message')
    return {'entity':'Observador do Limiar','type':kind,'text':body,
            'knowledge_basis':'player' if player_knew else 'observed_partial',
            'uncertain':uncertain,'xp':None,'mandatory':False,
            'story_record':'PROPOSAL_ONLY_UNTIL_NARRATED_AND_COMMITTED'}

def world_heartbeat(elapsed_minutes: int, known_schedules: list[dict], *,
                    observed_sources: set[str] | None=None) -> list[dict]:
    """Returns candidates for independent lives; no state mutation, no auto-canon.

    Schedules require ``id, offset_minutes, actor, action, source``. Only
    previously authored causal anchors can produce candidates.
    """
    if elapsed_minutes < 0: raise ExperienceRuleError('time cannot go backward')
    observed_sources = observed_sources or set()
    proposed=[]
    for event in known_schedules:
        if event.get('offset_minutes', 10**10) > elapsed_minutes: continue
        if not all(event.get(k) for k in ('id','actor','action','source')): continue
        proposed.append({'id':event['id'],'actor':event['actor'],'action':event['action'],
                         'source':event['source'],
                         'visibility':'public' if event['source'] in observed_sources else 'offscreen',
                         'evidence_status':'editorial_proposal','confirmed':False,
                         'causal_anchor':event.get('causal_anchor'),'requires':'editorial adjudication and canonical write'})
    return proposed
