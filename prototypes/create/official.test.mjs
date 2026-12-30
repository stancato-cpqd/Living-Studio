import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {validatePackage,officialDraft,officialBpmn,fieldsFor,fieldValue,setField,validateOfficialDraft,validateField,catalogRows,catalogKinds,officialProtected,StaticOfficialRepository} from './src/official.ts';
import {parseDraft,changes,history,commit,undo,redo,moveActivity,removeNode} from './src/model.ts';
const bytes=readFileSync(new URL('./public/official/package.json',import.meta.url));
const manifest=JSON.parse(readFileSync(new URL('./public/official/manifest.json',import.meta.url)));
const p=validatePackage({...JSON.parse(bytes),sha256:manifest.sha256});
const base=officialDraft(p);
const fields=s=>fieldsFor(p,s).flatMap(g=>g.fields);
const find=(s,suffix)=>fields(s).find(f=>f.key.endsWith('::'+suffix));
test('generated manifest hash, exact source revision, ids and canonical projection',()=>{
 assert.equal(createHash('sha256').update(bytes).digest('hex'),manifest.sha256);
 assert.equal(p.processId,manifest.processId);assert.equal(p.processVersion,manifest.processVersion);
 assert.deepEqual(base.macros.map(m=>[m.id,m.activities.map(a=>a.id)]),p.catalog.macroatividades.map(m=>[m.id,m.subatividades.map(a=>a.id)]));
 assert.equal(base.transitions.length,0);assert.equal(officialBpmn(p,base).transitions.length,p.catalog.grafo_execucao.bpmn.flows.length);
 assert.equal(p.extensions.raci.accountable['D.1'],'RS');assert.ok(p.raciFocus['D.1'].executors.length);
 const expectedCounts={'26.12.22':{roles:12,artifacts:49},'26.12.23':{roles:11,artifacts:48}}[p.processVersion];
 for(const [kind,source] of [['roles',p.catalog.papeis],['artifacts',p.catalog.artefatos]]){
  const ids=catalogRows(p,kind).map(r=>r.id);
  assert.deepEqual(ids,source.map(r=>r.id));
  assert.equal(new Set(ids).size,ids.length);
  if(expectedCounts)assert.equal(ids.length,expectedCounts[kind]);
 }
 if(p.processVersion==='26.12.23'){
  assert.ok(!catalogRows(p,'roles').some(r=>r.id==='REV'));
  assert.ok(!catalogRows(p,'artifacts').some(r=>r.id==='ART-041'));
 }
 assert.ok(p.guideText.flsa.length>0);assert.ok(p.flow.entities.length>0);assert.ok(Object.keys(p.sourceFiles).length>=25);
 validateOfficialDraft(base,p);
 assert.match(p.previousSha256,/^[a-f0-9]{64}$/);validateOfficialDraft({...base,authoring:{...base.authoring,sha256:p.previousSha256}},p);
});
test('all official activity inspectors and catalog source fields load and validate',()=>{
 const selections=[...base.macros.flatMap(m=>[{kind:'macro',id:m.id},...m.activities.map(a=>({kind:'activity',id:a.id}))]),...catalogKinds.flatMap(k=>catalogRows(p,k).map(r=>({kind:k,id:r.id})))];
 for(const s of selections)for(const f of fields(s))if(!f.readonly)validateField(p,f,f.value);
 for(const a of base.macros.flatMap(m=>m.activities)){const fs=fields({kind:'activity',id:a.id});for(const suffix of ['accountable','artifactLinks','guias','aplicabilidade_execucao','flow_contexts'])assert.ok(fs.some(f=>f.key.endsWith('::'+suffix)),a.id+' '+suffix);}
});
test('RACI and gains edit in a provenance-bound draft, never change original',()=>{
 const f=find({kind:'activity',id:'D.1'},'accountable');const d=setField(base,p,f,'AN');assert.equal(fieldValue(d,f),'AN');assert.equal(fieldValue(base,f),'RS');assert.equal(p.extensions.raci.accountable['D.1'],'RS');
 const gain=find({kind:'activity',id:'D.2'},'gain:jatai');const next=setField(d,p,gain,'Apoio proposto');
 assert.equal(fieldValue(next,gain),'Apoio proposto');assert.notEqual(fieldValue(base,gain),'Apoio proposto');assert.equal(changes(base,next).length,2);
 const h=commit(history(d),next);assert.deepEqual(undo(h).current,d);assert.deepEqual(redo(undo(h)).current,next);
 const imported=parseDraft(JSON.stringify(next));validateOfficialDraft(imported,p);assert.deepEqual(imported,next);
 const reset=setField(next,p,gain,gain.value);assert.deepEqual(reset.authoring.edits,d.authoring.edits);
});
test('artifact link edits preserve direction and operation semantics and reject invalid IDs',()=>{
 const f=find({kind:'activity',id:'D.1'},'artifactLinks');const copy=structuredClone(f.value);copy[0].ocorrencias[0].por_operacao[0].condicao='Condição da minuta';const next=setField(base,p,f,copy);
 assert.equal(fieldValue(next,f)[0].ocorrencias[0].por_operacao[0].condicao,'Condição da minuta');
 assert.notEqual(f.value[0].ocorrencias[0].por_operacao[0].condicao,'Condição da minuta');
 copy[0].artefato_id='unknown';assert.throws(()=>setField(base,p,f,copy));copy[0].artefato_id=f.value[0].artefato_id;copy[0].ocorrencias[0].operacoes=['C'];assert.throws(()=>setField(base,p,f,copy));
});
test('guide and Jira context edits are isolated and reference checked',()=>{
 const g=find({kind:'guides',id:'flsa'},'content_text');const d=setField(base,p,g,'Texto proposto');assert.equal(fieldValue(d,g),'Texto proposto');assert.notEqual(p.guideText.flsa,'Texto proposto');
 const f=find({kind:'activity',id:'D.1'},'flow_contexts');const copy=structuredClone(f.value);copy[0].description='Contexto proposto';assert.equal(fieldValue(setField(d,p,f,copy),f)[0].description,'Contexto proposto');copy[0].entityId='unknown';assert.throws(()=>setField(base,p,f,copy));
});
test('reject wrong revision, invalid properties, unsafe JSON and source deletion',()=>{
 const f=find({kind:'activity',id:'D.1'},'accountable');assert.throws(()=>setField(base,p,f,'unknown'));
 const wrong={...base,authoring:{...base.authoring,sha256:'a'.repeat(64)}};assert.throws(()=>validateOfficialDraft(wrong,p));
 const forged={...base,authoring:{...base.authoring,edits:{'unknown':'x'}}};assert.throws(()=>validateOfficialDraft(forged,p));
 assert.throws(()=>validateOfficialDraft(removeNode(base,'D.1'),p));assert.ok(officialProtected(p,{kind:'activity',id:'D.1'}));
 const moved=moveActivity(base,'D.1','A');validateOfficialDraft(moved,p);assert.equal(moved.macros.find(m=>m.id==='A').activities.at(-1).id,'D.1');
 assert.throws(()=>parseDraft(JSON.stringify({...base,authoring:{...base.authoring,edits:JSON.parse('{"__proto__":{}}')}})));
});
test('catalog roles and activities use a verified static read adapter; rejects corrupt bytes',async()=>{
 const prior=globalThis.fetch;
 try{
  globalThis.fetch=async url=>new Response(url.endsWith('manifest.json')?JSON.stringify(manifest):bytes);
  const loaded=await new StaticOfficialRepository('/').load();assert.equal(loaded.processId,p.processId);
  globalThis.fetch=async url=>new Response(url.endsWith('manifest.json')?JSON.stringify(manifest):'{}');
  await assert.rejects(()=>new StaticOfficialRepository('/').load(),/Integridade/);
 }finally{globalThis.fetch=prior;}
});

