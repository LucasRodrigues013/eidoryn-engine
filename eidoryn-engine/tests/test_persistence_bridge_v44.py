import unittest,sys,pathlib,json,copy,tempfile
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'engine'))
from persistence_bridge_v44 import *
class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.cp=json.loads((pathlib.Path(__file__).resolve().parents[2]/'checkpoints'/'checkpoint_rev000.json').read_text('utf8'))
        self.packet={'chapter_id':'cap001','title':'O Peso do Mundo','base_revision':0,
          'player_confirmed_closure':True,'player_confirmed_creation':True,'confirmation_source':'pdf:page-8-player',
          'scene_markdown':'Uma cena com descrição e escolha livre. '+('x'*80),
          'chronicle_entry':'## Capítulo 1: Elion conheceu Tessa e obteve informações locais.',
          'events':[{'id':'evt001','source':'pdf:page-8','fact_class':'observed','description':'Chegada'}],
          'location':'Ponte de Orvald','time':'manhã após 07h20',
          'protagonist':{'name':'Elion','age':29,'selected_skill':'CREATION'}}
    def test_baseline_hash(self):verify_base(self.cp)
    def test_creation_requires_consent(self):
        self.packet['player_confirmed_creation']=False
        with self.assertRaises(CanonGateError):build_candidate(self.cp,self.packet)
    def test_candidate(self):
        x=build_candidate(self.cp,self.packet)
        self.assertEqual(x['revision'],1);self.assertEqual(x['state']['protagonist']['name'],'Elion')
        self.assertEqual(x['status'],'ACTIVE'); verify_base(x)
    def test_stale_revision(self):
        self.packet['base_revision']=99
        with self.assertRaises(CanonGateError):build_candidate(self.cp,self.packet)
    def test_no_xp(self):
        self.packet['state_patch']={'xp':99}
        with self.assertRaises(CanonGateError):build_candidate(self.cp,self.packet)
    def test_no_commit_on_missing_closure(self):
        self.packet['player_confirmed_closure']=False
        with self.assertRaises(CanonGateError):build_candidate(self.cp,self.packet)
    def test_write_receipt_staged_only(self):
        with tempfile.TemporaryDirectory() as t:
            r=write_candidate(self.cp,self.packet,pathlib.Path(t))
            self.assertEqual(r['status'],'STAGED_ONLY_NOT_COMMITTED_TO_CLOUD')
            self.assertTrue((pathlib.Path(t)/'09_CHECKPOINT_CANONICO.json').exists())
if __name__=='__main__':unittest.main()

class SessionTests(unittest.TestCase):
    def setUp(self):
        self.cp=json.loads((pathlib.Path(__file__).resolve().parents[2]/'checkpoints'/'checkpoint_rev000.json').read_text('utf8'))
        self.s={'session_id':'20261110_001','chapter_id':'cap001','base_revision':0,
          'source_chat_reference':'https://chatgpt.com/share/example','narrated_text':'Uma cena continua no bairro de Orvald. '+('Cena '*20),
          'last_location':'Ponte de Orvald','last_time_label':'manhã após 07h20',
          'player_decisions':['procurar informações']}
    def test_draft_never_advances_canon(self):
        with tempfile.TemporaryDirectory() as t:
            r=write_session_snapshot(self.cp,self.s,pathlib.Path(t))
            self.assertTrue(r['status'].startswith('STAGED_DRAFT'))
            self.assertEqual(self.cp['revision'],0)
    def test_stale_draft_fails(self):
        self.s['base_revision']=123
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(CanonGateError):write_session_snapshot(self.cp,self.s,pathlib.Path(t))
    def test_draft_id_conflict_fails(self):
        with tempfile.TemporaryDirectory() as t:
            write_session_snapshot(self.cp,self.s,pathlib.Path(t))
            self.s['narrated_text']='Outra história não compatível. '+('Outra '*20)
            with self.assertRaises(CanonGateError):write_session_snapshot(self.cp,self.s,pathlib.Path(t))
