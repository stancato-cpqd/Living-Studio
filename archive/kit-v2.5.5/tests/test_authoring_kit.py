import copy,json,sys,unittest,tempfile
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'runtime'))
import build as b
class Authoring(unittest.TestCase):
 def setUp(self):
  self.s=b.read(R/'scenarios/planejamento-pessoas.authoring.demo.json');self.p=b.read(R/'presentation/soft-glass.profile.json')
 def fail(self,mut,expected):
  s=copy.deepcopy(self.s);mut(s)
  with self.assertRaisesRegex(ValueError,expected):b.validate(s,self.p)
 def test_valid(self):self.assertEqual(b.validate(self.s,self.p)[2]['events'],32)
 def test_unknown_ticket(self):self.fail(lambda s:s['events'][1]['payload'].update(id='MISSING'),'EV-002.*Issue inexistente')
 def test_invalid_transition(self):self.fail(lambda s:next(e for e in s['events'] if e['type']=='issue.move')['payload'].update(to='done'),'Transição inválida')
 def test_future_document(self):self.fail(lambda s:s['artifactDocuments'].update({'EV-999':'planejamento-pessoas/prd.md'}),'Documento deve referenciar')
 def test_missing_document(self):self.fail(lambda s:s['artifactDocuments'].update({next(iter(s['artifactDocuments'])):'planejamento-pessoas/missing.md'}),'Markdown inválido')
 def test_wrong_speaker(self):self.fail(lambda s:s['beats'][0].update(speaker='qa'),'Sem âncora')
 def test_cursor_rewind(self):self.fail(lambda s:s['beats'][-1].update(throughEvent='EV-001'),'Cursor inválido')
 def test_gate_authority(self):self.fail(lambda s:next(e for e in s['events'] if e['type']=='gate.decide')['actor'].update(kind='ai'),'scenario.schema.json')
 def test_unapproved_gate(self):
  def mut(s):next(e for e in s['events'] if e['type']=='artifact.review')['payload']['decision']='changes_requested'
  self.fail(mut,'Artefatos não aprovados')
 def test_unknown_priority(self):self.fail(lambda s:s['actionPresentation']['overrides'].update({'EV-999':'featured'}),'Prioridade referencia evento')
if __name__=='__main__':unittest.main(verbosity=2)