import {entries,links,saveRecord,saveLinks,removeRecord,validateCatalogs,defaultArtifact,requiredRoles,enablerContext} from './src/catalogs.ts';
import {blank,addMacro,addActivity,catalogTypes} from './src/model.ts';
test('official catalog association projection preserves every artifact, guide and gain',()=>{
 for(const m of base.macros)for(const a of m.activities){
  const fs=fields({kind:'activity',id:a.id});
  assert.deepEqual(links(p,base,a.id,'artifacts').map(l=>l.detail),fs.find(f=>f.key.endsWith('::artifactLinks')).value);
  assert.deepEqual(links(p,base,a.id,'guides').map(l=>l.entityId),fs.find(f=>f.key.endsWith('::guias')).value);
  assert.ok(links(p,base,a.id,'roles').some(l=>l.entityId===p.extensions.raci.accountable[a.id]));
  for(const [id,gain] of Object.entries(p.extensions.enablers.ganhos[a.id]??{}))assert.equal(links(p,base,a.id,'enablers').find(l=>l.entityId===id).description,gain);
 }
 assert.ok(enablerContext(p,base,'D.4','jatai'));assert.equal(links(p,base,'D.4','enablers').find(l=>l.entityId==='jatai').description,'');
 assert.ok(links(p,base,'D.1','enablers').some(l=>l.entityId==='ai-assisted'));
});
test('four catalog types can be registered and associated, saved, undone and removed safely',()=>{
 let d=base;for(const kind of catalogTypes){const id='new-'+kind;const record={kind,id,name:'Novo '+kind,description:'Descrição',content:'Conteúdo'};d=saveRecord(p,d,record);assert.ok(entries(p,d,kind).some(r=>r.id===id));const l={entityId:id,description:'Contexto específico',...(kind==='artifacts'?{detail:defaultArtifact(id,'entrada','U')}:{})};d=saveLinks(p,d,'D.1',kind,[...links(p,d,'D.1',kind),l]);assert.throws(()=>removeRecord(p,d,kind,id),/Desassocie/);assert.equal(links(p,d,'D.1',kind).find(r=>r.entityId===id).description,'Contexto específico');}
 validateCatalogs(d,p);assert.deepEqual(parseDraft(JSON.stringify(d)),d);assert.deepEqual(undo(commit(history(base),d)).current,base);
 for(const kind of catalogTypes){const id='new-'+kind;d=saveLinks(p,d,'D.1',kind,links(p,d,'D.1',kind).filter(l=>l.entityId!==id));d=removeRecord(p,d,kind,id);assert.ok(!entries(p,d,kind).some(r=>r.id===id));}
 assert.throws(()=>removeRecord(p,d,'enablers','jatai'),/oficial/);
});
test('new process catalog, orphan prevention, required role integrity and node cleanup',()=>{
 let [d,m]=addMacro(blank());let a;[d,a]=addActivity(d,m.id);
 d=saveRecord(null,d,{kind:'roles',id:'role-1',name:'Papel',description:'',content:''});
 d=saveRecord(null,d,{kind:'artifacts',id:'artifact-1',name:'Artefato',description:'',content:''});
 const detail=defaultArtifact('artifact-1','saida','C');detail.ocorrencias[0].papel_ids=['role-1'];
 d=saveLinks(null,d,a.id,'artifacts',[{entityId:'artifact-1',description:'',detail}]);
 assert.ok(requiredRoles(null,d,a.id).has('role-1'));assert.throws(()=>saveLinks(null,d,a.id,'roles',[]),/necessário/);assert.throws(()=>removeRecord(null,d,'roles','role-1'),/Desassocie/);
 assert.throws(()=>saveLinks(null,d,a.id,'guides',[{entityId:'missing',description:''}]));
 d=removeNode(d,a.id);assert.equal(d.catalogs.links.length,0);validateCatalogs(d,null);
});
test('legacy edits remain projected and new roles are selectable in RACI',()=>{
 const f=find({kind:'activity',id:'D.2'},'gain:jatai');const edited=setField(base,p,f,'Ganho anterior');assert.equal(links(p,edited,'D.2','enablers').find(l=>l.entityId==='jatai').description,'Ganho anterior');
 let d=saveRecord(p,base,{kind:'roles',id:'new-a',name:'Responsável',description:'',content:''});const acc=fieldsFor(p,{kind:'activity',id:'D.1'},d).flatMap(g=>g.fields).find(f=>f.key.endsWith('::accountable'));d=setField(d,p,acc,'new-a');assert.ok(requiredRoles(p,d,'D.1').has('new-a'));assert.throws(()=>removeRecord(p,d,'roles','new-a'));validateOfficialDraft(d,p);
});

