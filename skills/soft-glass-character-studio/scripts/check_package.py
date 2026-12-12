#!/usr/bin/env python3
"""Structural QA only, not a visual or platform acceptance test."""
import json, re, sys, hashlib
from pathlib import Path
from PIL import Image

ID = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
FRAMINGS = {'close','half-body','medium-open','full-body','wide'}
VIEWS = {'front','three-quarter','side'}
EXPRESSIONS = {'neutral','happy','thinking','concerned','surprised'}
POSES = {'neutral','explaining','listening','presenting','reviewing','working','reflecting','collaborating','concerned','celebrating'}
KINDS = {'avatar','body','expression','pose','combined'}

def check(root):
    root = Path(root).resolve()
    report = {'valid':False,'assets':[],'errors':[],'scope':'structural only; human visual review and runtime registration not verified'}
    errors=report['errors']
    try:
        m=json.loads((root/'character.json').read_text(encoding='utf-8'))
        if not isinstance(m,dict): raise ValueError('manifest must be object')
        if set(m)!={'format','id','revision','role','assets'}: raise ValueError('unexpected or missing manifest fields')
        if m['format']!='soft-glass.character-draft/1': raise ValueError('unsupported format')
        if not isinstance(m['id'],str) or not ID.fullmatch(m['id']): raise ValueError('invalid id')
        if type(m['revision']) is not int or m['revision']<1: raise ValueError('invalid revision')
        if not isinstance(m['role'],str) or not m['role'].strip(): raise ValueError('missing role')
        if not isinstance(m['assets'],list) or not m['assets']: raise ValueError('assets must be nonempty list')
        for name in ('identity.md','qa.md'):
            if not (root/name).is_file(): errors.append('missing '+name)
        seen=set(); combos=set()
        for i,a in enumerate(m['assets']):
            try:
                if not isinstance(a,dict) or set(a)!={'kind','file','expression','pose','framing','view','anchor','status'}: raise ValueError('unexpected or missing asset fields')
                if a['kind'] not in KINDS or a['framing'] not in FRAMINGS or a['view'] not in VIEWS: raise ValueError('invalid kind/framing/view')
                if a['expression'] is not None and a['expression'] not in EXPRESSIONS: raise ValueError('unknown expression')
                if a['pose'] is not None and a['pose'] not in POSES: raise ValueError('unknown pose')
                if a['kind']=='expression' and a['expression'] is None: raise ValueError('expression required')
                if a['kind']=='pose' and a['pose'] is None: raise ValueError('pose required')
                if a['kind']=='combined' and (a['pose'] is None or a['expression'] is None): raise ValueError('combined asset needs face and pose')
                if a['status'] != 'candidate': raise ValueError('draft assets must remain candidate; human approval is external')
                xy=a['anchor']
                if not isinstance(xy,list) or len(xy)!=2 or any(type(x) not in (int,float) or not 0<=x<=1 for x in xy): raise ValueError('invalid normalized anchor')
                f=a['file']
                if not isinstance(f,str) or not re.fullmatch(r'images/[a-zA-Z0-9][a-zA-Z0-9_-]*\.(png|webp)',f): raise ValueError('unsafe file path')
                p=root/f
                if not p.is_file() or p.is_symlink() or p.resolve().parent != root/'images': raise ValueError('missing or unsafe image')
                if f in seen: raise ValueError('duplicate image file')
                seen.add(f)
                combo=tuple(a[k] for k in ('kind','expression','pose','framing','view'))
                if combo in combos: raise ValueError('duplicate state combination')
                combos.add(combo)
                if p.stat().st_size>5*1024**2: raise ValueError('image exceeds 5 MiB')
                with Image.open(p) as im:
                    if im.format != {'.png':'PNG','.webp':'WEBP'}[p.suffix]: raise ValueError('extension/format mismatch')
                    if im.width*im.height>16_000_000: raise ValueError('image exceeds 16M pixels')
                    if getattr(im,'is_animated',False): raise ValueError('animated asset not supported')
                    im.load()
                    alpha=im.convert('RGBA').getchannel('A')
                    lo,hi=alpha.getextrema()
                    if lo!=0 or hi==0: raise ValueError('requires visible subject and transparent pixels')
                    report['assets'].append({'file':f,'width':im.width,'height':im.height,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'alpha_extrema':[lo,hi]})
            except Exception as e: errors.append(f'asset {i}: {e}')
    except Exception as e: errors.append(str(e))
    report['valid']=not errors
    return report

if __name__=='__main__':
    if len(sys.argv)!=2: sys.exit('usage: check_package.py <folder>')
    result=check(sys.argv[1]); print(json.dumps(result,ensure_ascii=False,indent=2)); sys.exit(0 if result['valid'] else 1)
