"""SQLite event store with immutable draft, explicit approval, CAS and replay.
Trust boundary: local trusted operator supplies actual user-message evidence.
No cryptographic assertion of ChatGPT user identity; official writes are disabled.
"""
from contextlib import contextmanager,closing
from pathlib import Path
import sqlite3, os, json
from .core import *
from .domain import initial,apply
from .story import validate_options,validate_new_options,choose,literary_review
from .context import player_view
from .world import propose

DDL='''
CREATE TABLE IF NOT EXISTS genesis (id INTEGER PRIMARY KEY CHECK(id=1), seed TEXT NOT NULL, hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS head (id INTEGER PRIMARY KEY CHECK(id=1), rev INTEGER NOT NULL, hash TEXT NOT NULL, state TEXT NOT NULL, state_hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS intents (id TEXT PRIMARY KEY, payload TEXT NOT NULL, hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS drafts (id TEXT PRIMARY KEY, rev INTEGER NOT NULL, payload TEXT NOT NULL, hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS journal (seq INTEGER PRIMARY KEY, draft_id TEXT UNIQUE NOT NULL REFERENCES drafts(id), choice_id TEXT UNIQUE NOT NULL, payload TEXT NOT NULL, prev TEXT NOT NULL, hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS snapshots (seq INTEGER PRIMARY KEY REFERENCES journal(seq), state TEXT NOT NULL, state_hash TEXT NOT NULL, journal_hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS dispositions (draft_id TEXT PRIMARY KEY REFERENCES drafts(id), payload TEXT NOT NULL, hash TEXT NOT NULL);
'''
class Ledger:
    def __init__(self,path):self.path=Path(path)
    @contextmanager
    def connection(self):
        require(self.path.is_file(),'Banco ausente; use init-synthetic');
        with closing(sqlite3.connect(self.path,timeout=10,isolation_level=None)) as c:
            c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON');c.execute('PRAGMA busy_timeout=10000');yield c
    @classmethod
    def create(cls,path,seed):
        s=initial(seed);path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
        try:
            with closing(sqlite3.connect(path)) as c:
                c.execute('PRAGMA journal_mode=WAL');c.execute('PRAGMA foreign_keys=ON');c.executescript(DDL)
                try:c.execute("CREATE VIRTUAL TABLE literal_search USING fts5(prose, tokenize='unicode61')")
                except sqlite3.OperationalError:c.execute('CREATE TABLE literal_search (rowid INTEGER PRIMARY KEY, prose TEXT NOT NULL)')
                for table in ('genesis','intents','drafts','journal','snapshots','dispositions'):
                    for op in ('UPDATE','DELETE'):
                        c.execute(f"CREATE TRIGGER immutable_{table}_{op.lower()} BEFORE {op} ON {table} BEGIN SELECT RAISE(ABORT,'immutable'); END")
                c.execute('INSERT INTO genesis VALUES(1,?,?)',(canonical(seed),digest(seed)))
                c.execute('INSERT INTO head VALUES(1,0,?,?,?)',(ZERO,canonical(s),digest(s)));c.commit()
        except Exception:
            path.unlink(missing_ok=True);raise
        return cls(path)
    @contextmanager
    def write(self):
        with self.connection() as c:
            c.execute('BEGIN IMMEDIATE')
            try:
                yield c;c.execute('COMMIT')
            except BaseException:
                c.execute('ROLLBACK');raise
    def _head(self,c):
        h=c.execute('SELECT * FROM head WHERE id=1').fetchone();require(h is not None,'HEAD ausente');s=load(h['state'])
        if digest(s)!=h['state_hash'] or s['project']!=PROJECT or s['mode']!='synthetic':raise IntegrityError('HEAD adulterado ou produção bloqueada')
        return h,s
    def head(self):
        with self.connection() as c:
            h,s=self._head(c);return {'project':PROJECT,'engine':RELEASE,'mode':'synthetic','revision':h['rev'],'hash':h['hash'],'state_hash':h['state_hash'],'status':s['status'],'time':s['time']}
    def state(self):
        with self.connection() as c:return self._head(c)[1]
    def record_initial_intent(self,intent):
        exact_keys(intent,('id','source','literal'));ident(intent['id']);nonempty(intent['source']);nonempty(intent['literal'])
        with self.write() as c:
            h,s=self._head(c);require(h['rev']==0 and s['status']=='PRE_GAME','Intenção inicial só em pré-jogo')
            row=c.execute('SELECT * FROM intents WHERE id=?',(intent['id'],)).fetchone()
            if row:require(row['hash']==digest(intent),'ID de intenção reutilizado');return
            require(c.execute('SELECT COUNT(*) FROM intents').fetchone()[0]==0,'Já existe intenção inicial; não sobrescrever')
            c.execute('INSERT INTO intents VALUES(?,?,?)',(intent['id'],canonical(intent),digest(intent)))
    def _intent(self,c,rev):
        if rev==0:
            r=c.execute('SELECT * FROM intents').fetchone()
            if r:
                v=load(r['payload']);require(digest(v)==r['hash'],'Intenção adulterada');return v
            return None
        r=c.execute('SELECT payload FROM journal WHERE seq=?',(rev,)).fetchone();require(r is not None,'Journal incompleto');return load(r['payload'])['next_intent']
    def _validate_draft(self,d,s,intent):
        exact_keys(d,('id','project','base_revision','base_hash','prose','events','options','classification','intent_ref'),('director_prose','choice_policy'));ident(d['id']);require(d['project']==PROJECT and d['classification']=='RASCUNHO','Projeto ou classificação inválida');integer(d['base_revision']);nonempty(d['prose']);require(len(d['prose'])<=2000000,'Texto fora do limite');(validate_new_options if d.get('choice_policy')=='four-balanced-v1' else validate_options)(d['options']);require(d['intent_ref']==(intent['id'] if intent else None),'Intenção não corresponde à escolha anterior');
        require(isinstance(d.get('director_prose',''),str),'Fonte reservada inválida');return apply(s,d['events'],d['prose'],intent,d.get('director_prose',''))
    def archive(self,d):
        with self.write() as c:
            h,s=self._head(c);old=c.execute('SELECT hash FROM drafts WHERE id=?',(d.get('id'),)).fetchone()
            if old:
                if old['hash']!=digest(d):raise Conflict('Mesmo ID de rascunho com conteúdo distinto')
            else:
                if (d.get('base_revision'),d.get('base_hash'))!=(h['rev'],h['hash']):raise Conflict('Revisão/hash base obsoleto')
                self._validate_draft(d,s,self._intent(c,h['rev']));c.execute('INSERT INTO drafts VALUES(?,?,?,?)',(d['id'],h['rev'],canonical(d),digest(d)))
        with self.connection() as c:
            row=c.execute('SELECT payload,hash FROM drafts WHERE id=?',(d['id'],)).fetchone();require(row is not None and digest(load(row['payload']))==row['hash']==digest(d),'Readback de rascunho falhou')
        return {'draft':d['id'],'hash':digest(d),'status':'RASCUNHO_ARQUIVADO_LOCAL','head_advanced':False,'advisory':literary_review(d['prose'])}
    def dispose(self,draft_id,classification,source,reason):
        require(classification in ('REJEITADO','SUPERADO'),'Classificação inválida');nonempty(source);nonempty(reason);v={'draft_id':draft_id,'classification':classification,'source':source,'reason':reason}
        with self.write() as c:
            require(c.execute('SELECT 1 FROM drafts WHERE id=?',(draft_id,)).fetchone() is not None,'Rascunho inexistente');require(c.execute('SELECT 1 FROM journal WHERE draft_id=?',(draft_id,)).fetchone() is None,'Não rejeitar cânone; correção compensatória necessária');old=c.execute('SELECT hash FROM dispositions WHERE draft_id=?',(draft_id,)).fetchone()
            if old:require(old['hash']==digest(v),'Disposição duplicada divergente')
            else:c.execute('INSERT INTO dispositions VALUES(?,?,?)',(draft_id,canonical(v),digest(v)))
    def promote(self,draft_id,choice,review,*,inject_failure=False):
        exact_keys(review,('source','approved','notes'));nonempty(review['source']);nonempty(review['notes']);require(review['approved'] is True,'Revisão editorial explícita exigida')
        with self.write() as c:
            h,s=self._head(c);old=c.execute('SELECT * FROM journal WHERE choice_id=?',(choice.get('id'),)).fetchone()
            if old:
                p=load(old['payload']);require(old['draft_id']==draft_id and p['choice']==choice and p['review']==review,'Escolha duplicada divergente');receipt={'revision':old['seq'],'hash':old['hash'],'draft':draft_id,'idempotent':True}
            else:
                require(c.execute('SELECT 1 FROM journal WHERE draft_id=?',(draft_id,)).fetchone() is None,'Rascunho já promovido');require(c.execute('SELECT 1 FROM dispositions WHERE draft_id=?',(draft_id,)).fetchone() is None,'Rascunho rejeitado/superado');r=c.execute('SELECT * FROM drafts WHERE id=?',(draft_id,)).fetchone();require(r is not None,'Rascunho não arquivado');d=load(r['payload']);require(digest(d)==r['hash'],'Rascunho adulterado')
                if (d['base_revision'],d['base_hash'])!=(h['rev'],h['hash']):raise Conflict('HEAD alterado')
                next_text=choose(d,choice);intent=self._intent(c,h['rev']);require(not intent or intent['id']!=choice['id'],'Escolha reutiliza intenção anterior');new=self._validate_draft(d,s,intent);rev=h['rev']+1
                p={'project':PROJECT,'version':VERSION,'classification':'CANÔNICO','seq':rev,'draft_hash':r['hash'],'draft_id':draft_id,'choice':choice,'review':review,'next_intent':{'id':choice['id'],'source':choice['source'],'literal':choice['literal'],'intent':next_text},'state_hash':digest(new),'prev':h['hash']};sha=digest(p)
                c.execute('INSERT INTO journal VALUES(?,?,?,?,?,?)',(rev,draft_id,choice['id'],canonical(p),h['hash'],sha))
                c.execute('INSERT INTO literal_search(rowid,prose) VALUES(?,?)',(rev,d['prose']))
                if inject_failure:raise RuntimeError('Injected rollback after journal insert')
                c.execute('UPDATE head SET rev=?,hash=?,state=?,state_hash=? WHERE id=1 AND rev=? AND hash=?',(rev,sha,canonical(new),digest(new),h['rev'],h['hash']))
                if rev%25==0:c.execute('INSERT INTO snapshots VALUES(?,?,?,?)',(rev,canonical(new),digest(new),sha))
                receipt={'revision':rev,'hash':sha,'draft':draft_id,'idempotent':False}
        # Separate connection, snapshot-consistent readback of receipt and full replay.
        a=self.audit();require(a['revision']>=receipt['revision'],'Readback de HEAD falhou')
        with self.connection() as c:
            row=c.execute('SELECT hash FROM journal WHERE seq=?',(receipt['revision'],)).fetchone();require(row and row['hash']==receipt['hash'],'Readback de journal falhou')
        return receipt|{'status':'COMMIT_LOCAL_VERIFICADO','external_persistence':'PENDENTE'}
    def audit(self):
        with self.connection() as c:
            c.execute('BEGIN');h,s=self._head(c);g=c.execute('SELECT * FROM genesis').fetchone();require(g and digest(load(g['seed']))==g['hash'],'Genesis adulterada');state=initial(load(g['seed']));prev=ZERO;rev=0;intent=self._intent(c,0)
            for d in c.execute('SELECT * FROM drafts'):
                require(digest(load(d['payload']))==d['hash'],'Rascunho adulterado')
            for d in c.execute('SELECT * FROM dispositions'):
                require(digest(load(d['payload']))==d['hash'],'Disposição adulterada')
            for r in c.execute('SELECT * FROM journal ORDER BY seq'):
                rev+=1;p=load(r['payload']);require(r['seq']==rev and p['seq']==rev and r['prev']==p['prev']==prev and digest(p)==r['hash'] and p['project']==PROJECT and p['version']==VERSION and p['classification']=='CANÔNICO','Cadeia de journal inválida')
                drow=c.execute('SELECT * FROM drafts WHERE id=?',(r['draft_id'],)).fetchone();d=load(drow['payload']);require(digest(d)==p['draft_hash']==drow['hash'] and d['id']==p['draft_id']==r['draft_id'] and d['base_revision']==rev-1 and d['base_hash']==prev,'Proveniência inválida')
                indexed=c.execute('SELECT prose FROM literal_search WHERE rowid=?',(rev,)).fetchone();require(indexed is not None and indexed['prose']==d['prose'],'Índice literal divergente')
                require(p['choice']['id']==r['choice_id'] and p['review']['approved'] is True,'Aprovação inválida');text=choose(d,p['choice']);require(p['next_intent']=={'id':p['choice']['id'],'source':p['choice']['source'],'literal':p['choice']['literal'],'intent':text},'Intenção derivada inválida');state=self._validate_draft(d,state,intent);require(digest(state)==p['state_hash'],'Projeção divergente');intent=p['next_intent'];prev=r['hash']
                snap=c.execute('SELECT * FROM snapshots WHERE seq=?',(rev,)).fetchone()
                if rev%25==0:require(snap is not None,'Snapshot ausente')
                if snap:require(digest(load(snap['state']))==snap['state_hash']==digest(state) and snap['journal_hash']==prev,'Snapshot adulterado')
            require(c.execute('SELECT count(*) FROM literal_search').fetchone()[0]==rev,'Índice contém registros não canônicos');require(rev==h['rev'] and prev==h['hash'] and digest(state)==h['state_hash'] and state==s,'HEAD diverge do replay');require(c.execute('PRAGMA integrity_check').fetchone()[0]=='ok','SQLite integrity_check falhou');require(not c.execute('PRAGMA foreign_key_check').fetchall(),'FK violada');c.execute('COMMIT')
            return {'revision':rev,'hash':prev,'state_hash':digest(state),'events':len(state['events_seen']),'snapshots':rev//25,'replay':'OK'}
    def resume(self,*,director=False,query=None):
        # Snapshot read transaction guarantees HEAD, draft and recent events agree.
        with self.connection() as c:
            c.execute('BEGIN');h,s=self._head(c);r=c.execute('SELECT payload FROM journal ORDER BY seq DESC LIMIT 1').fetchone();p=load(r[0]) if r else None
            last=None
            if p:
                row=c.execute('SELECT payload,hash FROM drafts WHERE id=?',(p['draft_id'],)).fetchone();last=load(row['payload']);require(digest(last)==row['hash']==p['draft_hash'] and digest(p)==h['hash'] and p['state_hash']==h['state_hash'] and p['seq']==h['rev'],'Fonte quente divergente')
            else:
                g=c.execute('SELECT seed,hash FROM genesis').fetchone();require(h['rev']==0 and h['hash']==ZERO and g and digest(load(g['seed']))==g['hash'] and initial(load(g['seed']))==s,'Genesis/HEAD divergente')
            pending=[{'id':x['id'],'hash':x['hash'],'revision':x['rev'],'classification':'RASCUNHO'} for x in c.execute('SELECT id,hash,rev FROM drafts WHERE rev=? AND id NOT IN(SELECT draft_id FROM journal) AND id NOT IN(SELECT draft_id FROM dispositions) ORDER BY id',(h['rev'],))]
            recent=[{'revision':x['seq'],'draft_id':x['draft_id'],'hash':x['hash']} for x in c.execute('SELECT seq,draft_id,hash FROM journal ORDER BY seq DESC LIMIT 5')]
            hits=[]
            if query:
                nonempty(query)
                # Literal narrative only; no search over director events or metadata.
                # Exact substring query deliberately preserves partial-word behavior.
                for x in c.execute('SELECT j.seq,d.payload,d.hash AS draft_hash,j.payload AS journal_payload,j.hash AS journal_hash,l.prose AS indexed FROM journal j JOIN drafts d ON d.id=j.draft_id JOIN literal_search l ON l.rowid=j.seq WHERE instr(lower(l.prose),lower(?))>0 ORDER BY j.seq DESC',(query,)) if query.isascii() else c.execute('SELECT j.seq,d.payload,d.hash AS draft_hash,j.payload AS journal_payload,j.hash AS journal_hash,l.prose AS indexed FROM journal j JOIN drafts d ON d.id=j.draft_id JOIN literal_search l ON l.rowid=j.seq ORDER BY j.seq DESC'):
                    d=load(x['payload']);jp=load(x['journal_payload']);require(digest(d)==x['draft_hash']==jp['draft_hash'] and digest(jp)==x['journal_hash'] and d['prose']==x['indexed'],'Fonte fria divergente');idx=d['prose'].casefold().find(query.casefold())
                    if idx>=0:hits.append({'revision':x['seq'],'draft':d['id'],'excerpt':d['prose'][max(0,idx-100):idx+len(query)+150]})
                    if len(hits)>=5:break
            return {'schema':'eidoryn/resume/5','authority':'local synthetic journal','head':{'revision':h['rev'],'hash':h['hash'],'state_hash':h['state_hash']},'hot':{'state':s if director else player_view(s),'last_literal':last['prose'] if last else None,'last_choice':p['choice'] if p else None,'next_intent':self._intent(c,h['rev']),'pending_drafts':pending},'warm':recent,'cold':hits,'official_campaign_locked':True}
    def plan_world(self,target):return propose(self.state(),target)
    def direct(self,**kwargs):
        from .direction import prepare
        r=self.resume(director=True);packet=prepare(r['hot']['state'],**kwargs);packet['basis']=r['head'];packet['recorded_intent_ref']=(r['hot']['next_intent'] or {}).get('id');return packet
    def backup(self,destination):
        dest=Path(destination);fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
        try:
            with self.connection() as source,closing(sqlite3.connect(dest)) as target:source.backup(target)
            a=Ledger(dest).audit();return {'path':str(dest),'sha256':bytes_hash(dest.read_bytes()),'audit':a}
        except BaseException:dest.unlink(missing_ok=True);raise
