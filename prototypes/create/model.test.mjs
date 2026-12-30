import test from 'node:test';import assert from 'node:assert/strict';import {example,blank,parseDraft,update,selected,addMacro,addActivity,history,commit,undo,redo,changes} from './src/model.ts';
test('example round trip and strict format',()=>{let d=example();assert.deepEqual(parseDraft(JSON.stringify(d)),d);assert.throws(()=>parseDraft(JSON.stringify({...d,unknown:true})));assert.throws(()=>parseDraft('{}'));});
test('rename preserves source, ID and unrelated fields',()=>{let d=example(),s={kind:'activity',id:'a-registrar'};let n=update(d,s,'Renomeado','Descrição');assert.equal(selected(n,s).name,'Renomeado');assert.equal(selected(d,s).name,'Registrar atendimento');assert.equal(selected(n,s).id,s.id);assert.deepEqual(n.macros[1],d.macros[1]);assert.equal(changes(d,n).length,1);});
test('new family creates independent hierarchy without inherited fields',()=>{let d=blank();let [m,s]=addMacro(d);let [a,t]=addActivity(m,s.id);assert.equal(d.macros.length,0);assert.equal(a.macros.length,1);assert.equal(selected(a,t).name,'Nova atividade');assert.deepEqual(parseDraft(JSON.stringify(a)),a);assert.notEqual(blank().id,d.id);assert.throws(()=>addActivity(d,'missing'));});
test('undo redo, fork invalidates redo',()=>{let d=blank();let [m]=addMacro(d);let h=commit(history(d),m);assert.equal(undo(h).current,d);assert.equal(redo(undo(h)).current,m);let fork=commit(undo(h),update(d,{kind:'process'},'Outro',''));assert.equal(fork.future.length,0);});
test('unsafe or unsupported imports are rejected without silent dropping',()=>{let d=example();d.macros[0].activities[0].id=d.id;assert.throws(()=>parseDraft(JSON.stringify(d)));assert.throws(()=>parseDraft(JSON.stringify({...example(),format:'formal'})));assert.throws(()=>update(example(),{kind:'process'},' ','x'));assert.throws(()=>parseDraft('x'.repeat(1000001)));});
import {addTransition,updateTransition,removeTransition,flowWarnings} from './src/model.ts';
test('legacy minutas migrate without inventing transitions',()=>{let {transitions,controls,layout,...rest}=example();let legacy={...rest,format:'living-studio.create-experimental/1'};const d=parseDraft(JSON.stringify(legacy));assert.equal(d.format,'living-studio.create-experimental/3');assert.deepEqual(d.macros,legacy.macros);assert.deepEqual(d.transitions,[]);});
test('create conditional and alternative, edit endpoints, remove, undo and round trip',()=>{const d={...example(),transitions:[],controls:[],layout:[]};let [next,tid]=addTransition(d,{source:'a-inspecionar',target:'a-orcamento',kind:'conditional',condition:'Necessita reparo'});let [branch]=addTransition(next,{source:'a-inspecionar',target:'a-entregar',kind:'otherwise',condition:''});assert.deepEqual(flowWarnings(branch),[]);let edited=updateTransition(branch,tid,{source:'a-inspecionar',target:'a-executar',kind:'conditional',condition:'Reparo autorizado'});assert.equal(edited.transitions[0].id,tid);assert.equal(edited.transitions[0].target,'a-executar');assert.equal(changes(branch,edited)[0].kind,'Conexão editada');let removed=removeTransition(edited,tid);assert.equal(changes(edited,removed)[0].kind,'Conexão removida');assert.equal(flowWarnings(removed).length,1);assert.deepEqual(undo(commit(history(edited),removed)).current,edited);assert.deepEqual(parseDraft(JSON.stringify(edited)),edited);assert.equal(d.transitions.length,0);});
test('reject invalid graph references, missing condition, duplicates and multiple alternatives',()=>{let d=example();const input={source:'a-inspecionar',target:'a-verificar',kind:'conditional',condition:'x'};assert.throws(()=>addTransition(d,{...input,source:'not-found'}));assert.throws(()=>addTransition(d,{...input,target:input.source}));assert.throws(()=>addTransition(d,{...input,condition:''}));assert.throws(()=>addTransition(d,{...input,target:'a-orcamento'}));assert.throws(()=>addTransition(d,{...input,kind:'otherwise',condition:''}));assert.throws(()=>parseDraft(JSON.stringify({...d,transitions:[{id:'bad',...input,target:'not-found'}]})));assert.throws(()=>parseDraft(JSON.stringify({...d,transitions:[{id:'bad',...input,unexpected:1}]})));});
test('explicit returns are allowed, and direct branches are flagged not inferred',()=>{let d={...example(),transitions:[],controls:[],layout:[]};let [a]=addTransition(d,{source:'a-executar',target:'a-verificar',kind:'direct',condition:''});let [b]=addTransition(a,{source:'a-verificar',target:'a-executar',kind:'direct',condition:''});assert.equal(flowWarnings(b).length,0);let [c]=addTransition(b,{source:'a-verificar',target:'a-entregar',kind:'conditional',condition:'ok'});assert.equal(flowWarnings(c).length,1);});
import {addControl,moveActivity,reorderEntity,duplicateActivity,removeNode,removeMacro,setPositions,autoLayout,allNodes,resolvedPositions} from './src/model.ts';
test('v2 migrates exact transitions with no invented controls or positions',()=>{const {controls,layout,...old}=example();const v2={...old,format:'living-studio.create-experimental/2',transitions:old.transitions.filter(t=>!controls.some(c=>c.id===t.source||c.id===t.target))};const next=parseDraft(JSON.stringify(v2));assert.deepEqual(next.transitions,v2.transitions);assert.deepEqual(next.controls,[]);assert.deepEqual(next.layout,[]);assert.equal(next.format,'living-studio.create-experimental/3');});
test('advanced example has complete controls, parallel paths and no warnings',()=>{const d=example();assert.equal(d.controls.length,5);assert.equal(flowWarnings(d).length,0);assert.deepEqual(parseDraft(JSON.stringify(d)),d);assert.equal(d.layout.length,allNodes(d).length);});
test('control creation, connection rules and structural diagnostics',()=>{let d=example();const [next,s]=addControl(d,'start');assert.equal(selected(next,s).kind,'start');assert.throws(()=>addTransition(next,{source:'a-registrar',target:s.id,kind:'direct',condition:''}));assert.throws(()=>addTransition(d,{source:'c-fim',target:'a-registrar',kind:'direct',condition:''}));assert.throws(()=>addTransition(d,{source:'c-paralelo',target:'a-registrar',kind:'conditional',condition:'x'}));assert.ok(flowWarnings(next).some(w=>w.includes('início deve ter uma saída')));const [linked]=addTransition(next,{source:s.id,target:'a-registrar',kind:'direct',condition:''});assert.deepEqual(flowWarnings(linked),[]);assert.deepEqual(parseDraft(JSON.stringify(linked)),linked);});
test('move and reorder preserve ID, transitions and prior version',()=>{const d=example(),s={kind:'activity',id:'a-registrar'};const moved=moveActivity(d,s.id,'m-manter');assert.equal(moved.macros[1].activities.at(-1).id,s.id);assert.equal(d.macros[0].activities[0].id,s.id);assert.deepEqual(moved.transitions,d.transitions);const ordered=reorderEntity(moved,s,-1);assert.equal(ordered.macros[1].activities.at(-2).id,s.id);assert.deepEqual(ordered.transitions,d.transitions);assert.equal(reorderEntity(d,{kind:'macro',id:'m-receber'},1).macros[1].id,'m-receber');});
test('duplicate with independent ID and no connections, remove cascades, undo restores',()=>{const d=example();const [copy,s]=duplicateActivity(d,'a-registrar');assert.notEqual(s.id,'a-registrar');assert.equal(selected(copy,s).description,selected(d,{kind:'activity',id:'a-registrar'}).description);assert.ok(!copy.transitions.some(t=>t.source===s.id||t.target===s.id));const removed=removeNode(copy,'a-registrar');assert.ok(!removed.transitions.some(t=>t.source==='a-registrar'||t.target==='a-registrar'));assert.ok(!removed.layout.some(p=>p.id==='a-registrar'));assert.equal(undo(commit(history(copy),removed)).current,copy);assert.deepEqual(parseDraft(JSON.stringify(removed)),removed);const without=removeMacro(d,'m-manter');assert.ok(!without.controls.some(c=>c.macroId==='m-manter'));assert.deepEqual(parseDraft(JSON.stringify(without)),without);});
test('position roundtrip, auto layout is deterministic and semantic data stays intact',()=>{const d=example();const moved=setPositions(d,[{id:'c-inicio',x:500.3,y:-32}]);assert.deepEqual(moved.layout.find(p=>p.id==='c-inicio'),{id:'c-inicio',x:500,y:-32});assert.deepEqual(parseDraft(JSON.stringify(moved)),moved);assert.deepEqual(moved.transitions,d.transitions);assert.deepEqual(moved.macros,d.macros);const auto=autoLayout(moved);assert.equal(auto.layout.length,allNodes(d).length);assert.deepEqual(autoLayout(d).layout,auto.layout);assert.equal(new Set(auto.layout.map(p=>p.x+':'+p.y)).size,auto.layout.length);assert.deepEqual(auto.transitions,d.transitions);assert.deepEqual(auto.controls,d.controls);assert.equal(resolvedPositions(auto).length,allNodes(d).length);assert.throws(()=>setPositions(d,[{id:'absent',x:2,y:3}]));assert.throws(()=>parseDraft(JSON.stringify({...d,layout:[{id:'absent',x:2,y:3}]})));assert.throws(()=>parseDraft(JSON.stringify({...d,layout:[d.layout[0],d.layout[0]]})));});

