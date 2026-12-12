"""Load trusted catalog extensions, never asset paths from imported packages."""
from pathlib import Path
import json,re
from PIL import Image
ROOT=Path(__file__).resolve().parent
def manifest(profile):
    base=json.loads((ROOT/'asset-manifest.json').read_text())
    ref=profile.get('assetCatalog')
    if not ref:return base
    path=(ROOT/ref).resolve()
    if not path.is_relative_to((ROOT/'assets/catalogs').resolve()):raise ValueError('Catálogo fora do diretório autorizado')
    ext=json.loads(path.read_text())
    if set(ext)!={'characters','scenes'}:raise ValueError('Catálogo inválido')
    for group,keys in [('characters',{'id','role','avatar','body'}),('scenes',{'id','file'})]:
        ids={x['id'] for x in base[group]}
        if not isinstance(ext[group],list) or len(ext[group])>30:raise ValueError('Limite de catálogo')
        for item in ext[group]:
            if not isinstance(item,dict) or set(item)!=keys:raise ValueError('Campos de asset inválidos')
            ident=item['id']
            if not isinstance(ident,str) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}',ident) or ident in ids or ident in ('constructor','prototype','__proto__'):raise ValueError('ID de asset inválido ou duplicado')
            ids.add(ident)
            if group=='characters' and (not isinstance(item['role'],str) or not 1<=len(item['role'])<=100):raise ValueError('Papel inválido')
            for k in keys-{'id','role'}:
                f=(ROOT/item[k]).resolve()
                if not f.is_relative_to((ROOT/'assets').resolve()) or f.suffix not in ('.png','.webp') or f.stat().st_size>5*1024*1024:raise ValueError('Asset inválido')
                with Image.open(f) as im:
                    if im.format!= {'.png':'PNG','.webp':'WEBP'}[f.suffix] or im.width*im.height>16000000:raise ValueError('Imagem inválida')
                    im.verify()
            base[group].append(item)
    return base
