"""Run after test_configuration_api_v241.py creates the recompiled fixture."""
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 for w,h in [(1440,900),(390,844)]:
  snapshots=[]
  for name,count in [('journey-v1.9.12.html',118),('planejamento-pessoas.authoring.html',32),('planejamento-recompiled-v2.4.1.html',32)]:
   page=browser.new_page(viewport={'width':w,'height':h});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.set_content((ROOT/'examples'/name).read_text(),wait_until='domcontentloaded');page.wait_for_function('window.SGSceneQA');page.locator('#tourSkip').click()
   state=page.evaluate('''()=>{for(const f of SGSceneQA.frames){SGSceneQA.seek(f.start);SGSceneQA.seek(f.start+f.ms-1)}return SGSceneQA.state}''')
   assert state['index']==count,(name,state['index']);assert not errors,errors;snapshots.append(state);page.close();print(w,name,count,'events PASS',flush=True)
  for k in ['issues','artifacts','gates','solutions','defects','observations','day','index']:assert snapshots[1][k]==snapshots[2][k],k
 browser.close()