import {reviewChanges} from './src/review.ts';
test('review identifies stable records, moves, removals, links, extended fields and layout',()=>{
 const base=example();
 const renamed=update(base,{kind:'activity',id:'a-registrar'},'Novo nome','Novo texto');
 const changes=reviewChanges(base,renamed,null);
 assert.equal(changes.length,1);
 assert.deepEqual(changes[0].fields.find(f=>f.label==='Nome'),{label:'Nome',before:'Registrar atendimento',after:'Novo nome'});
 assert.equal(changes[0].type,'edit');
 const moved=reviewChanges(base,moveActivity(base,'a-registrar','m-manter'),null);
 assert.equal(moved.length,1);
 assert.ok(moved[0].fields.some(f=>f.label==='Macroatividade'&&f.after==='m-manter'));
 const [added,selection]=addActivity(base,base.macros[0].id);
 assert.equal(reviewChanges(base,added,null).filter(c=>c.group==='Atividades').length,1);
 assert.equal(reviewChanges(base,added,null).find(c=>c.group==='Atividades').type,'add');
 assert.equal(reviewChanges(added,base,null).find(c=>c.group==='Atividades').type,'remove');
 assert.equal(reviewChanges(base,base,null).length,0);
 const record={kind:'artifacts',id:'test-art',name:'Um artefato',description:'Descrição',content:''};
 const next={...base,catalogs:{records:[record],links:[{targetId:'a-registrar',kind:'artifacts',items:[{entityId:record.id,description:'Usado aqui'}]}]},extended:{records:[{section:'indicators',id:'new-indicator',name:'Prazo',fields:{formula:'x/y'}}],links:[]}};
 const diff=reviewChanges(base,next,null);
 assert.deepEqual(new Set(diff.map(c=>c.group)),new Set(['Artefatos','Relacionamentos','Governança']));
 assert.ok(diff.every(c=>c.type==='add'));
 assert.ok(diff.find(c=>c.group==='Relacionamentos').target);
 const edited={...next,extended:{...next.extended,records:[{...next.extended.records[0],fields:{formula:'x/z'}}]}};
 assert.deepEqual(reviewChanges(next,edited,null)[0].fields,[{label:'Formula',before:'x/y',after:'x/z'}]);
 assert.ok(reviewChanges(base,setPositions(base,[{id:'c-inicio',x:500,y:-32}]),null).some(c=>c.group==='Apresentação'));
 assert.ok(reviewChanges(base,removeNode(base,'a-registrar'),null).some(c=>c.group==='Fluxo de execução'&&c.type==='remove'));
});

