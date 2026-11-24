import unittest,pathlib,sys,copy
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'engine'))
from adventure_arcs_v46 import read_arcs,validate_arcs,connected_arcs,stage_arc_shift,ArcError
A=read_arcs()
class AdventureArcTests(unittest.TestCase):
 def test_valid(self):validate_arcs(A)
 def test_six_arc_bases(self):self.assertEqual(len(A['arcs']),6)
 def test_arco_has_mythic_opportunity(self):self.assertTrue(any(x['kind']=='mythic' for x in connected_arcs(A,location_id='loc_arco_antigo')))
 def test_not_pushed_to_player(self):self.assertTrue(all(x['present_to_player_automatically'] is False for x in connected_arcs(A,location_id='loc_arco_antigo')))
 def test_npc_actors_have_independent_life(self):self.assertTrue(any(x['independent_actors'] for x in A['arcs']))
 def test_no_fixed_outcome(self):self.assertTrue(all(x['predetermined_outcome'] is False for x in A['arcs']))
 def test_no_forced_participation(self):self.assertTrue(all(x['forced_participation'] is False for x in A['arcs']))
 def test_reject_railroad(self):
  a=copy.deepcopy(A);a['arcs'][0]['forced_participation']=True
  with self.assertRaises(ArcError):validate_arcs(a)
 def test_player_does_not_auto_commit(self):
  x=stage_arc_shift(A,arc_id='arc_arco_e_memoria',next_state='emerging',cause_event_id='cap004_evt009',source='cap004',player_act=False,npc_initiative=True)
  self.assertEqual(x['commit_status'],'NOT_COMMITTED');self.assertEqual(A['arcs'][2]['status'],'latent')
 def test_player_agency(self):
  with self.assertRaises(ArcError):stage_arc_shift(A,arc_id='arc_arco_e_memoria',next_state='active',cause_event_id='a',source='b',player_act=True,player_authorized=False)
 def test_independent_arc_can_stay_latent(self):self.assertEqual(next(a for a in A['arcs'] if a['id']=='arc_sexta_lei_horizonte')['status'],'latent')
if __name__=='__main__':unittest.main()
