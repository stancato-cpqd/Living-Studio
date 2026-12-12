"""Offline Mermaid renderer. Uses installed Gradio 6.5.1's Mermaid 11.12.2 ESM assets.
The browser loads modules via local blob URLs, never an external service.
"""
import importlib.util, posixpath, re, os
from pathlib import Path
from functools import lru_cache
from playwright.sync_api import sync_playwright

@lru_cache(maxsize=1)
def modules():
    spec=importlib.util.find_spec('gradio')
    if not spec: raise RuntimeError('Install gradio==6.5.1 to compile Mermaid diagrams')
    root=Path(spec.origin).parent/'templates/frontend/assets'
    entry='mermaid.core-nQedeAL4.js'; result={}
    def load(name):
        if name in result or not (root/name).is_file(): return
        result[name]=''
        if name=='index-B5Zu_GVg.js':
            result[name]='export const _=(f)=>f(); export const F=()=>{}; export const p=()=>{};';return
        def sub(m):
            ref=posixpath.normpath(posixpath.join(posixpath.dirname(name),m[2]));load(ref)
            return m[1]+'sg/'+ref+m[3]
        result[name]=re.sub(r'''((?:\bfrom\s*|\bimport\s*\(?\s*)["'])(\.{1,2}/[^"']+\.js)(["'])''',sub,(root/name).read_text())
    load(entry)
    if entry not in result: raise RuntimeError('Mermaid assets not found; expected Gradio 6.5.1')
    return result,entry

@lru_cache(maxsize=8)
def render_many(sources):
    if not sources:return ()
    mods,entry=modules()
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox','--disable-dev-shm-usage'])
        try:
            page=b.new_page();page.route('http://**/*',lambda r:r.abort());page.route('https://**/*',lambda r:r.abort());page.set_content('<html><body></body></html>')
            page.evaluate('''mods=>{let imports={};for(let [k,v] of Object.entries(mods))imports['sg/'+k]=URL.createObjectURL(new Blob([v],{type:'text/javascript'}));let s=document.createElement('script');s.type='importmap';s.textContent=JSON.stringify({imports});document.head.append(s)}''',mods)
            return tuple(page.evaluate('''async ([entry,sources])=>{const m=(await import('sg/'+entry)).b5.default;m.initialize({startOnLoad:false,securityLevel:'strict',theme:'base',maxTextSize:20000,flowchart:{htmlLabels:false},themeVariables:{fontFamily:'Arial, sans-serif',primaryColor:'#EAE0FC',primaryTextColor:'#302D48',primaryBorderColor:'#9271E8',lineColor:'#7951CB',secondaryColor:'#DFECFC',tertiaryColor:'#DDF5EB',background:'#FCFBFF'}});let out=[];for(let i=0;i<sources.length;i++){try{if(sources[i].length>20000)throw Error('Diagrama excede o limite');let {svg}=await m.render('sgdiagram'+i,sources[i]);out.push({svg});}catch(e){out.push({error:String(e).slice(0,500)});document.body.replaceChildren();}}return out}''',[entry,list(sources)]))
        finally:b.close()
