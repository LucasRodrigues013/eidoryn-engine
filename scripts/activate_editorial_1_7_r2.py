"""Prospective reseal of approved 1.7.0-r2 policies, no history rewrite."""
from pathlib import Path
from copy import deepcopy
import sys
from eidoryn import github_store as g,runtime as r,legendary as l
from eidoryn.core import require
def main(root,base):
    root=Path(root);base=Path(base)
    prior=g.verify(base);old,_,idx,snap,menu,prose=g.load_head(base)
    require(old['editorial_version']=='1.7.0' and old['resume_cursor']['chapter']=='cap027','Base diferente da auditada')
    for p in (g.HEAD,g.MOTOR,g.RESUME):require(g.read(root,p)==g.read(base,p),'Estado alterado')
    for folder in (r.REQUEST,r.PREP,g.INBOX):
        for path in (root/folder).glob('cap*.json'):
            require((root/g.RECEIPTS/path.name).is_file(),'Rodada pendente: '+path.name)
    # Verify old historical requests/inbox exactly, before resealing policy.
    require(r.prepare_pending(base)==[] and g.process(base)==[],'Base possui trabalho pendente')
    h=deepcopy(old)
    allowed={'editorial','legendary_plan','legendary_operations','runtime_instructions'}
    for k,v in old['sources'].items():
        if k in allowed:h['sources'][k]=g.ref(root,v['path'])
        else:g.read_ref(root,v)
    h['previous_head_sha256']=old['head_sha256']
    h['editorial_refinement']={'revision':'1.7.0-r2','chapter_after':'cap027','previous_head_sha256':old['head_sha256'],'canon_advanced':False}
    h=g.sealed(h);g.put(root,g.HEAD,g.encode(h),True)
    g.put(root,g.RESUME,g.encode(g.packet(root)),True)
    after=g.verify(root);new,_,idx2,snap2,menu2,prose2=g.load_head(root)
    require((idx,snap,menu,prose)==(idx2,snap2,menu2,prose2),'História alterada')
    require(new['canonical']==old['canonical'] and new['resume_cursor']==old['resume_cursor'] and new['drafts_not_canon']==old['drafts_not_canon'],'Cursor ou cânone alterado')
    require(r.prepare_pending(root)==[] and g.process(root)==[],'Migração produziu rodada')
    assert g.packet(root)['legendary']['policy']['editorial_revision']=='1.7.0-r2'
    print({'previous':prior,'current':after,'revision':'1.7.0-r2'})
if __name__=='__main__':main(*sys.argv[1:])