import {records,newRecord,saveExtended,removeExtended,validateExtended,setAssociation,associated,sections} from './src/extended.ts';
test('official transverse model projects source records and stable identities',()=>{
 for(const [section,count] of Object.entries({guidelines:92,risks:46,opportunities:14,indicators:5,glossary:165,playbooks:8,criteria:11,templates:7,references:6,contexts:2,principles:16,artifactCategories:7,guideCategories:5,flowEntities:69}))assert.equal(records(p,base,section).length,count,section);
 assert.ok(records(p,base,'glossary').find(r=>r.id==='GLO-001').fields.description.includes('representante autorizado'));
 assert.ok(records(p,base,'guidelines').every(r=>r.fields.columns.length));
 assert.deepEqual(records(p,base,'relevance').find(r=>r.id==='D.2').fields.primaryRoleIds,p.extensions.relevance.contexts['D.2'].roles.primary);
 const previous={...base,authoring:{...base.authoring,sha256:p.legacySha256}};validateOfficialDraft(previous,p);
 validateExtended(base,p);
});
test('all new editable sections may create, persist, associate, edit, and delete',()=>{
 let d=base;
 for(const section of sections.filter(x=>!x.fixed)){
  const r=newRecord(section.id);r.name='Cadastro '+section.id;
  if(section.id==='flowRelations'){r.fields.sourceId='fl3';r.fields.targetId='fl2';}
  if(section.id==='flowReferences'){r.fields.targetKind='artifact';r.fields.targetId=p.catalog.artefatos[0].id;r.fields.entityId=p.flow.entities.find(e=>e.id==='initiative').id;}
  d=saveExtended(p,d,r);assert.equal(records(p,d,section.id).find(x=>x.id===r.id).name,r.name);
  if(section.linkable){d=setAssociation(p,d,'D.1',section.id,r.id,'Justificativa');assert.ok(associated(p,d,'D.1').some(x=>x.recordId===r.id));assert.throws(()=>removeExtended(p,d,section.id,r.id));d=setAssociation(p,d,'D.1',section.id,r.id,null);}
  d=saveExtended(p,d,{...r,name:'Editado'});assert.equal(records(p,d,section.id).find(x=>x.id===r.id).name,'Editado');
  d=removeExtended(p,d,section.id,r.id);assert.ok(!records(p,d,section.id).some(x=>x.id===r.id));
 }
 validateExtended(d,p);assert.deepEqual(parseDraft(JSON.stringify(d)),d);
});
test('new process has complete formal properties and references are checked',()=>{
 let [d,m]=addMacro(blank());let a;[d,a]=addActivity(d,m.id);
 d=saveRecord(null,d,{kind:'roles',id:'r1',name:'Responsável',description:'',content:''});
 const r=records(null,d,'activityDetails').find(x=>x.id===a.id);d=saveExtended(null,d,{...r,fields:{accountable:'r1',orientacoes:['Revisar resultado'],aplicabilidade_execucao:'condicional',consulted:[],informed:[]}});
 assert.equal(records(null,d,'activityDetails').find(x=>x.id===a.id).fields.accountable,'r1');
 assert.throws(()=>saveExtended(null,d,{...r,fields:{accountable:'unknown'}}),/Referência inválida/);
 const w=newRecord('flowEntities');w.name='Workflow';w.fields.states=[{id:'s1',title:'Aberto'},{id:'s2',title:'Fechado'}];w.fields.transitions=[{from:'s1',to:'s2'}];d=saveExtended(null,d,w);
 assert.throws(()=>saveExtended(null,d,{...w,fields:{...w.fields,transitions:[{from:'s1',to:'missing'}]}}));
 assert.throws(()=>setAssociation(null,d,a.id,'risks','missing','invalid'));
 d=removeNode(d,a.id);assert.ok(!d.extended.records.some(r=>r.id===a.id));validateExtended(d,null);
});
test('existing source FLSA and playbook links remain visible and may be overridden',()=>{
 const l=associated(p,base,'D.1').find(x=>x.section==='flowEntities');assert.ok(l);
 let d=setAssociation(p,base,'D.1',l.section,l.recordId,null);assert.ok(!associated(p,d,'D.1').some(x=>x.section===l.section&&x.recordId===l.recordId));
 d=setAssociation(p,d,'D.1',l.section,l.recordId,'Novo contexto');assert.equal(associated(p,d,'D.1').find(x=>x.recordId===l.recordId).description,'Novo contexto');
 assert.ok(associated(p,base,'D').some(l=>l.section==='playbooks'));
 assert.throws(()=>removeExtended(p,d,'glossary','GLO-001'),/protegido/);validateExtended(d,p);
});
test('extended overlay rejects malformed cardinality, unsafe content and unknown scopes',()=>{
 const risk=newRecord('risks');risk.name='Risco';let d=saveExtended(p,base,risk);
 assert.throws(()=>parseDraft(JSON.stringify({...d,extended:{...d.extended,records:[risk,risk]}})));
 assert.throws(()=>validateExtended({...d,extended:{...d.extended,records:[{...risk,section:'bogus'}]}},p));
 assert.throws(()=>parseDraft(JSON.stringify({...d,extended:{...d.extended,records:[{...risk,fields:JSON.parse('{"__proto__":{"evil":1}}')} ]}})));
});
import {authoringModel} from './src/extended.ts';
test('complete authoring export includes effective associations and new records, not published sources',()=>{
 const r=newRecord('risks');r.name='Risco proposto';let d=saveExtended(p,base,r);d=setAssociation(p,d,'D.1','risks',r.id,'Contexto');
 const output=authoringModel(p,d);assert.equal(output.publicationStatus,'draft');assert.equal(output.sections.glossary.length,165);assert.ok(output.sections.risks.some(x=>x.id===r.id));assert.ok(output.associations.find(x=>x.targetId==='D.1').additional.some(x=>x.recordId===r.id));assert.ok(output.catalogs.artifacts[0].source);assert.equal(output.base.processVersion,p.processVersion);
});

