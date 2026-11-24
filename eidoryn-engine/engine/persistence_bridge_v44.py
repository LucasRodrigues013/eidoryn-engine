#!/usr/bin/env python3
"""EIDORYN free-chat checkpoint candidate builder and validator, local-only.

This module DOES NOT access ChatGPT, the Google Drive API, the user's Library, or a
remote database. Chapters are proposals until uploaded+read back and HEAD updated.
"""
from __future__ import annotations
import argparse, copy, hashlib, json, pathlib

CANONICAL=lambda obj:json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8')
SHA=lambda b:hashlib.sha256(b).hexdigest()
POWERS={'METEOR','TIME STOP','DRAGON LORD','CREATION','INFINITE TREASURY'}
MONTHS=['Brotar','Céu-Claro','Florália','Solmaior','Marés-Altas','Dourafogo','Vindima','Cobre','Ventosul','Névoas','Noite-Longa','Geada']

class CanonGateError(ValueError):pass

def verify_base(cp:dict)->None:
    old=cp.get('checkpoint_sha256')
    payload={k:v for k,v in cp.items() if k!='checkpoint_sha256'}
    if old != SHA(CANONICAL(payload)):raise CanonGateError('checkpoint hash invalid')
    s=cp.get('state',{})
    for k in ('status','revision','event_count','last_event_hash'):
        if cp.get(k)!=s.get(k):raise CanonGateError('checkpoint/state mismatch: '+k)
    if s['status']=='PRE_GAME' and (s['revision']!=0 or s['event_count']!=0):
        raise CanonGateError('PRE_GAME unexpectedly contains committed events')

def date_key(ref:dict)->tuple[int,int,int,int]:
    if 'month' not in ref or ref['month'] not in MONTHS: raise CanonGateError('noncanonical month')
    hr,minu=map(int,ref['time'].split(':'))
    if not (1<=int(ref['day'])<=30 and 0<=hr<=23 and 0<=minu<=59):raise CanonGateError('invalid timestamp')
    return (int(ref['year']),MONTHS.index(ref['month']),int(ref['day']),hr*60+minu)

def validate_close_packet(cp:dict,packet:dict)->None:
    verify_base(cp)
    req=('chapter_id','title','base_revision','player_confirmed_closure','confirmation_source','scene_markdown','chronicle_entry','events','location','time')
    for k in req:
        if k not in packet:raise CanonGateError('missing chapter-close field: '+k)
    if packet['base_revision']!=cp['revision']:raise CanonGateError('revision conflict: stale chapter')
    if packet['chapter_id'] in cp.get('committed_chapters',[]):raise CanonGateError('chapter already committed')
    if not packet['player_confirmed_closure'] or not packet['confirmation_source']:
        raise CanonGateError('no explicit closure from reader/source')
    if len(packet['scene_markdown'].strip())<60 or len(packet['chronicle_entry'].strip())<20:
        raise CanonGateError('full scene and chronicle entry required')
    if not isinstance(packet['events'],list) or not packet['events']:
        raise CanonGateError('at least one sourced event required')
    ids=set()
    for ev in packet['events']:
        if not ev.get('id') or ev['id'] in ids or not ev.get('source'):
            raise CanonGateError('events need unique id and source')
        ids.add(ev['id'])
        if ev.get('fact_class') not in ('observed','confirmed_choice','corroborated_report'):
            raise CanonGateError('rumors, secrets and proposals are not confirmed events')
        if ev.get('power_nerf') or any(k in ev for k in ('xp','level')):
            raise CanonGateError('XP, levels, and fabricated nerfs are forbidden')
    hero=packet.get('protagonist')
    saved_skill=cp['state']['protagonist']['selected_skill']
    if cp['status']=='PRE_GAME':
        if not packet.get('player_confirmed_creation') or not isinstance(hero,dict):
            raise CanonGateError('first chapter needs explicit character/skill/start confirmation')
        if hero.get('selected_skill') not in POWERS or not hero.get('name'):
            raise CanonGateError('confirmed hero name and inaugural skill required')
    elif hero and saved_skill!=hero.get('selected_skill',saved_skill):
        raise CanonGateError('cannot change inaugural power silently')
    if packet.get('world_start_timestamp'):
        date_key(packet['world_start_timestamp'])
    if not packet['location'].strip() or not packet['time'].strip():
        raise CanonGateError('place and time label are required')
    if any(k in packet.get('state_patch',{}) for k in ('revision','status','protagonist','player_consent','saved_chapters','event_count','last_event_hash')):
        raise CanonGateError('reserved state fields cannot be overwritten via patch')
    forbidden=('xp','experience_points','player_level','combat_level')
    def scan_keys(x):
        if isinstance(x,dict):
            if any(k.lower() in forbidden for k in x.keys()):raise CanonGateError('XP schema is forbidden')
            for v in x.values():scan_keys(v)
        elif isinstance(x,list):
            for v in x:scan_keys(v)
    scan_keys(packet.get('state_patch',{}))

