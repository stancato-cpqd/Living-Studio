import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {loadPyodide} from 'pyodide';
import {validationFixture} from './src/validationFixture.ts';
import {authoringModel} from './src/extended.ts';
const model=authoringModel(null,validationFixture());
test('real Python runtime creates and validates candidate, rejects missing A, and protects published base',async()=>{
 const py=await loadPyodide({indexURL:new URL('./public/pyodide/',import.meta.url).pathname});
 await py.loadPackage(['jsonschema',new URL('./public/pyodide/markdown_it_py-4.0.0-py3-none-any.whl',import.meta.url).pathname,new URL('./public/pyodide/mdurl-0.1.2-py3-none-any.whl',import.meta.url).pathname]);
 for(const [path,content] of Object.entries(JSON.parse(readFileSync('public/validator/core.json','utf8')))){const full='/core/'+path;py.FS.mkdirTree(full.slice(0,full.lastIndexOf('/')));py.FS.writeFile(full,content);}
 py.FS.writeFile('/core/materialize.py',readFileSync('scripts/materialize.py','utf8'));
 py.runPython("import sys,json; sys.path.insert(0,'/core'); from materialize import compile_model");
 const run=m=>{py.globals.set('input_json',JSON.stringify(m));return JSON.parse(py.runPython("json.dumps(compile_model(json.loads(input_json),'26.12.1'))"));};
 const result=run(model);
 assert.equal(result.status,'validated-candidate');assert.equal(result.canonical.macroatividades,2);assert.equal(result.canonical.subatividades,3);assert.equal(result.canonical.vinculos_atividade_artefato,3);assert.equal(result.canonical.habilitadores,1);assert.equal(result.canonical.guias,1);assert.ok(result.canonical.sha256_raci);assert.ok(result.files.includes('process-content/26.12.1/process.json'));assert.ok(!result.files.some(x=>x.endsWith('releases.json')));
 py.globals.set('zipdata',result.zip);
 const extracted=JSON.parse(py.runPython("import base64,zipfile,io; z=zipfile.ZipFile(io.BytesIO(base64.b64decode(zipdata))); z.read('authoring-model.json').decode()"));assert.equal(extracted.process.transitions.length,5);assert.equal(extracted.process.controls.length,2);
 const invalid=structuredClone(model);invalid.sections.activityDetails.find(r=>r.fields.accountable).fields.accountable='';assert.throws(()=>run(invalid),/exatamente um A/);
 const broken=structuredClone(model);broken.associations.find(r=>r.catalogs.artifacts.length).catalogs.artifacts[0].detail.ocorrencias[0].papel_ids=[];assert.throws(()=>run(broken),/Papéis divergentes/);
 assert.throws(()=>run({...model,base:{processVersion:'26.12.19'}}),/reconciliar/);
});
