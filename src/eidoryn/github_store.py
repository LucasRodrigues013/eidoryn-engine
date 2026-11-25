"""Git-native campaign persistence. No network credentials, Drive, or automatic canon promotion."""
from __future__ import annotations
import argparse, copy, json, re, sys
from pathlib import Path
from .core import digest, bytes_hash, require, nonempty
from .story import validate_new_options, literary_review
from . import excellence, guardian

HEAD='campaign/current/HEAD.json'
RESUME='campaign/current/RESUME.json'
MOTOR='campaign/current/MOTOR_ATIVO.json'
DRAFT='campaign/drafts/'
INBOX='campaign/inbox/'
RECEIPTS='campaign/receipts/'
SCHEMA='eidoryn/github-head/1.0'

def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8')

def read(root, path, expected=None):
    root=Path(root).resolve(); p=(root/path).resolve()
    require(p.is_relative_to(root) and p.is_file(), 'Fonte ausente ou caminho inválido: '+path)
    raw=p.read_bytes()
    if expected is not None: require(bytes_hash(raw)==expected, 'Hash divergente: '+path)
    return raw

def obj(root, path, expected=None): return json.loads(read(root,path,expected))
def ref(root,path): return {'path':path,'sha256':bytes_hash(read(root,path))}
def read_ref(root,r): return read(root,r['path'],r['sha256'])
def json_ref(root,r): return json.loads(read_ref(root,r))
def sealed(head):
    head=copy.deepcopy(head); head.pop('head_sha256',None); head['head_sha256']=digest(head); return head

def chapter_num(id):
    require(isinstance(id,str) and re.fullmatch(r'cap[0-9]{3,}',id) is not None,'ID de capítulo inválido')
    return int(id[3:])

def check_menu(menu, prose_sha):
    require(menu['selected'] is None and menu['basis_sha256']==prose_sha and menu['free_action'] is True,'Menu divergente')
    validate_new_options(menu['options'])
    require(menu['status']==('PROPOSTA_NAO_SELECIONADA' if menu['options'] else 'CONTINUATION_AUTHORIZED'),'Status do menu divergente')

