import json,unittest,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
from literary_audit import audit_power_sources,review_scene

class V42PowerNarrativeTests(unittest.TestCase):
    def test_all_five_powers_in_policy(self):
        p=json.loads((ROOT/'data/policies/power_contract_v4_2.json').read_text(encoding='utf8'))
        self.assertEqual([x['name'] for x in p['skills']],['METEOR','TIME STOP','DRAGON LORD','CREATION','INFINITE TREASURY'])
    def test_dragon_lord_actual_command(self):
        x=json.loads((ROOT/'data/worldpack_v3.json').read_text(encoding='utf8'))
        s=next(x for x in x['skills'] if x['id']=='skill_bond')
        self.assertIn('Comandar',s['promise'])
        self.assertIn('obedecem',s['rule'])
    def test_rebuilder_cannot_restore_soft_nerf(self):
        self.assertTrue(audit_power_sources()['passed'],audit_power_sources())
    def test_active_directors_include_addendum(self):
        for f in ['engine/director.py','engine/runner.py']:
            self.assertIn('09_DIRECAO_LITERARIA_OP_V4_2.md',(ROOT/f).read_text(encoding='utf8'))
    def test_no_protagonist_prematurely_created(self):
        p=json.loads((ROOT/'data/policies/power_contract_v4_2.json').read_text(encoding='utf8'))
        self.assertFalse(p['pre_game']['protagonist_created'])
        self.assertIsNone(p['pre_game']['skill_selected'])
    def test_editorial_warnings_do_not_hardblock_good_scene(self):
        s='A cidade acordava. — Não aceito esse preço — retrucou a ferreira. '+('O sino bateu, e o mercado respondeu com risadas. '*12)
        self.assertTrue(review_scene(s,options=['Ficar','Partir','Explorar'])['passed_preflight'])
    def test_identifies_potential_dragon_lord_nerf(self):
        s='Ele precisava ganhar a confiança dos dragões para comandá-los.'
        self.assertFalse(review_scene(s,skill_id='skill_bond')['passed_preflight'])
    def test_explicit_dragon_nerf_never_committed(self):
        import tempfile
        from director import generate_and_commit
        from chronicle import start_db,info,RuleError
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/'story.sqlite3'
            start_db(db)
            def bad_narrator(_messages):
                return {
                    'title':'Ensaio inválido',
                    'scene_text': 'Ele precisava ganhar a confiança dos dragões para comandá-los. '+('Orvald acordava na manhã. '*20),
                    'summary':'Texto apenas de ensaio',
                    'absolute_day':16, 'minute':440,'location_id':'loc_passagem','viewpoint':'player',
                    'options':[],'image_prompt':'','changes':[]
                }
            with self.assertRaises(RuleError):
                generate_and_commit(db,'Começar',protagonist_name='Teste',skill_choice='skill_bond',narrator=bad_narrator)
            self.assertEqual(info(db)['revision'],0)
            self.assertEqual(info(db)['turns'],0)
    def test_no_automatic_quest_or_system_comments(self):
        s=(ROOT/'docs/v4/09_DIRECAO_LITERARIA_OP_V4_2.md').read_text(encoding='utf8')
        self.assertIn('não',s.lower()); self.assertIn('vitória',s.lower())
    def test_no_foreign_saga_in_world_seed(self):
        for f in ['data/worldpack_v3.json','data/world_seed_v2.json']:
            self.assertNotIn('Três Arcos',(ROOT/f).read_text(encoding='utf8'))

if __name__=='__main__':unittest.main()