import {importJson,reopenModel} from './src/roundtrip.ts';
test('complete authoring model reopens exactly, rejects divergent derived data and wrong provenance',()=>{
 const r=newRecord('risks');r.name='Registro round trip';let d=saveExtended(p,base,r);d=setAssociation(p,d,'D.1','risks',r.id,'Nota de associação');
 const m=authoringModel(p,d);assert.deepEqual(importJson(JSON.stringify(m),p),d);
 const bad=structuredClone(m);bad.process.macros[0].name='Outra informação';assert.throws(()=>reopenModel(bad,p),/divergente/);
 assert.throws(()=>reopenModel(m,null),/Fonte oficial/);
});
test('rich paragraph edits preserve immutable run structure',()=>{
 const selection=base.macros.flatMap(m=>[{kind:'macro',id:m.id},...m.activities.map(a=>({kind:'activity',id:a.id}))]).find(s=>fields(s).some(f=>f.rich));
 assert.ok(selection);const f=fields(selection).find(f=>f.rich);const inputs=structuredClone(f.value);inputs.find(x=>x.texto).texto+=' Revisado.';
 const d=setField(base,p,f,inputs);assert.deepEqual(fieldValue(d,f),inputs);assert.throws(()=>setField(base,p,f,inputs.slice(1)),/Trechos ricos/);
 const mutated=structuredClone(inputs);mutated[0].referencia='Alteração proibida';assert.throws(()=>setField(base,p,f,mutated),/Trechos ricos/);
});

