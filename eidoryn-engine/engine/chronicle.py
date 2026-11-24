#!/usr/bin/env python3
"""Eidoryn Engine v2 — deterministic, offline, auditable turn ledger.
NO LLM CALLS and NO remote connectivity. Python stdlib >= 3.10.
Canonical truth = genesis seed + committed events, not generated prose.
"""
from __future__ import annotations
import argparse, hashlib, json, sqlite3, uuid
from datetime import datetime, timezone
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / 'data' / 'world_seed_v2.json'
PACK = ROOT / 'data' / 'worldpack_v3.json'
EXTENSION = ROOT / 'data' / 'world_extension_v3.json'
EXTENSION_V4 = ROOT / 'data' / 'v4' / 'world_extension_v4.json'
GENESIS='0'*64
KINDS={'start_campaign','move','set_state','relationship','inventory','knowledge','clock','world_advance','new_entity','chronicle','promise'}
MUTABLE={'location','health','condition','status','role','reputation','occupation','mood','goal','home','schedule','known_aliases','risk','wealth_band','equipment','progress'}

class RuleError(ValueError): pass

def compact(obj): return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def hash_obj(obj): return hashlib.sha256(compact(obj).encode()).hexdigest()
def connect(db):
    c=sqlite3.connect(str(db)); c.row_factory=sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON'); c.execute('PRAGMA busy_timeout=5000')
    return c

@contextmanager
def db_session(db):
    c=connect(db)
    try:
        with c:
            yield c
    finally:
        c.close()

def schema(c):
    c.executescript('''
    CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS entities(id TEXT PRIMARY KEY,kind TEXT NOT NULL,name TEXT NOT NULL,base TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS state(entity TEXT NOT NULL,key TEXT NOT NULL,value TEXT NOT NULL,PRIMARY KEY(entity,key),FOREIGN KEY(entity) REFERENCES entities(id));
    CREATE TABLE IF NOT EXISTS relations(a TEXT NOT NULL,b TEXT NOT NULL,trust INTEGER NOT NULL DEFAULT 0,respect INTEGER NOT NULL DEFAULT 0,affection INTEGER NOT NULL DEFAULT 0,fear INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(a,b));
    CREATE TABLE IF NOT EXISTS inventory(owner TEXT NOT NULL,item TEXT NOT NULL,amount INTEGER NOT NULL CHECK(amount>=0),PRIMARY KEY(owner,item),FOREIGN KEY(owner) REFERENCES entities(id));
    CREATE TABLE IF NOT EXISTS knowledge(knower TEXT NOT NULL,claim_id TEXT NOT NULL,claim TEXT NOT NULL,status TEXT NOT NULL,source TEXT NOT NULL,visibility TEXT NOT NULL,PRIMARY KEY(knower,claim_id));
    CREATE TABLE IF NOT EXISTS clocks(id TEXT PRIMARY KEY,name TEXT NOT NULL,owner TEXT NOT NULL,progress INTEGER NOT NULL DEFAULT 0,total INTEGER NOT NULL CHECK(total>0),rate INTEGER NOT NULL DEFAULT 0,visibility TEXT NOT NULL,completed INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS promises(id TEXT PRIMARY KEY,debtor TEXT NOT NULL,creditor TEXT NOT NULL,description TEXT NOT NULL,status TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS turns(id TEXT PRIMARY KEY,revision INTEGER NOT NULL UNIQUE,day INTEGER NOT NULL,minute INTEGER NOT NULL,location TEXT NOT NULL,text TEXT NOT NULL,payload_digest TEXT NOT NULL,created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY AUTOINCREMENT,id TEXT UNIQUE NOT NULL,turn_id TEXT NOT NULL,kind TEXT NOT NULL,payload TEXT NOT NULL,prev_hash TEXT NOT NULL,digest TEXT NOT NULL,FOREIGN KEY(turn_id) REFERENCES turns(id));
    CREATE INDEX IF NOT EXISTS events_turn ON events(turn_id);
    ''')

