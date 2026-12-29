self.onmessage=async (event:MessageEvent)=>{
 try {
  const {model,version,base}=event.data;
  const {loadPyodide}=await import(/* @vite-ignore */ base+'pyodide/pyodide.mjs');
  const py=await loadPyodide({indexURL:base+'pyodide/'});
  if(model.catalogs.guides.length){await py.loadPackage(['jsonschema',base+'pyodide/markdown_it_py-4.0.0-py3-none-any.whl',base+'pyodide/mdurl-0.1.2-py3-none-any.whl']);}
  const core=await fetch(base+'validator/core.json').then(r=>{if(!r.ok)throw Error('Motor canônico indisponível');return r.json()});
  for(const [path,content] of Object.entries(core)){const full='/core/'+path;py.FS.mkdirTree(full.slice(0,full.lastIndexOf('/')));py.FS.writeFile(full,content);}
  py.FS.writeFile('/core/materialize.py',await fetch(base+'validator/materialize.py').then(r=>{if(!r.ok)throw Error('Compilador indisponível');return r.text()}));
  py.globals.set('input_json',JSON.stringify(model));py.globals.set('version',version);
  const raw=py.runPython("import sys,json; sys.path.insert(0,'/core'); from materialize import compile_model; json.dumps(compile_model(json.loads(input_json),version),ensure_ascii=False)");
  self.postMessage({result:JSON.parse(raw)});
 }catch(e){self.postMessage({error:String(e)});}
};
