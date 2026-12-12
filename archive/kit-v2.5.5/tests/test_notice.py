import copy,importlib.util,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('builder',R/'runtime/build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
class NoticeContract(unittest.TestCase):
 def setUp(self):
  self.s=b.read(R/'scenarios/antifraude.notice.demo.json');self.p=b.read(R/'presentation/soft-glass.profile.json')
 def invalid(self,fn):
  fn(self.s['notices'])
  with self.assertRaises(ValueError):b.validate(self.s,self.p)
 def test_equivalence(self):
  base=copy.deepcopy(self.s);base.pop('notices');self.assertEqual(b.validate(self.s,self.p),b.validate(base,self.p))
 def test_missing_anchor(self):self.invalid(lambda n:n[0].update(beforeBeat='missing'))
 def test_duplicate(self):self.invalid(lambda n:n.append(n[0]))
 def test_invalid_variant(self):self.invalid(lambda n:n[0].update(variant='quiz'))
 def test_invalid_duration(self):self.invalid(lambda n:n[0].update(duration=0))
 def test_no_business_payload(self):self.invalid(lambda n:n[0].update(events=[]))
 def test_id_collision(self):self.invalid(lambda n:n[0].update(id='B-001'))
if __name__=='__main__':unittest.main(verbosity=2)
