// Per-version storage; the sandboxed player communicates only with its parent.
const keyOf=j=>j.id;
let active=null,session='',pendingResume=0,studio=false;
const localFallback=new Map();
function readLocal(k){try{return localStorage.getItem(k)}catch{return localFallback.get(k)||null}}
function writeLocal(k,v){try{localStorage.setItem(k,v)}catch{localFallback.set(k,v)}}
const progressKey=j=>'sg.progress.v23.'+keyOf(j);
function progress(j){try{return JSON.parse(readLocal(progressKey(j)))||{time:0,duration:0}}catch{return {time:0,duration:0}}}
function saveProgress(j,p){try{writeLocal(progressKey(j),JSON.stringify(p))}catch{}}
function revision(j){return j.revision||1}
function family(j){return j.family||j.id}
function resumeLabel(j){const p=progress(j);return p.time>0&&p.time<p.duration?'Retomar jornada':'Iniciar jornada'}
function bridge(html,token,start){const code=`<script>(()=>{const token=${JSON.stringify(token)},start=${Number(start)||0};let last=-1;const tick=()=>{const q=window.SGSceneQA;if(!q)return;if(last===-1&&start>0)q.seek(Math.min(start,q.duration));last=q.time;parent.postMessage({kind:'sg-progress',token,time:q.time,duration:q.duration},'*')};setInterval(tick,500);addEventListener('message',e=>{if(e.source===parent&&e.data?.token===token&&e.data.kind==='sg-save')tick()})})();<\/script>`;return html.replace(/<\/body>/i,code+'</body>')}
window.addEventListener('message',e=>{const d=e.data;if(!active||e.source!==frame.contentWindow||d?.kind!=='sg-progress'||d.token!==session||!Number.isFinite(d.time)||!Number.isFinite(d.duration)||d.time<0||d.time>d.duration)return;saveProgress(active,{time:d.time,duration:d.duration});});
function startManaged(j,restart=false){active=j;session=crypto.randomUUID?.()||String(Math.random());const p=progress(j);pendingResume=restart||p.time>=p.duration?0:p.time;if(restart)saveProgress(j,{time:0,duration:p.duration});return bridge(new TextDecoder().decode(Uint8Array.from(atob(j.html),c=>c.charCodeAt(0))),session,pendingResume)}
function manage(j){selected=j;$('manageError').textContent='';$('editTitle').value=j.title;$('editDescription').value=j.description;$('editCover').value='';$('deleteVersion').hidden=!j.imported;$('manageDialog').showModal()}
$('cancelManage').onclick=()=>$('manageDialog').close();
$('manageForm').onsubmit=async e=>{e.preventDefault();const j=selected;if(!j)return;const title=$('editTitle').value.trim(),description=$('editDescription').value.trim();if(!title||!description)return;const updated={...j,title,description};const f=$('editCover').files[0];try{if(f){if(!['image/png','image/jpeg','image/webp'].includes(f.type)||f.size>1024*1024)throw Error('Use PNG, JPEG ou WebP até 1 MiB');updated.cover=await new Promise((ok,no)=>{const r=new FileReader();r.onload=()=>ok(r.result);r.onerror=no;r.readAsDataURL(f)})}if(j.imported)await mutate('put',updated);else writeLocal('sg.meta.v23.'+j.id,JSON.stringify({title,description,cover:updated.cover}));Object.assign(j,updated);$('manageDialog').close();render();say('Metadados salvos.')}catch(e){$('manageError').textContent=e.message}};
$('deleteVersion').onclick=async()=>{const j=selected;if(!j?.imported||!confirm('Excluir esta versão da jornada?'))return;try{await mutate('delete',j.id);entries.splice(entries.indexOf(j),1);writeLocal(progressKey(j),JSON.stringify({time:0,duration:0}));category='Todas';rebuildFilters();render();$('manageDialog').close();say('Versão excluída.')}catch(e){$('manageError').textContent=e.message}};
$('workflowStudio').onclick=()=>{studio=true;active=null;library.hidden=true;player.hidden=false;$('activeTitle').textContent='Workflow Studio';$('activeVersion').textContent='Editor de workflow';frame.removeAttribute('sandbox');frame.srcdoc=new TextDecoder().decode(Uint8Array.from(atob(WORKFLOW_STUDIO),c=>c.charCodeAt(0)));$('back').focus()};
for(const j of entries){try{const m=JSON.parse(readLocal('sg.meta.v23.'+j.id));if(m)Object.assign(j,m)}catch{}}
