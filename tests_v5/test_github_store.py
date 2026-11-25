import copy, json, shutil, tempfile, unittest
from pathlib import Path
from eidoryn.github_store import *
from eidoryn.core import RuleError

ROOT=Path(__file__).resolve().parents[1]
class GitHubStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.r=Path(self.tmp.name)
        # Use the migration baseline, not the ever-changing live campaign.
        # This avoids tests depending on the future cursor, pending threads, or inbox.
        h=obj(ROOT,'campaign/migration/HEAD_GITHUB_BASE.json')
        c=h['resume_cursor']; idx=json_ref(ROOT,c['index'])
        refs={r['path'] for r in h['canonical'].values()}|{r['path'] for r in h['sources'].values()}|{c[k]['path'] for k in ('index','menu','continuity','prose')}|{MOTOR}
        for d in idx['drafts']:
            for x in (d,d.get('prior_part1',{})):
                for k in ('file_name','continuity_file_name'):
                    if k in x: refs.add(DRAFT+x[k])
        for p in refs: put(self.r,p,read(ROOT,p))
        motor=obj(self.r,MOTOR); motor['editorial_version']=h['editorial_version']; motor['engine_version']=h['engine_version']; put(self.r,MOTOR,encode(motor),True)
        put(self.r,HEAD,encode(h)); put(self.r,RESUME,encode(packet(self.r)))
        h,_,_,s,m,_=load_head(self.r); self.h=h; self.s=s; self.m=m
        ch=f'cap{chapter_num(h["resume_cursor"]["chapter"])+1:03}'
        nxt=copy.deepcopy(s); nxt['chapter']['id']=ch; nxt['last_scene']['scene_id']=ch+'_scene01'; nxt['last_scene']['title']='TESTE ISOLADO — NÃO É CÂNONE'
        nxt['last_scene']['next_scene_not_started']=True
        nxt['authorized_actions_in_order'].append('TESTE ISOLADO')
        self.sub={'schema':'eidoryn/chapter-submission/1.0','expected_head_sha256':h['head_sha256'],'chapter':ch,'canon_promotion':False,'choice':{'literal':'TESTE ISOLADO','source':'unittest synthetic fixture, never real player choice','receipt_type':'OPERATOR_CAPTURE_ONLY','menu_sha256':h['resume_cursor']['menu']['sha256'],'option':m['options'][0]['id'] if m['options'] else 'free','intent':'TESTE ISOLADO'},'prose':'# TESTE ISOLADO\n\nNão é narrativa real.\n','snapshot':nxt,'next_menu':{'status':'PROPOSTA_NAO_SELECIONADA','selected':None,'free_action':True,'options':[{'id':str(i),'intent':f'Intent {i}','gain':f'Gain {i}','risk':f'Risk {i}','consequence':f'Consequence {i}'} for i in range(4)]},'audit':{'editorial_version':'1.5','powers_preserved':True,'agency_preserved':True,'intent':'Teste','time_interval':'Teste','material_progress':'Teste','stop_reason':'Teste','inventory_changes':[],'knowledge_changes':[],'relationship_changes':[],'world_changes':[],'resolved_threads':[]}}
    def tearDown(self): self.tmp.cleanup()
    def assert_rejected(self,sub):
        before=read(self.r,HEAD)
        with self.assertRaises((RuleError,KeyError,TypeError)): apply(self.r,sub)
        self.assertEqual(before,read(self.r,HEAD))
    def test_current(self): self.assertEqual(verify(self.r)['chapter'],self.h['resume_cursor']['chapter'])
    def test_atomic_files_and_resume(self):
        old_checkpoint=read_ref(self.r,self.h['canonical']['checkpoint']); result=apply(self.r,self.sub)
        self.assertEqual(result['chapter'],self.sub['chapter']); self.assertEqual(result['revision'],self.h['revision']); self.assertEqual(read_ref(self.r,self.h['canonical']['checkpoint']),old_checkpoint); self.assertEqual(packet(self.r)['last_literal'],self.sub['prose']); self.assertIsNone(packet(self.r)['menu']['selected']); self.assertEqual(verify(self.r),result)
    def test_stale(self): self.sub['expected_head_sha256']='0'*64; self.assert_rejected(self.sub)
    def test_duplicate(self): apply(self.r,self.sub); self.assert_rejected(self.sub)
    def test_skip(self): self.sub['chapter']='cap999'; self.assert_rejected(self.sub)
    def test_wrong_menu(self): self.sub['choice']['menu_sha256']='0'*64; self.assert_rejected(self.sub)
    def test_unknown_choice(self): self.sub['choice']['option']='invalid'; self.assert_rejected(self.sub)
    def test_promotion(self): self.sub['canon_promotion']=True; self.assert_rejected(self.sub)
    def test_knowledge_rollback(self): self.sub['snapshot']['new_knowledge']=[]; self.assert_rejected(self.sub)
    def test_missing_character(self): self.sub['snapshot']['characters']=[]; self.assert_rejected(self.sub)
    def test_pending_loss(self): self.sub['snapshot']['open_threads']=[]; self.assert_rejected(self.sub)
    def test_invalid_menu(self): self.sub['next_menu']['options']=[]; self.assert_rejected(self.sub)
    def test_tampered_prose(self):
        p=self.r/self.h['resume_cursor']['prose']['path']; p.write_text('changed');
        with self.assertRaises(RuleError): verify(self.r)
    def test_idempotent_process(self):
        p=self.r/INBOX/(self.sub['chapter']+'.json'); p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(encode(self.sub)); self.assertEqual(len(process(self.r)),1); self.assertEqual(process(self.r),[])
        self.sub['prose']+='altered'; p.write_bytes(encode(self.sub));
        with self.assertRaises(RuleError): process(self.r)
    def test_time_rollback(self):
        self.sub['snapshot']['last_scene']['local_time']='00:00'; self.assert_rejected(self.sub)
    def test_bad_resume(self):
        (self.r/RESUME).write_text('{}');
        with self.assertRaises(RuleError): verify(self.r)
if __name__=='__main__': unittest.main()