def load_head(root, full=True):
    h=obj(root,HEAD); require(h['schema']==SCHEMA and h['authority']=='github:LucasRodrigues013/eidoryn-engine@main','Autoridade inválida')
    require(h==sealed(h),'HEAD lógico divergente')
    require(h['revision']==1 and h['last_committed_chapter']=='cap001','Ratificação canônica exige migração expressa; este adaptador salva somente rascunhos')
    cp=json_ref(root,h['canonical']['checkpoint']); require(cp['checkpoint_sha256']==h['checkpoint_sha256']==digest({k:v for k,v in cp.items() if k!='checkpoint_sha256'}),'Checkpoint lógico divergente')
    require(cp['revision']==h['revision']==cp['state']['revision'] and cp['last_chapter_id']==h['last_committed_chapter'],'Revisão divergente')
    require(json_ref(root,h['canonical']['state'])==cp['state'],'Espelho canônico divergente')
    require(read_ref(root,h['canonical']['chronicle']).decode('utf-8')==cp['chronicle_markdown'],'Crônica canônica divergente')
    for key in ('confirmed_prose','confirmed_events','confirmed_manifest','wiki'): read_ref(root,h['canonical'][key])
    c=h['resume_cursor']; idx=json_ref(root,c['index']); snap=json_ref(root,c['continuity']); menu=json_ref(root,c['menu']); prose=read_ref(root,c['prose'])
    require(idx['canon_revision']==h['revision'] and idx['checkpoint_sha256']==h['checkpoint_sha256'],'Índice incompatível')
    ids=[x['id'] for x in idx['drafts']]; require(ids==h['drafts_not_canon'] and ids==[f'cap{i:03}' for i in range(2,chapter_num(c['chapter'])+1)],'Cadeia de capítulos divergente')
    require(idx['latest_narrated_scene_id']==c['chapter']==ids[-1] and c['last_scene']==snap['last_scene'] and snap['chapter']['id']==c['chapter'],'Cursor divergente')
    require(c['classification']==snap['status']=='DRAFT_NON_CANON' and snap['base_canon_revision']==h['revision'] and snap['base_checkpoint_logical_sha256']==h['checkpoint_sha256'],'Classificação divergente')
    require(snap['canon_advanced'] is False and snap['prior_drafts_promoted'] is False,'Promoção implícita')
    last=idx['drafts'][-1]; require(last['sha256']==snap['chapter']['prose_sha256']==bytes_hash(prose) and last['continuity_sha256']==c['continuity']['sha256'],'Prosa/snapshot divergentes')
    check_menu(menu,bytes_hash(prose)); require(c['next_choice'] is None,'Escolha futura executada')
    for d in idx['drafts']:
        require(d['status']=='DRAFT_NON_CANON' and d['base_revision']==h['revision'],'Rascunho inválido')
        if full:
            raw_d=read(root,DRAFT+d['file_name'],d['sha256'])
            if 'editorial_metrics' in d:
                e=d['editorial_metrics']; calc=excellence.narrative_pacing(raw_d.decode('utf-8'),e['day_slices'],e['start_day'],e['end_day'])
                require(all(e[k]==v for k,v in calc.items()),'Métricas editoriais divergentes')
                require(json_ref(root,{'path':DRAFT+d['continuity_file_name'],'sha256':d['continuity_sha256']})['editorial_metrics']==e,'Métricas do snapshot divergentes')
            if 'continuity_file_name' in d: read(root,DRAFT+d['continuity_file_name'],d['continuity_sha256'])
            if 'prior_part1' in d:
                p=d['prior_part1']; read(root,DRAFT+p['file_name'],p['sha256']); read(root,DRAFT+p['continuity_file_name'],p['continuity_sha256'])
    for r in h['sources'].values(): read_ref(root,r)
    mem=json_ref(root,h['sources']['recovery_memory']); inv=json_ref(root,h['sources']['inventory_baseline'])
    require(mem['inventory_sha256']==h['sources']['inventory_baseline']['sha256'] and len({i['id'] for i in inv['items']})==len(inv['items']),'Inventário divergente')
    require({x['id'] for x in mem['route_conflicts']}=={'R1','R2','R3','R4'},'Conflitos perdidos')
    require(mem['source']['sha256']==h['sources']['recovery_source']['sha256'],'Fonte recuperada divergente')
    require(h['editorial_version'] in ('1.5','1.6','1.6.1','1.6.2','1.7.0') and json_ref(root,h['sources']['editorial'])['version']==h['editorial_version'],'Diretriz divergente')
    return h,cp,idx,snap,menu,prose

def packet(root):
    h,cp,idx,snap,menu,prose=load_head(root)
    legacy=json_ref(root,h['sources']['migration_head'])
    p={'schema':'eidoryn/github-resume/1.0','head_sha256':h['head_sha256'],'authority':h['authority'],'canonical_revision':h['revision'],'last_confirmed':h['last_committed_chapter'],'current_cursor':h['resume_cursor']['last_scene'],'chapter':h['resume_cursor']['chapter'],'last_literal':prose.decode('utf-8'),'current_story':snap,'menu':menu,'protagonist_base':cp['state']['protagonist'],'canonical_context':cp['state'],'recovered_memory':json_ref(root,h['sources']['recovery_memory']),'inventory_baseline':json_ref(root,h['sources']['inventory_baseline']),'editorial':json_ref(root,h['sources']['editorial']),'power_contract':json_ref(root,h['sources']['power_contract']),'presentation':{'v1':legacy['presentation_addendum'],'v2':legacy['presentation_v2'],'rule':'Regras de estilo vigentes; referências antigas de armazenamento/cursor são históricas. HEAD atual governa.'},'source_refs':h['sources'],'storage_rule':'GitHub only; snapshot narrado não ratifica cânone. Não execute menu sem escolha.'}

    if h['editorial_version'] in ('1.6','1.6.1','1.6.2','1.7.0'):
        p['pacing']=excellence.pacing_summary(idx,h['editorial_activation']['first_complete_day'],snap['chapter']['narrative_day_index'])
    if h['editorial_version'] in ('1.6.1','1.6.2','1.7.0'):
        p['director']=guardian.director_packet(root,h,cp['state'],snap,p['recovered_memory'],p['inventory_baseline'])
    if h['editorial_version'] in ('1.6.2','1.7.0'):
        from . import runtime
        p['runtime']={'steps':runtime.STEPS,'state':runtime.fresh_state(snap),'request_path':runtime.REQUEST,'preparation_path':runtime.PREP,'generation':'OPERATOR_ONLY','mandatory_preparation':True}
    if h['editorial_version']=='1.7.0':
        from . import legendary
        p['legendary']=legendary.packet(root,h,p)
    return p

