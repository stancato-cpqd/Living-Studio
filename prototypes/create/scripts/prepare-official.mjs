import {existsSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
const root=fileURLToPath(new URL('../../../',import.meta.url));
const generator=fileURLToPath(new URL('./generate_official.py',import.meta.url));
const manifest=fileURLToPath(new URL('../public/official/manifest.json',import.meta.url));
if(existsSync(root+'process-content/releases.json')){
 const r=spawnSync(process.env.PYTHON??'python3',[generator,'--root',root],{stdio:'inherit'});if(r.error)throw r.error;if(r.status!==0)process.exit(r.status??1);
}else if(!existsSync(manifest))throw Error('Fonte oficial não encontrada: gere o pacote a partir do checkout do Living Studio.');
