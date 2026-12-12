"""Smoke test the frozen acceptance library. No native persistence claim."""
from pathlib import Path
import asyncio
from playwright.async_api import async_playwright
R=Path(__file__).resolve().parents[1]
async def check(browser,w,h):
    page=await browser.new_page(viewport={'width':w,'height':h},offline=True,reduced_motion='reduce')
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_default_timeout(15000)
    await page.set_content((R/'examples/journey-library-v2.5.3.html').read_text(),wait_until='domcontentloaded',timeout=30000)
    assert await page.locator('.journey').count()==3
    await page.locator('#search').fill('antifraude');assert await page.locator('.journey').count()==1
    await page.locator('#search').fill('');assert await page.locator('.journey').count()==3
    for title,count in [('Antifraude',118),('Planejamento de pessoas',32),('Do lead ao contrato',18)]:
        card=page.locator('.journey').filter(has_text=title);assert await card.count()==1
        await card.locator('.start').click()
        frame=page.frame_locator('#frame')
        await frame.locator('#play').wait_for(state='attached')
        fr=page.frames[-1];await fr.wait_for_function('window.SGSceneQA')
        result=await fr.evaluate('''()=>{const q=SGSceneQA;q.seek(q.duration);return {events:q.state.index,correct:JSON.stringify(q.state)===JSON.stringify(SGEngine.replay(DATA.scenario,q.state.index))}}''')
        assert result=={'events':count,'correct':True},result
        await page.locator('#back').click();assert await page.locator('.journey').count()==3
        print(w,title,result,'PASS',flush=True)
    await page.locator('#workflowStudio').click();assert await page.locator('#activeTitle').inner_text()=='Workflow Studio'
    await page.locator('#back').click();assert await page.locator('.journey').count()==3
    assert not errors,errors
    await page.screenshot(path=str(R/'examples'/f'preview-acceptance-{w}.png'),full_page=True)
    await page.close();print(w,'library search, player navigation, final state, studio return PASS',flush=True)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage']);await asyncio.gather(check(b,1440,900),check(b,390,844));await b.close()
if __name__=='__main__':asyncio.run(main())
