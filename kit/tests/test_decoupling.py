from pathlib import Path
import copy, importlib.util, unittest, sys
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/"runtime"))
spec=importlib.util.spec_from_file_location('builder',R/'runtime/build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
class Decoupling(unittest.TestCase):
 def setUp(self):
  self.s=b.read(R/'scenarios/antifraude.decoupled.demo.json');self.p=b.read(R/'presentation/soft-glass.profile.json')
 def invalid(self,fn):
  fn(self.s)
  with self.assertRaises(ValueError):b.validate(self.s,self.p)
 def test_business_equivalence(self):
  original=b.read(R/'scenarios/antifraude.summary.demo.json');self.assertEqual(self.s['events'],original['events']);self.assertEqual(b.validate(self.s,self.p)[2],b.validate(original,self.p)[2])
 def test_unknown_stage(self):self.invalid(lambda s:s['beats'][7].update(processStage='invalid'))
 def test_missing_scene(self):self.invalid(lambda s:s['beats'][7].pop('scene'))
 def test_missing_stage(self):self.invalid(lambda s:s['beats'][7].pop('processStage'))
 def test_outside_requires_level(self):self.invalid(lambda s:s['beats'][0].pop('flightLevel'))
 def test_unknown_level(self):self.invalid(lambda s:s['beats'][0].update(flightLevel='FL999'))
 def test_wrong_anchor(self):self.invalid(lambda s:s['beats'][7].update(scene='testing'))
 def test_duplicate_stage(self):self.invalid(lambda s:s['processStages'].append(copy.deepcopy(s['processStages'][0])))
 def test_unknown_chapter(self):self.invalid(lambda s:s['beats'][7].update(chapter='unknown'))
 def test_legacy_rejects_mixed(self):
  self.s=b.read(R/'scenarios/antifraude.demo.json');self.invalid(lambda s:s['beats'][0].update(scene='discovery'))
if __name__=='__main__':unittest.main(verbosity=2)
