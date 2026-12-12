#!/usr/bin/env python3
"""Export and validate using the exact Journey Library compiler (no alternate engine)."""
import argparse, base64, json, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'library'))
import package as canonical

def prepare(source, options=None):
    if source.name.endswith('.journey.json'):
        if options is not None: raise ValueError('Edite options no pacote explicitamente; nao sobrescreva silenciosamente.')
        raw=source.read_bytes()
    else:
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'export.journey.json'
            canonical.export(source,out,options)
            raw=out.read_bytes()
    if len(raw)>canonical.MAX_BYTES: raise ValueError('Pacote excede 2 MiB')
    return json.loads(raw)

def validate(data):
    # Exactly the same validation and compilation invoked by /api/import.
    result=canonical.compile_package(data)
    report={'status':'valid','validation':'canonical-library-compiler','format':data['format'],
            'id':result['id'],'chapters':result['chapters'],'beats':result['beats'],
            'events':result['events'],'documents':len(data['documents']),
            'profiles':result['profiles'],'platformVersion':result['platformVersion'],
            'warnings':[], 'errors':[]}
    for e in data['scenario']['events']:
        if e['type'] in ('artifact.create','artifact.revise') and e['id'] not in data['documents']:
            report['warnings'].append('Artefato sem Markdown: '+e['id'])
    html=base64.b64decode(result['html'])
    # Compiled DATA uses JSON; only inspect rendered artifact markup, not CSS/JS fallback definitions.
    import re
    match=re.search(rb'<script>\s*(?:const|window\.)?\s*DATA\s*=\s*(\{.*?\})\s*;?\s*</script>',html,re.S)
    if match:
        try:
            for eid,doc in json.loads(match.group(1)).get('artifactDocuments',{}).items():
                if 'mermaid-error' in doc.get('html',''): report['warnings'].append('Mermaid nao renderizado: '+eid)
        except (ValueError,AttributeError): report['warnings'].append('Inspecao do markup Mermaid indisponivel.')
    return report,html

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path);ap.add_argument('--options',type=Path)
    ap.add_argument('--package',type=Path,required=True);ap.add_argument('--report',type=Path,required=True)
    ap.add_argument('--preview',type=Path);a=ap.parse_args()
    paths=[p.resolve() for p in (a.source,a.options,a.package,a.report,a.preview) if p is not None]
    if len(set(paths))!=len(paths):ap.error('Entradas e saidas devem ser arquivos distintos')
    if not a.package.name.endswith('.journey.json') or a.report.suffix!='.json' or (a.preview and a.preview.suffix!='.html'):ap.error('Use .journey.json, .json e .html nas saidas')
    for p in (a.package,a.report,a.preview):
        if p and p.exists():ap.error('Saida ja existe; escolha novo caminho: '+str(p))
    report={'status':'invalid','errors':[]}
    try:
        data=prepare(a.source,canonical.compiler.read(a.options) if a.options else None)
        report,html=validate(data)
        raw=json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()
        if len(raw)>canonical.MAX_BYTES: raise ValueError('Pacote excede 2 MiB')
        a.package.parent.mkdir(parents=True,exist_ok=True);a.package.write_bytes(raw)
        if a.preview:a.preview.parent.mkdir(parents=True,exist_ok=True);a.preview.write_bytes(html)
    except Exception as exc:report={'status':'invalid','errors':[str(exc)]}
    a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 0 if report['status']=='valid' else 1
if __name__=='__main__':sys.exit(main())
