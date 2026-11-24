import sys,json,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
sys.path.insert(0,str(ROOT/'scripts'))
import chronicle as C
from continuity import find_lore,scene_bundle
from upgrade_catalog_v4 import upgrade
from director import generate_and_commit

class V4CanonTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/'eidoryn.sqlite3';C.start_db(self.db)
 def tearDown(self):self.tmp.cleanup()
 def test_exact_count_and_new_anchors(self):
  r=C.audit_pack();self.assertEqual(r['entities'],306)
  self.assertEqual(r['public_catalog_additions'],{'locations':80,'factions':34,'species':30,'artifacts':10,'situations':8})
 def test_pre_game_stays_pre_game(self):
  info=C.info(self.db)
  self.assertEqual((info['revision'],info['turns'],info['events']),(0,0,0))
  self.assertEqual(info['calendar']['day'],17);self.assertEqual(info['calendar']['month'],'Brotar')
 def test_new_locations_exist_in_ledger(self):
  with C.db_session(self.db) as c:
   for n in ('loc_v4_lumestra','loc_v4_laranjeiras_de_orno','loc_v4_ilhota_da_cancao_curta','fac_v4_conselho_dos_sete_sinos'):
    self.assertIsNotNone(C.entity(c,n),n)
 def test_five_skills_keep_meaning(self):
  w=json.loads((ROOT/'data/worldpack_v3.json').read_text())
  self.assertEqual([s['original_inspiration'] for s in w['skills']],['METEOR','TIME STOP','DRAGON LORD','CREATION','INFINITE TREASURY'])
  self.assertIn('comand', (ROOT/'docs/ERRATA_PODERES_V3.md').read_text().lower())
 def test_public_context_never_loads_director_envelopes(self):
  secret=json.loads((ROOT/'director/ENVELOPES_NAO_EXPLORADOS.json').read_text())
  context=scene_bundle(self.db,'temos mapas e Aruun',viewer='player')
  serialized=json.dumps(context,ensure_ascii=False)
  for rec in secret['unknown_regional_envelopes']:
   self.assertNotIn(rec['internal_name'],serialized)
 def test_public_search_expanded(self):
  r=find_lore('Guardiões do Dique',limit=30)
  self.assertTrue(any(x['record'].get('id')=='fac_v4_guardioes_do_dique_veyra' for x in r))
 def test_no_duplicate_ids(self):
  d=json.loads((ROOT/'data/v4/world_extension_v4.json').read_text())
  self.assertEqual(len(d['entities']),len({e['id'] for e in d['entities']}))
 def test_mysteries_have_three_clue_channels(self):
  d=json.loads((ROOT/'data/v4/world_extension_v4.json').read_text())
  self.assertTrue(all(len(x['clue_channels'])==3 for x in d['situations']))
 def test_catalog_upgrade_preserves_chain(self):
  with C.db_session(self.db) as c:
   for e in json.loads((ROOT/'data/v4/world_extension_v4.json').read_text())['entities']:
    c.execute('DELETE FROM entities WHERE id=?',(e['id'],))
   C.put(c,'edition','3.0.0')
  res=upgrade(self.db)
  self.assertEqual(res['entities_new'],114)
  self.assertTrue(Path(res['backup']).exists())
  self.assertEqual(C.info(self.db)['revision'],0)
  self.assertTrue(C.replay_verify(self.db)['projection_replay_verified'])
  self.assertTrue(upgrade(self.db)['already_current'])
 def test_protagonist_profile_event_v4(self):
  text='A manhã tinha cheiro de chuva. Um guarda folheava recibos enquanto a cidade acordava. '+('Diante do rio e dos sinos, as pessoas compravam frutas e carregavam sacas de farinha. '*5)
  payload={'turn_id':'perfil-1','expected_revision':0,'scene':{'day':16,'minute':440,'location_id':'loc_passagem','text':text},'events':[{'kind':'start_campaign','payload':{'name':'Ari','skill_id':'skill_bond','location_id':'loc_passagem','profile':{'personality':'calmo e irônico','appearance':'cabelo escuro'}}},{'kind':'chronicle','payload':{'title':'Abertura','summary':'Chegada a Orvald'}}]}
  result=C.submit(self.db,payload)
  self.assertEqual(result['revision'],1)
  with C.db_session(self.db) as c:
   row=c.execute('SELECT base FROM entities WHERE id=?',('pc_main',)).fetchone()
   self.assertEqual(json.loads(row['base'])['profile']['personality'],'calmo e irônico')
  self.assertTrue(C.replay_verify(self.db)['projection_replay_verified'])
 def test_profile_does_not_accept_untrusted_keys(self):
  with self.assertRaises(C.RuleError):
   C.submit(self.db,{'turn_id':'bad','expected_revision':0,'scene':{'day':16,'minute':440,'location_id':'loc_passagem','text':'abc'},'events':[{'kind':'start_campaign','payload':{'name':'Ari','skill_id':'skill_bond','location_id':'loc_passagem','profile':{'database_password':'not safe'}}}]})
  self.assertEqual(C.info(self.db)['revision'],0)
 def test_local_map_assets_exist(self):
  for name in ('ATLAS_PUBLICO_843','FRONTEIRAS_NAO_CARTOGRAFADAS','ORVALD_MAPA_URBANO'):
   self.assertGreater((ROOT/'maps/v4'/(name+'.png')).stat().st_size,20_000)
   self.assertGreater((ROOT/'maps/v4'/(name+'.svg')).stat().st_size,1_000)
 def test_no_unstarted_story_in_demo(self):
  self.assertIn('NÃO CANÔNICA',(ROOT/'docs/v4/05_DIRECAO_LITERARIA_E_CENAS.md').read_text())
  self.assertEqual(C.info(self.db)['events'],0)

if __name__=='__main__': unittest.main()
