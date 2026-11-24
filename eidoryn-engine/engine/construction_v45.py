"""Non-numeric, player-led construction/worldbuilding project planning."""
from __future__ import annotations
import copy
from world_director_v45 import content_hash

class ConstructionRuleError(ValueError): pass
PHASES=('intention','study','negotiation','design','construction','in_use','maintenance')
CONSIDERATIONS=('land_rights','water','food','health_and_sanitation','crafts_and_knowledge','people_and_consent','governance','access_routes','environment','upkeep')

def propose_project(*, project_id: str, title: str, place_id: str, actor_intent: str,
                    player_authorized: bool, source: str, stakeholders: list[str],
                    considerations: dict[str,str] | None=None) -> dict:
    if not (project_id and title and place_id and actor_intent and source):
        raise ConstructionRuleError('project identity, intent and source required')
    if not player_authorized:
        raise ConstructionRuleError('director may suggest works but cannot launch Elion project on own')
    if not isinstance(stakeholders,list):raise ConstructionRuleError('stakeholders must be list')
    considerations=considerations or {}
    if any(k not in CONSIDERATIONS for k in considerations):raise ConstructionRuleError('unknown consideration')
    result={'id':project_id,'title':title,'place_id':place_id,'initiated_by_player':True,
     'intent':actor_intent,'phase':'intention','source':source,'stakeholders':list(stakeholders),
     'considerations':copy.deepcopy(considerations),'milestones':[],
     'material_power':'CREATION may physically create matter without invented mana cost',
     'status':'STAGED_PROJECT_NOT_CANON','wiki_changed':False}
    result['hash']=content_hash({k:v for k,v in result.items() if k!='hash'})
    return result

def stage_milestone(project: dict, *, phase: str, description: str, evidence_source: str,
                    player_approved: bool, npc_consents: list[str] | None=None) -> dict:
    if phase not in PHASES:raise ConstructionRuleError('unsupported phase')
    if PHASES.index(phase)<PHASES.index(project['phase']):raise ConstructionRuleError('cannot rewind construction phase')
    if PHASES.index(phase)>PHASES.index(project['phase'])+1:raise ConstructionRuleError('cannot skip verification phases')
    if not description.strip() or not evidence_source.strip():raise ConstructionRuleError('milestone needs evidence')
    if not player_approved:raise ConstructionRuleError('player must authorize their project actions')
    if phase in ('construction','in_use') and not project.get('stakeholders'):
        raise ConstructionRuleError('cannot erase people from construction')
    x=copy.deepcopy(project)
    x['phase']=phase
    x['milestones'].append({'phase':phase,'description':description,'source':evidence_source,
                           'player_approved':True,'npc_consents':npc_consents or [],'not_auto_canon':True})
    x['hash']=content_hash({k:v for k,v in x.items() if k!='hash'})
    return x
