#!/usr/bin/env python3
"""Append-only offline migration of catalog v3 -> v4; never alters story events.
Usage: python scripts/upgrade_catalog_v4.py /path/to/existing.sqlite3
Creates a timestamped backup BEFORE changing anything.
"""
from __future__ import annotations
import sys,sqlite3,json,hashlib,datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
import chronicle as C

def upgrade(db:str|Path):
 db=Path(db).resolve()
 if not db.is_file():raise FileNotFoundError('Banco não encontrado; não criar um novo implicitamente')
 ext=json.loads((ROOT/'data/v4/world_extension_v4.json').read_text(encoding='utf8'))
 with C.db_session(db) as c:
  edition=C.get(c,'edition');status=C.get(c,'status');rev=int(C.get(c,'revision','-1'))
  if edition not in ('3.0.0','4.0.0') or status not in ('PRE_GAME','ACTIVE','PAUSED') or rev<0:
   raise C.RuleError('Banco não é EIDORYN v3/v4 verificável')
  baseline={k:c.execute(f'SELECT count(*) FROM {k}').fetchone()[0] for k in ('turns','events')}
  chain=C.get(c,'last_hash')
  count=sum(bool(c.execute('SELECT 1 FROM entities WHERE id=?',(e['id'],)).fetchone()) for e in ext['entities'])
  if edition=='4.0.0' and count==len(ext['entities']):
   return {'already_current':True,'edition':'4.0.0','entities_new':0,'revision':rev,'backup':None}
 stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 back=db.with_name(db.name+'.before-v4-'+stamp+'.sqlite3')
 with sqlite3.connect(str(db)) as c:
  with sqlite3.connect(str(back)) as b:c.backup(b)
 c=C.connect(db)
 try:
  c.execute('BEGIN IMMEDIATE')
  inserted=0
  for e in ext['entities']:
   if c.execute('SELECT 1 FROM entities WHERE id=?',(e['id'],)).fetchone():continue
   c.execute('INSERT INTO entities VALUES(?,?,?,?)',(e['id'],e['kind'],e['name'],C.compact(e['lore'])))
   inserted+=1
  C.put(c,'edition','4.0.0')
  C.put(c,'catalog_v4_digest',hashlib.sha256((ROOT/'data/v4/world_extension_v4.json').read_bytes()).hexdigest())
  for k,n in baseline.items():
   if c.execute(f'SELECT count(*) FROM {k}').fetchone()[0]!=n:raise C.RuleError('Não modificar história durante migração de catálogo')
  if C.get(c,'last_hash')!=chain or int(C.get(c,'revision'))!=rev:raise C.RuleError('Não modificar cadeia de história')
  c.commit()
 finally:c.close()
 return {'already_current':False,'edition':'4.0.0','entities_new':inserted,'revision':rev,'backup':str(back)}
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('Informe exatamente o caminho do banco')
 print(json.dumps(upgrade(sys.argv[1]),ensure_ascii=False,indent=2))