def get(c,k,default=None):
    r=c.execute('SELECT value FROM meta WHERE key=?',(k,)).fetchone()
    return r['value'] if r else default

def put(c,k,v): c.execute('INSERT INTO meta(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(k,str(v)))
def entity(c,i): return c.execute('SELECT id,kind FROM entities WHERE id=?',(i,)).fetchone()
def need_entity(c,i):
    if not isinstance(i,str) or not entity(c,i): raise RuleError('Entidade inexistente: '+repr(i))

def start_db(db):
    db=Path(db);db.parent.mkdir(parents=True,exist_ok=True)
    if db.exists() and db.stat().st_size>0:
        raise RuleError('Banco já existe: não sobrescrever uma campanha ou seed.')
    data=json.loads(SEED.read_text(encoding='utf-8'))
    pack=json.loads(PACK.read_text(encoding='utf-8'))
    with db_session(db) as c:
        schema(c)
        for e in data['entities']:
            c.execute('INSERT INTO entities VALUES(?,?,?,?)',(e['id'],e['kind'],e['name'],compact(e.get('lore',{}))))
            for k,v in e.get('state',{}).items():
                c.execute('INSERT INTO state VALUES(?,?,?)',(e['id'],k,compact(v)))
        for a,b,rel in data['relationships']:
            a,b=sorted((a,b))
            c.execute('INSERT INTO relations VALUES(?,?,?,?,?,?)',(a,b,int(rel),0,0,0))
        for e in pack['additional_entities']:
            c.execute('INSERT INTO entities VALUES(?,?,?,?)',(e['id'],e['kind'],e['name'],compact(e['lore'])))
            for k,v in e.get('state',{}).items(): c.execute('INSERT INTO state VALUES(?,?,?)',(e['id'],k,compact(v)))
        extension=json.loads(EXTENSION.read_text(encoding='utf-8'))
        for e in extension['additional_entities']:
            c.execute('INSERT INTO entities VALUES(?,?,?,?)',(e['id'],e['kind'],e['name'],compact(e.get('lore',{}))))
            for k,v in e.get('state',{}).items():c.execute('INSERT INTO state VALUES(?,?,?)',(e['id'],k,compact(v)))
        # Extension v4 is append-only. Earlier canonical IDs are never replaced.
        addon=json.loads(EXTENSION_V4.read_text(encoding='utf-8'))
        for e in addon['entities']:
            c.execute('INSERT INTO entities VALUES(?,?,?,?)',(e['id'],e['kind'],e['name'],compact(e['lore'])))
        for x in pack['clocks']:
            c.execute('INSERT INTO clocks VALUES(?,?,?,?,?,?,?,?)',(x['id'],x['name'],x['owner'],0,x['total'],x['rate'],x['visibility'],0))
        for x in extension['additional_clocks']:
            c.execute('INSERT INTO clocks VALUES(?,?,?,?,?,?,?,?)',(x['id'],x['name'],x['owner'],0,x['total'],0,x['visibility'],0))
        for v in {'project':'EIDORYN','edition':'4.0.0','status':'PRE_GAME','revision':'0','day':'16','minute':'440','last_hash':GENESIS,'seed_hash':hash_obj(data),'pack_hash':hash_obj(pack)}.items(): put(c,*v)
    return info(db)

def info(db):
    with db_session(db) as c:
        return {'edition':get(c,'edition'),'status':get(c,'status'),'revision':int(get(c,'revision')),'day':int(get(c,'day')),'minute':int(get(c,'minute')),'calendar':calendar_display(int(get(c,'day')),int(get(c,'minute'))),'entities':c.execute('SELECT COUNT(*) n FROM entities').fetchone()['n'],'turns':c.execute('SELECT COUNT(*) n FROM turns').fetchone()['n'],'events':c.execute('SELECT COUNT(*) n FROM events').fetchone()['n'],'hash':get(c,'last_hash')}

def check(c,event,day,minute):
    if not isinstance(event,dict) or event.get('kind') not in KINDS: raise RuleError('Tipo de evento inválido')
    p=event.get('payload'); kind=event['kind']
    if not isinstance(p,dict): raise RuleError('Payload deve ser objeto')
    if kind=='start_campaign':
        if get(c,'status')!='PRE_GAME':raise RuleError('Campanha já iniciada')
        if day < 16: raise RuleError('Cena inicial anterior à data do mundo')
        if not p.get('name') or p.get('skill_id') not in {'skill_matter','skill_gap','skill_sky','skill_bond','skill_vault'}:raise RuleError('Nome ou poder inicial inválido')
        profile=p.get('profile',{})
        if not isinstance(profile,dict) or any(k not in {'appearance','personality','values','backstory','pronouns','language_choice'} for k in profile):raise RuleError('Perfil opcional inválido')
        if len(compact(profile))>3000 or any(not isinstance(v,str) or len(v)>500 for v in profile.values()):raise RuleError('Perfil fora dos limites')
        need_entity(c,p.get('location_id'))
        if not entity(c,p['location_id'])['kind']=='location':raise RuleError('Início requer local específico')
    elif kind in ('move','set_state','inventory','knowledge','relationship','promise'):
        if get(c,'status')=='PRE_GAME':raise RuleError('Inicie campanha antes de gravar movimentações')
        if kind=='move':
            need_entity(c,p.get('entity_id'));need_entity(c,p.get('to'))
            if entity(c,p['to'])['kind'] not in ('location','region'):raise RuleError('Destino inválido')
            if not p.get('means') or not isinstance(p.get('duration_minutes'),int) or p['duration_minutes']<0:raise RuleError('Mover exige meio e tempo')
        elif kind=='set_state':
            need_entity(c,p.get('entity_id'))
            if p.get('key') not in MUTABLE or 'value' not in p:raise RuleError('Chave não mutável')
        elif kind=='inventory':
            need_entity(c,p.get('owner'))
            if not isinstance(p.get('item'),str) or not p['item'] or not isinstance(p.get('delta'),int) or isinstance(p['delta'],bool):raise RuleError('Item/delta inválido')
            old=c.execute('SELECT amount FROM inventory WHERE owner=? AND item=?',(p['owner'],p['item'])).fetchone()
            if (old['amount'] if old else 0)+p['delta']<0:raise RuleError('Inventário negativo')
        elif kind=='relationship':
            need_entity(c,p.get('a'));need_entity(c,p.get('b'))
            if p['a']==p['b'] or p.get('axis') not in ('trust','respect','affection','fear') or not isinstance(p.get('delta'),int) or isinstance(p['delta'],bool) or abs(p['delta'])>20 or not p.get('reason'):
                raise RuleError('Relação inválida')
        elif kind=='knowledge':
            need_entity(c,p.get('knower'))
            if p.get('status') not in ('observed','reported','believed','refuted') or p.get('visibility') not in ('public','player','gm_only') or not p.get('claim_id') or not p.get('claim') or not p.get('source'):
                raise RuleError('Conhecimento precisa fonte, status, visibilidade')
        elif kind=='promise':
            need_entity(c,p.get('debtor')); need_entity(c,p.get('creditor'))
            if not p.get('id') or not p.get('description') or p.get('status') not in ('open','fulfilled','broken','withdrawn'):raise RuleError('Promessa inválida')
    elif kind=='clock':
        r=c.execute('SELECT * FROM clocks WHERE id=?',(p.get('id'),)).fetchone()
        if r is None or not isinstance(p.get('delta'),int) or p['delta']<0 or p['delta']>r['total']:
            raise RuleError('Relógio inexistente ou avanço inválido')
    elif kind=='world_advance':
        if get(c,'status')!='ACTIVE': raise RuleError('Sem avanço do mundo antes da escolha inaugural')
        if not isinstance(p.get('days'),int) or isinstance(p['days'],bool) or p['days']<1 or p['days']>30:
            raise RuleError('Avanço diário entre 1 e 30 dias por lote')
    elif kind=='new_entity':
        e=p.get('entity')
        if not isinstance(e,dict) or e.get('kind') not in ('npc','item','location','organization','quest') or not e.get('id') or not e.get('name') or entity(c,e['id']):
            raise RuleError('Nova entidade inválida ou já existe')
    elif kind=='chronicle':
        if not p.get('summary') or not p.get('title'):raise RuleError('Crônica exige título e resumo')

def apply(c,kind,p):
    if kind=='start_campaign':
        c.execute('INSERT INTO entities VALUES(?,?,?,?)',('pc_main','player',p['name'],compact({'origin':'Terra','chosen_skill':p['skill_id'],'profile':p.get('profile',{})})))
        c.execute('INSERT INTO state VALUES(?,?,?)',('pc_main','location',compact(p['location_id'])))
        put(c,'status','ACTIVE')
    elif kind in ('move','set_state'):
        e=p['entity_id'];k='location' if kind=='move' else p['key'];v=p['to'] if kind=='move' else p['value']
        c.execute('INSERT INTO state VALUES(?,?,?) ON CONFLICT(entity,key) DO UPDATE SET value=excluded.value',(e,k,compact(v)))
    elif kind=='inventory':
        c.execute('INSERT INTO inventory VALUES(?,?,?) ON CONFLICT(owner,item) DO UPDATE SET amount=amount+excluded.amount',(p['owner'],p['item'],p['delta']))
    elif kind=='relationship':
        a,b=sorted((p['a'],p['b']));ax=p['axis']
        c.execute('INSERT OR IGNORE INTO relations(a,b) VALUES(?,?)',(a,b))
        old=c.execute(f'SELECT {ax} v FROM relations WHERE a=? AND b=?',(a,b)).fetchone()['v']
        c.execute(f'UPDATE relations SET {ax}=? WHERE a=? AND b=?',(max(-100,min(100,old+p['delta'])),a,b))
    elif kind=='knowledge':
        c.execute('INSERT INTO knowledge VALUES(?,?,?,?,?,?) ON CONFLICT(knower,claim_id) DO UPDATE SET claim=excluded.claim,status=excluded.status,source=excluded.source,visibility=excluded.visibility',
                  (p['knower'],p['claim_id'],p['claim'],p['status'],p['source'],p['visibility']))
    elif kind=='clock':
        c.execute('UPDATE clocks SET progress=min(total,progress+?),completed=CASE WHEN progress+?>=total THEN 1 ELSE completed END WHERE id=?',(p['delta'],p['delta'],p['id']))
    elif kind=='world_advance':
        for clock in c.execute('SELECT * FROM clocks WHERE completed=0 AND rate>0'):
            delta=clock['rate']*p['days']
            c.execute('UPDATE clocks SET progress=min(total,progress+?),completed=CASE WHEN progress+?>=total THEN 1 ELSE completed END WHERE id=?',(delta,delta,clock['id']))
    elif kind=='new_entity':
        e=p['entity'];c.execute('INSERT INTO entities VALUES(?,?,?,?)',(e['id'],e['kind'],e['name'],compact(e.get('lore',{}))))
    elif kind=='promise':
        c.execute('INSERT INTO promises VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET status=excluded.status',
                  (p['id'],p['debtor'],p['creditor'],p['description'],p['status']))

def submit(db,payload):
    if not isinstance(payload,dict):raise RuleError('Turno inválido')
    tid=payload.get('turn_id');rev=payload.get('expected_revision');evs=payload.get('events')
    if not tid or not isinstance(tid,str):raise RuleError('turn_id obrigatório')
    if not isinstance(rev,int) or isinstance(rev,bool):raise RuleError('expected_revision inteiro obrigatório')
    if not isinstance(evs,list) or not evs:raise RuleError('events[] obrigatório')
    if not isinstance(payload.get('scene'),dict):raise RuleError('scene obrigatório')
    scene=payload['scene'];day=scene.get('day');minute=scene.get('minute');location=scene.get('location_id');text=scene.get('text')
    if not isinstance(day,int) or isinstance(day,bool) or not isinstance(minute,int) or not (0<=minute<1440) or not isinstance(location,str) or not isinstance(text,str):
        raise RuleError('Scene: day/minute/location_id/text inválidos')
    if len(text)>300000:raise RuleError('Cena excessivamente longa')
    digest=hash_obj(payload)
    c=connect(db)
    try:
        c.execute('BEGIN IMMEDIATE')
        old=c.execute('SELECT payload_digest,revision FROM turns WHERE id=?',(tid,)).fetchone()
        if old:
            if old['payload_digest']!=digest:raise RuleError('turn_id reutilizado com conteúdo diferente')
            c.rollback();return {'idempotent':True,'revision':old['revision'],'turn_id':tid}
        current=int(get(c,'revision'))
        if rev!=current:raise RuleError('Conflito: esperado '+str(rev)+'; atual '+str(current))
        if day<int(get(c,'day')) or (day==int(get(c,'day')) and minute<int(get(c,'minute'))):raise RuleError('Não voltar no calendário sem branch/retcon')
        need_entity(c,location)
        if entity(c,location)['kind']!='location':raise RuleError('Cena exige local de categoria location')
        if get(c,'status')=='PRE_GAME' and not any(e.get('kind')=='start_campaign' for e in evs):raise RuleError('Campanha PRE_GAME: falta start_campaign')
        if get(c,'status')=='PRE_GAME' and evs[0]['kind']!='start_campaign':raise RuleError('Primeiro evento deve iniciar a campanha')
        elapsed_days=day-int(get(c,'day'))
        advances=[e for e in evs if e.get('kind')=='world_advance']
        if elapsed_days>0 and not advances:raise RuleError('Mudança de dia exige world_advance correspondente')
        if advances and (len(advances)!=1 or advances[0].get('payload',{}).get('days')!=elapsed_days):raise RuleError('world_advance deve corresponder aos dias reais transcorridos')
        # Validate geography against the SAME locked transaction used for the commit.
        from travel import validate_travel
        validate_travel(c,evs,scene)
        c.execute('INSERT INTO turns VALUES(?,?,?,?,?,?,?,?)',(tid,current+1,day,minute,location,text,digest,datetime.now(timezone.utc).isoformat()))
        prev=get(c,'last_hash')
        for i,e in enumerate(evs):
            check(c,e,day,minute)
            eventid=e.get('event_id') or f'{tid}:{i:03d}'
            if not isinstance(eventid,str) or not eventid:raise RuleError('event_id inválido')
            stable={'id':eventid,'turn_id':tid,'kind':e['kind'],'payload':e['payload'],'day':day,'minute':minute}
            h=hash_obj({'prev':prev,'event':stable})
            c.execute('INSERT INTO events(id,turn_id,kind,payload,prev_hash,digest) VALUES(?,?,?,?,?,?)',(eventid,tid,e['kind'],compact(e['payload']),prev,h))
            apply(c,e['kind'],e['payload']);prev=h
        if get(c,'status')=='ACTIVE' and scene.get('viewpoint','player')=='player':
            where=c.execute('SELECT value FROM state WHERE entity=? AND key=?',('pc_main','location')).fetchone()
            if where is None or json.loads(where['value'])!=location:
                raise RuleError('Local da cena diverge da posição confirmada do protagonista')
        if get(c,'status')=='ACTIVE':
            current_location=c.execute("SELECT value FROM state WHERE entity='pc_main' AND key='location'").fetchone()
            if not current_location or json.loads(current_location['value'])!=location:
                raise RuleError('Cena e localização real do protagonista não coincidem; registre um evento move')
        put(c,'revision',current+1);put(c,'day',day);put(c,'minute',minute);put(c,'last_hash',prev)
        c.commit()
        return {'idempotent':False,'revision':current+1,'turn_id':tid,'events':len(evs),'hash':prev}
    except Exception:
        c.rollback();raise
    finally:c.close()

def snapshot(c):
    tables=['entities','state','relations','inventory','knowledge','clocks','promises','turns','events']
    return {t:[dict(r) for r in c.execute(f'SELECT * FROM {t} ORDER BY 1')] for t in tables}

def export(db):
    with db_session(db) as c:
        return {'meta':{r['key']:r['value'] for r in c.execute('SELECT * FROM meta')},'data':snapshot(c)}

def verify(db):
    with db_session(db) as c:
        rows=c.execute('SELECT * FROM events ORDER BY seq').fetchall()
        prev=GENESIS
        for r in rows:
            t=c.execute('SELECT day,minute FROM turns WHERE id=?',(r['turn_id'],)).fetchone()
            event={'id':r['id'],'turn_id':r['turn_id'],'kind':r['kind'],'payload':json.loads(r['payload']),'day':t['day'],'minute':t['minute']}
            h=hash_obj({'prev':prev,'event':event})
            if r['prev_hash']!=prev or r['digest']!=h:raise RuleError('Ledger adulterado em seq '+str(r['seq']))
            prev=h
        if prev!=get(c,'last_hash'):raise RuleError('Hash terminal divergente')
        if c.execute('SELECT count(*) n FROM turns').fetchone()['n']!=int(get(c,'revision')):raise RuleError('Revisão divergente')
        return {'hash_chain_ok':True,'turns_ok':True,'events':len(rows),'projection_replay_verified':False,'hash':prev}

def replay_verify(db):
    """Replay full events into in-memory clone; compare projections. No writes to main DB."""
    raw=json.loads(SEED.read_text(encoding='utf-8'));pack=json.loads(PACK.read_text(encoding='utf-8'))
    c=connect(db);m=sqlite3.connect(':memory:');m.row_factory=sqlite3.Row;schema(m)
    with m:
        for e in raw['entities']:
            m.execute('INSERT INTO entities VALUES(?,?,?,?)',(e['id'],e['kind'],e['name'],compact(e.get('lore',{}))))
            for k,v in e.get('state',{}).items():m.execute('INSERT INTO state VALUES(?,?,?)',(e['id'],k,compact(v)))
        for a,b,r in raw['relationships']:
            a,b=sorted((a,b));m.execute('INSERT INTO relations VALUES(?,?,?,?,?,?)',(a,b,int(r),0,0,0))
        for e in pack['additional_entities']:
            m.execute('INSERT INTO entities VALUES(?,?,?,?)',(e['id'],e['kind'],e['name'],compact(e['lore'])))
            for k,v in e.get('state',{}).items():m.execute('INSERT INTO state VALUES(?,?,?)',(e['id'],k,compact(v)))
        extension=json.loads(EXTENSION.read_text(encoding='utf-8'))
        for e in extension['additional_entities']:
            m.execute('INSERT INTO entities VALUES(?,?,?,?)',(e['id'],e['kind'],e['name'],compact(e.get('lore',{}))))
            for k,v in e.get('state',{}).items():m.execute('INSERT INTO state VALUES(?,?,?)',(e['id'],k,compact(v)))
        # Extension v4 is append-only. Earlier canonical IDs are never replaced.
        addon=json.loads(EXTENSION_V4.read_text(encoding='utf-8'))
        for e in addon['entities']:
            m.execute('INSERT INTO entities VALUES(?,?,?,?)',(e['id'],e['kind'],e['name'],compact(e['lore'])))
        for x in pack['clocks']:
            m.execute('INSERT INTO clocks VALUES(?,?,?,?,?,?,?,?)',(x['id'],x['name'],x['owner'],0,x['total'],x['rate'],x['visibility'],0))
        for x in extension['additional_clocks']:
            m.execute('INSERT INTO clocks VALUES(?,?,?,?,?,?,?,?)',(x['id'],x['name'],x['owner'],0,x['total'],0,x['visibility'],0))
        for r in c.execute('SELECT * FROM events ORDER BY seq'):
            apply(m,r['kind'],json.loads(r['payload']))
        for t in ('entities','state','relations','inventory','knowledge','clocks','promises'):
            source=[tuple(row) for row in c.execute(f'SELECT * FROM {t} ORDER BY 1')]
            replay=[tuple(row) for row in m.execute(f'SELECT * FROM {t} ORDER BY 1')]
            if source!=replay:raise RuleError('Projeção difere do replay: '+t)
    c.close();m.close();result=verify(db);result['projection_replay_verified']=True;return result

def calendar_display(day,minute):
    """Calendário civil exato: 12 meses de 30 dias + 5 Dias do Véu.
    Dia absoluto 0 = 1 Brotar, ano 843. Dia absoluto 16 = 17 Brotar.
    """
    if not isinstance(day,int) or not isinstance(minute,int) or day<0 or not 0<=minute<1440:
        raise RuleError('Data fora dos limites')
    c=json.loads(PACK.read_text(encoding='utf-8'))['calendar']
    year=843+day//365
    slot=day%365
    wd=c['weekday_names'][day%7]
    hh,mm=divmod(minute,60)
    if slot>=360:
        return {'year':year,'month':None,'month_number':None,'day':slot-359,'season':'Interstício','weekday':wd,'hour':f'{hh:02d}:{mm:02d}','human':f'{slot-359}º Dia do Véu, ano {year} da Concordância — {wd}, {hh:02d}:{mm:02d}'}
    mi=slot//30
    dd=slot%30+1
    season=['Primavera','Verão','Outono','Inverno'][mi//3]
    return {'year':year,'month':c['months'][mi],'month_number':mi+1,'day':dd,'season':season,'weekday':wd,'hour':f'{hh:02d}:{mm:02d}','human':f'{dd} de {c["months"][mi]}, ano {year} da Concordância — {wd}, {hh:02d}:{mm:02d} ({season})'}

def audit_pack():
    raw=json.loads(SEED.read_text(encoding='utf-8'));pack=json.loads(PACK.read_text(encoding='utf-8'))
    extension=json.loads(EXTENSION.read_text(encoding='utf-8'))
    addon=json.loads(EXTENSION_V4.read_text(encoding='utf-8'))
    entries=raw['entities']+pack['additional_entities']+extension['additional_entities']+addon['entities']
    ids=[e['id'] for e in entries]
    if len(ids)!=len(set(ids)): raise RuleError('IDs duplicados no universo')
    idset=set(ids)
    for e in entries:
        region=e['lore'].get('region_id')
        if region and region not in idset: raise RuleError('Região inexistente: '+region)
        for key in ('location','home'):
            at=e.get('state',{}).get(key)
            if at and at not in idset: raise RuleError('Local inexistente em '+e['id']+': '+at)
    for sk in pack['skills']:
        if sk['id'] not in idset:raise RuleError('Poder inicial sem entidade '+sk['id'])
    assert len(pack['skills'])==5
    for ck in pack['clocks']+extension['additional_clocks']:
        if ck['owner'] not in idset:raise RuleError('Relógio de facção desconhecida '+ck['id'])
    if pack['opening']['start_location'] not in idset: raise RuleError('Local inicial ausente')
    assert calendar_display(16,440)['human'].startswith('17 de Brotar')
    assert calendar_display(359,0)['month']=='Geada'
    assert calendar_display(360,0)['month'] is None
    assert calendar_display(365,0)['year']==844
    return {'ok':True,'edition':'4.0.0','public_catalog_additions':addon['counts'],'entities':len(entries),'skills':5,'clocks':len(pack['clocks'])+len(extension['additional_clocks']),'opening':calendar_display(16,440)['human'],'world_status':'PRE_GAME'}

def scene_context(db,query='',viewer='player'):
    """Player view excludes hidden truths and private agendas; director view requires trusted caller.
    Offline CLI does not authenticate director; never expose this endpoint publicly without auth/RLS.
    """
    if viewer not in ('player','director'): raise RuleError('viewer inválido')
    with db_session(db) as c:
        status={k:get(c,k) for k in ('edition','status','revision','day','minute','last_hash')}
        status['calendar']=calendar_display(int(status['day']),int(status['minute']))
        player_location=None
        if get(c,'status')=='ACTIVE':
            x=c.execute('SELECT value FROM state WHERE entity=? AND key=?',('pc_main','location')).fetchone()
            if x:player_location=json.loads(x['value'])
        ents=[]
        for e in c.execute('SELECT * FROM entities'):
            base=json.loads(e['base'])
            def scrub(value):
                if isinstance(value,dict):
                    return {k:scrub(v) for k,v in value.items() if not k.startswith(('gm_','director_')) and k not in ('secret','hidden','gm_only','private_agenda','private_motivation')}
                if isinstance(value,list):return [scrub(v) for v in value]
                return value
            public_base=scrub(base)
            search_base=base if viewer=='director' else public_base
            blob=(e['id']+' '+e['name']+' '+json.dumps(search_base,ensure_ascii=False)).casefold()
            if query and not any(q in blob for q in query.casefold().split()): continue
            state={r['key']:json.loads(r['value']) for r in c.execute('SELECT key,value FROM state WHERE entity=?',(e['id'],))}
            if viewer=='player':
                base=public_base
                if e['kind']=='npc':
                    # Only public personhood, not their hidden goal/private mood/agenda.
                    state={'location':state.get('location')} if state.get('location')==player_location else {}
                if e['kind']=='faction':state={}
            info={'id':e['id'],'name':e['name'],'kind':e['kind'],'lore':base,'state':state}
            ents.append(info)
        known=[]
        for r in c.execute('SELECT * FROM knowledge'):
            if viewer=='player' and (r['visibility']!='public' and not (r['visibility']=='player' and r['knower']=='pc_main')):continue
            known.append(dict(r))
        clocks=[dict(r) for r in c.execute('SELECT * FROM clocks WHERE visibility!=? ORDER BY id',('gm_only',))] if viewer=='player' else [dict(r) for r in c.execute('SELECT * FROM clocks ORDER BY id')]
        recent=[{'turn_id':r['id'],'day':r['day'],'minute':r['minute'],'calendar':calendar_display(r['day'],r['minute'])['human'],'scene':r['text'][:1200]} for r in c.execute('SELECT * FROM turns ORDER BY revision DESC LIMIT 3')]
        # Entity retrieval ranks current place and direct name match instead of returning only the first 24 seed entries.
        tokens=query.casefold().split() if query else []
        def rank(item):
            name=item['name'].casefold(); place=item['id']==player_location
            exact=bool(tokens) and all(t in name for t in tokens)
            matched=bool(tokens) and any(t in name for t in tokens)
            return (0 if place else 1, 0 if exact else (1 if matched else 2), 0 if item['kind']=='location' else 1, item['name'])
        ents.sort(key=rank)
        return {'status':status,'entities':ents[:24],'knowledge':known[:30],'clocks':clocks,'last_scenes':recent,'notice':'Contexto local recuperado; sem conexão remota nem sincronização automática.'}

def main():
    pa=argparse.ArgumentParser(description='EIDORYN ENGINE v3 — standalone local')
    pa.add_argument('action',choices=['init','status','commit','verify','context','export','audit','calendar'])
    pa.add_argument('source',nargs='?',help='Arquivo de turno JSON ou texto de consulta')
    pa.add_argument('--db',default=str(ROOT/'eidoryn_live.sqlite3'))
    pa.add_argument('--viewer',choices=['player','director'],default='player')
    args=pa.parse_args()
    try:
        if args.action=='init':out=start_db(args.db)
        elif args.action=='status':out=info(args.db)
        elif args.action=='commit':out=submit(args.db,json.loads(Path(args.source).read_text(encoding='utf-8')))
        elif args.action=='verify':out=replay_verify(args.db)
        elif args.action=='context':out=scene_context(args.db,args.source or '',args.viewer)
        elif args.action=='audit':out=audit_pack()
        elif args.action=='calendar':
            with connect(args.db) as c:out=calendar_display(int(get(c,'day')),int(get(c,'minute')))
        elif args.action=='export':out=export(args.db)
        print(json.dumps(out,ensure_ascii=False,indent=2))
    except (RuleError,sqlite3.Error,ValueError,FileNotFoundError) as ex:pa.error(str(ex))

if __name__=='__main__':main()
