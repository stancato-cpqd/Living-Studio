"""Reference DOM/motion and pixel regression; capture only from frozen HTML.
Compare with --candidate-dir and a fresh --out; never regenerate goldens in CI.
"""
import argparse, asyncio, json, os, platform, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.async_api import async_playwright
R=Path(__file__).resolve().parents[1]; G=R/'experience-protection'/'golden'
CASES={'antifraude':'journey-v1.9.12.html','planejamento':'planejamento-pessoas.authoring.html','comercial':'commercial-v2.4.4.html'}
SIZES=[(1440,900),(390,844)]
PLAN='''()=>SGSceneQA.frames.map((f,i)=>{const p=f.plan;const a=p?[0,150,p.enter,Math.floor((p.enter+p.complete)/2),p.complete-1,p.commit-1,p.commit,p.commit+180,p.commit+450,p.commit+900,p.commit+1900,p.exitStart,f.ms-1]:[0,150,300,600,f.ms-1];return {i,kind:f.kind,start:f.start,ms:f.ms,chapter:f.chapter,scene:f.scene,stage:f.stage??null,level:f.level,plan:p?{enter:p.enter,complete:p.complete,commit:p.commit,exitStart:p.exitStart,trigger:p.trigger}:null,offsets:[...new Set(a.map(x=>Math.max(0,Math.min(f.ms-1,x))))].sort((a,b)=>a-b)}})'''
SNAP='''t=>{const q=SGSceneQA;q.seek(t);const rnd=n=>Math.round(n*1000)/1000;const read=e=>{if(!e)return null;const s=getComputedStyle(e),r=e.getBoundingClientRect();return {hidden:e.hidden||s.display==='none'||s.visibility==='hidden',rect:[r.x,r.y,r.width,r.height].map(rnd),opacity:rnd(+s.opacity),transform:s.transform,glow:['--recent-glow','--metric-glow','--avatar-halo'].map(k=>s.getPropertyValue(k).trim()),path:e.getAttribute('d')}};const map={};for(const id of ['stage','sceneNow','scenePrev','cinematicHeading','bubble','speechTail','tailPath','chapterIntro','notice','summary','speakerAvatar','speechActions','metrics','board','seekThumb'])map[id]=read(document.getElementById(id));for(const e of document.querySelectorAll('.issue[data-issue]'))map['issue:'+e.dataset.issue]=read(e);for(const [i,e] of [...document.querySelectorAll('.kpi,.kpi-val,.action-chip,.speech-action,.linked-progress i')].entries())map['part:'+i]=read(e);return {time:q.time,frame:q.frame,committed:q.committedBeat,index:q.state.index,reveal:q.visibleCharacters,dimensions:q.dimensions,speech:document.querySelector('#speech .spoken-visible')?.textContent||'',chat:document.querySelector('#messages').lastElementChild?.querySelector('.spoken-visible')?.textContent||'',kpi:[...document.querySelectorAll('.kpi-val')].map(e=>e.textContent),meter:[...document.querySelectorAll('[id^=meter]')].map(e=>e.style.width),nodes:map}}'''
def shots(plan):
    ds=[f for f in plan if f['plan']]; result=[('initial',0)]
    a=ds[0]; b=ds[len(ds)//2]; c=ds[-1]
    result.extend([('typing',a['start']+(a['plan']['enter']+a['plan']['complete'])//2),('commit',a['start']+a['plan']['commit']),('action',b['start']+min(b['ms']-1,b['plan']['commit']+350)),('exit',c['start']+min(c['ms']-1,c['plan']['exitStart']+100))])
    intro=next((f for f in plan[1:] if f['kind']=='intro'),None)
    if intro:result.append(('transition',intro['start']+min(250,intro['ms']-1)))
    result.append(('final',plan[-1]['start']+plan[-1]['ms']-1))
    return sorted(result,key=lambda x:x[1])
async def settle(page):
    await page.evaluate('''async()=>{await document.fonts.ready;await Promise.all([...document.images].filter(i=>i.src).map(i=>i.decode().catch(()=>{})));await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))}''')
async def open_player(browser,path,w,h):
    page=await browser.new_page(viewport={'width':w,'height':h},device_scale_factor=1,offline=True,reduced_motion='no-preference',locale='pt-BR',timezone_id='America/Sao_Paulo',color_scheme='light')
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    await page.set_content(path.read_text(),wait_until='domcontentloaded',timeout=30000);await page.wait_for_function('window.SGSceneQA')
    if await page.locator('#tourSkip').is_visible():await page.locator('#tourSkip').click()
    await page.evaluate('''()=>{document.activeElement?.blur();SGSceneQA.seek(0);window.scrollTo(0,0)}''');await settle(page)
    return page,errors
async def environment(browser,page):
    session=await page.context.new_cdp_session(page);await session.send('DOM.enable');await session.send('CSS.enable');root=(await session.send('DOM.getDocument'))['root']['nodeId'];fonts={}
    for sel in ['#scenarioTitle','#time']:
        nid=(await session.send('DOM.querySelector',{'nodeId':root,'selector':sel}))['nodeId']
        if nid:fonts[sel]=sorted({f['familyName'] for f in (await session.send('CSS.getPlatformFontsForNode',{'nodeId':nid}))['fonts']})
    return {'browser':browser.version,'system':platform.system(),'machine':platform.machine(),'fonts':fonts,'dpr':1,'locale':'pt-BR','reduced_motion':'no-preference'}
async def collect(browser,case,path,w,h,out,video=False):
    out.mkdir(parents=True,exist_ok=False);page,errors=await open_player(browser,path,w,h)
    try:
        plan=await page.evaluate(PLAN);env=await environment(browser,page);data=[]
        for f in plan:
            batch=await page.evaluate('''({code,times})=>{const snap=eval(code);return times.map(snap)}''',{'code':SNAP,'times':[f['start']+t for t in f['offsets']]});data.extend(batch)
        await page.evaluate('SGSceneQA.seek(0)');await settle(page);images=[]
        for label,t in shots(plan):
            await page.evaluate('t=>SGSceneQA.seek(t)',t);await settle(page);await page.screenshot(path=str(out/(label+'.png')),full_page=True,timeout=30000);images.append({'label':label,'time':t})
        last=next(f for f in reversed(plan) if f['plan']);t=last['start']+min(last['ms']-1,last['plan']['commit']+900)
        await page.evaluate('t=>SGSceneQA.seek(t)',t);await page.locator('#viewPlan').click();await page.evaluate('()=>{document.activeElement?.blur();window.scrollTo(0,0)}');await settle(page);await page.screenshot(path=str(out/'roadmap.png'),full_page=True);images.append({'label':'roadmap','time':t})
        await page.locator('#viewKanban').click();await page.evaluate('()=>{document.activeElement?.blur();window.scrollTo(0,0)}')
        if video:
            selection=await page.evaluate('''()=>SGSceneQA.frames.find(f=>f.kind==='dialogue'&&DATA.scenario.events.slice(f.i?DATA.beats[f.i-1][0]:0,DATA.beats[f.i][0]).some(e=>e.type==='issue.move'&&e.payload.id==='OP-01'))?.start??null''')
            if selection is not None:
                f=next(f for f in plan if f['start']==selection);start=max(0,f['start']+f['plan']['commit']-400);end=min(f['start']+f['ms']-1,start+2000);vd=out/'motion-film-frames';vd.mkdir()
                for i,t in enumerate(range(start,end+1,100)):
                    await page.evaluate('t=>SGSceneQA.seek(t)',t);await settle(page);await page.screenshot(path=str(vd/f'{i:03d}.png'))
                (vd/'timeline.json').write_text(json.dumps({'virtual_ms':list(range(start,end+1,100)),'fps':10},indent=2))
                subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate','10','-i',str(vd/'%03d.png'),'-c:v','libx264','-pix_fmt','yuv420p',str(out/'motion-reference.mp4')],check=True)
        assert not errors,errors
        result={'environment':env,'plan':plan,'trace':data,'images':images};(out/'trace.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n');print(case,w,len(data),'motion samples',len(images),'screenshots',flush=True);return result
    finally:await page.close()
def compare_trace(a,b):
    problems=[]
    def walk(x,y,p):
        if len(problems)>=25:return
        if type(x)!=type(y) and not (type(x) in (int,float) and type(y) in (int,float)):
            problems.append(p+': type mismatch');return
        if isinstance(x,dict):
            if x.keys()!=y.keys():problems.append(p+': keys mismatch');return
            for k in x:walk(x[k],y[k],p+'/'+k)
        elif isinstance(x,list):
            if len(x)!=len(y):problems.append(p+': length mismatch');return
            for i,(u,v) in enumerate(zip(x,y)):walk(u,v,p+'/'+str(i))
        elif type(x) in (int,float):
            tol=1 if '/rect/' in p else .01 if p.endswith('/opacity') else 0
            if abs(x-y)>tol:problems.append(f'{p}: {x} != {y} (tol {tol})')
        elif x!=y:
            if p.endswith('/transform') and isinstance(x,str) and isinstance(y,str) and x.startswith('matrix') and y.startswith('matrix'):
                try:
                    u=[float(z) for z in x.split('(')[1][:-1].split(',')];v=[float(z) for z in y.split('(')[1][:-1].split(',')]
                    if len(u)==len(v) and all(abs(m-n)<=.01 for m,n in zip(u,v)):return
                except ValueError:pass
            problems.append(f'{p}: {str(x)[:140]} != {str(y)[:140]}')
    walk(a,b,'');return problems

def compare_image(expected,actual,diff_path):
    im=Image.open(expected).convert('RGB');now=Image.open(actual).convert('RGB')
    if im.size!=now.size:return {'pass':False,'reason':'dimensions','expected':im.size,'actual':now.size}
    d=np.abs(np.asarray(im,dtype=np.int16)-np.asarray(now,dtype=np.int16));mask=d.max(axis=2)>12;global_ratio=float(mask.mean());mae=float(d.mean());h,w=mask.shape
    local=max(float(mask[y:min(y+128,h),x:min(x+128,w)].mean()) for y in range(0,h,128) for x in range(0,w,128) if min(y+128,h)-y>=32 and min(x+128,w)-x>=32)
    ok=global_ratio<=.002 and mae<=.35 and local<=.025
    if not ok:Image.fromarray(np.uint8(np.clip(d*4,0,255))).save(diff_path)
    return {'pass':ok,'changed_ratio':global_ratio,'mae':mae,'worst_tile_ratio':local}
async def main(a):
    if a.capture:
        if a.candidate_dir.resolve()!=(R/'examples').resolve():raise SystemExit('Capture frozen references only')
        subprocess.run([sys.executable,str(R/'tools/verify_frozen.py')],check=True);out=G;out.mkdir(parents=True,exist_ok=True)
    else:
        if not G.is_dir():raise SystemExit('Golden unavailable')
        out=a.out.resolve()
        if out==G.resolve() or G.resolve() in out.parents or out in G.resolve().parents:raise SystemExit('Evidence must be outside golden tree')
        out.mkdir(parents=True,exist_ok=False)
    reports=[]
    async with async_playwright() as p:
        exe=os.getenv('CHROMIUM_PATH','/usr/bin/chromium');b=await p.chromium.launch(executable_path=exe if Path(exe).is_file() else None,args=['--no-sandbox','--disable-dev-shm-usage'])
        try:
            for case,name in CASES.items():
                if a.case and case!=a.case:continue
                for w,h in SIZES:
                    sub=f'{case}-{w}';result=await collect(b,case,a.candidate_dir/name,w,h,out/sub,a.capture and case=='comercial' and w==1440)
                    if not a.capture:
                        gold=json.loads((G/sub/'trace.json').read_text());errors=compare_trace(gold,result);pics={i['label']:compare_image(G/sub/(i['label']+'.png'),out/sub/(i['label']+'.png'),out/sub/(i['label']+'-diff.png')) for i in gold['images']};report={'case':sub,'pass':not errors and all(x['pass'] for x in pics.values()),'trace_differences':errors,'images':pics};reports.append(report);print(sub,'PASS' if report['pass'] else 'FAIL',str(errors[:2]),flush=True)
        finally:await b.close()
    if not a.capture:
        (out/'report.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2)+'\n');return 0 if all(x['pass'] for x in reports) else 1
    return 0
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--candidate-dir',type=Path,default=R/'examples');p.add_argument('--out',type=Path,default=R/'qa'/'experience-candidate');p.add_argument('--capture',action='store_true');p.add_argument('--case',choices=CASES);sys.exit(asyncio.run(main(p.parse_args())))