import {reviewChanges} from './src/review.ts';
test('review compares official source values, nested edits and reverted values',()=>{
 const f=find({kind:'activity',id:'D.1'},'accountable');
 const changed=setField(base,p,f,'AN');
 const review=reviewChanges(base,changed,p);
 assert.equal(review.length,1);
 assert.equal(review[0].fields[0].before,'RS');
 assert.equal(review[0].fields[0].after,'AN');
 assert.equal(review[0].target.selection.id,'D.1');
 assert.deepEqual(reviewChanges(base,setField(changed,p,f,f.value),p),[]);
 const macro=base.macros.find(m=>m.activities.some(a=>a.id==='D.1'));
 const other=find({kind:'activity',id:'D.1'},'artifactLinks');
 const edited=structuredClone(other.value);
 assert.ok(edited.length);
 edited[0].ocorrencias[0].contexto='Revisão de teste';
 const nested={...base,authoring:{...base.authoring,edits:{[other.key]:edited}}};
 const diff=reviewChanges(base,nested,p);
 assert.equal(diff.length,1);
 assert.ok(diff[0].fields.some(f=>f.label.includes(edited[0].artefato_id)&&f.after==='Revisão de teste')||diff[0].fields.some(f=>JSON.stringify(f.after).includes('Revisão de teste')));
});

