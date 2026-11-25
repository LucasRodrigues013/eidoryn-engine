"""Issue #3: prospective reseal; preserves all historical chapter bytes."""
from pathlib import Path
from copy import deepcopy
import sys
from eidoryn import github_store as g, runtime as r
from eidoryn.core import require

def main(root,base):
    root,base=Path(root),Path(base)
    old,_,idx,snap,menu,prose=g.load_head(base)
    require(old['resume_cursor']['chapter']=='cap030','Cursor inesperado')
    for p in (g.HEAD,g.MOTOR,g.RESUME):require(g.read(root,p)==g.read(base,p),'Estado alterado antes da migração')
    req_path=r.REQUEST+'cap031.json'; prep_path=r.PREP+'cap031.json'
    req=g.obj(base,req_path); prep=g.obj(base,prep_path)
    require(req['choice']['literal']=='duelo_guardiao' and req['expected_head_sha256']==old['head_sha256'],'Escolha pendente divergente')
    require(not (root/g.INBOX/'cap031.json').exists() and not (root/g.RECEIPTS/'cap031.json').exists(),'Rodada já narrada')
    for p in (req_path,prep_path):
        require(g.read(root,p)==g.read(base,p),'Preparação original alterada')
        target='campaign/rejected/issue003_pre_hotfix_'+Path(p).parent.name+'_cap031.json'
        g.put(root,target,g.read(root,p));(root/p).unlink()
    h=deepcopy(old)
    h['sources']['runtime_runtime_module']=g.ref(root,r.MODULE)
    h['previous_head_sha256']=old['head_sha256']
    h['runtime_hotfix']={'issue':3,'revision':'expedition-conflicts.1','chapter_after':'cap030','previous_head_sha256':old['head_sha256'],'canon_advanced':False}
    h=g.sealed(h);g.put(root,g.HEAD,g.encode(h),True)
    g.put(root,g.RESUME,g.encode(g.packet(root)),True)
    new_req={**req,'expected_head_sha256':h['head_sha256']}
    g.put(root,req_path,g.encode(new_req))
    require(len(r.prepare_pending(root))==1,'Nova preparação não criada')
    new=g.obj(root,prep_path)
    require(new['brief']['intent']==req['choice']['intent'] and new_req['choice']==req['choice'],'Autorização alterada')
    require(r.prepare_pending(root)==[] and g.process(root)==[],'Migração produziu narrativa')
    after=g.verify(root);nh,_,idx2,snap2,menu2,prose2=g.load_head(root)
    require((idx,snap,menu,prose)==(idx2,snap2,menu2,prose2),'História alterada')
    require(nh['canonical']==old['canonical'] and nh['resume_cursor']==old['resume_cursor'] and nh['drafts_not_canon']==old['drafts_not_canon'],'Cânone ou cursor alterado')
    for folder in (g.DRAFT,g.RECEIPTS,r.REQUEST,r.PREP,g.INBOX):
        for p in (base/folder).glob('*'):
            if p.is_file() and p.name!='cap031.json':
                require(g.read(base,str(p.relative_to(base)))==g.read(root,str(p.relative_to(base))),'Histórico alterado: '+p.name)
    packet=g.packet(root)
    actor=r.expedition_adversary_id('santuario_ultimo_alvorecer','Guardião autômato de basalto e metal')
    require(actor in r.projection(packet)['actors'],'Adversário não projetado')
    print({'verified':after,'adversary_id':actor,'preparation':new['preparation_sha256'],'history_unchanged':True})
if __name__=='__main__':main(*sys.argv[1:])
