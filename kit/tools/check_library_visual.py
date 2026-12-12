"""Visual regression of catalog, details, filtered list and Workflow Studio."""
import argparse, asyncio, json, os, sys
from pathlib import Path
from playwright.async_api import async_playwright
from check_experience import R,SIZES,compare_image,settle
G=R/'experience-protection'/'library';EX=R/'examples'/'journey-library-v2.5.3.html'
async def take(b,path,out,w,h):
    page=await b.new_page(viewport={'width':w,'height':h},device_scale_factor=1,offline=True,locale='pt-BR',timezone_id='America/Sao_Paulo',color_scheme='light',reduced_motion='no-preference');errors=[];page.on('pageerror',lambda e:errors.append(str(e)));out.mkdir(parents=True)
    async def shot(name):
        await page.evaluate('()=>{document.activeElement?.blur();window.scrollTo(0,0)}');await settle(page);await page.screenshot(path=str(out/(name+'.png')),full_page=True)
    try:
        await page.set_content(path.read_text(),wait_until='domcontentloaded');await page.locator('.journey').first.wait_for();assert await page.locator('.journey').count()==3;await shot('catalog')
        await page.locator('#search').fill('antifraude');assert await page.locator('.journey').count()==1;await shot('filtered')
        await page.locator('.journey .detail').click();await page.locator('#details').wait_for(state='visible');await shot('detail');await page.locator('#closeDetails').click();await page.locator('#search').fill('')
        await page.locator('#workflowStudio').click();await page.wait_for_function('document.getElementById("activeTitle").textContent==="Workflow Studio"');fr=page.frame_locator('#frame');await fr.locator('body').wait_for();await page.wait_for_timeout(350);await shot('studio');await page.locator('#back').click();assert await page.locator('.journey').count()==3
        assert not errors,errors;print(w,'library: 4 screenshots',flush=True)
    finally:await page.close()
async def main(a):
    if a.capture:
        if G.exists() or a.candidate.resolve()!=EX.resolve():raise SystemExit('Capture once from frozen reference')
        out=G
    else:
        out=a.out.resolve()
        if out==G.resolve() or G.resolve() in out.parents or out in G.resolve().parents:raise SystemExit('Do not overwrite golden')
    out.mkdir(parents=True,exist_ok=False)
    async with async_playwright() as p:
        exe=os.getenv('CHROMIUM_PATH','/usr/bin/chromium');b=await p.chromium.launch(executable_path=exe if Path(exe).is_file() else None,args=['--no-sandbox','--disable-dev-shm-usage'])
        try:
            for w,h in SIZES:await take(b,a.candidate,out/str(w),w,h)
            (out/'environment.json').write_text(json.dumps({'browser':b.version,'dpr':1,'locale':'pt-BR','viewport':SIZES},indent=2))
        finally:await b.close()
    if a.capture:return 0
    report={str(w):{s:compare_image(G/str(w)/(s+'.png'),out/str(w)/(s+'.png'),out/str(w)/(s+'-diff.png')) for s in ['catalog','filtered','detail','studio']} for w,h in SIZES};ok=(G/'environment.json').read_bytes()==(out/'environment.json').read_bytes() and all(v['pass'] for group in report.values() for v in group.values());(out/'report.json').write_text(json.dumps({'pass':ok,'images':report},indent=2));print('PASS' if ok else 'FAIL',flush=True);return 0 if ok else 1
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--capture',action='store_true');p.add_argument('--candidate',type=Path,default=EX);p.add_argument('--out',type=Path,default=R/'qa'/'library-candidate');sys.exit(asyncio.run(main(p.parse_args())))