import {catalogFormFields,saveCompleteRecord} from './src/extended.ts';
test('7B full catalog transaction retains field values, stable IDs and effective dependencies',()=>{
 let [d,m]=addMacro(blank());let a;[d,a]=addActivity(d,m.id);
 const role={kind:'roles',id:'role-7b',name:'Responsável',description:'Descrição',content:''};
 d=saveCompleteRecord(null,d,role,{...catalogFormFields(null,d,'roles'),description:'Descrição',responsibilities:['Revisar'],roleMapping:['architect']});
 const artifact={kind:'artifacts',id:'art-7b',name:'Registro',description:'Descrição',content:''};
 d=saveCompleteRecord(null,d,artifact,{...catalogFormFields(null,d,'artifacts'),finalidade:'Registrar',representacoes:'Documento',tipo:'Registro',escopo:'Item',aplicabilidade:'Sempre'});
 const guide={kind:'guides',id:'guide-7b',name:'Guia',description:'Resumo',content:''};
 d=saveCompleteRecord(null,d,guide,{...catalogFormFields(null,d,'guides'),content:'## Guia',roleIds:[role.id],artifactIds:[artifact.id],showFlow:true});
 assert.throws(()=>removeRecord(null,d,'roles',role.id),/Desassocie/);
 assert.throws(()=>removeRecord(null,d,'artifacts',artifact.id),/Desassocie/);
 const prior=d;
 assert.throws(()=>saveCompleteRecord(null,d,{...guide,name:'Inválido'},{roleIds:['missing']}),/Referência inválida/);
 assert.equal(entries(null,prior,'guides')[0].name,'Guia');
 d=saveCompleteRecord(null,d,{...guide,name:'Guia revisto'}, {...catalogFormFields(null,d,'guides',entries(null,d,'guides')[0]),roleIds:[],artifactIds:[]});
 assert.equal(records(null,d,'guideDetails')[0].name,'Guia revisto');
 assert.equal(records(null,d,'guideDetails')[0].fields.content,'## Guia');
 d=saveExtended(null,d,{section:'activityDetails',id:a.id,name:'Atividade',fields:{accountable:role.id}});
 assert.throws(()=>removeRecord(null,d,'roles',role.id),/Desassocie/);
 d=saveExtended(null,d,{section:'activityDetails',id:a.id,name:'Atividade',fields:{accountable:''}});
 d=removeRecord(null,d,'roles',role.id);d=removeRecord(null,d,'artifacts',artifact.id);
 d=removeRecord(null,d,'guides',guide.id);assert.equal(d.catalogs.records.length,0);
 assert.deepEqual(parseDraft(JSON.stringify(d)),d);
});
test('7B deletion checks complementary categories and method dictionaries, explicit empty fields remain',()=>{
 let [d,m]=addMacro(blank());let a;[d,a]=addActivity(d,m.id);
 d=saveExtended(null,d,{section:'guideCategories',id:'cat-7b',name:'Categoria',fields:{description:''}});
 d=saveCompleteRecord(null,d,{kind:'guides',id:'guide-7b',name:'Guia',description:'Resumo',content:'Texto antigo'},{...catalogFormFields(null,d,'guides'),categoryId:'cat-7b',content:''});
 assert.equal(records(null,d,'guideDetails')[0].fields.content,'');
 assert.throws(()=>removeExtended(null,d,'guideCategories','cat-7b'),/referências/);
 d=removeRecord(null,d,'guides','guide-7b');d=removeExtended(null,d,'guideCategories','cat-7b');
 assert.equal(records(null,d,'guideCategories').length,0);
 const officialRoles=p.extensions.raci.consulted??{};
 const existing=Object.keys(officialRoles).find(id=>officialRoles[id].length);
 if(existing)assert.ok(requiredRoles(p,base,existing).has(officialRoles[existing][0]));
});

