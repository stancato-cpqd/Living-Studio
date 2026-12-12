"""Compare candidate frame traces to frozen reference HTMLs. Never capture in CI."""
import argparse, asyncio, hashlib, json, os
from pathlib import Path
from playwright.async_api import async_playwright
R=Path(__file__).resolve().parents[1]
G=R/'tests/golden-traces.json'
NAMES=['journey-v1.9.12.html','planejamento-pessoas.authoring.html','commercial-v2.4.4.html']
def digest(state):
    return hashlib.sha256(json.dumps(state,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
async def trace(browser,path):
    page=await browser.new_page(viewport={'width':1440,'height':900},offline=True,reduced_motion='reduce')
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    try:
        await page.set_content(path.read_text(),wait_until='domcontentloaded',timeout=30000)
        await page.wait_for_function('window.SGSceneQA')
        data=await page.evaluate('''()=>{const q=SGSceneQA;const rows=[];for(const f of q.frames){for(const t of [f.start, f.start+f.ms-1]){q.seek(t);rows.push({time:t,kind:f.kind,stage:f.stage??null,chapter:f.chapter??null,scene:f.scene??null,level:f.level??null,index:q.state.index,state:JSON.parse(JSON.stringify(q.state))})}}q.seek(q.duration);return {duration:q.duration,frames:q.frames.length,final:q.state,rows}}''')
        assert not errors,errors
        for row in data['rows']:row['stateSHA256']=digest(row.pop('state'))
        data['finalSHA256']=digest(data.pop('final'))
        return data
    finally:await page.close()
async def main(args):
    async with async_playwright() as p:
        exe=os.getenv('CHROMIUM_PATH','/usr/bin/chromium')
        b=await p.chromium.launch(executable_path=exe if Path(exe).is_file() else None,args=['--no-sandbox','--disable-dev-shm-usage'])
        try: results=dict(zip(NAMES,await asyncio.gather(*(trace(b,args.candidate_dir/n) for n in NAMES))))
        finally:await b.close()
    if args.capture:
        if G.exists():raise SystemExit('Golden traces already exist; refusing to overwrite')
        if args.candidate_dir.resolve()!=(R/'examples').resolve():raise SystemExit('Capture only from frozen references')
        G.write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
    else:
        expected=json.loads(G.read_text())
        for name in NAMES:
            if results[name]!=expected[name]:raise AssertionError('Golden divergence: '+name)
    for name,data in results.items():print(name,data['frames'],'frames',len(data['rows']),'checkpoints', 'CAPTURED' if args.capture else 'PASS',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--candidate-dir',type=Path,default=R/'examples');p.add_argument('--capture',action='store_true');asyncio.run(main(p.parse_args()))
