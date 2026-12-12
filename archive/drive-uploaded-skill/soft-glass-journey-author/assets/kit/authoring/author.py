#!/usr/bin/env python3
"""Authoring CLI: reuse canonical compiler, no separate business engine."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'runtime'))
import build as compiler

def run(args):
    report={'status':'invalid','scenario':str(args.scenario),'warnings':[],'errors':[]}
    try:
        s=compiler.read(args.scenario); p=compiler.read(args.profile); w=compiler.read(args.workflow) if args.workflow else None
        _,_,result=compiler.validate(s,p,w)
        docs=s.get('artifactDocuments',{}); report.update(id=s['id'],events=len(s['events']),beats=len(s['beats']),documents=len(docs),metrics=result['metrics'])
        for e in s['events']:
            if e['type'] in ('artifact.create','artifact.revise') and e['id'] not in docs:
                report['warnings'].append({'event':e['id'],'message':'Artefato sem conteúdo Markdown; visualizador exibirá estado vazio.'})
        for eid,doc in compiler.artifact_documents(s).items():
            if 'mermaid-error' in doc['html']: report['warnings'].append({'event':eid,'message':'Diagrama Mermaid não renderizado; revisar sintaxe.'})
        if args.out:
            if args.out.resolve()==args.scenario.resolve() or args.out.suffix.lower()!='.html': raise ValueError('Saída deve ser HTML e não sobrescrever o cenário')
            compiler.build(s,p,args.out,w);report['html']=str(args.out)
        report['status']='valid'
    except Exception as e:
        report['errors'].append(str(e))
    return report

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('scenario',type=Path);ap.add_argument('--profile',type=Path,default=ROOT/'presentation/soft-glass.profile.json');ap.add_argument('--workflow',type=Path);ap.add_argument('--out',type=Path);ap.add_argument('--report',type=Path);a=ap.parse_args()
    if a.report and (a.report.suffix.lower()!='.json' or a.report.resolve() in [p.resolve() for p in (a.scenario,a.profile,a.workflow,a.out) if p]): ap.error('Relatório deve ser JSON separado dos arquivos de entrada e saída')
    report=run(a); text=json.dumps(report,ensure_ascii=False,indent=2);print(text)
    if a.report: a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(text+'\n',encoding='utf-8')
    return 0 if report['status']=='valid' else 1
if __name__=='__main__':sys.exit(main())