def verify(root,allow_unreceipted=False):
    h,_,idx,*_=load_head(root); require(obj(root,RESUME)==packet(root),'Pacote de retomada divergente')
    m=obj(root,MOTOR); require(m['head_path']==HEAD and m['resume_path']==RESUME and m['authority']==h['authority'],'Motor aponta para fonte incorreta')
    require(m['editorial_version']==h['editorial_version'] and m['engine_version']==h['engine_version'],'Versão do motor divergente')
    if h['editorial_version'] in ('1.6.2','1.7.0'):
        from . import runtime
        runtime.verify_manifest(root,m,h)
        runtime.verify_history(root,h,idx,allow_unreceipted)
    if h['editorial_version']=='1.7.0':
        from . import legendary
        legendary.verify_manifest(root,m,h)
    return {'status':'VERIFIED','head_sha256':h['head_sha256'],'chapter':h['resume_cursor']['chapter'],'revision':h['revision'],'drafts':len(h['drafts_not_canon'])}

def put(root,path,raw,overwrite=False):
    p=Path(root)/path; require(overwrite or not p.exists(),'Arquivo já existe: '+path); p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(raw)

def validate_submission(root, submission):
    h,_,idx,old,old_menu,prose=load_head(root)
    require(submission['schema']=='eidoryn/chapter-submission/1.0','Formato de entrada inválido')
    require(submission['expected_head_sha256']==h['head_sha256'],'HEAD mudou; recupere estado e reavalie, nunca reaplique às cegas')
    ch=submission['chapter']; n=chapter_num(ch); require(n==chapter_num(h['resume_cursor']['chapter'])+1,'Capítulo duplicado, fora de ordem ou salto')
    require(submission.get('canon_promotion') is False,'Promoção canônica proibida')
    receipt=submission['choice']; nonempty(receipt['literal']); nonempty(receipt['source']); require(receipt['receipt_type']=='OPERATOR_CAPTURE_ONLY','Origem do recibo inválida')
    require(receipt['menu_sha256']==h['resume_cursor']['menu']['sha256'],'Menu desatualizado')
    allowed={o['id'] for o in old_menu['options']}|{'free'}
    if not old_menu['options']: allowed.add('continue')
    require(receipt['option'] in allowed,'Escolha não pertence ao menu vigente')
    if receipt['option']=='free': nonempty(receipt['intent'])
    if receipt['option']=='continue': require(old_menu.get('authorization_literal')==receipt['literal'],'Continuação sem intenção autorizada')
    raw=nonempty(submission['prose']).encode('utf-8'); s=copy.deepcopy(submission['snapshot'])
    require(s['status']=='DRAFT_NON_CANON' and s['base_canon_revision']==h['revision'] and s['base_checkpoint_logical_sha256']==h['checkpoint_sha256'],'Base do snapshot inválida')
    require(s['canon_advanced'] is False and s['prior_drafts_promoted'] is False,'Promoção canônica proibida')
    require(s['chapter']['id']==ch and s['last_scene']['scene_id'].startswith(ch+'_') and s['last_scene']['next_scene_not_started'] is True,'Cursor inválido')
    require(s['chapter']['narrative_day_index']>=old['chapter']['narrative_day_index'],'Dia narrativo regressivo')
    for k in ('fictional_date','local_time','location','protagonist_state','title'): nonempty(s['last_scene'][k])
    date_re=r'(\d{1,2}) de (\S+) de (\d{1,6})'
    prev_date=re.fullmatch(date_re,old['last_scene']['fictional_date']); end_date=re.fullmatch(date_re,s['last_scene']['fictional_date'])
    require(end_date is not None,'Data prospectiva precisa ser explícita')
    if prev_date:
        require(int(end_date[3])>=int(prev_date[3]),'Ano regressivo')
        if end_date.groups()[1:]==prev_date.groups()[1:]: require(int(end_date[1])>=int(prev_date[1]),'Dia regressivo')
        if end_date.groups()==prev_date.groups():
            a=old['last_scene']['local_time']; b=s['last_scene']['local_time']; pattern=r'(?:[01]\d|2[0-3]):[0-5]\d'
            if re.fullmatch(pattern,a) and re.fullmatch(pattern,b): require(b>=a,'Hora regressiva')
    require(isinstance(s['chapter']['fictional_calendar'],dict),'Calendário ausente')
    for k in ('characters','new_knowledge','open_threads','authorized_actions_in_order','pending','events','discovered_locations'): require(isinstance(s[k],list),'Campo de continuidade ausente: '+k)
    for k in ('new_knowledge','authorized_actions_in_order'): require(s[k][:len(old[k])]==old[k],'Histórico cumulativo reescrito: '+k)
    require({x['name'] for x in old['characters']}<={x['name'] for x in s['characters']},'Personagem anterior omitido')
    require(isinstance(s['inventory_and_economy'],dict),'Inventário ausente')
    require(s['inventory_and_economy'].get('baseline_inventory_sha256')==h['sources']['inventory_baseline']['sha256'],'Base de inventário perdida')
    audit=submission['audit']; require(audit['editorial_version']==h['editorial_version'] and audit['powers_preserved'] is True and audit['agency_preserved'] is True,'Auditoria autoral insuficiente')
    for k in ('intent','time_interval','material_progress','stop_reason'): nonempty(audit[k])
    for k in ('inventory_changes','knowledge_changes','relationship_changes','world_changes','resolved_threads'): require(isinstance(audit[k],list),'Delta ausente: '+k)
    require(set(old['open_threads'])-set(s['open_threads'])<=set(audit['resolved_threads']),'Pendência removida sem registro de resolução')
    review=literary_review(submission['prose']); require(not review['flags'] or audit.get('reviewed_flags')==review['flags'],'Revisão literária sinalizou problema: '+str(review['flags']))
    if h['editorial_version'] in ('1.6','1.6.1','1.6.2','1.7.0'):
        s['editorial_metrics']=excellence.validate_excellence(submission['prose'],audit,old,s,submission['next_menu'])
    if h['editorial_version'] in ('1.6.1','1.6.2','1.7.0'):
        s['guardian_state']=guardian.validate(root,h,old,s,submission)
    if h['editorial_version'] in ('1.6.2','1.7.0'):
        from . import runtime
        s['runtime_state']=runtime.validate(root,h,old,s,submission)
    s['chapter']['prose_file']=ch.upper()+'_RASCUNHO.md'; s['chapter']['prose_sha256']=bytes_hash(raw)
    s['previous_draft']=h['resume_cursor']['chapter']; s['previous_draft_sha256']=bytes_hash(prose); s['choice_receipt']=receipt; s['editorial_audit']=audit
    # Historical transport IDs are not carried into new snapshots.
    s.pop('prose_drive_id',None); s.pop('source_chat_url',None)
    menu=copy.deepcopy(submission['next_menu']); menu['basis_sha256']=bytes_hash(raw); check_menu(menu,bytes_hash(raw))
    if not menu['options']: require(menu.get('authorization_literal')==receipt['literal'],'Continuação requer a mesma autorização literal')
    return h,idx,s,menu,raw

