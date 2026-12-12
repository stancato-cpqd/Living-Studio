"""Replay approved players frame-by-frame and exercise continuous playback of the commercial journey."""
from pathlib import Path
from playwright.async_api import async_playwright
import asyncio,json
R=Path(__file__).resolve().parents[1]
async def verify(b,w,h):
 for name,count in [('journey-v1.9.12.html',118),('planejamento-pessoas.authoring.html',32),('commercial-v2.4.4.html',18)]:
  p=await b.new_page(viewport={'width':w,'height':h},offline=True,reduced_motion='reduce'); errors=[];p.on('pageerror',lambda e:errors.append(str(e)));await p.set_content((R/'examples'/name).read_text(),wait_until='domcontentloaded');await p.wait_for_function('window.SGSceneQA');
  if await p.locator('#tourSkip').is_visible():await p.locator('#tourSkip').click()
  result=await p.evaluate('''()=>{const q=SGSceneQA;for(const f of q.frames){q.seek(f.start);q.seek(f.start+f.ms-1);if(JSON.stringify(q.state)!==JSON.stringify(SGEngine.replay(DATA.scenario,q.state.index)))throw Error('Replay mismatch')}return {events:q.state.index,frames:q.frames.length}}''');assert result['events']==count and not errors,(result,errors);print(w,name,result,'PASS',flush=True);await p.close()
async def realtime(b,w,h):
 p=await b.new_page(viewport={'width':w,'height':h},offline=True,reduced_motion='no-preference'); errors=[];p.on('pageerror',lambda e:errors.append(str(e)));await p.set_content((R/'examples/commercial-v2.4.4.html').read_text(),wait_until='domcontentloaded');await p.wait_for_function('window.SGSceneQA');
 if await p.locator('#tourSkip').is_visible():await p.locator('#tourSkip').click()
 await p.evaluate('''()=>{SGSceneQA.seek(0);document.querySelector('[data-rate="4"]').click();window.audit={seen:new Set(),acks:0};function monitor(){const q=SGSceneQA;audit.seen.add(q.frame);if(!q.playing&&q.notice&&q.time<q.duration){audit.acks++;document.getElementById('noticeContinue').click()}if(q.time<q.duration)requestAnimationFrame(monitor)}document.getElementById('play').click();requestAnimationFrame(monitor)}''')
 await p.wait_for_function('SGSceneQA.time>1500&&SGSceneQA.playing',timeout=15000);await p.locator('#play').click();t=await p.evaluate('SGSceneQA.time');await p.wait_for_timeout(350);assert await p.evaluate('SGSceneQA.time')==t;await p.locator('#play').click();await p.wait_for_function('SGSceneQA.time===SGSceneQA.duration&&!SGSceneQA.playing',timeout=120000);result=await p.evaluate('''()=>({visited:audit.seen.size,frames:SGSceneQA.frames.length,events:SGSceneQA.state.index,final:JSON.stringify(SGSceneQA.state)===JSON.stringify(SGEngine.replay(DATA.scenario,18)),acks:audit.acks})''');assert result['visited']==result['frames'] and result['events']==18 and result['final'] and not errors,(result,errors);print(w,'REALTIME PASS',json.dumps(result),flush=True);await p.close()
async def main():
 async with async_playwright() as p:
  b=await p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows']);await asyncio.gather(verify(b,1440,900),verify(b,390,844));await asyncio.gather(realtime(b,1440,900),realtime(b,390,844));await b.close()
asyncio.run(main())
