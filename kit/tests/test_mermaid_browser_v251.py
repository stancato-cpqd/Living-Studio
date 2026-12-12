"""Offline check of the previously recompiled player, without recompiling diagrams."""
from pathlib import Path
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage']);
 for w,h in [(1440,900),(390,844)]:
  page=b.new_page(viewport={'width':w,'height':h},reduced_motion='reduce',offline=True);errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_default_timeout(8000);page.set_content((R/'examples/artifact-recompiled-v2.4.3.html').read_text(),wait_until='domcontentloaded');page.wait_for_function('window.SGSceneQA');
  if page.locator('#tourSkip').is_visible():page.locator('#tourSkip').click()
  page.evaluate('SGSceneQA.seek(SGSceneQA.duration-1)');page.locator('#openArtifacts').click();page.locator('#dialogBody [data-artifact="DD-001"]').click();fig=page.locator('.mermaid-figure').first;assert page.locator('.mermaid-figure img').count()==2;fig.scroll_into_view_if_needed();page.wait_for_function("Array.from(document.querySelectorAll('.mermaid-figure img')).every(i=>i.complete&&i.naturalWidth>0)");fig.locator('[data-diagram-zoom="1"]').click();assert fig.locator('img').evaluate('(el)=>el.style.width')=='125%';fig.locator('[data-diagram-expand]').click();assert fig.evaluate("e=>e.classList.contains('mermaid-expanded')");fig.locator('[data-diagram-zoom="-1"]').click();fig.locator('[data-diagram-expand]').click();page.locator('#artifactSource').click();assert '```mermaid' in page.locator('#artifactContent pre').inner_text();page.locator('#artifactRendered').click();assert page.locator('.mermaid-figure img').count()==2;assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');page.locator('#closeDialog').click();page.evaluate('SGSceneQA.seek(0)');
  if page.locator('#noticeContinue').is_visible():page.locator('#noticeContinue').click()
  page.evaluate('SGSceneQA.seek(SGSceneQA.frames.find(f=>f.kind==="dialogue").start)');page.locator('#openArtifacts').click();assert 'Nenhum artefato' in page.locator('#dialogBody').inner_text();assert not errors,errors;page.close();print(w,'PASS offline: render, zoom, expand, source toggle, rewind',flush=True)
 b.close()
