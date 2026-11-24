import unittest, tempfile, json, shutil
from pathlib import Path
from eidoryn.story import validate_new_options,validate_options
from eidoryn.operational import capture_choice,recover_drive
from eidoryn.core import digest,RuleError
class RC3(unittest.TestCase):
    def menu(self):return {'selected':None,'options':[{'id':str(i),'intent':f'ação {i}','consequence':f'consequência {i}','gain':f'ganho {i}','risk':f'risco {i}'} for i in range(4)]}
    def test_four_balanced_structure(self):self.assertEqual(validate_new_options(self.menu()['options'])['ranking'],None)
    def test_no_three_new(self):
        o=self.menu()['options'][:3];validate_options(o);self.assertRaises(RuleError,validate_new_options,o)
    def test_risk_required(self):
        o=self.menu()['options'];o[0]['risk']='';self.assertRaises(RuleError,validate_new_options,o)
    def test_duplicate_gain(self):
        o=self.menu()['options'];o[1]['gain']=o[0]['gain'];self.assertRaises(RuleError,validate_new_options,o)
    def test_capture_no_promotion(self):
        m=self.menu();r=capture_choice(m,option='free',literal='Minha ação',source='fixture',expected_menu_hash=digest(m));self.assertFalse(r['canon_advanced']);self.assertFalse(r['approval_of_prior_chapters'])
    def test_capture_stale_or_invalid(self):
        m=self.menu();self.assertRaises(RuleError,capture_choice,m,option='0',literal='0',source='fixture',expected_menu_hash='stale');self.assertRaises(RuleError,capture_choice,m,option='x',literal='x',source='fixture',expected_menu_hash=digest(m))
