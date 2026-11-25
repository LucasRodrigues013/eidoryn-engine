import copy, unittest
from eidoryn import excellence as e
from eidoryn.core import RuleError
from eidoryn.github_store import *
from test_github_store import GitHubStoreTests as Fixture
class ExcellenceTests(unittest.TestCase):
    def test_unicode_count(self):
        self.assertEqual(e.narrative_words('# Título\n*24 de Brotar · 12h30*\n— Olá, mundo! guarda-chuva.\n*CREATION.*'),4)
    def test_cross_day(self):
        m=e.narrative_pacing('Uma palavra.\n# Dia novo\nOutra palavra.',[{'day':8,'line':1},{'day':9,'line':2}],8,9)
        self.assertEqual(m['day_words'],{'8':2,'9':2})
    def test_missing_boundary(self):
        with self.assertRaises(RuleError): e.narrative_pacing('Texto',[{'day':8,'line':1}],8,9)
    def test_invalid_order(self):
        with self.assertRaises(RuleError): e.narrative_pacing('Um\nDois',[{'day':8,'line':1},{'day':9,'line':1}],8,9)
    def test_partial_excluded(self):
        idx={'drafts':[{'editorial_metrics':{'start_day':8,'day_words':{'8':4000,'9':5500,'10':6000,'11':5000,'12':9999}}}]}
        p=e.pacing_summary(idx,9,12)
        self.assertEqual(p['rolling_mean'],5500); self.assertEqual(p['complete_days'],3); self.assertTrue(p['longitudinal_ready']); self.assertEqual(p['current_partial_words_since_activation'],9999)
    def test_skips_visible(self):
        p=e.pacing_summary({'drafts':[]},9,12)
        self.assertEqual(p['rolling_mean'],0); self.assertTrue(all(d['no_prose'] for d in p['last_three_complete_days']))
    def test_no_artificial_grade(self):
        self.assertIsNone(e.literary_qa('Texto.')['grade'])
    def test_repetition(self):
        s='Uma frase suficientemente longa com oito palavras distintas aqui.'
        self.assertEqual(e.literary_qa(s+'\n'+s)['repeated_long_paragraphs'],1)
    def test_stop_requires_menu(self):
        with self.assertRaises(RuleError): e.chapter_composer('authorized_continuation',{'options':[1]},['world'])
    def test_no_transformation(self):
        with self.assertRaises(RuleError): e.chapter_composer('natural_end',{'options':[1]},[])
    def test_real_store_16(self):
        f=Fixture(); f.setUp()
        try:
            for p in ('campaign/editorial/DIRETRIZ_NARRATIVA_1_6.json','src/eidoryn/excellence.py','docs/operations/EXCELENCIA_1_6.md'):
                put(f.r,p,read(Path(__file__).resolve().parents[1],p))
            h0=load_head(f.r)[0]; e.activate(f.r); h=load_head(f.r)[0]
            self.assertEqual(h0['resume_cursor'],h['resume_cursor']); self.assertEqual(h0['canonical'],h['canonical'])
            sub=copy.deepcopy(f.sub); sub['expected_head_sha256']=h['head_sha256']; sub['audit']['editorial_version']='1.6'
            with self.assertRaises(RuleError): apply(f.r,sub)
            day=f.s['chapter']['narrative_day_index']
            sub['audit']['excellence']={'mode':'IMERSAO','day_slices':[{'day':day,'line':1}],'scenes':[{'title':'Teste','objective':'Teste','change':'Teste','repercussion':'Teste','mode':'IMERSAO'}],'dimensions':['world'],'plot_threads':[],'stop_kind':'material_choice','module_reviews':{k:'Teste isolado' for k in e.MODULES},'revision_notes':'Teste isolado'}
            apply(f.r,sub); p=packet(f.r)
            self.assertEqual(p['current_story']['editorial_metrics']['narrative_words'],4)
            self.assertTrue(p['current_story']['editorial_metrics']['advisories'])
            self.assertEqual(p['canonical_revision'],1); self.assertEqual(verify(f.r)['chapter'],sub['chapter'])
        finally: f.tearDown()
