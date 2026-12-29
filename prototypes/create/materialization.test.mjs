import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {loadPyodide} from 'pyodide';
import {validationFixture} from './src/validationFixture.ts';
import {validatePackage,officialDraft,fieldsFor,setField} from './src/official.ts';
import {authoringModel} from './src/extended.ts';
const model=authoringModel(null,validationFixture());
test('real Python runtime creates and validates candidate, rejects missing A, and protects published base',async()=>{
 const py=await loadPyodide({indexURL:new URL('./public/pyodide/',import.meta.url).pathname});
 await py.loadPackage(['jsonschema',new URL('./public/pyodide/markdown_it_py-4.0.0-py3-none-any.whl',import.meta.url).pathname,new URL('./public/pyodide/mdurl-0.1.2-py3-none-any.whl',import.meta.url).pathname]);
 for(const [path,content] of Object.entries(JSON.parse(readFileSync('public/validator/core.json','utf8')))){const full='/core/'+path;py.FS.mkdirTree(full.slice(0,full.lastIndexOf('/')));py.FS.writeFile(full,content);}
 for(const [path,content] of Object.entries(JSON.parse(readFileSync('public/validator/assets.json','utf8')))){const full='/core/'+path;py.FS.mkdirTree(full.slice(0,full.lastIndexOf('/')));py.FS.writeFile(full,Buffer.from(content,'base64'));}
 for(const name of ['materialize','revision','projections'])py.FS.writeFile('/core/'+name+'.py',readFileSync('scripts/'+name+'.py','utf8'));
 py.runPython("import sys,json; sys.path.insert(0,'/core'); from materialize import compile_model");
 const run=(m,v='26.12.1',snapshot=null)=>{py.globals.set('input_json',JSON.stringify(m));py.globals.set('v',v);py.globals.set('snapshot_json',JSON.stringify(snapshot));return JSON.parse(py.runPython("json.dumps(compile_model(json.loads(input_json),v,json.loads(snapshot_json)))"));};
 const result=run(model);
 assert.equal(result.status,'validated-candidate');assert.equal(result.canonical.macroatividades,2);assert.equal(result.canonical.subatividades,3);assert.equal(result.canonical.vinculos_atividade_artefato,3);assert.equal(result.canonical.habilitadores,1);assert.equal(result.canonical.guias,1);assert.ok(result.canonical.sha256_raci);assert.ok(result.files.includes('process-content/26.12.1/process.json'));assert.ok(!result.files.some(x=>x.endsWith('releases.json')));
 py.globals.set('zipdata',result.zip);
 const extracted=JSON.parse(py.runPython("import base64,zipfile,io; z=zipfile.ZipFile(io.BytesIO(base64.b64decode(zipdata))); z.read('authoring-model.json').decode()"));assert.equal(extracted.process.transitions.length,5);assert.equal(extracted.process.controls.length,2);
 const invalid=structuredClone(model);invalid.sections.activityDetails.find(r=>r.fields.accountable).fields.accountable='';assert.throws(()=>run(invalid),/exatamente um A/);
 const broken=structuredClone(model);broken.associations.find(r=>r.catalogs.artifacts.length).catalogs.artifacts[0].detail.ocorrencias[0].papel_ids=[];assert.throws(()=>run(broken),/Papéis divergentes/);
 assert.ok(result.explore.pages>15);assert.ok(result.files.some(p=>p.endsWith('fluxo-detalhado.bpmn')));assert.ok(result.files.some(p=>p.includes('/relevance/')));assert.ok(result.files.some(p=>p.includes('/flow-management/catalogs/')));
 const raw=JSON.parse(readFileSync('public/official/package.json'));const p=validatePackage({...raw,sha256:JSON.parse(readFileSync('public/official/manifest.json')).sha256});
 const base=officialDraft(p),f=fieldsFor(p,{kind:'activity',id:'D.1'}).flatMap(g=>g.fields).find(f=>f.key.endsWith('::raci_note'));
 const modified=setField(base,p,f,'Nota proposta na revisão candidata');
 const sm=authoringModel(p,modified),snapshot=JSON.parse(readFileSync('public/validator/base.json','utf8'));
 const revised=run(sm,'26.12.20',snapshot);assert.equal(revised.canonical.subatividades,32);assert.equal(revised.canonical.artefatos,48);assert.ok(revised.canonical.blocos_historicos>0);
 py.globals.set('zipdata',revised.zip);
 const read=path=>{py.globals.set('path',path);return JSON.parse(py.runPython("z=zipfile.ZipFile(io.BytesIO(base64.b64decode(zipdata))); z.read(path).decode()"));};
 const src=read('process-content/26.12.20/process.json'),old=JSON.parse(snapshot.files['process-content/26.12.19/process.json']);assert.deepEqual(src.recursos,old.recursos);assert.deepEqual(src.historico_migracao,old.historico_migracao);assert.equal(read('process-content/raci/26.12.20.json').notes['D.1'],'Nota proposta na revisão candidata');
 assert.throws(()=>run(sm,'26.12.19',snapshot),/Versão já registrada/);
 const corrupted=structuredClone(snapshot);corrupted.files['process-content/26.12.19/process.json']+=' ';assert.throws(()=>run(sm,'26.12.20',corrupted),/Hash da fonte divergente/);

});
