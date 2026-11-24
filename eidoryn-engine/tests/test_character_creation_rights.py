import unittest
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'engine'))
from director import generate_and_commit
from chronicle import start_db, RuleError,info
import tempfile

class CharacterRights(unittest.TestCase):
    def test_ui_no_prefilled_protagonist(self):
        for f in ('app/index.html','app/static/index.html'):
            s=(ROOT/f).read_text()
            self.assertNotIn('value="Lucas"',s)
        s=(ROOT/'app/static/index.html').read_text()
        self.assertIn('id="age"',s)
        self.assertIn('id="points"',s)
        self.assertIn('id="determinations"',s)

    def test_no_start_without_name_and_power(self):
        with tempfile.TemporaryDirectory() as t:
            db=Path(t)/'init.sqlite3';start_db(db)
            with self.assertRaises(RuleError):
                generate_and_commit(db,'Começar',protagonist_name='',skill_choice='skill_matter')
            with self.assertRaises(RuleError):
                generate_and_commit(db,'Começar',protagonist_name='Pessoa',skill_choice=None)
            self.assertEqual(info(db)['status'],'PRE_GAME')
            self.assertEqual(info(db)['revision'],0)
