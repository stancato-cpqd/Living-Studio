"""Declarative journey package. Author export and trusted compiler worker."""
import argparse, base64, json, re, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'runtime'))
import build as compiler
import configuration
FORMAT='soft-glass.journey/1'
MAX_BYTES=2*1024*1024

def export(scenario_path,out,options=None):
    scenario=compiler.read(scenario_path)
    root=(ROOT/'scenarios/documents').resolve()
    docs={}
    for eid,rel in scenario.get('artifactDocuments',{}).items():
        p=(root/rel).resolve()
        if not p.is_relative_to(root) or p.suffix!='.md': raise ValueError('Documento fora do diretório permitido')
        docs[eid]=p.read_text(encoding='utf-8')
    package={'format':FORMAT,'scenario':scenario,'documents':docs}
    if options is not None: configuration.resolve(options);package['options']=options
    raw=json.dumps(package,ensure_ascii=False,indent=2).encode()
    if len(raw)>MAX_BYTES: raise ValueError('Pacote excede 2 MiB')
    Path(out).write_bytes(raw)

def compile_package(package):
    if not isinstance(package,dict) or not {'format','scenario','documents'}<=set(package) or not set(package)<={'format','scenario','documents','options'} or package['format']!=FORMAT: raise ValueError('Formato de pacote inválido. Importe um arquivo .journey.json, não HTML.')
    s=package['scenario']; docs=package['documents']
    compiler.schema('scenario.schema.json',s)
    if len(s['id'])>100 or len(s['events'])>1000 or len(s['beats'])>500: raise ValueError('Limites: ID de 100 caracteres, 1000 eventos, 500 falas')
    if not isinstance(docs,dict) or set(docs)!=set(s.get('artifactDocuments',{})): raise ValueError('Documentos do pacote não correspondem às referências do cenário')
    if any(not isinstance(v,str) or len(v.encode())>262144 for v in docs.values()): raise ValueError('Markdown inválido ou acima de 256 KiB')
    resolved=configuration.resolve(package.get('options',{}));workflow=resolved['workflow']
    root=ROOT/'scenarios/documents'
    with tempfile.TemporaryDirectory(prefix='import-',dir=root) as tmp:
        tmp=Path(tmp); refs={}
        for i,(eid,source) in enumerate(docs.items()):
            original=Path(s['artifactDocuments'][eid]).name
            if not re.fullmatch(r'[A-Za-z0-9_.-]{1,100}\.md',original): original='document.md'
            folder=tmp/str(i);folder.mkdir();path=folder/original;path.write_text(source,encoding='utf-8');refs[eid]=str(path.relative_to(root))
        s={**s,'artifactDocuments':refs}
        out=tmp/'player.html'; compiler.build(s,resolved['presentation'],out,workflow,resolved['terminology'],resolved['metrics'])
        # Assets from trusted local manifest only.
        cover=resolved['cover']
        return {'id':s['id'],'title':s['title'],'description':s['description'],'sourceDescription':s['description'],'category':resolved['category'],'version':'2.4.4','profiles':resolved['references'],'platformVersion':resolved['platformVersion'],'featured':False,'mode':s['mode'],'chapters':len(s['chapters']),'beats':len(s['beats']),'events':len(s['events']),'html':base64.b64encode(out.read_bytes()).decode(),'cover':'data:image/'+('png' if cover.suffix=='.png' else 'webp')+';base64,'+base64.b64encode(cover.read_bytes()).decode(),'imported':True}

def main():
    ap=argparse.ArgumentParser();sub=ap.add_subparsers(dest='cmd',required=True);e=sub.add_parser('export');e.add_argument('scenario',type=Path);e.add_argument('out',type=Path);e.add_argument('--options',type=Path);sub.add_parser('compile');a=ap.parse_args()
    try:
        if a.cmd=='export':export(a.scenario,a.out,compiler.read(a.options) if a.options else None)
        else:
            raw=sys.stdin.buffer.read(MAX_BYTES+1)
            if len(raw)>MAX_BYTES:raise ValueError('Pacote excede 2 MiB')
            print(json.dumps(compile_package(json.loads(raw)),ensure_ascii=False))
    except Exception as exc: print(str(exc)[:2000],file=sys.stderr);return 1
    return 0
if __name__=='__main__':sys.exit(main())
