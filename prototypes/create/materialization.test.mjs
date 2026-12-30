import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {execFileSync} from 'node:child_process';
import {loadPyodide} from 'pyodide';
import {createHash} from 'node:crypto';
import {validationFixture} from './src/validationFixture.ts';
import {validatePackage,officialDraft,fieldsFor,setField} from './src/official.ts';
import {authoringModel,newRecord,saveExtended,setAssociation,records,associated,saveCompleteRecord,catalogFormFields} from './src/extended.ts';
import {entries,links,saveLinks,defaultArtifact} from './src/catalogs.ts';
import {reopenModel} from './src/roundtrip.ts';
import {planDeletion} from './src/deletion.ts';
let fixture=validationFixture();
const artifact=entries(null,fixture,'artifacts')[0];
fixture=saveCompleteRecord(null,fixture,{kind:artifact.kind,id:artifact.id,name:artifact.name,description:artifact.description,content:artifact.content},{...catalogFormFields(null,fixture,'artifacts',artifact),tipo:'Registro de atendimento',escopo:'Solicitação',aplicabilidade:'Sempre',representacoes:'Registro eletrônico',referencias_processo:['Atendimento']});
const nativeDraftRecords=[];
for(const kind of ['risks','opportunities','indicators','criteria','guidelines','glossary','playbooks','policies']){
 const r=newRecord(kind);r.name='Novo '+kind;
 if(Array.isArray(r.fields.columns))r.fields.columns=r.fields.columns.map(c=>({...c,text:'Conteúdo '+c.label}));
 if(kind==='glossary')r.fields.description='Definição 7C';
 if(kind==='playbooks')r.fields.content='Conteúdo 7C';
 if(kind==='criteria')r.fields.nivel_item='Item';
 fixture=saveExtended(null,fixture,r);nativeDraftRecords.push(r);
}
const workflow={section:'flowEntities',id:'wf-7d',name:'Fluxo 7D',fields:{kind:'workflow',description:'Workflow de validação',itemIds:['chamado'],states:[{id:'open',title:'Aberto'}],transitions:[],sourcePages:[]}};
fixture=saveExtended(null,fixture,workflow);
for(const r of [
 {section:'flowEntities',id:'profile-7d',name:'Perfil 7D',fields:{kind:'profile',description:'Perfil de teste'}},
 {section:'flowEntities',id:'level-7d',name:'Nível 7D',fields:{kind:'level',description:'Nível de teste'}},
 {section:'flowEntities',id:'column-7d',name:'Coluna 7D',fields:{kind:'column',description:'Coluna',statusMappings:[],markers:[]}},
 {section:'flowEntities',id:'board-7d',name:'Quadro 7D',fields:{kind:'board',description:'Quadro',profileId:'profile-7d',levelId:'level-7d',itemIds:['chamado'],columnIds:['column-7d']}}
])fixture=saveExtended(null,fixture,r);
const policy=newRecord('flowPolicies');policy.name='Política de fluxo 7D';policy.fields.content='Definição formal de teste';fixture=saveExtended(null,fixture,policy);
const newMacroBpmn=structuredClone(records(null,fixture,'macroBpmn')[0]);newMacroBpmn.fields.flows=[{source:newMacroBpmn.fields.nodes[0].id,target:newMacroBpmn.fields.nodes[1].id,condition:'Se aplicável'}];fixture=saveExtended(null,fixture,newMacroBpmn);
const model=authoringModel(null,fixture);
test('real Python runtime creates and validates candidate, rejects missing A, and protects published base',async()=>{
 const py=await loadPyodide({indexURL:new URL('./public/pyodide/',import.meta.url).pathname});
 await py.loadPackage(['jsonschema',new URL('./public/pyodide/markdown_it_py-4.0.0-py3-none-any.whl',import.meta.url).pathname,new URL('./public/pyodide/mdurl-0.1.2-py3-none-any.whl',import.meta.url).pathname]);
 for(const [path,content] of Object.entries(JSON.parse(readFileSync('public/validator/core.json','utf8')))){const full='/core/'+path;py.FS.mkdirTree(full.slice(0,full.lastIndexOf('/')));py.FS.writeFile(full,content);}
 for(const [path,content] of Object.entries(JSON.parse(readFileSync('public/validator/assets.json','utf8')))){const full='/core/'+path;py.FS.mkdirTree(full.slice(0,full.lastIndexOf('/')));py.FS.writeFile(full,Buffer.from(content,'base64'));}
 for(const name of ['materialize','revision','projections','roundtrip'])py.FS.writeFile('/core/'+name+'.py',readFileSync('scripts/'+name+'.py','utf8'));
 py.runPython("import sys,json; sys.path.insert(0,'/core'); from materialize import compile_model");
 const run=(m,v='26.12.1',snapshot=null)=>{py.globals.set('input_json',JSON.stringify(m));py.globals.set('v',v);py.globals.set('snapshot_json',JSON.stringify(snapshot));return JSON.parse(py.runPython("json.dumps(compile_model(json.loads(input_json),v,json.loads(snapshot_json)))"));};
 const withMethod=structuredClone(model);
 const target=withMethod.associations.find(a=>a.catalogs.enablers.length).targetId;
 const enabler=withMethod.catalogs.enablers[0];
 enabler.details.methods=[{id:'metodo-teste',nome:'Método de teste',descricao:'Método de atendimento',orientacao:'Consultar a solicitação',fontes:[{titulo:'Referência',url:'https://example.com/'}],orientacoes:{[target]:'Consultar registro'}}];
 const result=run(withMethod);
 const preview=(candidate)=>{py.globals.set('candidate_zip',candidate.zip);return JSON.parse(py.runPython("from tools.process_studio.runtime_create import browser_preview; json.dumps(browser_preview(candidate_zip))"));};
 const checkPreview=(candidate)=>{const view=preview(candidate);assert.equal(view.processId,candidate.processId);assert.equal(view.version,candidate.version);const parse=path=>JSON.parse(Buffer.from(view.files['process-data/'+path],'base64').toString());const family=parse('catalog.json').processes[0];assert.equal(family.currentVersion,candidate.version);assert.equal(family.versions.length,1);const rev=family.versions[0];for(const resource of [rev,rev.relationshipMap,rev.illustratedMap,rev.classic]){assert.ok(resource);const bytes=Buffer.from(view.files['process-data/'+resource.url],'base64');assert.equal(bytes.length,resource.bytes);assert.equal(createHash('sha256').update(bytes).digest('hex'),resource.sha256);}assert.ok(Object.keys(view.files).every(path=>path.startsWith('process-data/')));return {view,rev,parse};};
 const newPreview=checkPreview(result);
 const flowBody=newPreview.parse(newPreview.rev.illustratedMap.url).body;
 assert.match(flowBody,/data-map-library="playbook-flow"/);
 assert.doesNotMatch(flowBody,/data-flow-demo-start/); // No demo authored for a new candidate.
 for(const name of ['flow-live.js','flow-live.css']){
  const expected=readFileSync(resolve('../../tools/process_studio/',name));
  assert.deepEqual(readFileSync('public/candidate-explore/processes/static/'+name),expected);
  assert.ok(result.files.includes('explore/processes/static/'+name));
 }
 assert.equal(result.status,'validated-candidate');assert.equal(result.canonical.macroatividades,2);assert.equal(result.canonical.subatividades,3);assert.equal(result.canonical.vinculos_atividade_artefato,3);assert.equal(result.canonical.habilitadores,1);assert.equal(result.canonical.guias,1);assert.ok(result.canonical.sha256_raci);assert.ok(result.files.includes('process-content/26.12.1/process.json'));assert.ok(!result.files.some(x=>x.endsWith('releases.json')));
 py.globals.set('zipdata',result.zip);
 const enablers=JSON.parse(py.runPython("import base64,zipfile,io; z=zipfile.ZipFile(io.BytesIO(base64.b64decode(zipdata))); z.read('process-content/26.12.1/enablers.json').decode()"));
 assert.equal(enablers.ganhos[target][enabler.id],'Evita perda de solicitações.');
 assert.equal(enablers.orientacoes[target],undefined);
 const candidateProcess=JSON.parse(py.runPython("z.read('process-content/26.12.1/process.json').decode()"));
 const nativeIndices=candidateProcess.indices_semanticos;
 assert.deepEqual(candidateProcess.catalogo.grafo_execucao.bpmn.flows,newMacroBpmn.fields.flows);
 assert.ok(result.files.includes('process-content/26.12.1/fluxo-macro.bpmn'));
 const flowBinding=JSON.parse(py.runPython("z.read('process-content/flow-management/26.12.1.json').decode()"));
 py.globals.set('flsafile','process-content/flow-management/catalogs/'+flowBinding.catalogId+'.json');
 const nativeFlow=JSON.parse(py.runPython("z.read(flsafile).decode()"));
 assert.deepEqual(nativeFlow.entities.find(e=>e.id===workflow.id).transitions,[]);
 assert.deepEqual(nativeFlow.entities.find(e=>e.id==='column-7d').statusMappings,[]);
 assert.deepEqual(nativeFlow.entities.find(e=>e.id==='column-7d').markers,[]);
 assert.ok(nativeFlow.formalSections.some(id=>candidateProcess.estrutura.secoes.some(s=>s.id===id&&s.titulo===policy.name)));
 for(const [kind,key] of Object.entries({risks:'riscos',opportunities:'oportunidades',indicators:'dimensoes_indicadores',criteria:'criterios_prontidao_conclusao',glossary:'glossario',playbooks:'playbooks_referencia'})){
  assert.ok(nativeIndices[key].some(r=>r.id===nativeDraftRecords.find(r=>r.section===kind).id),kind);
 }
 assert.ok(nativeIndices.diretrizes.some(g=>g.regras.some(r=>r.id===nativeDraftRecords.find(r=>r.section==='guidelines').id)));
 const nativeArtifact=candidateProcess.catalogo.artefatos.find(r=>r.id===artifact.id);
 assert.equal(nativeArtifact.tipo,'Registro de atendimento');assert.equal(nativeArtifact.escopo,'Solicitação');assert.equal(nativeArtifact.representacoes,'Registro eletrônico');
 const methods=JSON.parse(py.runPython("z.read('process-content/enabler-methods/26.12.1.json').decode()"));
 assert.equal(methods.metodos[0].habilitador,enabler.id);
 const extracted=JSON.parse(py.runPython("import base64,zipfile,io; z=zipfile.ZipFile(io.BytesIO(base64.b64decode(zipdata))); z.read('authoring-model.json').decode()"));assert.equal(extracted.process.transitions.length,5);assert.equal(extracted.process.controls.length,2);
 const invalid=structuredClone(model);invalid.sections.activityDetails.find(r=>r.fields.accountable).fields.accountable='';assert.throws(()=>run(invalid),/exatamente um A/);
 const broken=structuredClone(model);broken.associations.find(r=>r.catalogs.artifacts.length).catalogs.artifacts[0].detail.ocorrencias[0].papel_ids=[];assert.throws(()=>run(broken),/Papéis divergentes/);
 assert.ok(result.explore.pages>15);assert.ok(result.files.some(p=>p.endsWith('fluxo-detalhado.bpmn')));assert.ok(result.files.some(p=>p.includes('/relevance/')));assert.ok(result.files.some(p=>p.includes('/flow-management/catalogs/')));
 // Multi-family index uses the very same registry paths as Explore, and
 // each normalized source snapshot is matched by its own verified hash.
 const multi=mkdtempSync(join(tmpdir(),'create-multiple-'));
 try{
  writeFileSync(join(multi,'new.zip'),Buffer.from(result.zip,'base64'));
  const python=process.env.PYTHON??'python3',repo=resolve('../..');
  execFileSync(python,['-c',`import pathlib,sys,json,zipfile,shutil
root=pathlib.Path(sys.argv[1]); repo=pathlib.Path(sys.argv[2]); pid=sys.argv[3]
content=root/'process-content'; content.mkdir()
with zipfile.ZipFile(root/'new.zip') as z:
 for path in z.namelist():
  if path.startswith('process-content/'): z.extract(path,root/'new')
shutil.move(root/'new/process-content',content/'new')
(content/'new/releases.json').write_text(json.dumps({'schemaVersion':1,'processId':pid,'versioning':'calver','currentVersion':'26.12.1','versions':[{'version':'26.12.1','publicationStatus':'published','publishedAt':'2026-12-30','required':[]}]}))
shutil.copytree(repo/'process-content',content/'original')
original=json.loads((content/'original/releases.json').read_text())['processId']
(content/'releases.json').write_text(json.dumps({'schemaVersion':1,'processes':[{'processId':original,'registry':'original/releases.json'},{'processId':pid,'registry':'new/releases.json'}]}))
for name in ('tools','contracts','assets'): (root/name).symlink_to(repo/name,target_is_directory=True)
`,multi,repo,model.processId]);
  execFileSync(python,['scripts/generate_official.py','--root',multi,'--out',join(multi,'official')]);
  execFileSync(python,['scripts/prepare-source.py',multi,join(multi,'official','base.json'),join(multi,'official','package.json')]);
  const index=JSON.parse(readFileSync(join(multi,'official/catalog.json')));
  assert.equal(index.processes.length,2);assert.notEqual(index.processes[0].sha256,index.processes[1].sha256);
  for(const entry of index.processes){
   const bytes=readFileSync(join(multi,'official',entry.package));assert.equal(createHash('sha256').update(bytes).digest('hex'),entry.sha256);
   const source=JSON.parse(readFileSync(join(multi,'official/bases',entry.sha256+'.json')));
   assert.equal(JSON.parse(source.files['process-content/releases.json']).processId,entry.processId);
   const loaded=validatePackage({...JSON.parse(bytes),sha256:entry.sha256});assert.equal(officialDraft(loaded).id,entry.processId);
  }
 }finally{rmSync(multi,{recursive:true,force:true});}
 const raw=JSON.parse(readFileSync('public/official/package.json'));const p=validatePackage({...raw,sha256:JSON.parse(readFileSync('public/official/manifest.json')).sha256});
 const base=officialDraft(p),f=fieldsFor(p,{kind:'activity',id:'D.1'}).flatMap(g=>g.fields).find(f=>f.key.endsWith('::raci_note'));
 let modified=setField(base,p,f,'Nota proposta na revisão candidata');
 const transversal=structuredClone(records(p,base,'transversal')[0]);transversal.fields.condicao+=' Revisão transversal 7D.';modified=saveExtended(p,modified,transversal);
 const macroBpmn=structuredClone(records(p,base,'macroBpmn')[0]);macroBpmn.fields.flows[0].condition='Condição 7D';modified=saveExtended(p,modified,macroBpmn);
 const flowEdit=structuredClone(records(p,base,'flowEntities').find(r=>r.fields.kind==='workflow'));flowEdit.name+=' — revisão 7D';flowEdit.fields.transitions=[];modified=saveExtended(p,modified,flowEdit);
 const flowReference=newRecord('flowReferences');flowReference.name='Vínculo 7D';flowReference.fields={entityId:p.flow.entities[0].id,targetKind:'role',targetId:p.catalog.papeis[0].id};modified=saveExtended(p,modified,flowReference);
 const risk=newRecord('risks');risk.name='Risco round trip';risk.fields.columns=[{label:'Controle de referência',text:'Acompanhar pelo Explore'}];
 const oldRisk=structuredClone(records(p,base,'risks')[0]);const oldRiskColumn=oldRisk.fields.columns.find(c=>c.label==='Consequência potencial');oldRiskColumn.text+=' — revisão 7C';
 modified=saveExtended(p,modified,oldRisk);
 const term=structuredClone(records(p,base,'glossary')[0]);term.fields.description+=' Revisão 7C.';modified=saveExtended(p,modified,term);
 const control=structuredClone(records(p,base,'guidelines').find(r=>r.fields.kind==='control'));control.fields.columns.at(-1).text+=' — revisão 7C';modified=saveExtended(p,modified,control);
 const play=records(p,base,'playbooks')[0];modified=setAssociation(p,modified,'D.1','playbooks',play.id,'Contexto 7C');
 modified=saveExtended(p,modified,{section:'processSettings',id:base.id,name:base.name,fields:{modelo_execucao:'Modelo de execução revisado'}});
 const guide={kind:'guides',id:'guia-teste-7b',name:'Guia teste 7B',description:'Novo guia',content:''};
 const category=records(p,modified,'guideCategories')[0].id;
 modified=saveCompleteRecord(p,modified,guide,{...catalogFormFields(p,modified,'guides'),categoryId:category,content:'## Guia teste 7B',keywords:['teste'],sources:['Fonte de teste 7B'],roleIds:[p.catalog.papeis[0].id],artifactIds:[p.catalog.artefatos[0].id],showFlow:false});
 modified=saveLinks(p,modified,'D.1','guides',[...links(p,modified,'D.1','guides'),{entityId:guide.id,description:'Usar na homologação'}]);
 const macroArt=p.catalog.artefatos[0].id;
 modified=saveLinks(p,modified,'D','artifacts',[{entityId:macroArt,description:'Referência macro',detail:defaultArtifact(macroArt,'referencia_contextual','U')}]);
 modified=saveExtended(p,modified,risk);modified=setAssociation(p,modified,'D.1','risks',risk.id,'Vínculo de homologação');
 const rich=base.macros.flatMap(m=>[{kind:'macro',id:m.id},...m.activities.map(a=>({kind:'activity',id:a.id}))]).flatMap(sel=>fieldsFor(p,sel).flatMap(g=>g.fields)).find(f=>f.rich&&f.value.some(v=>v.texto&&v.referencia));
 assert.ok(rich);const edited=structuredClone(rich.value);edited.find(v=>v.texto).texto+=' Revisão do trecho.';modified=setField(modified,p,rich,edited);
 const sm=authoringModel(p,modified),snapshot=JSON.parse(readFileSync('public/validator/base.json','utf8'));
 const oldVersion=p.processVersion,parts=oldVersion.split('.');
 // The published base can have one or more registered, unpublished successors.
 const registeredVersions=new Set(JSON.parse(snapshot.files['process-content/releases.json']).versions.map(r=>r.version));
 let sequence=Number(parts[2])+1;
 const versionAt=n=>parts.slice(0,2).join('.')+'.'+n;
 while(registeredVersions.has(versionAt(sequence)))sequence++;
 const nextVersion=versionAt(sequence);
 const revised=run(sm,nextVersion,snapshot);assert.equal(revised.canonical.subatividades,base.macros.flatMap(m=>m.activities).length);assert.equal(revised.canonical.artefatos,p.catalog.artefatos.length);assert.ok(revised.explore.pages>70);assert.ok(revised.canonical.blocos_historicos>0);
 const revisedPreview=checkPreview(revised);
 const revisedFlowBody=revisedPreview.parse(revisedPreview.rev.illustratedMap.url).body;
 assert.match(revisedFlowBody,/data-map-library="playbook-flow"/);
 assert.doesNotMatch(revisedFlowBody,/data-flow-demo-start/); // Exact-revision demo must not leak into a new revision.
 assert.equal(revisedPreview.parse(revisedPreview.rev.url).raci.notes['D.1'],'Nota proposta na revisão candidata');
 py.globals.set('candidate_zip',revised.zip);
 assert.throws(()=>py.runPython("from tools.process_studio.runtime_create import candidate_data; from pathlib import Path; from tempfile import TemporaryDirectory; import base64; t=TemporaryDirectory(); a=Path(t.name)/'revision.zip'; a.write_bytes(base64.b64decode(candidate_zip)); candidate_data(a,t.name)"),/somente processo novo/);
 py.globals.set('zipdata',revised.zip);
 const read=path=>{py.globals.set('path',path);return JSON.parse(py.runPython("z=zipfile.ZipFile(io.BytesIO(base64.b64decode(zipdata))); z.read(path).decode()"));};
 const src=read(`process-content/${nextVersion}/process.json`);assert.equal(src.processo.modelo_execucao,'Modelo de execução revisado');const old=JSON.parse(snapshot.files[`process-content/${oldVersion}/process.json`]);assert.deepEqual(src.catalogo.macroatividades.map(m=>[m.id,m.subatividades.map(a=>a.id)]),old.catalogo.macroatividades.map(m=>[m.id,m.subatividades.map(a=>a.id)]));assert.deepEqual(src.recursos,old.recursos);assert.deepEqual(src.historico_migracao,old.historico_migracao);assert.equal(read(`process-content/raci/${nextVersion}.json`).notes['D.1'],'Nota proposta na revisão candidata');
 const richId=rich.key.split('::').at(-1).slice(5);const origRuns=old.estrutura.blocos[richId].trechos,newRuns=src.estrutura.blocos[richId].trechos;
 assert.deepEqual(newRuns.map(r=>({...r,texto:''})),origRuns.map(r=>({...r,texto:''})));
 assert.ok(newRuns.some(r=>r.texto?.includes('Revisão do trecho.')));
 assert.deepEqual(read('process-content/experience.json').profiles,JSON.parse(snapshot.files['process-content/experience.json']).profiles);
 assert.equal(src.catalogo.interacoes_transversais[0].condicao,transversal.fields.condicao);
 assert.deepEqual(src.catalogo.grafo_execucao.bpmn.nodes,old.catalogo.grafo_execucao.bpmn.nodes);
 assert.equal(src.catalogo.grafo_execucao.bpmn.flows[0].condition,'Condição 7D');
 const fb=read('process-content/flow-management/'+nextVersion+'.json');const fc=read('process-content/flow-management/catalogs/'+fb.catalogId+'.json');
 assert.equal(fc.entities.find(e=>e.id===flowEdit.id).title,flowEdit.name);
 assert.deepEqual(fc.entities.find(e=>e.id===flowEdit.id).transitions,[]);
 assert.ok(fc.references.some(r=>r.entityId===flowReference.fields.entityId&&r.targetId===flowReference.fields.targetId&&r.targetKind==='role'));
 const native=src.indices_semanticos;const changedRisk=native.riscos.find(r=>r.id===oldRisk.id);
 const nativeRisk=native.riscos.find(r=>r.id===risk.id);assert.equal(nativeRisk.titulo,risk.name);
 const cellText=(r,index)=>src.estrutura.blocos[r.tabela_id].linhas.find(x=>x.numero===r.linha).celulas[index].bloco_ids.map(id=>src.estrutura.blocos[id].texto).join('\n');
 assert.equal(cellText(changedRisk,2),oldRiskColumn.text);assert.equal(cellText(nativeRisk,3),'Acompanhar pelo Explore');
 const nativeTerm=native.glossario.find(r=>r.id===term.id);assert.ok(src.estrutura.blocos[nativeTerm.bloco_id].texto.endsWith('Revisão 7C.'));
 const nativeControl=native.diretrizes.flatMap(g=>g.controles??[]).find(r=>r.id===control.id);assert.equal(cellText(nativeControl,1),control.fields.columns.at(-1).text);
 assert.ok(native.playbooks_referencia.find(r=>r.id===play.id).contexto_ids.includes('D.1'));
 const changedBlocks=new Set([richId,nativeTerm.bloco_id,...src.estrutura.blocos[changedRisk.tabela_id].linhas.find(x=>x.numero===changedRisk.linha).celulas[2].bloco_ids,...src.estrutura.blocos[nativeControl.tabela_id].linhas.find(x=>x.numero===nativeControl.linha).celulas[1].bloco_ids]);
 const sourceBlocks=old.estrutura.blocos;for(const [id,block] of Object.entries(sourceBlocks))if(!changedBlocks.has(id))assert.deepEqual(src.estrutura.blocos[id],block,id);
 assert.ok(Object.entries(revised.explore.files).some(([path,data])=>path.endsWith('modelagem.html')&&Buffer.from(data,'base64').toString().includes('Risco round trip')));
 assert.ok(Object.entries(revised.explore.files).some(([path,data])=>path.endsWith('/index.html')&&Buffer.from(data,'base64').toString().includes('Vínculo de homologação')));
 // Simulate publishing only inside a temporary fixture, then regenerate the
 // official projection from its JSON sources, not from the embedded draft.
 const temp=mkdtempSync(join(tmpdir(),'create-reopen-'));
 try{
  writeFileSync(join(temp,'candidate.zip'),Buffer.from(revised.zip,'base64'));
  const python=process.env.PYTHON??'python3',repo=resolve('../..');
  execFileSync(python,['-c',`import json,os,pathlib,sys,zipfile
root=pathlib.Path(sys.argv[1]); repo=pathlib.Path(sys.argv[2]); version=sys.argv[3]; pid=sys.argv[4]
with zipfile.ZipFile(root/'candidate.zip') as z:
 for path in z.namelist():
  if path.startswith('process-content/'): z.extract(path,root)
(root/'process-content/releases.json').write_text(json.dumps({'schemaVersion':1,'processId':pid,'versioning':'custom','currentVersion':version,'versions':[{'version':version,'publicationStatus':'published','publishedAt':'2026-12-30','required':[]}]}))
for name in ('tools','contracts','assets'): (root/name).symlink_to(repo/name,target_is_directory=True)
`,temp,repo,nextVersion,p.processId]);
  execFileSync(python,['scripts/generate_official.py','--root',temp,'--out',join(temp,'official')]);
  const reopened=validatePackage({...JSON.parse(readFileSync(join(temp,'official/package.json'))),sha256:JSON.parse(readFileSync(join(temp,'official/manifest.json'))).sha256});
  const successor=officialDraft(reopened);
  assert.equal(successor.description,'Modelo de execução revisado');
  assert.equal(records(reopened,successor,'macroBpmn')[0].fields.flows[0].condition,'Condição 7D');
  assert.equal(records(reopened,successor,'flowEntities').find(r=>r.id===flowEdit.id).name,flowEdit.name);
  assert.deepEqual(records(reopened,successor,'flowEntities').find(r=>r.id===flowEdit.id).fields.transitions,[]);
  assert.ok(records(reopened,successor,'flowReferences').some(r=>r.id===flowReference.id));
  assert.equal(records(reopened,successor,'guideDetails').find(r=>r.id===guide.id).fields.content,'## Guia teste 7B');
  assert.equal(links(reopened,successor,'D.1','guides').find(r=>r.entityId===guide.id).description,'Usar na homologação');
  assert.equal(links(reopened,successor,'D','artifacts').find(r=>r.entityId===macroArt).detail.papeis_fluxo[0],'referencia_contextual');
  assert.equal(records(reopened,successor,'risks').find(r=>r.id===risk.id).name,risk.name);
  assert.equal(records(reopened,successor,'risks').find(r=>r.id===oldRisk.id).fields.columns.find(c=>c.label==='Consequência potencial').text,oldRiskColumn.text);
  assert.equal(records(reopened,successor,'glossary').find(r=>r.id===term.id).fields.description,term.fields.description);
  assert.ok(associated(reopened,successor,'D.1').some(l=>l.recordId===play.id));
  assert.equal(associated(reopened,successor,'D.1').find(l=>l.recordId===risk.id).description,'Vínculo de homologação');
  // A guide becomes official only in this temporary candidate. Its live link
  // blocks deletion; clearing the link enables a real successor revision.
  assert.ok(planDeletion(reopened,successor,{kind:'guides',id:guide.id}).blockers.length);
  const unlinked=saveLinks(reopened,successor,'D.1','guides',links(reopened,successor,'D.1','guides').filter(r=>r.entityId!==guide.id));
  const deletion=planDeletion(reopened,unlinked,{kind:'guides',id:guide.id});
  assert.ok(deletion.next,JSON.stringify(deletion.blockers));
  assert.deepEqual(reopenModel(authoringModel(reopened,deletion.next),reopened),deletion.next);
  execFileSync(python,['scripts/prepare-source.py',temp,join(temp,'official','base.json'),join(temp,'official','package.json')]);
  const snap=JSON.parse(readFileSync(join(temp,'official','base.json'),'utf8'));
  const deletionCandidate=run(authoringModel(reopened,deletion.next),'99.12.999998',snap);
  assert.equal(deletionCandidate.status,'validated-candidate');
  assert.ok(!entries(reopened,deletion.next,'guides').some(r=>r.id===guide.id));
  py.globals.set('deletezip',deletionCandidate.zip);
  const nextGuides=JSON.parse(py.runPython("zipfile.ZipFile(io.BytesIO(base64.b64decode(deletezip))).read('process-content/99.12.999998/guides.json').decode()"));
  assert.ok(!nextGuides.guides.some(g=>g.id===guide.id));
  assert.ok(JSON.parse(snap.files['process-content/'+nextVersion+'/guides.json']).guides.some(g=>g.id===guide.id));
  py.globals.set('zipdata',revised.zip);

 }finally{rmSync(temp,{recursive:true,force:true});}
 const imported=JSON.parse(py.runPython("from roundtrip import verify_candidate_zip; json.dumps(verify_candidate_zip(base64.b64decode(zipdata)))"));
 assert.deepEqual(reopenModel(imported.model,p),modified);
 const manifest=read('manifest.json');
 const again=run(authoringModel(p,reopenModel(imported.model,p)),nextVersion,snapshot);
 py.globals.set('zipdata',again.zip);const againManifest=read('manifest.json');
 const normative=m=>Object.fromEntries(Object.entries(m.files).filter(([k])=>k.startsWith('process-content/')));
 assert.deepEqual(normative(againManifest),normative(manifest));
 py.globals.set('zipdata',revised.zip);
 assert.throws(()=>py.runPython("buf=io.BytesIO(); original=zipfile.ZipFile(io.BytesIO(base64.b64decode(zipdata))); bad=zipfile.ZipFile(buf,'w'); [(bad.writestr(i.filename, original.read(i.filename)+(b' ' if i.filename=='authoring-model.json' else b''))) for i in original.infolist()]; bad.close(); verify_candidate_zip(buf.getvalue())"),/Hash divergente/);
 assert.throws(()=>run(sm,oldVersion,snapshot),/Versão já registrada/);
 if(registeredVersions.has(versionAt(Number(parts[2])+1)))assert.throws(()=>run(sm,versionAt(Number(parts[2])+1),snapshot),/Versão já registrada/);
 const corrupted=structuredClone(snapshot);corrupted.files[`process-content/${oldVersion}/process.json`]+=' ';assert.throws(()=>run(sm,nextVersion,corrupted),/Hash da fonte divergente/);

});