test('7D BPMN macro explicit graph validates references and maintains separate detailed canvas',()=>{
 const r=structuredClone(records(p,base,'macroBpmn')[0]);const original=structuredClone(r.fields.nodes);
 r.fields.flows[0].condition='Nova condição';
 const d=saveExtended(p,base,r);
 assert.deepEqual(records(p,d,'macroBpmn')[0].fields.nodes,original);
 assert.deepEqual(d.transitions,base.transitions);
 const invalid=structuredClone(r);invalid.fields.flows[0].target='missing';
 assert.throws(()=>saveExtended(p,base,invalid),/Referência inválida|BPMN macro/);
 const duplicates=structuredClone(r);duplicates.fields.flows.push(duplicates.fields.flows[0]);
 assert.throws(()=>saveExtended(p,base,duplicates),/BPMN macro/);
});

import {macroFlow,macroGraph,saveMacroTransition,deleteMacroTransition,moveMacroNodes,addMacroNode,renameMacroNode,deleteMacroNode} from './src/flowEditing.ts';
test('shared flow editing changes only the selected macro graph, preserving source and detailed draft',()=>{
 const initial=macroGraph(p,base).fields;
 const [withTask,id]=addMacroNode(p,base,'task','Tarefa auxiliar');
 const [withGate,gate]=addMacroNode(p,withTask,'decision','Decisão');
 const [connected,edge]=saveMacroTransition(p,withGate,{source:gate,target:id,kind:'conditional',condition:'Se autorizado'});
 assert.equal(macroFlow(p,connected).transitions.find(t=>t.id===edge).condition,'Se autorizado');
 const [changed]=saveMacroTransition(p,connected,{source:gate,target:id,kind:'otherwise',condition:''},edge);
 assert.equal(macroFlow(p,changed).transitions.find(t=>t.id===edge).kind,'otherwise');
 assert.throws(()=>saveMacroTransition(p,changed,{source:gate,target:id,kind:'direct',condition:''}),/Já existe/);
 const moved=moveMacroNodes(p,renameMacroNode(p,changed,id,'Tarefa revisada'),[{id,x:560,y:290}]);
 assert.equal(macroFlow(p,moved).layout.find(n=>n.id===id).x,560);
 assert.equal(macroFlow(p,moved).macros[0].activities.find(n=>n.id===id).name,'Tarefa revisada');
 const removed=deleteMacroNode(p,deleteMacroTransition(p,moved,edge),id);
 assert.deepEqual(removed.transitions,base.transitions);
 assert.deepEqual(removed.controls,base.controls);
 assert.deepEqual(removed.macros,base.macros);
 assert.deepEqual(removed.layout,base.layout);
 assert.deepEqual(macroGraph(p,removed).fields.flows,initial.flows);
 assert.deepEqual(macroGraph(p,base).fields,initial);
 assert.deepEqual(undo(commit(history(base),removed)).current,base);
});

import {detailedFlow,detailOwner,detailNeedsGlobalView,setScopedPositions} from './src/flowEditing.ts';
test('macro drill-down shows only its subactivities and explicit internal transitions, without changing the draft',()=>{
 const first=base.macros[0],second=base.macros[1];
 const a=first.activities[0].id,b=first.activities[1].id,c=second.activities[0].id;
 const d={...base,transitions:[{id:'inside',source:a,target:b,kind:'direct',condition:''},{id:'outside',source:b,target:c,kind:'direct',condition:''}],controls:[{id:'scoped',name:'Início',description:'',kind:'start',macroId:first.id},{id:'external',name:'Fim global',description:'',kind:'end',macroId:null}],layout:[{id:a,x:5,y:10},{id:c,x:15,y:20}]};
 const scoped=detailedFlow(d,first.id);
 assert.deepEqual(scoped.macros.map(m=>m.id),[first.id]);
 assert.deepEqual(scoped.macros[0].activities,first.activities);
 assert.deepEqual(scoped.controls.map(n=>n.id),['scoped']);
 assert.deepEqual(scoped.transitions.map(t=>t.id),['inside']);
 assert.deepEqual(scoped.layout,[d.layout[0]]);
 const repositioned=setScopedPositions(d,first.id,[{id:b,x:80,y:120}]);
 assert.deepEqual(repositioned.layout.find(p=>p.id===c),d.layout[1]);
 assert.equal(repositioned.layout.length,3);
 assert.throws(()=>setScopedPositions(d,first.id,[{id:c,x:0,y:0}]),/fora da macroatividade/);
 assert.deepEqual(detailedFlow(d,second.id).transitions,[]);
 assert.equal(detailOwner(d,c),second.id);
 assert.equal(detailOwner(d,'external'),undefined);
 assert.equal(detailNeedsGlobalView(d),true);
 assert.equal(detailNeedsGlobalView(base),false);
 assert.deepEqual(d.transitions.map(t=>t.id),['inside','outside']);
 assert.equal(macroFlow(p,d).transitions.length,macroFlow(p,base).transitions.length);
});

