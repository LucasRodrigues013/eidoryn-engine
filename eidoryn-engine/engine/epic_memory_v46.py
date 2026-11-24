"""EIDORYN 4.6 | read-only campaign layering, evidence and spoiler boundaries.

This module never interprets an unsaved draft as a committed chapter.
It refuses missing/contradictory sources rather than reconstructing fiction.
"""
from __future__ import annotations
import copy
import hashlib
import json
from pathlib import Path
from typing import Any
from world_director_v45 import validate_registry, check_registry_against_checkpoint

ROOT = Path(__file__).resolve().parents[1]
BASE_REGISTRY = ROOT / 'data/v45/world_registry.json'
CHECKPOINT = Path(__file__).resolve().parents[2] / 'checkpoints/09_CHECKPOINT_CANONICO.json'
HEAD = Path(__file__).resolve().parents[2] / 'checkpoints/HEAD.json'
INDEX = Path(__file__).resolve().parents[2] / 'docs/05_INDICE_RASCUNHOS_V4_5.json'
CAP004 = ROOT / 'campaign/drafts/CAP004_DIA4_CONTINUIDADE_V4_5.json'
PROSE004 = ROOT / 'campaign/drafts/CAP004_DIA4_SESSAO_V4_5_RASCUNHO.md'

class ContinuityError(ValueError): pass

def digest(data:bytes)->str:return hashlib.sha256(data).hexdigest()
def read_json(path:Path)->dict:return json.loads(path.read_text(encoding='utf-8'))

def validate_layered_sources(*, registry:dict, head:dict, checkpoint:dict, index:dict, cap004:dict, cap004_bytes:bytes)->dict:
    validate_registry(registry)
    check_registry_against_checkpoint(registry, checkpoint)
    if head.get('revision') != checkpoint.get('revision') or head.get('checkpoint_sha256') != checkpoint.get('checkpoint_sha256'):
        raise ContinuityError('HEAD/checkpoint mismatch')
    if index.get('canon_revision') != checkpoint['revision'] or index.get('checkpoint_sha256') != checkpoint['checkpoint_sha256']:
        raise ContinuityError('draft index refers to a different canon')
    if cap004.get('base_canon_revision') != checkpoint['revision'] or cap004.get('base_checkpoint_logical_sha256') != checkpoint['checkpoint_sha256']:
        raise ContinuityError('session was written against another checkpoint')
    drafts=index.get('drafts',[])
    if [x.get('id') for x in drafts] != ['cap002','cap003','cap004']:
        raise ContinuityError('missing, duplicated or misordered draft chain')
    if any(x.get('status') != 'DRAFT_NON_CANON' for x in drafts):
        raise ContinuityError('draft classification corrupted')
    if cap004.get('status')!='DRAFT_NON_CANON' or cap004.get('chapter',{}).get('id') != 'cap004':
        raise ContinuityError('chapter 4 not a draft')
    got=digest(cap004_bytes)
    if got != cap004['chapter']['prose_sha256'] or got != drafts[-1]['sha256']:
        raise ContinuityError('cap004 prose checksum mismatch')
    if head.get('last_committed_chapter') != 'cap001':
        raise ContinuityError('v4.6 package baseline is specifically revision 001/cap001')
    if cap004.get('last_scene',{}).get('next_scene_not_started') is not True:
        raise ContinuityError('last scene must be explicitly not continued')
    return {'status':'VERIFIED_READ_ONLY','canonical_revision':checkpoint['revision'],
        'last_committed_chapter':'cap001','draft_chain':[x['id'] for x in drafts],
        'last_narrated_chapter':'cap004','last_narrated_day':20,'last_narrated_time':'20:47',
        'next_day_not_started':True,'cap004_prose_sha256':got, 'wiki_mutated':False}

def load_campaign()->dict:
    reg=read_json(BASE_REGISTRY); head=read_json(HEAD); checkpoint=read_json(CHECKPOINT)
    index=read_json(INDEX); c=read_json(CAP004); b=PROSE004.read_bytes()
    verified=validate_layered_sources(registry=reg,head=head,checkpoint=checkpoint,index=index,cap004=c,cap004_bytes=b)
    # Strictly check ALL supplied narrative drafts, not just the latest one.
    for row in index['drafts']:
        candidate=ROOT / 'campaign/drafts' / row['file_name']
        if not candidate.is_file():
            raise ContinuityError('missing source chapter '+row['file_name'])
        if digest(candidate.read_bytes()) != row['sha256']:
            raise ContinuityError('chapter bytes differ from index: '+row['id'])
    verified['all_draft_hashes_verified']=True
    return {'registry':reg,'head':head,'checkpoint':checkpoint,'index':index,'cap004':c,'integrity':verified}

def layered_view(campaign:dict,*, include_drafts:bool=True)->dict:
    """Compute only the supported difference between saved canon and lived draft.
    The base registry remains unchanged. NPC feelings are not guessed.
    """
    reg=campaign['registry']; cap=campaign['cap004']; continuity=campaign['integrity']
    people={n['name']:copy.deepcopy(n) for n in reg['npcs']}
    if include_drafts:
        for record in cap.get('characters',[]):
            name=record.get('name'); evidence=record.get('notable_change')
            if name in people and evidence:
                people[name]['latest_draft_encounter']={'description':evidence,
                    'source':'CAP004_DIA4_CONTINUIDADE_V4_5.json', 'classification':'draft'}
    events=(copy.deepcopy(cap.get('events',[])) if include_drafts else [])
    for e in events:
        if e.get('canonical') is not False or e.get('evidence_class')!='draft':
            raise ContinuityError('draft event misrepresented as canonical')
    last_position=(copy.deepcopy(cap['last_scene']) if include_drafts else copy.deepcopy(reg['canon_last_position']))
    return {'schema':'eidoryn/layered-adventure-view/4.6','source_revision':continuity['canonical_revision'],
        'confirmed_chapters':['cap001'],'draft_chapters':(continuity['draft_chain'] if include_drafts else []),
        'current':last_position, 'npc_profiles':people,'events_in_draft':events,
        'observer_state':copy.deepcopy(cap.get('observer',{})) if include_drafts else copy.deepcopy(reg['observer']),
        'open_threads':copy.deepcopy(cap.get('open_threads',[])) if include_drafts else [],
        'facts_classified':True,'state_not_committed':True,'write_to_drive':False}

def knowledge_boundary(*, claim:str, source_class:str, known_to_elion:bool, visibility:str='public')->dict:
    if source_class not in ('canon','draft','lore','rumor','proposal'):
        raise ContinuityError('unknown source class')
    if visibility not in ('public','director_only','known_to_elion'):
        raise ContinuityError('unknown visibility')
    return {'claim':claim,'classification':source_class,
        'usable_in_elion_pov':bool(known_to_elion and visibility!='director_only' and source_class!='proposal'),
        'cannot_be_promoted_to_canon':source_class!='canon'}
