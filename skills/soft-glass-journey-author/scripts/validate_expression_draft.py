#!/usr/bin/env python3
"""Validate planning sidecar against the frozen package schema and trusted presentation; not a renderer."""
import json, sys
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[1]/'assets/kit'
sys.path.insert(0,str(ROOT/'runtime'))
import configuration
from presentation_assets import manifest
STATES={'neutral','happy','thinking','concerned','surprised'}
def check(package, draft):
    if not isinstance(package,dict) or package.get('format')!='soft-glass.journey/1': raise ValueError('Pacote incompatível')
    s=package['scenario']; Draft202012Validator(configuration.read('contracts/scenario.schema.json')).validate(s)
    p=configuration.resolve(package.get('options',{}))['presentation']; m=manifest(p)
    chars={c['id'] for c in m['characters']}
    if not isinstance(draft,dict) or set(draft)!={'format','journeyId','beats'} or draft['format']!='soft-glass.expressions-draft/1' or draft['journeyId']!=s['id']: raise ValueError('Plano ou ID inválido')
    if not isinstance(draft['beats'],dict): raise ValueError('beats deve ser objeto')
    beats={b['id']:b for b in s['beats']}; count=0
    for bid, expressions in draft['beats'].items():
        if bid not in beats or not isinstance(expressions,dict) or not expressions: raise ValueError('Beat desconhecido ou mapa vazio: '+bid)
        b=beats[bid]; scene=b.get('scene') if 'processStages' in s else p['visualOverrides'].get(b['chapter'],{}).get(b.get('speaker'),b['chapter'])
        for actor,state in expressions.items():
            if actor not in chars or actor not in p['anchors'].get(scene,{}): raise ValueError('Personagem fora da cena: '+actor)
            if actor!='architect' or not isinstance(state,str) or state not in STATES or not (ROOT/'runtime/assets/characters/architect'/f'{state}.webp').is_file(): raise ValueError('Expressão indisponível: '+actor)
            count+=1
    return {'status':'draft-valid','expressions':count,'importable':False,'rendered':False}
if __name__=='__main__':
    try:
        if len(sys.argv)!=3: raise ValueError('Uso: validate_expression_draft.py pacote.journey.json plano.expressions.draft.json')
        print(json.dumps(check(*(json.loads(Path(p).read_text()) for p in sys.argv[1:])),ensure_ascii=False))
    except Exception as e: print(str(e),file=sys.stderr);sys.exit(1)
