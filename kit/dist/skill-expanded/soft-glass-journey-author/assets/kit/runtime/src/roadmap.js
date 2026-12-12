/* Read-only projection. No additional business state. */
(function(root){'use strict';
function project(s,events,schedules={}){
 const rows=[], created=new Map(), finished=new Map();
 for(const e of events.slice(0,s.index)){const p=e.payload;if(['issue.create','solution.propose','defect.find'].includes(e.type))created.set(p.id,e.day);if(['solution.decide','defect.resolve'].includes(e.type))finished.set(p.id,e.day);}
 const done=x=>x.closed!=null&&x.status!=='Cancelado';
 const ratio=a=>a.length?100*a.filter(done).length/a.length:null;
 for(const x of Object.values(s.issues)){const children=Object.values(s.issues).filter(y=>y.parent===x.id);rows.push({id:x.id,parent:x.parent,type:x.kind,title:x.title,status:x.status,progress:children.length?ratio(children):done(x)?100:0,created:x.created,actualStart:x.committed,actualEnd:x.closed,owner:x.ownership?.assignee?.id,complete:done(x),cancelled:x.status==='Cancelado'});}
 for(const x of Object.values(s.solutions)){rows.push({id:x.id,parent:x.initiative,type:'solution',title:x.hypothesis,status:{draft:'Em validação',validated:'Validada',rejected:'Rejeitada'}[x.status]||x.status,progress:x.status==='validated'?100:null,created:created.get(x.id),actualStart:created.get(x.id),actualEnd:finished.get(x.id),complete:x.status==='validated',cancelled:x.status==='rejected'});}
 for(const e of events.slice(0,s.index).filter(e=>e.type==='experiment.record')){rows.push({id:e.id,parent:e.payload.solution,type:'experiment',title:e.payload.result,status:'Registrado',progress:100,created:e.day,actualStart:e.day,actualEnd:e.day,complete:true,record:true,owner:e.actor.id});}
 for(const x of Object.values(s.defects))rows.push({id:x.id,parent:x.parent,type:'defect',title:x.title,status:x.resolved==null?'Aberto':'Resolvido',progress:x.resolved==null?0:100,created:x.found,actualStart:x.found,actualEnd:x.resolved,complete:x.resolved!=null});
 const order=new Map(events.slice(0,s.index).map((e,i)=>[e.id,i]));
 for(const x of rows){const p=(schedules[x.id]||[]).filter(v=>order.has(v.atEvent)).sort((a,b)=>order.get(a.atEvent)-order.get(b.atEvent)).at(-1);x.plan=p?{start:p.start,end:p.end}:null;}
 return rows.sort((a,b)=>a.created-b.created);
}
function flatten(rows,collapsed=new Set()){const out=[];function visit(x,depth){out.push({...x,depth,hasChildren:rows.some(y=>y.parent===x.id)});if(!collapsed.has(x.id))rows.filter(y=>y.parent===x.id).forEach(y=>visit(y,depth+1));}rows.filter(x=>!x.parent||!rows.some(y=>y.id===x.parent)).forEach(x=>visit(x,0));return out;}
const api={project,flatten};if(typeof module!=='undefined')module.exports=api;else root.SGRoadmap=api;
})(typeof window!=='undefined'?window:globalThis);
