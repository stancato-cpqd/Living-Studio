"""Run explicitly: python tests/test_stability_v251.py [--controlled].
Native mode uses actual HTTP and IndexedDB; controlled mode substitutes only
transport and storage, with real HTTP compilation via urllib. No browser policy changes.
"""
import argparse, base64, copy, json, os, subprocess, sys, urllib.request, urllib.error
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
SAMPLE=json.loads((ROOT/'library/samples/commercial.journey.json').read_text())
LIB=ROOT/'examples/journey-library-v2.5.1.html'

def run(controlled):
 server=subprocess.Popen([sys.executable,'library/serve.py','--port','18765'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
 try:
  print(server.stdout.readline().strip(),flush=True);url='http://127.0.0.1:18765'
  def api(raw):
   req=urllib.request.Request(url+'/api/import',data=raw.encode(),headers={'Content-Type':'application/json','Origin':url})
   try:
    with urllib.request.urlopen(req,timeout=125) as r:return [r.status,json.load(r)]
   except urllib.error.HTTPError as e:return [e.code,json.load(e)]
  with urllib.request.urlopen(url+'/api/health',timeout=10) as r:assert json.load(r)['version']=='2.5.1'
  html=LIB.read_text(); data={}; prefs={}
  if controlled:
   begin=html.index('function database(){');end=html.index('let ready=false;',begin)
   html=html[:begin]+'''async function store(entry){await window.qaStore(entry)}
async function mutate(method,value){await window.qaMutate(method,value)}
async function load(){return await window.qaLoad()}
'''+html[end:]
   html=html.replace("if(!['http:','https:'].includes(location.protocol))","if(false)").replace("const health=await fetch('/api/health');","const health={ok:true,json:async()=>({version:'2.5.1'})};")
   html=html.replace("const r=await fetch('/api/import',{method:'POST',headers:{'Content-Type':'application/json'},body:raw});","const response=await window.qaApi(raw);const r={ok:response[0]===200,json:async()=>response[1]};")
   html=html.replace("function readLocal(k){try{return localStorage.getItem(k)}catch{return localFallback.get(k)||null}}","function readLocal(k){return window.qaPrefs[k]??null}").replace("function writeLocal(k,v){try{localStorage.setItem(k,v)}catch{localFallback.set(k,v)}}","function writeLocal(k,v){window.qaPrefs[k]=v;window.qaWrite(k,v)}")
  with sync_playwright() as p:
   exe=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium')
   b=p.chromium.launch(executable_path=exe if Path(exe).exists() else None,args=['--no-sandbox','--disable-dev-shm-usage'])
   for w,h in [(1440,900),(390,844)]:
    data.clear();prefs.clear();ctx=b.new_context(viewport={'width':w,'height':h});errors=[]
    def new_page():
     page=ctx.new_page();page.set_default_timeout(15000);page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
     if controlled:
      page.expose_function('qaStore',lambda e:data.update({e['id']:e}));page.expose_function('qaLoad',lambda:list(data.values()));page.expose_function('qaMutate',lambda m,v:data.pop(v,None) if m=='delete' else data.update({v['id']:v}));page.expose_function('qaApi',api);page.expose_function('qaWrite',lambda k,v:prefs.update({k:v}));page.set_content('<script>window.qaPrefs='+json.dumps(prefs)+'</script>'+html,wait_until='domcontentloaded',timeout=30000)
     else:page.goto(url,wait_until='domcontentloaded',timeout=30000)
     page.wait_for_function("!document.querySelector('#importButton').disabled");return page
    page=new_page(); assert page.locator('.journey').count()==3
    def upload(pkg):page.locator('#importFile').set_input_files({'name':'test.journey.json','mimeType':'application/json','buffer':json.dumps(pkg).encode()})
    bad=copy.deepcopy(SAMPLE);bad['options']['workflow']='unknown@1';upload(bad);page.wait_for_function("document.querySelector('#importStatus').dataset.error==='true'");assert page.locator('.journey').count()==3
    upload(SAMPLE);page.wait_for_function("document.querySelectorAll('.journey').length===4",timeout=130000)
    upload(SAMPLE);page.wait_for_function("document.querySelector('#importStatus').dataset.error==='true'");assert 'já existe' in page.locator('#importStatus').inner_text()
    second=copy.deepcopy(SAMPLE);second['scenario']['title']='Jornada comercial revisada';upload(second);page.wait_for_function("document.querySelectorAll('.journey').length===5",timeout=130000)
    card=page.locator('.journey').filter(has_text='Jornada comercial revisada');assert card.count()==1;assert 'R3' in card.inner_text();rid=card.get_attribute('data-id');card.locator('.manage').click();page.locator('#editTitle').fill('Revisão editada');page.locator('#editDescription').fill('Descrição de teste');cover=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/l2sAAAAASUVORK5CYII=');page.locator('#editCover').set_input_files({'name':'cover.png','mimeType':'image/png','buffer':cover});page.locator('#manageForm button[type=submit]').click();page.get_by_text('Revisão editada',exact=True).wait_for();card=page.locator(f'.journey[data-id="{rid}"]');assert card.locator('img').get_attribute('src').startswith('data:image/png;base64,')
    card.locator('.start').click();fr=page.frames[-1];fr.wait_for_function('window.SGSceneQA');fr.evaluate('SGSceneQA.seek(5000)');page.wait_for_timeout(1300);page.locator('#back').click();assert 'Retomar' in card.locator('.start').inner_text();page.close();page=new_page();card=page.locator(f'.journey[data-id="{rid}"]');assert page.locator('.journey').count()==5;assert 'Revisão editada' in card.inner_text() and 'Retomar' in card.locator('.start').inner_text();assert card.locator('img').get_attribute('src').startswith('data:image/png;base64,');card.locator('.start').click();fr=page.frames[-1];fr.wait_for_function('window.SGSceneQA && SGSceneQA.time>=5000');page.locator('#back').click();card.locator('.manage').click();page.locator('#deleteVersion').click();page.wait_for_function("document.querySelectorAll('.journey').length===4");page.close();page=new_page();assert page.locator('.journey').count()==4;assert page.locator(f'.journey[data-id="{rid}"]').count()==0;assert not errors,errors;ctx.close();print(w,'PASS', 'controlled adapters' if controlled else 'native IndexedDB and localStorage',flush=True)
   b.close()
 finally:server.terminate();server.wait(timeout=10)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--controlled',action='store_true');run(ap.parse_args().controlled)
