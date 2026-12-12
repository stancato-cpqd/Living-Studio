from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 for w,h in [(1440,900),(390,844)]:
  states=[]
  for mode in ['complete','narrative','operational']:
   page=browser.new_page(viewport={'width':w,'height':h});page.set_default_timeout(6000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.set_content((ROOT/'examples'/f'presentation-{mode}-v2.4.2.html').read_text(),wait_until='domcontentloaded');page.wait_for_function('window.SGSceneQA && window.SGOnboarding');
   if page.locator('#tourSkip').is_visible():
    if mode=='narrative': assert page.locator('#tourTitle').inner_text()=='Atendimento em foco'
    page.locator('#tourSkip').click()
   assert page.locator('.board-panel').is_visible()==(mode!='narrative')
   assert page.locator('.metrics-panel').is_visible()==(mode!='narrative')
   assert page.locator('.chat').is_visible()==(mode=='complete')
   assert page.locator('.transport').is_visible()
   if mode=='operational': assert page.locator('.board-panel').bounding_box()['y']<page.locator('.middle').bounding_box()['y']
   state=page.evaluate('''()=>{for(const f of SGSceneQA.frames){SGSceneQA.seek(f.start);SGSceneQA.seek(f.start+f.ms-1)}return SGSceneQA.state}''')
   assert state['index']==3,(mode,state['index']);assert not errors,errors;states.append(state)
   page.evaluate('SGSceneQA.seek(SGSceneQA.frames.find(f=>f.kind==="dialogue").start+1000)');page.screenshot(path=str(ROOT/'examples'/f'preview-presentation-{mode}-{w}.png'));page.close();print(w,mode,'PASS',flush=True)
  for k in ['issues','artifacts','gates','solutions','defects','observations','day','index']:
   assert states[0][k]==states[1][k]==states[2][k],k
 browser.close()
