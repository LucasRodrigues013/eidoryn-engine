"""EIDORYN Engine v1.0 — protótipo local sem dependências externas.

Banco SQLite com fatos de origem imutáveis, ledger de eventos verificável e
projeções reconstruíveis. Não é um servidor hospedado nem um conector ChatGPT.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import sqlite3
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / 'data' / 'world_seed.json'
GENESIS_HASH = '0' * 64
KINDS = {'move', 'set_state', 'relationship_shift', 'fact', 'chronicle', 'advance_time', 'new_entity'}
DYNAMIC_KEYS = {'location', 'status', 'intent', 'goal', 'health', 'resources', 'inventory', 'quest', 'reputation', 'notes', 'condition', 'visibility', 'custom'}


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'), sort_keys=True)


def hash_event(prev_hash, event):
    return hashlib.sha256((prev_hash + '|' + canonical(event)).encode('utf-8')).hexdigest()


def db_connect(path):
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    conn.execute('PRAGMA journal_mode=WAL')
    return conn


def initialize(db, seed_path=SEED):
    seed = json.loads(Path(seed_path).read_text(encoding='utf8'))
    conn = db_connect(db)
    try:
        with conn:
            conn.executescript('''
            CREATE TABLE IF NOT EXISTS metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS entities(
                id TEXT PRIMARY KEY, kind TEXT NOT NULL, name TEXT NOT NULL,
                lore TEXT NOT NULL, initial_state TEXT NOT NULL, created_event TEXT);
            CREATE TABLE IF NOT EXISTS state(
                entity_id TEXT NOT NULL REFERENCES entities(id), key TEXT NOT NULL,
                value_json TEXT NOT NULL, last_seq INTEGER NOT NULL,
                PRIMARY KEY(entity_id,key));
            CREATE TABLE IF NOT EXISTS origin_relations(
                a TEXT NOT NULL, b TEXT NOT NULL, affinity INTEGER NOT NULL, PRIMARY KEY(a,b));
            CREATE TABLE IF NOT EXISTS relations(
                a TEXT NOT NULL REFERENCES entities(id), b TEXT NOT NULL REFERENCES entities(id),
                affinity INTEGER NOT NULL CHECK(affinity BETWEEN -100 AND 100),
                last_seq INTEGER NOT NULL, PRIMARY KEY(a,b));
            CREATE TABLE IF NOT EXISTS facts(
                id TEXT PRIMARY KEY, entity_id TEXT NOT NULL REFERENCES entities(id),
                claim TEXT NOT NULL, evidence TEXT NOT NULL,
                visibility TEXT NOT NULL, event_seq INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS events(
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT NOT NULL UNIQUE,
                in_world_day INTEGER NOT NULL, kind TEXT NOT NULL,
                payload_json TEXT NOT NULL, prev_hash TEXT NOT NULL,
                current_hash TEXT NOT NULL, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS proposals(
                proposal_id TEXT PRIMARY KEY, event_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL);
            ''')
            already = conn.execute("SELECT value FROM metadata WHERE key='seed_version'").fetchone()
            if already:
                raise ValueError('Banco já inicializado; não sobrescrever origem. Use outro arquivo.')
            ids = set()
            for e in seed['entities']:
                if e['id'] in ids:
                    raise ValueError('ID duplicado no seed: ' + e['id'])
                ids.add(e['id'])
                conn.execute('INSERT INTO entities(id,kind,name,lore,initial_state,created_event) VALUES(?,?,?,?,?,NULL)',
                             (e['id'],e['kind'],e['name'],canonical(e.get('lore',{})),canonical(e.get('state',{}))))
                for k,v in e.get('state',{}).items():
                    conn.execute('INSERT INTO state VALUES(?,?,?,0)',(e['id'],k,canonical(v)))
            for a,b,v in seed.get('relationships',[]):
                if a not in ids or b not in ids:
                    raise ValueError('Relação de origem aponta a entidade inexistente')
                ordered=sorted([a,b])
                conn.execute('INSERT INTO origin_relations VALUES(?,?,?)',(*ordered,v))
                conn.execute('INSERT INTO relations VALUES(?,?,?,0)',(*ordered,v))
            for k,v in {
                'seed_version':seed['version'], 'seed_hash':hashlib.sha256(Path(seed_path).read_bytes()).hexdigest(),
                'world_name':seed['name'], 'day':'0', 'last_hash':GENESIS_HASH, 'campaign_status':'PRE_GAME',
                'canon_release':'v1.0', 'schema_version':'1'
            }.items():
                conn.execute('INSERT INTO metadata VALUES(?,?)',(k,str(v)))
        return {'entities':len(seed['entities']), 'world':seed['name'], 'db':str(db)}
    finally:
        conn.close()


def meta(conn, key):
    r = conn.execute('SELECT value FROM metadata WHERE key=?',(key,)).fetchone()
    if not r: raise ValueError('Banco não inicializado')
    return r['value']


def entity_exists(conn,id):
    return conn.execute('SELECT 1 FROM entities WHERE id=?',(id,)).fetchone() is not None


def get_state(conn,eid,key,default=None):
    r=conn.execute('SELECT value_json FROM state WHERE entity_id=? AND key=?',(eid,key)).fetchone()
    return json.loads(r[0]) if r else default


def set_state(conn,eid,key,value,seq):
    conn.execute('''INSERT INTO state VALUES(?,?,?,?) ON CONFLICT(entity_id,key)
                    DO UPDATE SET value_json=excluded.value_json,last_seq=excluded.last_seq''',
                 (eid,key,canonical(value),seq))


def validate(conn, event):
    if not isinstance(event,dict) or event.get('kind') not in KINDS:
        raise ValueError('Evento deve ser objeto com kind reconhecido')
    kind=event['kind']; p=event.get('payload')
    if not isinstance(p,dict): raise ValueError('payload deve ser objeto')
    if 'in_world_day' not in event or not isinstance(event['in_world_day'],int) or isinstance(event['in_world_day'],bool):
        raise ValueError('in_world_day inteiro obrigatório')
    if event['in_world_day'] < int(meta(conn,'day')):
        raise ValueError('Dia narrativo anterior ao presente: retcon proibido. Use branch nova ou correção explícita.')
    if kind in ('move','set_state','fact'):
        eid=p.get('entity_id')
        if not eid or not entity_exists(conn,eid): raise ValueError('entity_id não encontrado')
    if kind=='move':
        loc=conn.execute('SELECT kind FROM entities WHERE id=?',(p.get('location_id'),)).fetchone()
        if not loc or loc['kind'] not in ('location','region'):
            raise ValueError('Destino deve ser local/região existente')
    elif kind=='set_state':
        if p.get('key') not in DYNAMIC_KEYS:
            raise ValueError('Tentativa de alterar campo canônico estático; apenas chaves dinâmicas são permitidas')
        if 'value' not in p: raise ValueError('value obrigatório')
    elif kind=='relationship_shift':
        a,b=p.get('a'),p.get('b'); delta=p.get('delta')
        if not entity_exists(conn,a) or not entity_exists(conn,b) or a==b:
            raise ValueError('Relação precisa de duas entidades válidas e distintas')
        if not isinstance(delta,int) or isinstance(delta,bool) or abs(delta)>20:
            raise ValueError('delta de relação deve ser inteiro entre -20 e +20 por evento')
        if not p.get('reason'): raise ValueError('relationship_shift exige razão')
    elif kind=='fact':
        if p.get('evidence') not in ('observed','player_approved'):
            raise ValueError('Fato novo exige evidência observada ou aprovação do jogador')
        if p.get('visibility','public') not in ('public','private','gm_only'):
            raise ValueError('visibilidade inválida')
        if len(p.get('claim','').strip())<8: raise ValueError('Fato demasiadamente curto')
    elif kind=='chronicle':
        if not p.get('title') or not p.get('summary'):
            raise ValueError('Crônica exige título e resumo')
    elif kind=='advance_time':
        if p.get('to_day')!=event['in_world_day'] or p['to_day']<int(meta(conn,'day')):
            raise ValueError('advance_time exige to_day igual ao dia do evento e >= dia atual')
    elif kind=='new_entity':
        e=p.get('entity',{});
        if not isinstance(e,dict) or e.get('kind') not in ('npc','location','quest','item','organization'):
            raise ValueError('Tipos permitidos para descobertas: npc, location, quest, item, organization')
        if not e.get('id') or not e.get('name') or entity_exists(conn,e['id']):
            raise ValueError('Entidade nova requer id/nome e id ainda inexistente')
        if not isinstance(e.get('state',{}),dict): raise ValueError('state deve ser um objeto')
    return True


def apply_event(conn,kind,p,seq,event_id):
    if kind=='move': set_state(conn,p['entity_id'],'location',p['location_id'],seq)
    elif kind=='set_state': set_state(conn,p['entity_id'],p['key'],p['value'],seq)
    elif kind=='relationship_shift':
        a,b=sorted([p['a'],p['b']]); curr=conn.execute('SELECT affinity FROM relations WHERE a=? AND b=?',(a,b)).fetchone()
        affinity=max(-100,min(100,(curr['affinity'] if curr else 0)+p['delta']))
        conn.execute('''INSERT INTO relations VALUES(?,?,?,?) ON CONFLICT(a,b)
                        DO UPDATE SET affinity=excluded.affinity,last_seq=excluded.last_seq''',(a,b,affinity,seq))
    elif kind=='fact':
        conn.execute('INSERT INTO facts VALUES(?,?,?,?,?,?)',
                     (event_id,p['entity_id'],p['claim'],p['evidence'],p.get('visibility','public'),seq))
    elif kind=='new_entity':
        e=p['entity']
        conn.execute('INSERT INTO entities VALUES(?,?,?,?,?,?)',
                     (e['id'],e['kind'],e['name'],canonical(e.get('lore',{})),canonical(e.get('state',{})),event_id))
        for k,v in e.get('state',{}).items(): set_state(conn,e['id'],k,v,seq)
    # chronicle e advance_time preservam auditabilidade sem projetar outras colunas.


def commit(db,event):
    conn=db_connect(db)
    try:
        with conn:
            eid=event.get('event_id') or str(uuid.uuid4())
            old=conn.execute('SELECT seq, current_hash FROM events WHERE event_id=?',(eid,)).fetchone()
            if old: return {'event_id':eid,'seq':old['seq'],'hash':old['current_hash'],'idempotent':True}
            if event.get('expected_seq') is not None:
                last=conn.execute('SELECT COALESCE(MAX(seq),0) FROM events').fetchone()[0]
                if event['expected_seq']!=last: raise ValueError('Concorrência: expected_seq != último evento')
            validate(conn,event)
            stable={'event_id':eid,'in_world_day':event['in_world_day'],
                    'kind':event['kind'],'payload':event['payload']}
            prev=meta(conn,'last_hash'); h=hash_event(prev,stable)
            cur=conn.execute('INSERT INTO events(event_id,in_world_day,kind,payload_json,prev_hash,current_hash,created_at) VALUES(?,?,?,?,?,?,?)',
                             (eid,event['in_world_day'],event['kind'],canonical(event['payload']),prev,h,
                              datetime.now(timezone.utc).isoformat()))
            seq=cur.lastrowid
            apply_event(conn,event['kind'],event['payload'],seq,eid)
            conn.execute("UPDATE metadata SET value=? WHERE key='last_hash'",(h,))
            conn.execute("UPDATE metadata SET value=? WHERE key='day'",(str(event['in_world_day']),))
            if meta(conn,'campaign_status')=='PRE_GAME':
                conn.execute("UPDATE metadata SET value='STARTED' WHERE key='campaign_status'")
            return {'event_id':eid,'seq':seq,'hash':h,'idempotent':False}
    finally: conn.close()


def verify(db):
    conn=db_connect(db)
    try:
        prev=GENESIS_HASH; count=0
        for row in conn.execute('SELECT * FROM events ORDER BY seq'):
            event={'event_id':row['event_id'],'in_world_day':row['in_world_day'],'kind':row['kind'],
                   'payload':json.loads(row['payload_json'])}
            current=hash_event(prev,event)
            if row['prev_hash']!=prev or row['current_hash']!=current:
                raise ValueError('Ledger adulterado/inconsistente na sequência '+str(row['seq']))
            prev=current; count+=1
        if prev!=meta(conn,'last_hash'): raise ValueError('Hash final diverge de metadata')
        # As projeções também são conferidas, não apenas o hash do registro.
        expected_state={}
        for r in conn.execute('SELECT id,initial_state FROM entities WHERE created_event IS NULL'):
            for key,value in json.loads(r['initial_state']).items():
                expected_state[(r['id'],key)]=canonical(value)
        expected_rel={(r['a'],r['b']):r['affinity'] for r in conn.execute('SELECT * FROM origin_relations')}
        expected_facts={}
        expected_entities={r['id'] for r in conn.execute('SELECT id FROM entities WHERE created_event IS NULL')}
        last_day=0
        for row in conn.execute('SELECT * FROM events ORDER BY seq'):
            p=json.loads(row['payload_json']);k=row['kind'];seq=row['seq'];last_day=row['in_world_day']
            if k=='move': expected_state[(p['entity_id'],'location')]=canonical(p['location_id'])
            elif k=='set_state': expected_state[(p['entity_id'],p['key'])]=canonical(p['value'])
            elif k=='relationship_shift':
                a,b=sorted((p['a'],p['b']));expected_rel[(a,b)]=max(-100,min(100,expected_rel.get((a,b),0)+p['delta']))
            elif k=='fact': expected_facts[row['event_id']]=(p['entity_id'],p['claim'],p['evidence'],p.get('visibility','public'),seq)
            elif k=='new_entity':
                e=p['entity'];expected_entities.add(e['id'])
                for key,value in e.get('state',{}).items(): expected_state[(e['id'],key)]=canonical(value)
        actual_state={(r['entity_id'],r['key']):r['value_json'] for r in conn.execute('SELECT * FROM state')}
        actual_rel={(r['a'],r['b']):r['affinity'] for r in conn.execute('SELECT * FROM relations')}
        actual_facts={r['id']:(r['entity_id'],r['claim'],r['evidence'],r['visibility'],r['event_seq']) for r in conn.execute('SELECT * FROM facts')}
        actual_entities={r['id'] for r in conn.execute('SELECT id FROM entities')}
        if (actual_state,actual_rel,actual_facts,actual_entities)!=(expected_state,expected_rel,expected_facts,expected_entities):
            raise ValueError('Projeções divergem do histórico de eventos (estado, relações, fatos ou entidades)')
        if int(meta(conn,'day'))!=last_day: raise ValueError('Dia atual diverge do histórico')
        return {'ok':True,'events':count,'projection_ok':True,'last_hash':prev,'day':last_day}
    finally: conn.close()


def status(db):
    conn=db_connect(db)
    try:
        return {'world':meta(conn,'world_name'),'canon':meta(conn,'canon_release'),
                'campaign_status':meta(conn,'campaign_status'),'day':int(meta(conn,'day')),
                'entities':conn.execute('SELECT COUNT(*) FROM entities').fetchone()[0],
                'events':conn.execute('SELECT COUNT(*) FROM events').fetchone()[0],
                'pending_proposals':conn.execute("SELECT COUNT(*) FROM proposals WHERE status='pending'").fetchone()[0],
                'last_hash':meta(conn,'last_hash')}
    finally: conn.close()


def search(db,query,limit=12):
    conn=db_connect(db)
    try:
        rows=conn.execute('SELECT id,kind,name,lore FROM entities ORDER BY kind,name').fetchall()
        q=query.casefold()
        matches=[{'id':r['id'],'kind':r['kind'],'name':r['name'],'lore':json.loads(r['lore'])}
                 for r in rows if q in (r['id']+' '+r['name']+' '+r['lore']).casefold()]
        facts=[dict(row) for row in conn.execute('SELECT entity_id,claim,visibility FROM facts WHERE visibility != ?',( 'gm_only',)) if q in row['claim'].casefold()]
        return {'entities':matches[:limit],'facts':facts[:limit]}
    finally: conn.close()


def export(db, path):
    conn=db_connect(db)
    try:
        payload={'status':status(db)}
        for table in ('entities','state','origin_relations','relations','facts','events','metadata','proposals'):
            payload[table]=[dict(r) for r in conn.execute('SELECT * FROM '+table)]
        Path(path).write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf8')
        return {'path':str(path),'events':len(payload['events'])}
    finally: conn.close()


def propose(db,event):
    conn=db_connect(db)
    try:
        with conn:
            validate(conn,event)
            pid=str(uuid.uuid4())
            event=dict(event)
            event.setdefault('event_id',str(uuid.uuid4()))
            conn.execute('INSERT INTO proposals VALUES(?,?,?,?)',(pid,canonical(event),'pending',datetime.now(timezone.utc).isoformat()))
        return {'proposal_id':pid,'status':'pending','applied':False}
    finally: conn.close()


def approve(db,proposal_id):
    conn=db_connect(db)
    try:
        row=conn.execute('SELECT event_json,status FROM proposals WHERE proposal_id=?',(proposal_id,)).fetchone()
        if not row or row['status']!='pending': raise ValueError('Proposta não encontrada ou já tratada')
        event=json.loads(row['event_json'])
    finally: conn.close()
    result=commit(db,event)
    conn=db_connect(db)
    try:
        with conn: conn.execute("UPDATE proposals SET status='committed' WHERE proposal_id=?",(proposal_id,))
    finally: conn.close()
    return result



def resume_card(db, output=None):
    """Cartão legível para trocar de chat, derivado do banco — não é a fonte de verdade."""
    conn=db_connect(db)
    try:
        st=status(db)
        rows=conn.execute('SELECT seq,in_world_day,kind,payload_json FROM events ORDER BY seq DESC LIMIT 10').fetchall()
        lines=[f"# EIDORYN — Retomada automática ({st['canon']})",
               f"- Estado: **{st['campaign_status']}**",f"- Dia diegético: **{st['day']}**",
               f"- Último evento: **{st['events']}**; hash: `{st['last_hash']}`",
               '- Regra: consultar o banco para fatos; este cartão é apenas um índice.',
               '- Regras fixas: autonomia dos NPCs; protagonista e dom OP sob controle do jogador; sem retcon silencioso; narração em prosa; escolhas só quando significativas.',
               '', '## Últimos acontecimentos aprovados']
        if not rows: lines.append('- Nenhum. Campanha ainda não iniciada.')
        else:
            for r in reversed(rows):
                p=json.loads(r['payload_json']); detail=p.get('summary') or p.get('claim') or p.get('reason') or str(p)[:180]
                lines.append(f"- Evento {r['seq']}, dia {r['in_world_day']} [{r['kind']}]: {detail}")
        lines.extend(['','## Pendências', f"- Propostas aguardando revisão: {st['pending_proposals']}",
                      '- Verificar o contrato narrativo e as entidades relevantes da cena antes de continuar.',
                      '- Não declarar gravação sem sucesso confirmado por ferramenta.'])
        content='\n'.join(lines)+'\n'
        if output: Path(output).write_text(content,encoding='utf8')
        return content
    finally: conn.close()


def cli():
    ap=argparse.ArgumentParser(description='EIDORYN ENGINE — ledger narrativo local')
    ap.add_argument('--db',default=str(ROOT/'eidoryn.sqlite3'))
    sub=ap.add_subparsers(dest='command',required=True)
    sub.add_parser('init');sub.add_parser('status');sub.add_parser('verify')
    p=sub.add_parser('resume');p.add_argument('--output',default=None)
    s=sub.add_parser('search');s.add_argument('query')
    for op in ('commit','propose'):
        p=sub.add_parser(op);p.add_argument('event_file')
    p=sub.add_parser('approve');p.add_argument('proposal_id')
    p=sub.add_parser('export');p.add_argument('output_file')
    args=ap.parse_args()
    try:
        if args.command=='init': result=initialize(args.db)
        elif args.command=='status': result=status(args.db)
        elif args.command=='verify': result=verify(args.db)
        elif args.command=='resume':
            result={'card':resume_card(args.db,args.output),'output_file':args.output}
        elif args.command=='search': result=search(args.db,args.query)
        elif args.command in ('commit','propose'):
            event=json.loads(Path(args.event_file).read_text(encoding='utf8'))
            result=commit(args.db,event) if args.command=='commit' else propose(args.db,event)
        elif args.command=='approve': result=approve(args.db,args.proposal_id)
        elif args.command=='export': result=export(args.db,args.output_file)
        print(json.dumps(result,ensure_ascii=False,indent=2));return 0
    except Exception as exc:
        print(json.dumps({'ok':False,'error':str(exc)},ensure_ascii=False,indent=2),file=sys.stderr);return 1

if __name__=='__main__': raise SystemExit(cli())
