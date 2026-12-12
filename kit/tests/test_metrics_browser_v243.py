from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 for width,height in [(1440,900),(390,844)]:
  page=b.new_page(viewport={'width':width,'height':height});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.set_content((ROOT/'examples/metrics-v2.4.3.html').read_text(),wait_until='domcontentloaded');page.wait_for_function('window.SGSceneQA');
  if page.locator('#tourSkip').is_visible():page.locator('#tourSkip').click()
  assert page.locator('#metrics .kpi').count()==3
  assert 'Atendimentos em curso' in page.locator('#metrics').inner_text()
  page.evaluate('SGSceneQA.seek(SGSceneQA.frames.find(f=>f.kind==="dialogue").start+1000)')
  page.screenshot(path=str(ROOT/'examples'/f'preview-metrics-{width}.png'),full_page=True)
  state=page.evaluate('''()=>{for(const f of SGSceneQA.frames){SGSceneQA.seek(f.start);SGSceneQA.seek(f.start+f.ms-1)}return SGSceneQA.state}''')
  assert state['index']==3
  assert 'Atendimentos concluídos' in page.locator('#summaryTiles').inner_text()
  assert 'Pendentes' in page.locator('#summaryTiles').inner_text()
  assert page.locator('#summaryTiles strong').all_inner_texts()==['0','1','1 dias']
  assert not errors,errors
  page.screenshot(path=str(ROOT/'examples'/f'preview-metrics-summary-{width}.png'));page.close();print(width,'PASS')
 b.close()