def build_candidate(cp:dict, packet:dict)->dict:
    validate_close_packet(cp,packet)
    new=copy.deepcopy(cp)
    new_rev=cp['revision']+1
    state=new['state']
    if cp['status']=='PRE_GAME':
        state['protagonist'].update(packet['protagonist'])
        state['player_consent']={'world_start':True,'skill_selection_confirmed':True}
        state['opening_reference']['scene_started']=True
        state['status']='ACTIVE'
    for k,v in packet.get('state_patch',{}).items():
        if k not in ('inventory','player_relationships','discovered_locations','player_knowledge','consequences','active_campaign_arcs','current_position'):
            raise CanonGateError('unapproved state field: '+k)
        state[k]=v
    state['revision']=new_rev
    state['saved_chapters']=int(state['saved_chapters'])+1
    state['event_count']=int(state['event_count'])+len(packet['events'])
    last=cp['last_event_hash'] or 'GENESIS'
    for ev in packet['events']:
        last=SHA(CANONICAL({'previous_hash':last,'revision':new_rev,'event':ev}))
    state['last_event_hash']=last
    state['last_canon_chapter']=packet['chapter_id']
    state['save_protocol_version']='4.4.0'
    state['current_scene']={'location':packet['location'],'time_label':packet['time'],'chapter':packet['chapter_id']}
    new.update(revision=new_rev,status='ACTIVE',event_count=state['event_count'],last_event_hash=last,
               last_chapter_id=packet['chapter_id'])
    new['committed_chapters'].append(packet['chapter_id'])
    new['chronicle_markdown']=cp['chronicle_markdown'].rstrip()+'\n\n'+packet['chronicle_entry'].strip()+'\n'
    new['commit_status']='LOCAL_CANDIDATE_NOT_DRIVE_COMMITTED'
    new['checkpoint_sha256']=SHA(CANONICAL({k:v for k,v in new.items() if k!='checkpoint_sha256'}))
    return new

