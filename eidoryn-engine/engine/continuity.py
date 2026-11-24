"""EIDORYN v3 | deterministic, scoped context for a literary scene.

Never present director-only knowledge to the reader. No calls to remote servers.
Catalog facts are static; campaign events are dynamic and take precedence.
"""
from __future__ import annotations
import json,re
from pathlib import Path
from chronicle import db_session,get,calendar_display,ROOT,compact,RuleError

EXTENSION=ROOT/'data/world_extension_v3.json'
EXTENSION_V4=ROOT/'data/v4/world_extension_v4.json'
PACK=ROOT/'data/worldpack_v2.json'
STOP={'de','da','dos','das','do','em','e','a','o','um','uma','por','com','no','na','que','para','o','a','os','as'}

def tokens(s):
    return set(x for x in re.findall(r'[\wÀ-ÿ]{3,}',s.casefold()) if x not in STOP)

def redacted(v):
    if isinstance(v,dict):
        return {k:redacted(a) for k,a in v.items() if k not in ('secret','hidden','gm_only','private_agenda','private_motivation','director') and not k.startswith(('gm_','director_'))}
    if isinstance(v,list):return [redacted(x) for x in v]
    return v

def load_lore():
    return json.loads(EXTENSION.read_text(encoding='utf-8'))

def find_lore(query='',limit=12):
    if not 1<=limit<=30:raise RuleError('limit 1..30')
    w=load_lore();addon=json.loads(EXTENSION_V4.read_text(encoding='utf-8'));words=tokens(query)
    hits=[]
    collections=['additional_entities','polities','cultures','fauna','magic_disciplines','mysteries']
    for category in collections:
        for rec in w[category]:
            public=redacted(rec)
            name=public.get('name',public.get('id',''))
            blob=compact(public).casefold()
            score=sum((4 if word in str(name).casefold() else 1) for word in words if word in blob)
            # Empty query chooses introductory entries, not entire universe.
            if words and not score:continue
            if not words: score=1 if category in ('polities','additional_entities') else 0
            if score: hits.append((score,category,public))
    # Director envelopes are never loaded into the reader path.
    for rec in addon['entities']:
        if rec.get('visibility')!='public':continue
        safe=redacted(rec);blob=compact(safe).casefold()
        score=sum((4 if t in rec['name'].casefold() else 1) for t in words if t in blob)
        if not words and rec['kind']=='location': score=1
        if score:hits.append((score,'v4_'+rec['kind'],safe))
    return [{'category':k,'record':r,'score':v} for v,k,r in sorted(hits,key=lambda x:(-x[0],str(x[2].get('name',x[2].get('id')))))[:limit]]

def scene_bundle(db,request='',viewer='player',limit_entities=12):
    if viewer not in ('player','director'):raise RuleError('view inválida')
    with db_session(db) as c:
        status={k:get(c,k) for k in ('edition','status','revision','day','minute','last_hash')}
        status['calendar']=calendar_display(int(status['day']),int(status['minute']))
        current_loc='loc_passagem'
        if status['status']=='ACTIVE':
            row=c.execute('SELECT value FROM state WHERE entity=? AND key=?',('pc_main','location')).fetchone()
            if row:current_loc=json.loads(row['value'])
        loc=c.execute('SELECT id,name,base FROM entities WHERE id=?',(current_loc,)).fetchone()
        region=json.loads(loc['base']).get('region_id') if loc else 'reg_valemir'
        terms=tokens(request)
        selection=[]
        for e in c.execute('SELECT id,kind,name,base FROM entities'):
            base=json.loads(e['base'])
            safe=redacted(base) if viewer=='player' else base
            state={x['key']:json.loads(x['value']) for x in c.execute('SELECT key,value FROM state WHERE entity=?',(e['id'],))}
            score=0
            if e['id']==current_loc:score+=30
            if e['id']==region:score+=18
            if safe.get('region_id')==region:score+=4
            if e['kind']=='npc' and state.get('location')==current_loc:score+=10
            search_text=f"{e['name']} {compact(safe)}".casefold()
            score+=sum(3 if tok in e['name'].casefold() else 1 for tok in terms if tok in search_text)
            if e['kind']=='npc' and viewer=='player':
                state={'location':state.get('location')} if state.get('location')==current_loc else {}
            if e['kind']=='faction' and viewer=='player':state={}
            if score:selection.append((score,{'id':e['id'],'name':e['name'],'kind':e['kind'],'lore':safe,'state':state}))
        selection.sort(key=lambda pair:(-pair[0],pair[1]['id']))
        knowledge=[]
        for r in c.execute('SELECT * FROM knowledge ORDER BY claim_id'):
            if viewer=='director' or r['visibility']=='public' or (r['visibility']=='player' and r['knower']=='pc_main'):
                knowledge.append(dict(r))
        last_turns=[]
        for r in c.execute('SELECT id,revision,day,minute,location,text FROM turns ORDER BY revision DESC LIMIT 4'):
            last_turns.append({'turn_id':r['id'],'revision':r['revision'],'date':calendar_display(r['day'],r['minute'])['human'],
                        'location_id':r['location'],'text':r['text'][-3500:]})
        # Older story memory: deterministic text matching, always sourced from stored turns.
        old=[]
        if terms:
            for r in c.execute('SELECT id,revision,text,day,minute FROM turns ORDER BY revision DESC LIMIT 80 OFFSET 4'):
                score=sum(1 for t in terms if t in r['text'].casefold())
                if score:old.append((score,{'turn_id':r['id'],'revision':r['revision'],'date':calendar_display(r['day'],r['minute'])['human'],'excerpt':r['text'][-750:]}))
        old.sort(key=lambda x:-x[0])
        clocks=[]
        for r in c.execute('SELECT * FROM clocks ORDER BY id'):
            if viewer=='director' or r['visibility']!='gm_only':clocks.append(dict(r))
        return {'world_id':'EIDORYN','canon_version':'4.0.0','status':status,'location_id':current_loc,
                'region_id':region,'focused_entities':[v for _,v in selection[:limit_entities]],
                'world_lore_hits':find_lore(request+' '+(loc['name'] if loc else ''),limit=9),
                'player_knowledge':knowledge[-20:],'recent_scenes':list(reversed(last_turns)),
                'older_memories':[x[1] for x in old[:5]],'public_clocks':clocks[:8],
                'source':'SQLite ledger + public world_extension_v3/v4; director envelopes excluded; no cloud access implied'}
