"""Real 1x player segment, not a seek-only test. Timing tolerance is generous to
avoid conflating slow CI with changed virtual motion. Report jitter, do not claim FPS.
"""
import argparse, asyncio,json,os,sys
from pathlib import Path
from playwright.async_api import async_playwright
from check_experience import R,CASES,SIZES,open_player
async def case(b,path,w,h):
    p,errs=await open_player(b,path,w,h)
    try:
        # Pick an actual move in the visible board level, or first committed beat.
        start=await p.evaluate('''()=>{const f=SGSceneQA.frames.find(f=>f.kind==='dialogue'&&DATA.scenario.events.slice(f.i?DATA.beats[f.i-1][0]:0,DATA.beats[f.i][0]).some(e=>e.type==='issue.move'))||SGSceneQA.frames.find(f=>f.kind==='dialogue');return f.start+Math.max(0,f.plan.commit-250)}''')
        await p.evaluate('''t=>{SGSceneQA.seek(t);document.querySelector('[data-rate="1"]').click();window.motionAudit=[];window.motionCollect=true;function sample(ts){if(!motionCollect)return;const q=SGSceneQA;motionAudit.push({wall:ts,virtual:q.time,playing:q.playing,index:q.state.index});requestAnimationFrame(sample)}requestAnimationFrame(sample)}''',start)
        await p.locator('#play').click();await p.wait_for_function('t=>SGSceneQA.time>=t+600',arg=start,timeout=8000);await p.locator('#play').click();t=await p.evaluate('SGSceneQA.time');await p.wait_for_timeout(250);assert await p.evaluate('SGSceneQA.time')==t,'Pause advanced clock';await p.locator('#play').click();await p.wait_for_function('t=>SGSceneQA.time>=t+400',arg=t,timeout=8000);await p.locator('#play').click()
        a=await p.evaluate('''()=>{window.motionCollect=false;return {rows:motionAudit,final:SGSceneQA.time,playing:SGSceneQA.playing}}''');rows=a['rows'];assert a['playing']==False and not errs and len(rows)>=5,(errs,len(rows));steps=[(y['wall']-x['wall'],y['virtual']-x['virtual']) for x,y in zip(rows,rows[1:]) if x['playing'] and y['playing'] and y['virtual']>x['virtual']];assert steps;segments=[];segment=[]
        for row in rows:
            if row['playing']:segment.append(row)
            elif segment:segments.append(segment);segment=[]
        if segment:segments.append(segment)
        spans=[(g[-1]['wall']-g[0]['wall'],g[-1]['virtual']-g[0]['virtual']) for g in segments if len(g)>2];assert len(spans)>=2 and all(abs(w-v)<=max(150,w*.2) for w,v in spans),spans
        assert any(y['index']>x['index'] for x,y in zip(rows,rows[1:])), 'Commit not observed';return {'viewport':[w,h],'samples':len(rows),'moving_steps':len(steps),'max_raf_interval_ms':max(x[0] for x in steps),'continuous_spans_wall_virtual_ms':spans,'pause_ms':250,'start_virtual_ms':start,'final_virtual_ms':a['final'],'pass':True}
    finally:await p.close()
async def main(a):
    async with async_playwright() as p:
        exe=os.getenv('CHROMIUM_PATH','/usr/bin/chromium');b=await p.chromium.launch(executable_path=exe if Path(exe).is_file() else None,args=['--no-sandbox','--disable-dev-shm-usage'])
        try:
            results={}
            for k,n in CASES.items():
                for w,h in SIZES:
                    key=f'{k}-{w}';results[key]=await case(b,a.candidate_dir/n,w,h);print(key,results[key],flush=True)
        finally:await b.close()
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--candidate-dir',type=Path,default=R/'examples');p.add_argument('--out',type=Path,default=R/'qa'/'realtime-motion-candidate.json');asyncio.run(main(p.parse_args()))
