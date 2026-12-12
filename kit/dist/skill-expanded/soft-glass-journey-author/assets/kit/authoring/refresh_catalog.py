#!/usr/bin/env python3
"""Generate author-facing catalog from the trusted registry and actual manifests."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'runtime'))
import configuration as c
from presentation_assets import manifest

def make():
    registry=c.read('configuration/registry.json'); result={'registry':registry,'platform':c.platform(),'presentationCatalogs':{}}
    for key,path in registry['presentation'].items():
        p=c.read(path);c.validate('presentation',p);m=manifest(p)
        result['presentationCatalogs'][key]={'characters':[{'id':x['id'],'role':x['role']} for x in m['characters']], 'scenes':[{'id':x['id'],'speakers':list(p['anchors'].get(x['id'],{}))} for x in m['scenes']]}
    default=result['presentationCatalogs']['soft-glass@1'];return {**default,**result}
if __name__=='__main__':
    (ROOT/'authoring/asset-catalog.json').write_text(json.dumps(make(),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
