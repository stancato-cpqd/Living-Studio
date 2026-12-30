import {existsSync,readFileSync,writeFileSync,mkdirSync,copyFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
const root=[resolve('../../'),resolve('../official-input')].find(r=>existsSync(resolve(r,'tools/process_studio/adapter.py')));
mkdirSync('public/pyodide',{recursive:true});mkdirSync('public/validator',{recursive:true});
for(const name of ['pyodide.mjs','pyodide.asm.js','pyodide.asm.wasm','python_stdlib.zip','pyodide-lock.json'])copyFileSync('node_modules/pyodide/'+name,'public/pyodide/'+name);
const paths=['tools/studio_navigation.py','tools/character_library.py','tools/journey_player/flow_validation.py','tools/journey_player/flow_profile.py',...['process-releases','process-catalog','process-changelog','process-runtime-catalog','process-runtime-package','process-flow-replay'].map(n=>'contracts/'+n+'.schema.json'),'assets/v2/process-role-map.json','assets/v2/asset-manifest.json','contracts/process-experience.schema.json','contracts/process-guides.schema.json','contracts/process-flow-management.schema.json',...['adapter','experience','artifact_types','execution_graph','raci','activity_focus','preview','enablers','operation_flows','editorial','guides','process_map','relationship_graph','reader','classic','responsibilities','exports','playbook','map_mascots','bpmn','relevance','flow_management','flow_live','catalog','releases','changes','runtime_data','runtime_create','runtime_illustrated','runtime_classic','runtime_fragments','relationship_projection','relationship_layers','relationship_visuals'].map(n=>'tools/process_studio/'+n+'.py')];
if(root){writeFileSync('public/validator/core.json',JSON.stringify(Object.fromEntries(paths.map(p=>[p,readFileSync(resolve(root,p),'utf8')]))));}
else if(!existsSync('public/validator/core.json'))throw Error('Motor canônico indisponível');
for(const name of ['materialize','revision','projections','roundtrip'])copyFileSync('scripts/'+name+'.py','public/validator/'+name+'.py');
if(root){
 const p=spawnSync(process.env.PYTHON??'python3',['scripts/prepare-source.py',root,'public/validator/base.json','public/official/package.json'],{stdio:'inherit'});
 if(p.status!==0)throw Error('Fonte integral indisponível');
}else if(!existsSync('public/validator/base.json'))throw Error('Fonte integral indisponível');

const explore=spawnSync(process.env.PYTHON??'python3',['scripts/prepare-explore.py',root??'-','public/validator/assets.json','public/candidate-explore'],{stdio:'inherit'});
if(explore.status!==0)throw Error('Assets do leitor indisponíveis');
writeFileSync("public/pyodide/package.json",'{"type":"commonjs"}\n');

// The canonical guide parser requires Python packages; pin and verify Pyodide's own wheels.
// npm installs the runtime; all validation assets are served same-origin in the deployed build.
const lock=JSON.parse(readFileSync('node_modules/pyodide/pyodide-lock.json','utf8')).packages;
const needed=new Set();
function include(k){k=k.replaceAll("_","-");if(needed.has(k))return;needed.add(k);for(const d of lock[k].depends)include(d);}
include('jsonschema');
await Promise.all([...needed].map(async k=>{
 const row=lock[k],path='public/pyodide/'+row.file_name;
 if(!existsSync(path)){
  const {execFile}=await import('node:child_process');
  await new Promise((res,rej)=>execFile('curl',['-fsSL','--retry','2','--max-time','60','https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'+row.file_name,'-o',path],e=>e?rej(e):res()));
 }
 if(createHash('sha256').update(readFileSync(path)).digest('hex')!==row.sha256)throw Error('Wheel checksum mismatch: '+k);
}));
const pip=spawnSync(process.env.PYTHON??'python3',['-m','pip','download','--disable-pip-version-check','--no-deps','--only-binary=:all:','--dest','public/pyodide','markdown-it-py==4.0.0','mdurl==0.1.2'],{stdio:'inherit'});
if(pip.status!==0)throw Error('Guide Markdown packages unavailable');
for(const [name,hash] of Object.entries({'markdown_it_py-4.0.0-py3-none-any.whl':'87327c59b172c5011896038353a81343b6754500a08cd7a4973bb48c6d578147','mdurl-0.1.2-py3-none-any.whl':'84008a41e51615a49fc9966191ff91509e3c40b939176e643fd50a5c2196b8f8'}))if(createHash('sha256').update(readFileSync('public/pyodide/'+name)).digest('hex')!==hash)throw Error('Wheel checksum mismatch: '+name);
