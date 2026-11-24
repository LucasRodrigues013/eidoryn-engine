import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'engine'))
from experience_v44 import *
class ExperienceTests(unittest.TestCase):
    def test_high_risk_needs_anchor(self):
        with self.assertRaises(ExperienceRuleError):
            verify_proposal({'evidence_status':'editorial_proposal','source':'scene1','threat_intensity':'high'})
    def test_high_risk_with_cause(self):
        verify_proposal({'evidence_status':'editorial_proposal','source':'scene1','threat_intensity':'high','player_sought_risk':True})
    def test_offscreen_proposal_not_fact(self):
        with self.assertRaises(ExperienceRuleError):
            verify_proposal({'evidence_status':'editorial_proposal','source':'clock1','confirmed':True})
    def test_xp_rejected(self):
        with self.assertRaises(ExperienceRuleError):
            verify_proposal({'evidence_status':'observed_event','source':'scene1','xp':200})
    def test_mission_not_forced(self):
        mission={'id':'a','title':'a','kind':'main_thread','offered_by':'Observador','trigger':'sopa','goal':'casa', 'consequences':[],'status':'available','forced':True}
        with self.assertRaises(ExperienceRuleError): verify_mission(mission)
    def test_main_thread_allowed_optional(self):
        mission={'id':'a','title':'Um teto','kind':'main_thread','offered_by':'Observador','trigger':'chegada','goal':'hospedagem', 'consequences':['tempo','contatos'],'status':'available'}
        verify_mission(mission)
    def test_world_pulse_is_candidate(self):
        x=world_heartbeat(80,[{'id':'a','offset_minutes':60,'actor':'Tessa','action':'abrir loja','source':'agenda_tessa'}])
        self.assertEqual(x[0]['confirmed'],False)
        self.assertEqual(x[0]['evidence_status'],'editorial_proposal')
    def test_header(self):
        x=build_scene_header(chapter=1,title='O Peso do Mundo',continent='Ildara',region='Valemir',polity='Cidades Livres de Orvald',settlement='Orvald',place='Cozinha de Tessa',day=17,month='Brotar',year=843,season='Primavera',time_label='manhã, após 07h20')
        self.assertIn('CREATION',x); self.assertIn('Cidades Livres de Orvald',x)
    def test_system_no_xp(self):
        x=system_message('warning','Cuidado com a ponte.'); self.assertIsNone(x['xp'])
if __name__=='__main__':unittest.main()
