"""Render real reference SoundSystem cues via Chromium OfflineAudioContext.
This checks synthesis, not physical speakers, browser unlock, or real-time scheduling.
"""
import argparse, asyncio, json, os, sys, wave
from pathlib import Path
import numpy as np
from playwright.async_api import async_playwright
R=Path(__file__).resolve().parents[1];G=R/'experience-protection'/'sound';EX=R/'examples'/'commercial-v2.4.4.html'
JS='''async()=>{const spec=SGSound.cues,rate=44100,n=rate,results={};for(const key of Object.keys(spec)){const actual=new OfflineAudioContext(1,n,rate);const wrapped={state:'running',get currentTime(){return actual.currentTime},destination:actual.destination,createGain:()=>actual.createGain(),createOscillator:()=>actual.createOscillator(),resume:async()=>{}};const sound=new SGSound.SoundSystem({contextFactory:()=>wrapped,volume:.35});if(!await sound.enable()||!sound.play(key,true))throw Error('Cue not played '+key);const buf=await actual.startRendering();results[key]=Array.from(buf.getChannelData(0),v=>Math.max(-32768,Math.min(32767,Math.round(v*32767))));}return {spec,rate,results}}'''
async def render(path):
    async with async_playwright() as p:
        exe=os.getenv('CHROMIUM_PATH','/usr/bin/chromium');b=await p.chromium.launch(executable_path=exe if Path(exe).is_file() else None,args=['--no-sandbox','--disable-dev-shm-usage']);page=await b.new_page(offline=True);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        try:
            await page.set_content(path.read_text(),wait_until='domcontentloaded');await page.wait_for_function('window.SGSound');data=await page.evaluate(JS);data['browser']=b.version;assert not errors,errors;return data
        finally:await b.close()
def wav(path,data,rate):
    with wave.open(str(path),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(np.asarray(data,dtype='<i2').tobytes())
def read(path):
    with wave.open(str(path),'rb') as w:return w.getframerate(),np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(np.int32)
async def main(a):
    if a.capture:
        if G.exists() or a.candidate.resolve()!=EX.resolve():raise SystemExit('Capture once from frozen reference only')
        out=G
    else:
        out=a.out.resolve()
        if out==G.resolve() or G.resolve() in out.parents or out in G.resolve().parents:raise SystemExit('Do not overwrite golden')
    out.mkdir(parents=True,exist_ok=False);data=await render(a.candidate);samples=data.pop('results');(out/'cues.json').write_text(json.dumps(data,indent=2)+'\n');rate=data['rate'];merged=[]
    for k,arr in samples.items():
        assert max(abs(x) for x in arr)>0,k;wav(out/(k+'.wav'),arr,rate);merged.extend(arr);merged.extend([0]*(rate//4))
    wav(out/'all-cues.wav',merged,rate)
    if a.capture:print('CAPTURED',len(samples),'real synthesized cues');return 0
    expected=json.loads((G/'cues.json').read_text());report={'spec_equal':expected==data,'waveforms':{}}
    for k in expected['spec']:
        r1,x=read(G/(k+'.wav'));r2,y=read(out/(k+'.wav'));ok=r1==r2 and x.shape==y.shape;delta=int(np.max(np.abs(x-y))) if ok else None;report['waveforms'][k]={'pass':ok and delta<=2,'max_delta_pcm16':delta}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');ok=report['spec_equal'] and all(x['pass'] for x in report['waveforms'].values());print('PASS' if ok else 'FAIL',report);return 0 if ok else 1
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--capture',action='store_true');p.add_argument('--candidate',type=Path,default=EX);p.add_argument('--out',type=Path,default=R/'qa'/'sound-candidate');sys.exit(asyncio.run(main(p.parse_args())))
