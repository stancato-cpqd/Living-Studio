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
 assert.equal(base.macros.length,7);assert.equal(base.macros.flatMap(m=>m.activities).length,32);
 assert.equal(base.transitions.length,0);assert.equal(officialBpmn(p,base).transitions.length,p.catalog.grafo_execucao.bpmn.flows.length);
 assert.equal(p.extensions.raci.accountable['D.1'],'RS');assert.ok(p.raciFocus['D.1'].executors.length);
 assert.equal(catalogRows(p,'roles').length,12);assert.equal(catalogRows(p,'artifacts').length,48);
 assert.ok(p.guideText.flsa.length>0);assert.ok(p.flow.entities.length>0);assert.ok(Object.keys(p.sourceFiles).length>=25);
 validateOfficialDraft(base,p);
});
test('all 32 activity inspectors and catalog source fields load and validate',()=>{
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
