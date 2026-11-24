"""Read-only Drive snapshot recovery. No fabricated promotion, no connector credentials.
The caller must obtain fresh files via the authenticated Drive connector.
"""
from pathlib import Path
from .core import require,digest,bytes_hash,load,nonempty
from .story import validate_new_options

def recover_drive(folder, *, include_literal=False):
    root=Path(folder)
    def read(name,sha=None):
        require(Path(name).name==name,'Nome de fonte inválido')
        b=(root/name).read_bytes()
        if sha:require(bytes_hash(b)==sha,'Fonte divergente: '+name)
        return b
    def obj(name,sha=None):return load(read(name,sha))
    h=obj('HEAD.json');require(h['head_sha256']==digest({k:v for k,v in h.items() if k!='head_sha256'}),'HEAD lógico divergente')
    cp=obj('09_CHECKPOINT_CANONICO.json',h['file_hashes']['checkpoint_bytes_sha256'])
    require(cp['checkpoint_sha256']==digest({k:v for k,v in cp.items() if k!='checkpoint_sha256'})==h['checkpoint_sha256'],'Checkpoint lógico divergente')
    require(cp['world_id']=='eidoryn' and cp['revision']==cp['state']['revision']==h['revision'] and cp['last_chapter_id']==h['last_committed_chapter'],'Autoridade divergente')
    require(cp['event_count']==cp['state']['event_count'] and cp['last_event_hash']==cp['state']['last_event_hash'],'Eventos divergentes')
    canon=read('capitulo_'+h['last_committed_chapter']+'.md',h['file_hashes'][h['last_committed_chapter']+'_md_sha256'])
    idx=obj('05_INDICE_RASCUNHOS_V4_5.json',h['resume_cursor']['index_sha256']);require(idx['canon_revision']==h['revision'] and idx['checkpoint_sha256']==h['checkpoint_sha256'],'Índice incompatível')
    drafts=[]
    for d in idx['drafts']:
        require(d['status']=='DRAFT_NON_CANON' and d['base_revision']==h['revision'],'Classificação de rascunho incompatível')
        b=read(d['file_name'],d['sha256']);drafts.append({'id':d['id'],'status':d['status'],'sha256':d['sha256'],**({'literal':b.decode('utf-8')} if include_literal else {})})
    require(h['drafts_not_canon']==[d['id'] for d in drafts],'HEAD/índice divergente')
    last=idx['drafts'][-1];snap=obj(last['continuity_file_name'],last['continuity_sha256']);require(snap['status']=='DRAFT_NON_CANON' and snap['base_canon_revision']==h['revision'] and snap['chapter']['prose_sha256']==last['sha256'],'Continuidade divergente')
    menu=obj('ESCOLHAS_RETOMADA.json',h['resume_cursor']['menu_sha256']);require(menu['status']=='PROPOSTA_NAO_SELECIONADA' and menu['basis_sha256']==last['sha256'] and menu['selected'] is None,'Menu incompatível');validate_new_options(menu['options'])
    require(h['resume_cursor']['chapter']==last['id'] and h['resume_cursor']['last_scene']==snap['last_scene'],'Cursor divergente')
    return {'authority':'Drive canonical HEAD; draft cursor separate','revision':h['revision'],'head_sha256':h['head_sha256'],'canonical_state':cp['state'],'canonical_literal':canon.decode('utf-8') if include_literal else None,'drafts':drafts,'last_narrated':snap['last_scene'],'draft_context':{k:snap[k] for k in ('characters','inventory_and_economy','open_threads','authorized_actions_in_order')},'options':menu,'next_choice':None,'write_performed':False,'remote_authentication':'connector/operator; not established by this CLI'}

def capture_choice(menu, *, option, literal, source, expected_menu_hash):
    """Bind explicit literal choice to the displayed menu, never imply authenticity."""
    require(digest(menu)==expected_menu_hash,'Menu mudou')
    require(menu['selected'] is None,'Menu já selecionado')
    nonempty(literal);nonempty(source);validate_new_options(menu['options'])
    ids={o['id'] for o in menu['options']};require(option in ids|{'free'},'Escolha inexistente')
    return {'option':option,'literal':literal,'source':source,'menu_hash':expected_menu_hash,'receipt_type':'OPERATOR_CAPTURE_ONLY','approval_of_prior_chapters':False,'canon_advanced':False}
