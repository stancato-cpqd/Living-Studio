import copy, importlib.util, json, unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('builder',R/'runtime/build.py'); b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
class PriorityContract(unittest.TestCase):
 def setUp(self):
  self.s=b.read(R/'scenarios/reserva.smoke.json');self.p=b.read(R/'presentation/soft-glass.profile.json')
 def test_legacy(self): self.assertEqual(b.validate(self.s,self.p)[2]['events'],3)
 def test_valid(self):
  self.s['actionPresentation']={'defaults':{'issue.create':'normal'},'overrides':{next(e['id'] for e in self.s['events'] if e['type']=='issue.create'):'subtle'}}
  self.assertEqual(b.validate(self.s,self.p)[2]['events'],3)
 def test_invalid(self):
  for cfg in [{'defaults':{'issue.create':'high'}},{'defaults':{'dialogue':'featured'}},{'overrides':{'missing':'normal'}},{'unknown':True}]:
   s=copy.deepcopy(self.s);s['actionPresentation']=cfg
   with self.assertRaises(ValueError):b.validate(s,self.p)
if __name__=='__main__':unittest.main()
