import {parseDraft,type Draft} from './model.ts';
import {authoringModel,validateExtended} from './extended.ts';
import {validateCatalogs} from './catalogs.ts';
import {validateOfficialDraft,type Official} from './official.ts';
const stable=(v:unknown):string=>JSON.stringify(v,(_k,x)=>x&&typeof x==='object'&&!Array.isArray(x)?Object.fromEntries(Object.keys(x).sort().map(k=>[k,x[k]])):x);
export function reopenModel(input:unknown,p:Official|null):Draft{
 if(!input||typeof input!=='object'||!('format' in input)||input.format!=='living-studio.authoring-model/1'||!('draft' in input))throw Error('Modelo completo de autoria não reconhecido.');
 const d=parseDraft(JSON.stringify(input.draft)),base=d.authoring?p:null;
 if(d.authoring){if(!base)throw Error('Fonte oficial não disponível para reabrir a minuta.');validateOfficialDraft(d,base);}
 validateCatalogs(d,base);validateExtended(d,base);
 if(stable(authoringModel(base,d))!==stable(input))throw Error('Modelo completo divergente da minuta ou da fonte: nenhum dado foi importado.');
 return d;
}
export function importJson(raw:string,p:Official|null):Draft{
 if(raw.length>25_000_000)throw Error('Modelo excede 25 MB.');
 const x=JSON.parse(raw);
 if(x?.format==='living-studio.authoring-model/1')return reopenModel(x,p);
 return parseDraft(raw);
}
