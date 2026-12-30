self.onmessage=async (event:MessageEvent)=>{
 let stage='runtime';
 try {
  const {model,version,base,preflight}=event.data;
  const progress=(stage:string)=>{if(!preflight)self.postMessage({progress:stage});};
  progress('Carregando o motor Python…');
  const {loadPyodide}=await import(/* @vite-ignore */ base+'pyodide/pyodide.mjs');
  const py=await loadPyodide({indexURL:base+'pyodide/'});
  progress('Carregando dependências de validação…');
  {await py.loadPackage(['jsonschema',base+'pyodide/markdown_it_py-4.0.0-py3-none-any.whl',base+'pyodide/mdurl-0.1.2-py3-none-any.whl']);}
  progress('Carregando contratos e fontes oficiais…');
  const core=await fetch(base+'validator/core.json').then(r=>{if(!r.ok)throw Error('Motor canônico indisponível');return r.json()});
  for(const [path,content] of Object.entries(core)){const full='/core/'+path;py.FS.mkdirTree(full.slice(0,full.lastIndexOf('/')));py.FS.writeFile(full,content);}
  const assets=await fetch(base+'validator/assets.json').then(r=>{if(!r.ok)throw Error('Assets do leitor indisponíveis');return r.json()});
  for(const [path,data] of Object.entries(assets)){const full='/core/'+path;py.FS.mkdirTree(full.slice(0,full.lastIndexOf('/')));py.FS.writeFile(full,Uint8Array.from(atob(data as string),c=>c.charCodeAt(0)));}
  for(const name of ['materialize','revision','projections'])py.FS.writeFile('/core/'+name+'.py',await fetch(base+'validator/'+name+'.py').then(r=>{if(!r.ok)throw Error('Compilador indisponível');return r.text()}));
  if(model.base&&!/^[a-f0-9]{64}$/.test(model.base.sha256))throw Error('Hash da revisão base inválido');
  const snapshot=model.base?await fetch(base+'validator/bases/'+model.base.sha256+'.json').then(r=>{if(!r.ok)throw Error('Fonte integral indisponível');return r.text()}):'null';
  py.globals.set('snapshot_json',snapshot);
  py.globals.set('input_json',JSON.stringify(model));py.globals.set('version',version);
  stage='canonical';
  progress('Validando e gerando os JSONs…');
  const raw=py.runPython("import sys,json; sys.path.insert(0,'/core'); from materialize import compile_model; json.dumps(compile_model(json.loads(input_json),version,json.loads(snapshot_json)),ensure_ascii=False)");
  const result=JSON.parse(raw);
  if(preflight){self.postMessage({result:{status:result.status}});return;}
  progress('Preparando a visualização Explore…');
  try{
   py.globals.set('candidate_zip',result.zip);
   result.dynamicExplore=JSON.parse(py.runPython("from tools.process_studio.runtime_create import browser_preview; json.dumps(browser_preview(candidate_zip),ensure_ascii=False)"));
  }catch(e){result.warnings.push('Prévia dinâmica indisponível; o ZIP validado inclui a documentação completa. '+String(e));}
  self.postMessage({result});
 }catch(e){self.postMessage({error:String(e),stage});}
};
