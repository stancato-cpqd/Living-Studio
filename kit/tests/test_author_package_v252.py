import copy,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'authoring'))
import author_package as a
import refresh_catalog as c
class AuthorPackage(unittest.TestCase):
 def sample(self,name):return json.loads((ROOT/'library/samples'/f'{name}.journey.json').read_text())
 def test_catalog(self):self.assertEqual(c.make(),json.loads((ROOT/'authoring/asset-catalog.json').read_text()))
 def test_profiles(self):
  for name in ('single-level','narrative','operational','metrics','commercial'):
   with self.subTest(name=name):
    data=self.sample(name);r,html=a.validate(data);self.assertEqual(r['status'],'valid');self.assertEqual(r['events'],len(data['scenario']['events']));self.assertTrue(html.startswith(b'<!'));self.assertEqual(r['profiles'],a.canonical.configuration.resolve(data.get('options'))['references'])
 def test_export(self):
  data=a.prepare(ROOT/'scenarios/commercial.demo.json',json.loads((ROOT/'library/samples/commercial.options.json').read_text()));self.assertEqual(data,self.sample('commercial'))
 def test_revision(self):
  data=self.sample('commercial'); original=copy.deepcopy(data); data['scenario']['beats'][0]['text']='Vamos avaliar esta oportunidade comercial com base nas necessidades do cliente.';r,_=a.validate(data);self.assertEqual(r['id'],original['scenario']['id']);self.assertEqual(data['options'],original['options']);self.assertNotEqual(data,original)
 def test_invalid(self):
  for key,value in [('workflow','missing@1'),('presentation','missing@1'),('metrics','missing@1'),('cover','../secret.png')]:
   with self.subTest(key=key):
    d=self.sample('commercial');d['options'][key]=value
    with self.assertRaises(Exception):a.validate(d)
 def test_document_mismatch(self):
  d=self.sample('commercial');d['documents']={}
  with self.assertRaises(ValueError):a.validate(d)
 def test_disallow_options_override(self):
  with self.assertRaises(ValueError):a.prepare(ROOT/'library/samples/commercial.journey.json',{})
 def test_cli_failure(self):
  import subprocess
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);source=p/'bad.journey.json';data=self.sample('commercial');data['options']['workflow']='missing@1';source.write_text(json.dumps(data));out=p/'out.journey.json';report=p/'report.json';r=subprocess.run([sys.executable,str(ROOT/'authoring/author_package.py'),str(source),'--package',str(out),'--report',str(report)],capture_output=True);self.assertNotEqual(r.returncode,0);self.assertFalse(out.exists());self.assertEqual(json.loads(report.read_text())['status'],'invalid')
if __name__=='__main__':unittest.main(verbosity=2)
