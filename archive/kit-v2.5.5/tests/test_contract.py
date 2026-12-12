import copy, hashlib, importlib.util, json, unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('builder',R/'runtime/build.py'); b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
class Contracts(unittest.TestCase):
 def setUp(self):self.s=b.read(R/'scenarios/antifraude.demo.json');self.p=b.read(R/'presentation/soft-glass.profile.json')
 def invalid(self,fn):
  fn(self.s,self.p)
  with self.assertRaises(ValueError):b.validate(self.s,self.p)
 def test_original_equivalence(self):
  beats,over,result=b.validate(self.s,self.p);self.assertEqual(beats,b.read(R/'reference-implementation/src/beats.json'));self.assertEqual(over,b.read(R/'reference-implementation/src/presentation.json')['visualOverrides']);self.assertEqual(result['events'],95);self.assertEqual(result['metrics']['throughput'],2)
 def test_second_scenario(self):self.assertEqual(b.validate(b.read(R/'scenarios/reserva.smoke.json'),self.p)[2]['events'],3)
 def test_event_type(self):self.invalid(lambda s,p:s['events'][0].update(type='scene.change'))
 def test_ai_authority(self):self.invalid(lambda s,p:s['events'][1]['actor'].update(kind='ai'))
 def test_missing_payload(self):self.invalid(lambda s,p:s['events'][1]['payload'].pop('title'))
 def test_duplicate_event(self):self.invalid(lambda s,p:s['events'][1].update(id=s['events'][0]['id']))
 def test_invalid_move(self):self.invalid(lambda s,p:next(e for e in s['events'] if e['type']=='issue.move')['payload'].update(to='Fechado'))
 def test_unknown_cursor(self):self.invalid(lambda s,p:s['beats'][0].update(throughEvent='NO'))
 def test_regressive_cursor(self):self.invalid(lambda s,p:s['beats'][2].update(throughEvent=None))
 def test_incomplete_cursor(self):self.invalid(lambda s,p:s['beats'][-1].update(throughEvent=s['beats'][-2]['throughEvent']))
 def test_duplicate_beat(self):self.invalid(lambda s,p:s['beats'][1].update(id=s['beats'][0]['id']))
 def test_missing_anchor(self):self.invalid(lambda s,p:p['anchors']['discovery'].pop('ai-agent'))
 def test_invalid_anchor(self):self.invalid(lambda s,p:p['anchors']['discovery']['ai-agent'].__setitem__(0,1.2))
 def test_wrong_chapter(self):self.invalid(lambda s,p:s['chapters'].pop(0))
 def test_chapter_order(self):self.invalid(lambda s,p:s['chapters'].reverse())
 def test_duplicate_chapter(self):self.invalid(lambda s,p:s['chapters'].__setitem__(1,s['chapters'][0]))
 def test_baselines(self):
  for name,h in b.read(R/'baselines/sha256.json').items():self.assertEqual(hashlib.sha256((R/'baselines'/name).read_bytes()).hexdigest(),h)
 def test_unchanged_clock_and_tokens(self):
  for f in ['clock.js','tokens.css']:self.assertEqual((R/'runtime/src'/f).read_bytes(),(R/'reference-implementation/src'/f).read_bytes())
 def test_css_extension_only(self):
  self.assertTrue((R/'runtime/src/app.css').read_bytes().startswith((R/'reference-implementation/src/app.css').read_bytes()))
if __name__=='__main__':unittest.main(verbosity=2)
