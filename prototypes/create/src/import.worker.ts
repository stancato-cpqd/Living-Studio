self.onmessage=async (event:MessageEvent)=>{
 try{
  const {bytes,base}=event.data;
  const {loadPyodide}=await import(/* @vite-ignore */ base+'pyodide/pyodide.mjs');
  const py=await loadPyodide({indexURL:base+'pyodide/'});
  py.FS.writeFile('/roundtrip.py',await fetch(base+'validator/roundtrip.py').then(r=>{if(!r.ok)throw Error('Validador indisponível.');return r.text()}));
  py.FS.writeFile('/candidate.zip',new Uint8Array(bytes));
  const raw=py.runPython("import json,sys; sys.path.insert(0,'/'); from roundtrip import verify_candidate_zip; json.dumps(verify_candidate_zip(open('/candidate.zip','rb').read()),ensure_ascii=False)");
  self.postMessage({result:JSON.parse(raw)});
 }catch(e){self.postMessage({error:String(e)});}
};
