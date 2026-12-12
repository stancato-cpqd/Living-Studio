import copy,json,sys,unittest,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'runtime'))
import configuration as c
from presentation_assets import manifest
class Presentation(unittest.TestCase):
 def test_default(self):self.assertEqual(c.resolve()['presentation']['id'],'soft-glass-static')
 def test_registered_profiles(self):
  for n in ['narrative@1','operational@1']:
   self.assertEqual(c.resolve({'presentation':n})['references']['presentation'],n)
 def test_extended_assets(self):
  m=manifest(c.resolve({'presentation':'narrative@1'})['presentation']);self.assertIn('service-lead',[a['id'] for a in m['characters']]);self.assertIn('service-office',[a['id'] for a in m['scenes']])
 def test_reject_unknown_profile(self):
  with self.assertRaises(ValueError):c.resolve({'presentation':'../unknown'})
 def test_reject_invalid_settings(self):
  base=c.resolve()['presentation']
  for patch in [{'layout':{'hidden':['narrative']}},{'layout':{'order':['process','process','board','metrics']}},{'onboarding':{'steps':[{'target':'body *','title':'x','description':'x'}]}},{'sound':{'events':{'issue.create':'unknown'}}}]:
   with self.subTest(patch=patch),self.assertRaises(Exception):c.validate('presentation',{**base,**patch})
 def test_reject_asset_escape(self):
  with self.assertRaises(ValueError):manifest({**c.resolve()['presentation'],'assetCatalog':'../../etc/passwd'})
 def test_sound_mapping(self):
  code="const assert=require('node:assert/strict'),s=require('./runtime/src/sound.js');assert.equal(s.choose([{type:'issue.create'}],null), 'create');assert.equal(s.choose([{type:'issue.create'}],null,{events:{'issue.create':null}}),null);assert.equal(s.choose([], 'intro',{frames:{intro:'resolution'}}),'resolution');"
  subprocess.run(['node','-e',code],cwd=ROOT,check=True)
if __name__=='__main__':unittest.main()
