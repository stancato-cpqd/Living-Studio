from pathlib import Path
import base64,copy,hashlib,json,subprocess,sys,unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'runtime'))
import configuration as config
class Configuration(unittest.TestCase):
 def setUp(self):self.package=json.loads((ROOT/'library/samples/single-level.journey.json').read_text())
 def compile(self,data):return subprocess.run([sys.executable,str(ROOT/'library/package.py'),'compile'],input=json.dumps(data),capture_output=True,text=True,timeout=120)
 def test_defaults(self):
  r=config.resolve();self.assertEqual(r['references']['workflow'],'cpqd@1');self.assertEqual(r['category'],'Importada');self.assertEqual(r['terminology']['processTitle'],'Desenvolver Software')
 def test_configured_package(self):
  p=self.compile(self.package);self.assertEqual(p.returncode,0,p.stderr);r=json.loads(p.stdout);self.assertEqual(r['category'],'Atendimento');self.assertEqual(r['profiles']['workflow'],'single-level@1');self.assertIn('Atender solicitações',base64.b64decode(r['html']).decode());self.assertEqual(r['events'],3)
 def test_unknown_or_invalid_options(self):
  for key,value in [('workflow','../../etc/passwd'),('terminology','unknown@1'),('category','unknown'),('cover','../../etc/passwd'),('script','alert(1)')]:
   with self.subTest(key=key):
    p=copy.deepcopy(self.package);p['options'][key]=value;self.assertNotEqual(self.compile(p).returncode,0)
 def test_incompatible_workflow(self):
  p=copy.deepcopy(self.package);p['options']['workflow']='cpqd@1';self.assertNotEqual(self.compile(p).returncode,0)
 def test_old_package(self):
  p=self.compile(json.loads((ROOT/'library/samples/planejamento.journey.json').read_text()));self.assertEqual(p.returncode,0,p.stderr);r=json.loads(p.stdout);self.assertEqual(r['events'],32);self.assertEqual(r['category'],'Importada')
if __name__=='__main__':unittest.main(verbosity=2)
