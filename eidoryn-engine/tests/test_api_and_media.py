import os,sys,tempfile,io,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
sys.path.insert(0,str(ROOT/'app'))
from PIL import Image
import chronicle as C
from director import generate_and_commit
from media import render_saved_scene,saved_prompt

class MediaTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.dir=Path(self.tmp.name)
  self.db=self.dir/'world.sqlite';C.start_db(self.db)
  def narrator(m):return {'title':'Ponte','scene_text':'Uma voz veio do outro lado. '*28+'CREATION.',
      'summary':'Uma chegada sob o sol das sete estradas.','absolute_day':16,'minute':440,
      'location_id':'loc_passagem','viewpoint':'player','options':['Observar'],
      'image_prompt':'Ponte de Orvald ao amanhecer, desenho original', 'changes':[]}
  self.saved=generate_and_commit(self.db,'Escolho e chego',skill_choice='skill_matter',protagonist_name='Lucas',narrator=narrator)
 def tearDown(self):self.tmp.cleanup()
 def fake(self,prompt):
  img=Image.new('RGB',(128,96),(188,146,115));b=io.BytesIO();img.save(b,format='PNG');return b.getvalue()
 def test_render_saved_scene(self):
  tid=self.saved['commit']['turn_id'];r=render_saved_scene(self.db,tid,self.dir/'images',renderer=self.fake)
  self.assertTrue(r['rendered']);self.assertFalse(r['existing']);self.assertTrue((self.dir/'images'/r['name']).exists())
  again=render_saved_scene(self.db,tid,self.dir/'images',renderer=lambda p:None)
  self.assertTrue(again['existing'])
 def test_image_requires_saved_turn(self):
  with self.assertRaises(C.RuleError):render_saved_scene(self.db,'unknown',self.dir,renderer=self.fake)
 def test_image_bad_id(self):
  with self.assertRaises(C.RuleError):render_saved_scene(self.db,'../bad',self.dir,renderer=self.fake)
 def test_image_invalid_content(self):
  with self.assertRaises(C.RuleError):render_saved_scene(self.db,self.saved['commit']['turn_id'],self.dir,renderer=lambda p:b'bad')
 def test_image_is_prompt_only_before_render(self):
  self.assertIn('Ponte',saved_prompt(self.db,self.saved['commit']['turn_id']))
  self.assertFalse(list(self.dir.glob('**/*.png')))

class AppTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory()
  cls.db=Path(cls.tmp.name)/'api.sqlite';C.start_db(cls.db)
  os.environ['EIDORYN_ACCESS_TOKEN']='this-is-a-long-enough-private-test-token'
  os.environ['EIDORYN_DB_PATH']=str(cls.db)
  from app.server import app
  from fastapi.testclient import TestClient
  cls.client=TestClient(app)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def test_authorization_required(self):
  self.assertEqual(self.client.get('/v1/status').status_code,401)
  self.assertEqual(self.client.get('/v1/status',headers={'Authorization':'Bearer wrong'}).status_code,401)
 def test_read_only_status_pre_game(self):
  r=self.client.get('/v1/status',headers={'Authorization':'Bearer this-is-a-long-enough-private-test-token'})
  self.assertEqual(r.status_code,200);self.assertEqual(r.json()['status'],'PRE_GAME')
 def test_pre_game_generate_no_choice_fails_before_llm(self):
  r=self.client.post('/v1/generate',headers={'Authorization':'Bearer this-is-a-long-enough-private-test-token'},json={'action':'Quero entrar sem decidir'})
  self.assertEqual(r.status_code,409)
  self.assertEqual(C.info(self.db)['revision'],0)
 def test_static_interface(self):
  r=self.client.get('/')
  self.assertEqual(r.status_code,200);self.assertIn('A Sexta Lei',r.text)
 def test_image_download_requires_token(self):
  self.assertEqual(self.client.get('/v1/turns/noimage/image').status_code,401)

if __name__=='__main__':unittest.main()