def apply(root, submission):
    # Caller operates on a disposable Git checkout; only a verified complete Git commit is published.
    h,idx,s,menu,raw=validate_submission(root,submission); ch=submission['chapter']; cap=ch.upper();
    paths={'prose':DRAFT+cap+'_RASCUNHO.md','continuity':DRAFT+cap+'_CONTINUIDADE.json','menu':DRAFT+'ESCOLHAS_'+cap+'.json','index':DRAFT+'INDICE_'+cap+'.json'}
    receipt_path=RECEIPTS+ch+'.json'; require(all(not (Path(root)/p).exists() for p in [*paths.values(),receipt_path]),'Colisão de arquivo')
    put(root,paths['prose'],raw); put(root,paths['continuity'],encode(s)); put(root,paths['menu'],encode(menu))
    idx['drafts'].append({'id':ch,'chapter':ch,'day':s['chapter']['fictional_calendar']['day'],'month':s['chapter']['fictional_calendar']['month'],'year':s['chapter']['fictional_calendar']['year'],'base_revision':h['revision'],'status':'DRAFT_NON_CANON','file_name':Path(paths['prose']).name,'sha256':bytes_hash(raw),'continuity_file_name':Path(paths['continuity']).name,'continuity_sha256':ref(root,paths['continuity'])['sha256'],'end_scene':s['last_scene']['fictional_date']+' '+s['last_scene']['local_time']+'; '+s['last_scene']['location']})
    if h['editorial_version'] in ('1.6','1.6.1','1.6.2','1.7.0'): idx['drafts'][-1]['editorial_metrics']=s['editorial_metrics']
    idx['latest_narrated_scene_id']=ch; idx['next_canon_close_sequence']=[d['id'] for d in idx['drafts']]; idx['previous_index_sha256']=h['resume_cursor']['index']['sha256']; idx['head_field_drafts_not_canon_is_stale']=False; idx['source']='GitHub transaction, no canon advancement'
    put(root,paths['index'],encode(idx)); previous=h['head_sha256']; h['drafts_not_canon'].append(ch); h['previous_head_sha256']=previous
    h['resume_cursor']={'classification':'DRAFT_NON_CANON','chapter':ch,'last_scene':s['last_scene'],'next_choice':None,**{k:ref(root,p) for k,p in paths.items()}}
    h=sealed(h); put(root,HEAD,encode(h),True); put(root,RESUME,encode(packet(root)),True); result=verify(root,allow_unreceipted=True)
    runtime_receipt={}
    if h['editorial_version'] in ('1.6.2','1.7.0'):
        x=s['runtime_state']['last_execution'];runtime_receipt={'runtime_request_sha256':x['request_sha256'],'runtime_preparation_record_sha256':x['preparation_record_sha256'],'runtime_execution':x}
    put(root,receipt_path,encode({**runtime_receipt,'status':'VALIDATED_FOR_GIT_COMMIT','chapter':ch,'submission_sha256':digest(submission),'previous_head_sha256':previous,'head_sha256':h['head_sha256'],'canon_advanced':False,'files':h['resume_cursor'],'verification':result}))
    if h['editorial_version'] in ('1.6.2','1.7.0'):verify(root)
    return result

def process(root):
    root=Path(root); verify(root); done=[]
    for p in sorted((root/INBOX).glob('cap*.json')):
        submission=json.loads(p.read_bytes()); require(p.name==submission['chapter']+'.json','Nome de entrada divergente')
        receipt=root/RECEIPTS/p.name
        if receipt.exists():
            require(json.loads(receipt.read_bytes())['submission_sha256']==digest(submission),'Entrada processada alterada'); continue
        done.append(apply(root,submission))
    return done

def main():
    p=argparse.ArgumentParser(); p.add_argument('command',choices=['verify','resume','process']); p.add_argument('--root',default='.'); a=p.parse_args()
    try: print(json.dumps({'verify':verify,'resume':packet,'process':process}[a.command](Path(a.root)),ensure_ascii=False))
    except (ValueError,KeyError,TypeError,OSError) as e: print('EIDORYN: '+str(e),file=sys.stderr); return 1
    return 0

if __name__=='__main__': raise SystemExit(main())
