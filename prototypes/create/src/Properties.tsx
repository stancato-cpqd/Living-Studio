import {useState} from 'react';
import type {Draft,Json,Selection} from './model';
import {catalogKinds,catalogLabels,catalogRows,fieldsFor,fieldValue,nestedOptions,pretty,type Field,type Official,type CatalogSelection,type Option,type Row} from './official';
const object=(v:Json):v is Record<string,Json>=>!!v&&typeof v==='object'&&!Array.isArray(v);
const clone=(v:Json):Json=>structuredClone(v);
const empty=(v:Json):Json=>Array.isArray(v)?[]:object(v)?Object.fromEntries(Object.entries(v).map(([k,x])=>[k,empty(x)])):typeof v==='boolean'?false:typeof v==='number'?0:'';
function ReadValue({value,p,keyName=''}:{value:Json;p:Official;keyName?:string}){
 if(Array.isArray(value))return value.length?<ul className="read-values">{value.map((v,i)=><li key={i}><ReadValue value={v} p={p} keyName={keyName}/></li>)}</ul>:<p>Não declarado.</p>;
 if(object(value))return <dl className="read-record">{Object.entries(value).map(([key,v])=><div key={key}><dt>{pretty(key)}</dt><dd><ReadValue value={v} p={p} keyName={key}/></dd></div>)}</dl>;
 return <span>{typeof value==='boolean'?value?'Sim':'Não':nestedOptions(p,keyName)?.find(o=>o.id===value)?.name??(String(value??'')||'—')}</span>;
}
function InputValue({value,onChange,p,name,options,template,depth=0,label}:{value:Json;onChange:(x:Json)=>void;p:Official;name:string;options?:Option[];template?:Json;depth?:number;label:string}){
 const opts=options??nestedOptions(p,name);
 if(opts&&Array.isArray(value))return <fieldset className="check-grid"><legend>{label}</legend>{opts.length?opts.map(o=><label key={o.id}><input type="checkbox" checked={value.includes(o.id)} onChange={e=>onChange(e.target.checked?[...value,o.id]:value.filter(x=>x!==o.id))}/><span>{o.name} <small>({o.id})</small></span></label>):<p>Nenhuma opção declarada.</p>}</fieldset>;
 if(opts)return <label>{label}<select value={String(value??'')} onChange={e=>onChange(e.target.value)}><option value="">Selecionar…</option>{opts.map(o=><option key={o.id} value={o.id}>{o.name} ({o.id})</option>)}</select></label>;
 if(Array.isArray(value)){
  const templates:Record<string,Json>={ocorrencias:{operacoes:['U'],condicional:false,papel_ids:[],contexto:'',por_operacao:[{operacao:'U',condicional:false,condicao:'',responsabilidades:[]}]},por_operacao:{operacao:'U',condicional:false,condicao:'',responsabilidades:[]},responsabilidades:{papel_id:'',tipo:'executa'}};
  const base=template??templates[name]??(value.length?empty(value[0]):'');
  return <div className="array-field"><b>{label} ({value.length})</b>{value.map((v,i)=><details key={i} className="record-field" open={typeof v!=='object'}><summary>{object(v)?String(v.artefato_id??v.entityId??v.id??v.operacao??v.papel_id??'Registro '+(i+1)):typeof v==='string'?v.slice(0,55)||'Novo item':'Registro '+(i+1)}</summary><InputValue p={p} name={name} value={v} label={'Item '+(i+1)} onChange={x=>onChange(value.map((old,j)=>i===j?x:old))} depth={depth+1}/><button type="button" className="danger small" onClick={()=>onChange(value.filter((_,j)=>j!==i))}>Remover item</button></details>)}<button type="button" className="small" onClick={()=>onChange([...value,clone(base)])}>＋ Adicionar item</button></div>;
 }
 if(object(value))return <div className="record-edit">{Object.entries(value).map(([k,v])=><InputValue key={k} value={v} p={p} name={k} label={pretty(k)} onChange={x=>onChange({...value,[k]:x})} depth={depth+1}/>)}</div>;
 if(typeof value==='boolean')return <label className="bool-field"><input type="checkbox" checked={value} onChange={e=>onChange(e.target.checked)}/>{label}</label>;
 if(typeof value==='number')return <label>{label}<input type="number" value={value} onChange={e=>onChange(Number(e.target.value))}/></label>;
 return <label>{label}<textarea rows={String(value??'').length>220?5:2} maxLength={12000} value={String(value??'')} onChange={e=>onChange(e.target.value)}/></label>;
}
function PropertyField({f,d,p,onApply}:{f:Field;d:Draft;p:Official;onApply:(f:Field,v:Json)=>void}){
 const current=fieldValue(d,f);const [value,setValue]=useState<Json>(()=>clone(current));const changed=JSON.stringify(value)!==JSON.stringify(current);
 const edited=JSON.stringify(current)!==JSON.stringify(f.value);
 return <div className="property-field">{f.readonly?<><h4>{f.label}</h4><ReadValue p={p} value={current}/><small>Somente referência</small></>:<><InputValue p={p} label={f.label} name={f.key.split('::').at(-1)!} value={value} onChange={setValue} options={f.options} template={f.template}/>{f.help&&<p className="hint">{f.help}</p>}<div className="property-buttons"><button type="button" className="small primary" disabled={!changed} onClick={()=>onApply(f,value)}>Aplicar</button>{changed&&<button type="button" className="small" onClick={()=>setValue(clone(current))}>Cancelar</button>}{edited&&<button type="button" className="small" onClick={()=>onApply(f,f.value)}>Restaurar original</button>}{edited&&<span className="edited-mark">Alterado</span>}</div></>}<p className="source-line">{f.source}</p></div>;
}
export function Properties({d,p,selection,onApply}:{d:Draft;p:Official;selection:Selection|CatalogSelection;onApply:(f:Field,v:Json)=>void}){
 const groups=fieldsFor(p,selection);
 const artifactField=groups.flatMap(g=>g.fields).find(f=>f.key.endsWith('::artifactLinks'));
 const focus=selection.kind==='activity'?p.raciFocus[selection.id]:undefined;const editedLinks=artifactField&&JSON.stringify(fieldValue(d,artifactField))!==JSON.stringify(artifactField.value);
 return <div className="official-properties"><h3>Propriedades da revisão base</h3>{!groups.length&&<p>Nenhum registro oficial correspondente a este elemento novo. Propriedades formais adicionais exigem um novo registro na minuta.</p>}{groups.map(g=><details className="property-section" key={g.name}><summary>{g.name} <span>{g.fields.length}</span></summary>{g.name==='Papéis e RACI'&&<div className="raci-summary"><b>R — execução da revisão base</b>{focus?.executors?.length?focus.executors.map((id:string)=><p key={id}><span className="role-chip">{focus.conditional_executors.includes(id)?'R*':'R'}</span> {catalogRows(p,'roles').find(x=>x.id===id)?.nome??id}</p>):<p>Nenhum executor na projeção canônica.</p>}{editedLinks&&<p className="hint">Operações alteradas na minuta. A matriz R será recalculada pelo core na futura materialização.</p>}<p>C e I: a definir na fonte.</p></div>}{g.fields.map(f=><PropertyField key={f.key+JSON.stringify(fieldValue(d,f))} f={f} d={d} p={p} onApply={onApply}/>)}</details>)}</div>;
}
export function CatalogNav({p,search,selected,onSelect}:{p:Official;search:string;selected:CatalogSelection|null;onSelect:(s:CatalogSelection)=>void}){
 return <div className="catalog-nav"><h3>Catálogos oficiais</h3>{catalogKinds.map(k=><details key={k}><summary>{catalogLabels[k]} <span>{catalogRows(p,k).length}</span></summary>{catalogRows(p,k).filter(r=>(r.id+' '+(r.nome??r.title??'')).toLocaleLowerCase().includes(search.toLocaleLowerCase())).map(r=><button key={r.id} className={'tree '+(selected?.kind===k&&selected.id===r.id?'selected':'')} onClick={()=>onSelect({kind:k,id:r.id})}><span className="catalog-id">{r.id}</span><span>{r.nome??r.title??r.id}</span></button>)}</details>)}</div>;
}
