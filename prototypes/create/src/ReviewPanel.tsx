import {useEffect,useMemo,useRef,useState} from 'react';
import {reviewLabel,type ReviewChange,type ReviewTarget} from './review';
import type {Draft} from './model';
import type {Official} from './official';
import {catalogKinds,catalogRows} from './official';

const status={add:{label:'Incluído',plural:'Inclusões',icon:'+'},edit:{label:'Alterado',plural:'Alterações',icon:'~'},remove:{label:'Removido',plural:'Remoções',icon:'−'}} as const;
const normalize=(s:string)=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase();
function TextDifference({value,other,names}:{value:unknown;other:unknown;names:Map<string,string>}){
 if(typeof value!=='string'||typeof other!=='string'||!value||!other||names.has(value)||names.has(other))return <Value value={value} names={names}/>;
 let left=0,right=0;
 while(left<Math.min(value.length,other.length)&&value[left]===other[left])left++;
 while(right<Math.min(value.length,other.length)-left&&value[value.length-right-1]===other[other.length-right-1])right++;
 const end=value.length-right;
 return <span className="review-value">{value.slice(0,left)}<mark>{value.slice(left,end)}</mark>{value.slice(end)}</span>;
}
function Value({value,names}:{value:unknown;names:Map<string,string>}){
 if(value===undefined)return <span className="review-empty-value">Não existia</span>;
 if(value===null||value==='')return <span className="review-empty-value">Não definido</span>;
 if(typeof value==='boolean')return <>{value?'Sim':'Não'}</>;
 if(Array.isArray(value))return value.length?<ul className="review-values">{value.map((v,i)=><li key={i}><Value value={v} names={names}/></li>)}</ul>:<span className="review-empty-value">Lista vazia</span>;
 if(typeof value==='object')return Object.keys(value).length?<dl className="review-record">{Object.entries(value).map(([k,v])=><div key={k}><dt>{reviewLabel(k)}</dt><dd><Value value={v} names={names}/></dd></div>)}</dl>:<span className="review-empty-value">Sem detalhes</span>;
 const label=typeof value==='string'?names.get(value):undefined;
 return <span className="review-value">{label&&label!==value?<>{label} <small className="review-id">({String(value)})</small></>:String(value)}</span>;
}
export default function ReviewPanel({changes,base,d,p,onClose,onNavigate}:{changes:ReviewChange[];base:Draft;d:Draft;p:Official|null;onClose:()=>void;onNavigate:(t:ReviewTarget)=>void}){
 const dialog=useRef<HTMLDialogElement>(null);
 const [filter,setFilter]=useState<'all'|ReviewChange['type']>('all');
 const [group,setGroup]=useState('all');
 const [search,setSearch]=useState('');
 useEffect(()=>{const el=dialog.current;el?.showModal();return ()=>el?.close();},[]);
 const names=useMemo(()=>{
  const map=new Map<string,string>();
  for(const x of [base,d]){for(const m of x.macros){map.set(m.id,m.name);for(const a of m.activities)map.set(a.id,a.name);}for(const c of x.controls)map.set(c.id,c.name);for(const r of x.catalogs?.records??[])map.set(r.id,r.name);for(const r of x.extended?.records??[])map.set(r.id,r.name);}
  if(p)for(const k of catalogKinds)for(const r of catalogRows(p,k))if(!map.has(r.id))map.set(r.id,String(r.nome??r.title??r.id));
  return map;
 },[base,d,p]);
 const groups=[...new Set(changes.map(c=>c.group))].sort((a,b)=>a.localeCompare(b,'pt-BR'));
 const counts={add:0,edit:0,remove:0};for(const c of changes)counts[c.type]++;
 const shown=changes.filter(c=>(filter==='all'||c.type===filter)&&(group==='all'||c.group===group)&&normalize([c.title,c.context,c.group,...c.fields.map(f=>f.label+' '+JSON.stringify(f.before)+' '+JSON.stringify(f.after))].join(' ')).includes(normalize(search.trim())));
 const grouped=groups.map(g=>({name:g,items:shown.filter(c=>c.group===g)})).filter(g=>g.items.length);
 return <dialog ref={dialog} className="review-dialog" aria-labelledby="review-title" onCancel={e=>{e.preventDefault();onClose();}}>
  <div className="review-head">
   <div><h2 id="review-title">Revisão das alterações</h2><p>Compare a minuta atual com a {p?'revisão oficial de origem':'minuta na abertura'}.</p></div>
   <button onClick={onClose} aria-label="Fechar revisão" autoFocus>✕ Fechar</button>
  </div>
  <div className="review-baseline"><div><small>Antes</small><strong>{p?'Revisão '+p.processVersion:base.name}</strong></div><span aria-hidden="true">→</span><div><small>Depois</small><strong>Minuta em edição</strong></div></div>
  <div className="review-summary" aria-label="Filtrar por tipo de alteração">
   <button className={'review-stat '+(filter==='all'?'selected':'')} aria-pressed={filter==='all'} onClick={()=>setFilter('all')}><span>Todos os itens</span><strong>{changes.length}</strong></button>
   {(['add','edit','remove'] as const).map(t=><button key={t} className={'review-stat '+t+(filter===t?' selected':'')} aria-pressed={filter===t} onClick={()=>setFilter(filter===t?'all':t)}><span>{status[t].icon} {status[t].plural}</span><strong>{counts[t]}</strong></button>)}
  </div>
  <div className="review-filters"><label>Área<select value={group} onChange={e=>setGroup(e.target.value)}><option value="all">Todas as áreas</option>{groups.map(g=><option key={g} value={g}>{g} ({changes.filter(c=>c.group===g).length})</option>)}</select></label><label>Buscar alterações<input type="search" placeholder="Nome, ID, campo ou conteúdo" value={search} onChange={e=>setSearch(e.target.value)}/></label></div>
  <div className="review-results" aria-live="polite"><span>{shown.length} de {changes.length} itens de revisão</span>{(filter!=='all'||group!=='all'||search)&&<button className="small" onClick={()=>{setFilter('all');setGroup('all');setSearch('');}}>Limpar filtros</button>}</div>
  <div className="review-scroll">
   {!changes.length?<div className="review-empty"><span aria-hidden="true">✓</span><h3>Nenhuma alteração</h3><p>A minuta coincide com a base de comparação.</p></div>:!shown.length?<div className="review-empty"><h3>Nenhuma alteração encontrada</h3><p>Tente outro filtro ou termo de busca.</p></div>:grouped.map(g=><section className="review-group" key={g.name}><h3>{g.name} <span>{g.items.length}</span></h3>
    {g.items.map(c=><details className={'review-change '+c.type} key={c.id} open={shown.length===1?true:undefined}>
     <summary><span className={'review-kind '+c.type}>{status[c.type].icon} {status[c.type].label}</span><div className="review-change-title"><strong>{c.title}</strong><small>{c.context}</small><small className="review-field-hint">{c.fields.map(f=>f.label).slice(0,3).join(' · ')}{c.fields.length>3?' · +'+(c.fields.length-3):''}</small></div><span className="review-field-count">{c.fields.length} {c.fields.length===1?'campo':'campos'}</span></summary>
     <div className="review-detail">
      {c.fields.map(f=><div className="review-field" key={f.label}><h4>{f.label}</h4><div className="review-values-grid"><div className="review-before"><span className="review-side-label">Antes</span><TextDifference value={f.before} other={f.after} names={names}/></div><div className="review-after"><span className="review-side-label">Depois</span><TextDifference value={f.after} other={f.before} names={names}/></div></div></div>)}
      {c.target&&<button className="review-open" onClick={()=>onNavigate(c.target!)}>Abrir no editor →</button>}
     </div>
    </details>)}</section>)}
  </div>
 </dialog>;
}