import {planDeletion} from './src/deletion.ts';
test('7F analyzes protected official dependencies and allows explicit unreferenced deletion only',()=>{
 const blocked=planDeletion(p,base,{kind:'enablers',id:'jatai'});
 assert.ok(blocked.blockers.length);assert.equal(blocked.next,undefined);
 const p2=structuredClone(p);
 const guide={id:'guide-isolated-7f',title:'Guia sem uso',summary:'Guia isolado',content:'guides/isolated/index.md'};
 p2.extensions.guides.guides.push(guide);p2.guideText[guide.id]='## Guia';
 const d=officialDraft(p2),plan=planDeletion(p2,d,{kind:'guides',id:guide.id});
 assert.ok(plan.next,JSON.stringify(plan.blockers));assert.ok(plan.official);
 assert.deepEqual(plan.next.authoring.removed,[{kind:'guides',id:guide.id}]);
 assert.ok(entries(p2,d,'guides').some(r=>r.id===guide.id));
 assert.ok(!entries(p2,plan.next,'guides').some(r=>r.id===guide.id));
 assert.deepEqual(parseDraft(JSON.stringify(plan.next)),plan.next);
 assert.deepEqual(undo(commit(history(d),plan.next)).current,d);
 assert.ok(reviewChanges(d,plan.next,p2).some(r=>r.type==='remove'&&r.context===guide.id));
 const forged={...plan.next,authoring:{...plan.next.authoring,removed:[{kind:'guides',id:'unknown-guide'}]}};
 assert.throws(()=>validateOfficialDraft(forged,p2),/não pertence/);
 const p3=structuredClone(p);const mid='macro-isolated-7f',aid='activity-isolated-7f';
 p3.catalog.macroatividades.push({id:mid,nome:'Macro isolada',subatividades:[{id:aid,nome:'Atividade isolada'}]});
 const s=officialDraft(p3),macro=planDeletion(p3,s,{kind:'macro',id:mid});
 assert.ok(macro.next,JSON.stringify(macro.blockers));assert.equal(macro.next.macros.some(m=>m.id===mid),false);
 assert.deepEqual(macro.next.authoring.removed,[{kind:'macro',id:mid},{kind:'activity',id:aid}]);
 const lone=planDeletion(p3,s,{kind:'activity',id:aid});assert.ok(lone.blockers.some(x=>x.includes('pelo menos')));
 p3.catalog.macroatividades[0].subatividades.push({id:'isolated-child-7f',nome:'Subatividade isolada'});
 const another=officialDraft(p3),child=planDeletion(p3,another,{kind:'activity',id:'isolated-child-7f'});
 assert.ok(child.next,JSON.stringify(child.blockers));assert.equal(child.next.macros[0].activities.length,another.macros[0].activities.length-1);
});

test('official process index selects one verified package and rejects duplicate or unsafe entries',async()=>{
 const index=JSON.parse(readFileSync(new URL('./public/official/catalog.json',import.meta.url)));
 const {validateOfficialCatalog}=await import('./src/official.ts');
 const selected=index.processes[0];
 const other={...selected,processId:'PROCESSO-TESTE',name:'Teste',sha256:'a'.repeat(64),package:'packages/'+'a'.repeat(64)+'.json'};
 assert.equal(validateOfficialCatalog({...index,processes:[selected,other]}).length,2);
 assert.throws(()=>validateOfficialCatalog({...index,processes:[selected,selected]}));
 assert.throws(()=>validateOfficialCatalog({...index,processes:[{...selected,package:'../package.json'}]}));
 const prior=globalThis.fetch;
 try{globalThis.fetch=async url=>new Response(url.endsWith('catalog.json')?JSON.stringify(index):bytes);
 const repo=new StaticOfficialRepository('/');const options=await repo.list();assert.equal((await repo.load(options[0])).processId,p.processId);
 await assert.rejects(()=>repo.load(other),/Integridade/);
 }finally{globalThis.fetch=prior;}
});
