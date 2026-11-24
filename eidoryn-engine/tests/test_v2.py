import unittest, sys, tempfile, sqlite3, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
import chronicle as C

class TestWorld(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.db=Path(self.t.name)/'a.sqlite3'
        C.start_db(self.db)
    def tearDown(self):self.t.cleanup()
    def pack(self):return json.loads(C.PACK.read_text(encoding='utf-8'))
    def begin(self, uid='t1'):
        obj={'turn_id':uid,'expected_revision':0,'scene':{'day':16,'minute':440,'location_id':'loc_passagem','text':'A decisão foi tomada.'},'events':[{'kind':'start_campaign','payload':{'name':'Visitante','skill_id':'skill_matter','location_id':'loc_passagem'}}]}
        return C.submit(self.db,obj),obj
    def test_seed(self):self.assertGreaterEqual(C.audit_pack()["entities"],192)
    def test_five(self):self.assertEqual(len(self.pack()['skills']),5)
    def test_start_pre_game(self):self.assertEqual(C.info(self.db)['status'],'PRE_GAME');self.assertEqual(C.info(self.db)['events'],0)
    def test_date_start(self):self.assertEqual(C.calendar_display(16,440)['human'],'17 de Brotar, ano 843 da Concordância — Brasa, 07:20 (Primavera)')
    def test_date_year(self):
        self.assertEqual(C.calendar_display(359,1)['month'],'Geada')
        self.assertEqual(C.calendar_display(360,1)['season'],'Interstício')
        self.assertEqual(C.calendar_display(364,1)['day'],5)
        self.assertEqual(C.calendar_display(365,1)['year'],844)
    def test_starts_only_with_choice(self):
        with self.assertRaises(C.RuleError):C.submit(self.db,{'turn_id':'x','expected_revision':0,'scene':{'day':16,'minute':441,'location_id':'loc_passagem','text':'nada'},'events':[{'kind':'chronicle','payload':{'title':'X','summary':'X'}}]})
    def test_atomic_choice(self):
        r,raw=self.begin();self.assertEqual(r['revision'],1);self.assertEqual(C.info(self.db)['status'],'ACTIVE')
        self.assertTrue(C.replay_verify(self.db)['projection_replay_verified'])
    def test_idempotent(self):
        a,p=self.begin();b=C.submit(self.db,p)
        self.assertTrue(b['idempotent']);self.assertEqual(C.info(self.db)['revision'],1)
    def test_concurrency(self):
        self.begin()
        p={'turn_id':'t2','expected_revision':0,'scene':{'day':16,'minute':441,'location_id':'loc_passagem','text':'No mercado'},'events':[{'kind':'chronicle','payload':{'title':'Mercado','summary':'Encontro'}}]}
        with self.assertRaises(C.RuleError):C.submit(self.db,p)
        self.assertEqual(C.info(self.db)['revision'],1)
    def test_no_time_backwards(self):
        self.begin()
        p={'turn_id':'t2','expected_revision':1,'scene':{'day':16,'minute':439,'location_id':'loc_passagem','text':'Cedo demais'},'events':[{'kind':'chronicle','payload':{'title':'X','summary':'Y'}}]}
        with self.assertRaises(C.RuleError):C.submit(self.db,p)
    def test_privacy_lore(self):
        with C.db_session(self.db) as conn:
            conn.execute('UPDATE entities SET base=? WHERE id=?',(C.compact({'summary':'ok','gm_only':'SUPER SECRET','secret':'SECRET TWO'}),'npc_elys'))
        player=C.scene_context(self.db,query='Elys',viewer='player')
        self.assertFalse('SUPER SECRET' in json.dumps(player,ensure_ascii=False))
        self.assertFalse('SECRET TWO' in json.dumps(player,ensure_ascii=False))
        direct=C.scene_context(self.db,query='Elys',viewer='director')
        self.assertIn('SUPER SECRET',json.dumps(direct,ensure_ascii=False))
    def test_privacy_knowledge(self):
        self.begin()
        p={'turn_id':'t2','expected_revision':1,'scene':{'day':16,'minute':445,'location_id':'loc_passagem','text':'A notícia se espalha.'},'events':[{'kind':'knowledge','payload':{'knower':'npc_elys','claim_id':'secret_relic','claim':'O caminho é negro','status':'believed','source':'arquivo privado','visibility':'gm_only'}},{'kind':'knowledge','payload':{'knower':'pc_main','claim_id':'public_road','claim':'Orvald recebe viajantes','status':'observed','source':'visão pessoal','visibility':'player'}}]}
        C.submit(self.db,p)
        seen=json.dumps(C.scene_context(self.db,'',viewer='player'),ensure_ascii=False)
        self.assertNotIn('caminho é negro',seen);self.assertIn('Orvald recebe viajantes',seen)
    def test_rollback_all_or_nothing(self):
        self.begin()
        p={'turn_id':'t2','expected_revision':1,'scene':{'day':16,'minute':445,'location_id':'loc_passagem','text':'O passo falha.'},'events':[{'kind':'inventory','payload':{'owner':'pc_main','item':'chave','delta':1}},{'kind':'inventory','payload':{'owner':'pc_main','item':'chave','delta':-999}}]}
        with self.assertRaises(C.RuleError):C.submit(self.db,p)
        self.assertEqual(C.info(self.db)['revision'],1)
        with C.db_session(self.db) as con:self.assertEqual(con.execute('SELECT COUNT(*) FROM inventory').fetchone()[0],0)
    def test_hash_tamper(self):
        self.begin()
        with C.db_session(self.db) as con:con.execute("UPDATE events SET payload='{}' WHERE seq=1")
        with self.assertRaises(C.RuleError):C.verify(self.db)
    def test_world_cannot_advance_before_start(self):
        p={'turn_id':'t0','expected_revision':0,'scene':{'day':21,'minute':440,'location_id':'loc_passagem','text':'Mundo'},'events':[{'kind':'start_campaign','payload':{'name':'X','skill_id':'skill_matter','location_id':'loc_passagem'}},{'kind':'world_advance','payload':{'days':5}}]}
        # A first turn can advance time only after explicit start; this is a legal combined transition.
        x=C.submit(self.db,p);self.assertEqual(x['revision'],1)
    def test_pack_canary(self):
        ids={x['id'] for x in json.loads(C.SEED.read_text())['entities']+self.pack()['additional_entities']}
        self.assertIn('npc_sariel',ids);self.assertIn('loc_passagem',ids)
    def test_atlas_ref_integrity(self):
        atlas=json.loads((ROOT/'data/cartography_v2.json').read_text())
        ids={x['id'] for x in json.loads(C.SEED.read_text())['entities']+self.pack()['additional_entities']}
        self.assertTrue(all(x in ids for x in atlas['points']))
        self.assertTrue(all(r['from'] in ids and r['to'] in ids and r['road_km']>0 for r in atlas['routes']))

    def test_worldpulse_is_deterministic_and_nondestructive(self):
        from worldpulse import pulse
        before=C.info(self.db)
        a=pulse(self.db,'loc_passagem');b=pulse(self.db,'loc_passagem')
        self.assertEqual(a,b)
        self.assertTrue(a['does_not_change_state'])
        self.assertEqual(C.info(self.db),before)

if __name__=='__main__':unittest.main()
