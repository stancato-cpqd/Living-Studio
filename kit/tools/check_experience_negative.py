"""Disposable mutation: reject intentional visual AND motion degradation."""
import argparse,json,subprocess,sys,tempfile
from pathlib import Path
R=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='living-studio-negative-') as d:
    path=Path(d);name='commercial-v2.4.4.html';source=(R/'examples'/name).read_text()
    for old,new in [('#9271E8','#e84141'),('rotate(${tr.rotation||0}deg)','rotate(0deg)')]:
        if old not in source:sys.exit('Mutation target absent: '+old)
        source=source.replace(old,new)
    (path/name).write_text(source)
    result=subprocess.run([sys.executable,str(R/'tools/check_experience.py'),'--case','comercial','--candidate-dir',str(path),'--out',str(a.out.resolve())],cwd=R)
    report=a.out/'report.json'
    if result.returncode!=1 or not report.is_file():sys.exit('FAIL: expected completed rejection report')
    cases=json.loads(report.read_text())
    if len(cases)!=2 or not all(not x['pass'] and x['trace_differences'] and any(not y['pass'] for y in x['images'].values()) for x in cases):sys.exit('FAIL: did not detect both degradation classes in both viewports')
    print('PASS: intentional visual and motion regression rejected in both viewports')
