"""Build a self-contained, read-only library using trusted precompiled players."""
from pathlib import Path
import json,base64,argparse,sys
from html import escape

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'runtime'))
import configuration
def build(out):
    platform=configuration.platform()
    catalog=json.loads((ROOT/'library/catalog.json').read_text())
    entries=[];ids=set()
    for item in catalog:
        if item['category'] not in platform['categories']: raise ValueError('Categoria não cadastrada: '+item['category'])
        scenario=json.loads((ROOT/item['scenario']).read_text())
        if scenario['id'] in ids: raise ValueError('Duplicate journey ID: '+scenario['id'])
        ids.add(scenario['id'])
        # Trusted shipped HTML only; no user-supplied import in v2.1.
        html=(ROOT/item['html']).read_bytes()
        cover=(ROOT/item['cover']).read_bytes()
        entries.append({**{k:item[k] for k in ['title','description','category','version','featured']},'id':scenario['id'],'mode':scenario['mode'],'sourceDescription':scenario['description'],'chapters':len(scenario['chapters']),'beats':len(scenario['beats']),'events':len(scenario['events']),'html':base64.b64encode(html).decode(),'cover':'data:image/webp;base64,'+base64.b64encode(cover).decode()})
    data='const WORKFLOW_STUDIO='+json.dumps(base64.b64encode((ROOT/'examples/workflow-studio.html').read_bytes()).decode())+';const CATALOG='+json.dumps(entries,ensure_ascii=True).replace('<','\\u003c')+';'
    template=(ROOT/'library/index.html').read_text();
    for k in ('name','tagline','libraryTitle','libraryDescription','disclaimer'): template=template.replace('/*PLATFORM_'+k+'*/',escape(platform[k]));
    tokens=(ROOT/'runtime/src/tokens.css').read_text();app=(ROOT/'library/app.js').read_text().replace('/*MANAGEMENT*/',(ROOT/'library/management.js').read_text()).replace('/*IMPORT*/',(ROOT/'library/import.js').read_text())
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(template.replace('/*TOKENS*/',tokens).replace('/*CATALOG*/',data).replace('/*APP*/',app),encoding='utf-8')
    print(f'{len(entries)} journeys; {out.stat().st_size} bytes; {out}')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=ROOT/'examples/journey-library-v2.5.1.html');build(p.parse_args().out)
