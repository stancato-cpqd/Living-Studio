"""Commercial domain: compile and browser checks without changing the runtime."""
import json,sys,subprocess,base64,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from playwright.sync_api import sync_playwright

def run():
 package=ROOT/'library/samples/commercial.journey.json'
 r=subprocess.run([sys.executable,str(ROOT/'library/package.py'),'compile'],input=package.read_bytes(),capture_output=True,timeout=90,check=True)
 result=json.loads(r.stdout);assert result['events']==18 and result['chapters']==5 and result['beats']==11
 assert all(result['profiles'][key]=='commercial@1' for key in ['workflow','terminology','presentation','metrics'])
 html=base64.b64decode(result['html']).decode();(ROOT/'examples/commercial-v2.4.4.html').write_text(html)
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
  for w,h in [(1440,900),(390,844)]:
   page=browser.new_page(viewport={'width':w,'height':h},offline=True,reduced_motion='reduce');errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.set_default_timeout(10000);page.set_content(html,wait_until='domcontentloaded');page.wait_for_function('window.SGSceneQA')
   assert page.locator('#metrics .kpi').count()==4
   assert 'Contratos fechados' in page.locator('#metrics').inner_text()
   state=page.evaluate('''()=>{for(const f of SGSceneQA.frames){SGSceneQA.seek(f.start);SGSceneQA.seek(f.start+f.ms-1)}return SGSceneQA.state}''')
   assert state['index']==18 and state['issues']['OP-01']['closed']==8 and state['issues']['OP-02']['blocked']
   assert state['artifacts']['PROP-01']['status']=='approved' and state['gates']['G-01']['status']=='approved'
   metrics=page.evaluate('SGEngine.metrics(SGSceneQA.state)');assert metrics['throughput']==1 and metrics['wip']==1 and metrics['cycleTime']==6 and metrics['blocked']==1,metrics
   assert page.locator('#summaryTiles strong').all_inner_texts()==['1','1','6,0 dias','1'] or page.locator('#summaryTiles strong').all_inner_texts()==['1','1','6 dias','1'],page.locator('#summaryTiles strong').all_inner_texts()
   page.screenshot(path=str(ROOT/'examples'/f'preview-commercial-summary-{w}.png'))
   page.evaluate('SGSceneQA.seek(SGSceneQA.frames.filter(f=>f.kind==="dialogue")[7].start+SGSceneQA.frames.filter(f=>f.kind==="dialogue")[7].plan.exitStart-1)')
   page.screenshot(path=str(ROOT/'examples'/f'preview-commercial-{w}.png'),full_page=True)
   page.locator('#openArtifacts').click();page.locator('#dialogBody [data-artifact="PROP-01"]').click();assert '120.000' in page.locator('#artifactContent').inner_text()
   assert not errors,errors;page.close();print(w,'PASS: all events, metrics, approval, document, offline',flush=True)
  browser.close()
if __name__=='__main__':run()
