"""Compare active records by identity, keeping ordered process flows intact."""
from html import escape
import json
from hashlib import sha256
from urllib.parse import quote
from tools.process_studio.preview import href


def normalize(value):
    if isinstance(value, dict):
        return {k:normalize(v) for k,v in value.items() if k not in {"pagina", "estilo"}}
    if isinstance(value, list):
        return [normalize(x) for x in value]
    return " ".join(value.split()) if isinstance(value, str) else value


def records(r, page):
    out = {}
    def put(kind, key, name, value, url):
        out[kind,key] = (name, normalize(value), url)

    for key, macro in r.macros.items():
        sec = r.macro_index.get(key, {}).get("secao_id")
        put("Macroatividade", key, macro["nome"], [macro["nome"], [a["id"] for a in macro["subatividades"]],
            r.context_roles.get(key)], href(page,r.section_pages.get(sec,r.index)))
    for key, a in r.activities.items():
        dest = r.activity_index.get(key)
        url = href(page,r.section_pages[dest[0]])+"#"+quote(dest[1]) if dest else href(page,r.index)
        put("Atividade",key,a["nome"],a,url)
    for m in r.macro_index.values():
        for a in m["subatividades"]:
            key = a["atividade_id"]
            if ("Atividade",key) in out:
                name, value, link = out["Atividade",key]
                put("Atividade",key,name,[value,[r.blocks[x].get("texto","") for x in a["conteudo_bloco_ids"]]],link)
    for kind, rows, routes in (("Papel",r.roles,r.role_pages),("Artefato",r.artifacts,r.artifact_pages),
                                ("Habilitador",r.enablers,r.enabler_pages)):
        for key, item in rows.items():
            put(kind,key,item["nome"],{k:v for k,v in item.items() if k!="tipo_visual"},href(page,routes[key]))
    for key, row in r.guides.items():
        put("Guia", key, row["title"], {k:v for k,v in row.items() if k != "html"} | {"contextos": r.guide_inverse[key]}, href(page, r.guide_pages[key]))
    for term in r.semantic.get("glossario",[]):
        put("Glossário",term["id"],term["termo"],r.glossary_definition(term),href(page,r.glossary)+"#"+quote(term["id"]))
    for k,v in r.catalog.items():
        if k not in {"macroatividades","papeis","artefatos","contextos_adicionais","versao","data","estado","fonte_base"}:
            put("Regra ou fluxo",k,k.replace("_"," "),v,href(page,r.map_page or r.index))
    for k,v in r.semantic.items():
        if k not in {"glossario","macroatividades"}:
            put("Referência",k,k.replace("_"," "),v,href(page,r.document_index))
    for key,block in r.blocks.items():
        if block.get("texto") and block.get("secao_id") in r.section_pages:
            sec = r.sections.get(block["secao_id"], {})
            put("Texto",key,sec.get("titulo",key),block["texto"],r.block_link(page,key))
    put("Habilitador","orientacoes","Orientações",dict(r.enabler_guidance),href(page,r.index))
    put("Visual","imagens","Imagens e ilustrações",
        {str(k.relative_to(r.index.parent)):sha256(v).hexdigest()
         for k,v in r.files.items() if isinstance(v,bytes) and k.suffix in {".webp",".png",".jpg",".gif"}},href(page,r.index))
    put("Visual","perfil","Mapa e personagens",[r.presentation.get("coordinates"),r.presentation.get("shortTitles"),
        r.presentation.get("paths"),{k:[x["id"] for x in v] for k,v in r.role_characters.items()},
        {k:v.get("tipo_visual") for k,v in r.artifacts.items()}],href(page,r.index))
    return out


def comparison(registry, old, new, page):
    before, after = [records(registry.readers[v],page) for v in (old,new)]
    changes, ids = [], set()
    broad = False
    for key in sorted(before.keys() | after.keys()):
        a,b = before.get(key),after.get(key)
        if a and b and a[:2]==b[:2]:
            continue
        kind, ident = key
        if kind != "Visual":
            ids.add(ident)
            broad |= kind in {"Regra ou fluxo","Referência","Texto","Macroatividade"} or ident=="orientacoes"
        status = "Adicionado" if not a else "Removido" if not b else "Alterado"
        details = []
        for v,item in ((old,a),(new,b)):
            if item:
                value = item[1]
                if isinstance(value,dict) and a and b and isinstance(a[1],dict) and isinstance(b[1],dict):
                    value = {k:x for k,x in value.items() if a[1].get(k)!=b[1].get(k)}
                text = value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,indent=2)
                details.append(f'<a href="{item[2]}">v{v} · {escape(item[0])}</a><p>{escape(text)}</p>')
        changes.append(f'<details><summary>{status} · {kind} · {escape((b or a)[0])}</summary>{"".join(details)}</details>')
    impact = []
    for data, scenario, route in registry.references.values():
        if data["processVersion"] != old:
            continue
        used = set(data.get("actorRoles",{}).values()) | set(data.get("instances",{}).values())
        for row in data["scenes"] + data.get("scope",[]):
            used.update([row.get("activityId"),row.get("roleId"),*row.get("artifactIds",[]),*row.get("enablerIds",[])])
        hits = sorted(ids & used)
        label = "Revisar " + ", ".join(hits) if hits else "Revisar mudanças gerais" if broad else "Sem referência direta alterada"
        impact.append(f'<li><a href="{href(page,route)}">{escape(scenario["title"])}</a> · {escape(label)}</li>')
    review = '<h4>Impacto potencial na migração</h4><ul>'+''.join(impact)+'</ul>' if impact else ''
    return f'<h3>O que mudou desde v{old}</h3>{review}<p>{len(changes)} registros alterados</p>'+''.join(changes)