import {validateDraft,hasErrors,canonicalMessage} from './src/validation.ts';
import {validationFixture} from './src/validationFixture.ts';
import {records,saveExtended} from './src/extended.ts';
test('complete validation reports empty and disconnected drafts without preventing editing',()=>{
 const empty=validateDraft(null,blank());assert.ok(hasErrors(empty));assert.ok(empty.diagnostics.some(x=>x.code==='empty-process'));
 const [m,s]=addMacro(blank());assert.ok(validateDraft(null,m).diagnostics.some(x=>x.code==='empty-macro'));
 const [a]=addActivity(m,s.id);const report=validateDraft(null,a);assert.ok(report.diagnostics.some(x=>x.code==='isolated-node'&&x.severity==='error'));assert.ok(report.model);
});
test('complete validation finds new isolated activity and missing A together; fixture stays valid',()=>{
 const fixture=validationFixture();assert.equal(hasErrors(validateDraft(null,fixture)),false);
 const [more,sel]=addActivity(fixture,fixture.macros[0].id);const aid=fixture.macros[0].activities[0].id;
 const detail=records(null,more,'activityDetails').find(r=>r.id===aid);
 const changed=saveExtended(null,more,{...detail,fields:{...detail.fields,accountable:''}});
 const report=validateDraft(null,changed);assert.ok(report.diagnostics.some(x=>x.code==='isolated-node'&&x.target?.selection?.id===sel.id));
 assert.ok(report.diagnostics.some(x=>x.code==='missing-accountable'&&x.target?.selection?.id===aid));assert.ok(hasErrors(report));assert.ok(report.model);
});
test('canonical failure has concise actionable message without exposing traceback in summary',()=>{
 assert.equal(canonicalMessage('PythonError: Traceback (most recent call last):\n  File "/core/materialize.py"\nValueError: informe exatamente um A por atividade'),'informe exatamente um A por atividade');
});
test('validator aggregates independent invalid catalog associations and complement records',()=>{
 const d=validationFixture();
 const aid=d.macros[0].activities[0].id;
 const bad={...d,catalogs:{...d.catalogs,links:d.catalogs.links.map(g=>g.targetId===aid&&g.kind==='artifacts'?{...g,items:g.items.map(l=>({...l,detail:{...l.detail,papeis_fluxo:['invalid']}}))}:g)},extended:{...d.extended,records:[...d.extended.records,
  {section:'flowRelations',id:'bad-relation',name:'Relação inválida',fields:{sourceId:'missing-source',targetId:'missing-target',label:'broken'}},
  {section:'references',id:'bad-reference',name:'Referência inválida',fields:{artefato_ids:['missing-artifact']}},
  {section:'relevance',id:aid,name:'Relevância inválida',fields:{primaryRoleIds:['solicitante'],secondaryRoleIds:['solicitante']}}
 ]}};
 const result=validateDraft(null,bad)
 assert.ok(hasErrors(result));assert.equal(result.model,null);
 assert.ok(result.diagnostics.some(x=>x.code==='catalog-association'&&x.target?.selection?.id===aid));
 const extended=result.diagnostics.filter(x=>x.code==='extended-record');
 assert.equal(extended.length,3);assert.ok(extended.some(x=>x.target?.section==='flowRelations'));assert.ok(extended.some(x=>x.target?.section==='references'));assert.ok(extended.some(x=>x.target?.section==='relevance'));
 assert.throws(()=>parseDraft(JSON.stringify({...bad,id:''})));
});