def write_candidate(cp:dict,packet:dict,dest:pathlib.Path)->dict:
    new=build_candidate(cp,packet)
    dest.mkdir(parents=True,exist_ok=True)
    docs={
      '09_CHECKPOINT_CANONICO.json':json.dumps(new,ensure_ascii=False,indent=2)+'\n',
      '03_ESTADO_DA_HISTORIA.json':json.dumps(new['state'],ensure_ascii=False,indent=2)+'\n',
      '04_CRONICA_DE_EVENTOS.md':new['chronicle_markdown'],
      f"capitulo_{packet['chapter_id']}.md":packet['scene_markdown'],
      f"eventos_{packet['chapter_id']}.json":json.dumps(packet['events'],ensure_ascii=False,indent=2)+'\n',
      f'checkpoint_rev{new["revision"]:03d}.json':json.dumps(new,ensure_ascii=False,indent=2)+'\n',
    }
    for filename,data in docs.items():(dest/filename).write_text(data,encoding='utf8')
    receipt={'schema':'eidoryn/staged-receipt/1.0','base_revision':cp['revision'],
      'candidate_revision':new['revision'],'chapter_id':packet['chapter_id'],
      'status':'STAGED_ONLY_NOT_COMMITTED_TO_CLOUD','file_sha256':{k:SHA(v.encode()) for k,v in docs.items()},
      'checkpoint_sha256':new['checkpoint_sha256'],
      'publish_order':['immutable chapter','revision backup','state mirror','chronicle mirror','current checkpoint','HEAD.json LAST'],
      'required_confirmation':'upload+readback all then update HEAD last; verify HEAD readback; optionally mirror Library',
      'warning':'not a multi-file ACID transaction; never claim saved before Drive HEAD verification'}
    (dest/'RECIBO_PREPARADO.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return receipt


def write_session_snapshot(cp:dict, session:dict, dest:pathlib.Path)->dict:
    """Store a continuation snapshot WITHOUT changing the canonical checkpoint.

    Callers must upload the resulting file(s) to Drive and verify readback.
    """
    verify_base(cp)
    required=('session_id','chapter_id','source_chat_reference','narrated_text',
              'last_location','last_time_label','player_decisions')
    for key in required:
        if key not in session or not session[key]:
            raise CanonGateError('session field missing: '+key)
    if session.get('base_revision')!=cp['revision']:
        raise CanonGateError('session base revision conflicts with canonical HEAD')
    if len(session['narrated_text'].strip())<40:
        raise CanonGateError('session text too short to preserve narrative continuity')
    if not isinstance(session['player_decisions'],list):
        raise CanonGateError('player_decisions must be list')
    payload={'schema':'eidoryn/chat-session-snapshot/1.0','source_chat_reference':session['source_chat_reference'],
       'session_id':session['session_id'],'chapter_id':session['chapter_id'],
       'base_revision':cp['revision'],'status':'DRAFT_NON_CANON',
       'last_location':session['last_location'],'last_time_label':session['last_time_label'],
       'player_decisions':session['player_decisions'],
       'narrated_text':session['narrated_text'],
       'unresolved_threads':session.get('unresolved_threads',[]),
       'npc_updates_proposed':session.get('npc_updates_proposed',[]),
       'offscreen_events_proposed':session.get('offscreen_events_proposed',[]),
       'progressed_checkpoint':False,'wiki_changed':False}
    payload['session_sha256']=SHA(CANONICAL(payload))
    dest.mkdir(parents=True,exist_ok=True)
    p=dest/f"sessao_{session['session_id']}.json"
    if p.exists():
        old=json.loads(p.read_text('utf8'))
        if old.get('session_sha256')!=payload['session_sha256']:
            raise CanonGateError('same session_id has conflicting content')
    p.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return {'status':'STAGED_DRAFT_NOT_UPLOADED','file':str(p),'bytes_sha256':SHA(p.read_bytes()),
       'session_sha256':payload['session_sha256'],'canonical_revision_unchanged':cp['revision'],
       'requires':'Drive upload and readback; no HEAD revision update'}

def main()->None:
    p=argparse.ArgumentParser()
    p.add_argument('operation',choices=['verify','stage','stage-session'])
    p.add_argument('--checkpoint',required=True)
    p.add_argument('--packet')
    p.add_argument('--out')
    a=p.parse_args()
    cp=json.loads(pathlib.Path(a.checkpoint).read_text('utf8'))
    verify_base(cp)
    if a.operation in ('stage','stage-session'):
        if not a.packet or not a.out:p.error('--packet and --out required')
        packet=json.loads(pathlib.Path(a.packet).read_text('utf8'))
        receipt=(write_candidate(cp,packet,pathlib.Path(a.out)) if a.operation=='stage'
                 else write_session_snapshot(cp,packet,pathlib.Path(a.out)))
        print(json.dumps(receipt,ensure_ascii=False,indent=2))
    else:print('OK checkpoint',cp['revision'],cp['status'],cp['checkpoint_sha256'])
if __name__=='__main__':main()
