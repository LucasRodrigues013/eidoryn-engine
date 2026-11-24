import unittest,sys,tempfile,os,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
import chronicle as C
from continuity import scene_bundle,find_lore,redacted
from director import generate_and_commit
from safecommit import commit
from travel import validate_travel

class V3Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/'a.sqlite';C.start_db(self.db)
 def tearDown(self):self.tmp.cleanup()
 def sample(self,skill='skill_matter',location='loc_passagem',day=16,minute=440,changes=None):
  return {'title':'O rio e a primeira manhã','scene_text':('O chão de pedra guardava a umidade da chuva. Um padeiro discutia com um guarda a respeito de farinha e estrada. O rio passava sob a ponte enquanto a cidade acordava; ninguém esperava pelo viajante. '+('O cheiro de pão quente se misturava ao vento do sul. '*10)+'CREATION. '+('Uma criança ria junto aos carros de grãos. '*10)),
   'summary':'O viajante desperta na passagem enquanto a cidade se ocupa de sua rotina.',
   'absolute_day':day,'minute':minute,'location_id':location,'viewpoint':'player',
   'options':['Conversar com o padeiro','Observar a ponte','Caminhar em silêncio'],
   'image_prompt':'Ilustração anime original da Ponte de Orvald na primavera, carroças e rio ao amanhecer',
   'changes':changes or []}
 def test_extended_entity_count(self):self.assertGreaterEqual(C.audit_pack()['entities'],192)
 def test_no_start_without_choice(self):
  with self.assertRaises(C.RuleError):generate_and_commit(self.db,'Abro os olhos',narrator=lambda m:self.sample())
 def test_first_turn_commit_and_replay(self):
  res=generate_and_commit(self.db,'Abro os olhos',protagonist_name='Lucas',skill_choice='skill_matter',narrator=lambda m:self.sample())
  self.assertTrue(res['saved']);self.assertEqual(C.info(self.db)['revision'],1)
  self.assertTrue(C.replay_verify(self.db)['projection_replay_verified'])
  context=scene_bundle(self.db,'ponte');self.assertIn('O chão de pedra',context['recent_scenes'][0]['text'])
 def test_exact_one_power(self):
  self.test_first_turn_commit_and_replay()
  with self.assertRaises(C.RuleError):generate_and_commit(self.db,'Quero outro poder',skill_choice='skill_gap',narrator=lambda m:self.sample(day=16,minute=460))
 def test_invalid_fake_location_blocks_entire_scene(self):
  a=self.sample(location='loc_nao_existe')
  with self.assertRaises(C.RuleError):generate_and_commit(self.db,'Começar',skill_choice='skill_matter',protagonist_name='Lucas',narrator=lambda m:a)
  self.assertEqual(C.info(self.db)['revision'],0)
 def test_new_settlements_in_database(self):
  with C.db_session(self.db) as c:
   for i in ('loc_pedra_salgada','loc_porto_serena','loc_raiz_quieta','loc_ferro_cantante'):
    self.assertIsNotNone(C.entity(c,i))
 def test_query_world_lore(self):
  r=find_lore('marés farol')
  self.assertTrue(r)
 def test_nested_secrecy(self):
  clean=redacted({'public':{'nested':{'gm_only':'NÃO MOSTRAR','name':'aberto'}},'director_x':12})
  self.assertNotIn('NÃO MOSTRAR',json.dumps(clean,ensure_ascii=False))
 def test_compiled_context_contains_location(self):
  d=scene_bundle(self.db,'Orvald')
  self.assertEqual(d['location_id'],'loc_passagem')
  self.assertIn('loc_passagem',[r['id'] for r in d['focused_entities']])
 def test_travel_faster_than_physics_rejected(self):
  generate_and_commit(self.db,'Inicio',protagonist_name='Lucas',skill_choice='skill_matter',narrator=lambda m:self.sample())
  r=self.sample(location='loc_haven',minute=480,changes=[{'kind':'move','payload_json':json.dumps({'entity_id':'pc_main','to':'loc_haven','duration_minutes':20,'means':'a pé'}),'reason':'pessoa caminhou'}])
  with self.assertRaises(C.RuleError):generate_and_commit(self.db,'Caminho para Havendre',narrator=lambda m:r)
  self.assertEqual(C.info(self.db)['revision'],1)
 def test_unknown_route_requires_evidence(self):
  generate_and_commit(self.db,'Inicio',protagonist_name='Lucas',skill_choice='skill_matter',narrator=lambda m:self.sample())
  r=self.sample(location='loc_pedra_salgada',minute=500,changes=[{'kind':'move','payload_json':json.dumps({'entity_id':'pc_main','to':'loc_pedra_salgada','duration_minutes':10,'means':'a pé'}),'reason':'mudou'}])
  with self.assertRaises(C.RuleError):generate_and_commit(self.db,'Vou à vila',narrator=lambda m:r)
 def test_new_location_scene_requires_move(self):
  generate_and_commit(self.db,'Inicio',protagonist_name='Lucas',skill_choice='skill_matter',narrator=lambda m:self.sample())
  with self.assertRaises(C.RuleError):generate_and_commit(self.db,'Estou em Havendre',narrator=lambda m:self.sample(location='loc_haven',minute=445))
 def test_fake_future_day_needs_advancement(self):
  generate_and_commit(self.db,'Inicio',protagonist_name='Lucas',skill_choice='skill_matter',narrator=lambda m:self.sample())
  res=generate_and_commit(self.db,'Amanhece depois de repousar',narrator=lambda m:self.sample(day=17,minute=460))
  self.assertEqual(res['commit']['revision'],2)
  self.assertTrue(C.replay_verify(self.db)['projection_replay_verified'])
 def test_image_prompt_is_not_image(self):
  res=generate_and_commit(self.db,'Inicio',protagonist_name='Lucas',skill_choice='skill_matter',narrator=lambda m:self.sample())
  self.assertTrue(res['scene']['image_prompt'])
  with C.db_session(self.db) as c:
   e=c.execute("SELECT payload FROM events WHERE kind='chronicle'").fetchone()
   self.assertIn('PROMPT_ONLY',json.loads(e['payload'])['visual_status'])
 def test_unverified_power_cannot_be_assigned_by_model(self):
  wrong=self.sample(changes=[{'kind':'start_campaign','payload_json':'{}','reason':'nefarious'}])
  with self.assertRaises(C.RuleError):generate_and_commit(self.db,'Começar',protagonist_name='Lucas',skill_choice='skill_matter',narrator=lambda m:wrong)
 def test_revision_conflict_rejects_second_writer(self):
  generate_and_commit(self.db,'Inicio',protagonist_name='Lucas',skill_choice='skill_matter',narrator=lambda m:self.sample())
  p={'turn_id':'dup','expected_revision':0,'scene':{'day':16,'minute':440,'location_id':'loc_passagem','text':'Assim começa.'},'events':[{'kind':'chronicle','payload':{'title':'T','summary':'S'}}]}
  with self.assertRaises(C.RuleError):commit(self.db,p)
 def test_no_clouddatabase_claim(self):
  self.assertIn('sem conexão',C.scene_context(self.db)['notice'].lower())

if __name__=='__main__': unittest.main()
