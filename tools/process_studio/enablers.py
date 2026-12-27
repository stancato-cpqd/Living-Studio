"""Versioned strategic enablers; activity relationships are indexed, never mirrored."""
from collections import defaultdict
from html import escape
from urllib.parse import urlsplit
import re

from tools.process_studio.preview import href

DRAWINGS = {
    "blocks": '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="8.5" y="14" width="7" height="7" rx="1"/>',
    "sparkles": '<path d="M9 2l1.8 5.2L16 9l-5.2 1.8L9 16l-1.8-5.2L2 9l5.2-1.8ZM19 12v6m-3-3h6M19 2v4m-2-2h4"/>',
    "bee": '<ellipse cx="12" cy="14" rx="4" ry="6"/><path d="M8 12C1 13 1 4 5 5c3 0 5 4 5 4m6 3c7 1 7-8 3-7-3 0-5 4-5 4M8.3 13h7.4m-7.2 3.5h7M10 8 8 4m6 4 2-4m-4 16v2"/>',
}
AI_PREFIX = re.compile(r"^(?:apoio\s+)?(?:ai|ia)-assisted\s*:\s*", re.I)


def index_enablers(model, profile):
    """Validate a revision-bound extension and derive the inverse from activity IDs."""
    def fail(message):
        raise ValueError("Habilitadores: " + message)

    process = model["processo"]
    if not isinstance(profile, dict) or (profile.get("processo_id"), profile.get("versao")) != (
            process["id"], process["versao_proposta"]):
        fail("processo ou versão divergente")
    catalog = {}
    rows = profile.get("habilitadores")
    if not isinstance(rows, list) or not rows:
        fail("catálogo vazio ou inválido")
    for row in rows:
        if not isinstance(row, dict):
            fail("ficha inválida")
        key = row.get("id")
        if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9-]*", key) or key in catalog:
            fail("ID inválido ou duplicado")
        for field in ("nome", "descricao", "proposito", "orientacao"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                fail(f"{key}: campo {field} ausente")
        for field in ("capacidades", "beneficios", "indicadores"):
            if not isinstance(row.get(field), list) or not row[field] or not all(
                    isinstance(v, str) and v.strip() for v in row[field]):
                fail(f"{key}: lista {field} inválida")
        if row.get("icone") not in DRAWINGS:
            fail(f"{key}: ícone desconhecido")
        if row.get("tom") not in ("violet", "amber", "neutral"):
            fail(f"{key}: tom desconhecido")
        catalog[key] = row
    macros = {m["macroatividade_id"]: m for m in model["indices_semanticos"].get("macroatividades", [])}
    activities = {a["atividade_id"]: a for m in macros.values() for a in m["subatividades"]}
    blocks = model["estrutura"]["blocos"]
    # The legacy extraction convention is opt-in via its declared enabler and
    # existing source paragraphs. A same-named enabler without those paragraphs
    # is treated like any other declared capability.
    legacy_ai_targets = {target for target, activity in activities.items()
                         if "ai-assisted" in catalog and any(
                             AI_PREFIX.match(blocks[b].get("texto", "").strip())
                             for b in activity.get("conteudo_bloco_ids", ()))}
    guidance = profile.get("orientacoes", {})
    if not isinstance(guidance, dict) or set(guidance) - (macros.keys() | activities.keys()):
        fail("orientação em atividade ou macroatividade inexistente")
    result = {}
    for target, refs in guidance.items():
        if not isinstance(refs, dict) or not refs or set(refs) - catalog.keys():
            fail(f"{target}: referência de habilitador inválida")
        if target in legacy_ai_targets and "ai-assisted" in refs:
            fail(f"{target}: IA-assisted já é extraída dos blocos formais")
        if not all(isinstance(v, str) and v.strip() for v in refs.values()):
            fail(f"{target}: orientação vazia")
        result[target] = {k: {"texto": v} for k, v in refs.items()}
    # Gains are distinct from process instructions. Keep the legacy guidance
    # projection for existing readers/journey links, but never mix the sources.
    gains = profile.get("ganhos", {})
    if not isinstance(gains, dict) or set(gains) - activities.keys():
        fail("ganho em atividade inexistente")
    gain_index = {}
    for target, refs in gains.items():
        if (not isinstance(refs, dict) or not refs or set(refs) - catalog.keys()
                or (target in legacy_ai_targets and "ai-assisted" in refs) or set(refs) & result.get(target, {}).keys()):
            fail(f"{target}: referência de ganho inválida ou duplicada")
        if not all(isinstance(v, str) and v.strip() for v in refs.values()):
            fail(f"{target}: ganho vazio")
        gain_index[target] = {key: {"texto": value} for key, value in refs.items()}
        result.setdefault(target, {}).update(gain_index[target])

    process_refs = profile.get("orientacoes_processo", {})
    if not isinstance(process_refs, dict) or set(process_refs) - activities.keys():
        fail("orientação do processo em atividade inexistente")
    process_index = {}
    used_blocks = set()
    for target, refs in process_refs.items():
        if (not isinstance(refs, dict) or not refs or set(refs) - catalog.keys()
                or (target in legacy_ai_targets and "ai-assisted" in refs)):
            fail(f"{target}: referência de orientação do processo inválida")
        for key, block_id in refs.items():
            if (not isinstance(block_id, str) or block_id in used_blocks
                    or block_id not in activities[target].get("conteudo_bloco_ids", [])):
                fail(f"{target}: orientação deve apontar para um bloco próprio e ativo")
            block = blocks.get(block_id, {})
            text = block.get("texto", "").strip()
            prefix = catalog[key]["nome"] + ":"
            if block.get("tipo") != "paragrafo" or not text.startswith(prefix) or not text[len(prefix):].strip():
                fail(f"{target}: orientação do processo sem texto ou identificação do habilitador")
            used_blocks.add(block_id)
            process_index.setdefault(target, {})[key] = {
                "texto": text[len(prefix):].strip(), "bloco": block_id,
            }

    # Revisions with separated concepts must not keep old generic guidance
    # for the same enabler, which would reintroduce misleading relationships.
    separated = {key for refs in (*gain_index.values(), *process_index.values()) for key in refs}
    if any(set(refs) & separated for refs in guidance.values()):
        fail("habilitador com ganhos/orientações do processo e orientação legada duplicada")
    ai_blocks = {}
    for target, activity in activities.items():
        for block in activity.get("conteudo_bloco_ids", []):
            text = blocks[block].get("texto", "").strip()
            if "ai-assisted" in catalog and AI_PREFIX.match(text):
                ai_blocks[block] = target
                entry = result.setdefault(target, {}).setdefault("ai-assisted", {"texto": "", "blocos": []})
                entry["blocos"].append(block)
                entry["texto"] = "\n".join(AI_PREFIX.sub("", blocks[b]["texto"].strip()) for b in entry["blocos"])
    # Macro links include declared macro guidance and activity relationships.
    inverse = defaultdict(dict)
    for macro, row in macros.items():
        for key in catalog:
            related = [a["atividade_id"] for a in row["subatividades"]
                       if key in result.get(a["atividade_id"], {})]
            if related or key in result.get(macro, {}):
                inverse[key][macro] = related
    return {"catalogo": catalog, "orientacoes": result, "inverso": dict(inverse), "blocos_ia": ai_blocks,
            "ganhos": gain_index, "orientacoes_processo": process_index}


def enabler_icon(row):
    return (f'<svg class="enabler-icon enabler-{row["tom"]}" viewBox="0 0 24 24" width="24" height="24" '
            f'fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{DRAWINGS[row["icone"]]}</svg>')


def title_link(reader, page, key):
    row = reader.enablers[key]
    return (f'<a class="enabler-heading" data-enabler-link="{key}" href="{href(page, reader.enabler_pages[key])}">'
            f'{enabler_icon(row)}<span>{escape(row["nome"])}</span></a>')


def guidance_html(reader, page, target, *, exclude=(), macro=False, prefix=""):
    sections = []
    for key in reader.enablers:
        if key in exclude:
            continue
        entry = reader.enabler_guidance.get(target, {}).get(key)
        related = reader.enabler_inverse.get(key, {}).get(target, []) if macro else []
        if not entry and not related:
            continue
        is_gain = key in reader.enabler_gains.get(target, {})
        label = "<strong>Ganho:</strong> " if is_gain else ""
        content = f'<p>{label}{escape(entry["texto"])}</p>' if entry else ""
        if related:
            count = len(related)
            content += f'<p class="enabler-count">{count} {"atividade relacionada" if count == 1 else "atividades relacionadas"}.</p>'
        content += method_context(reader, page, key, target)
        anchor = escape(f"{prefix}enabler-{target}-{key}", quote=True)
        sections.append(f'<section class="enabler-guidance" id="{anchor}">'
                        f'<h4>{title_link(reader, page, key)}</h4>{content}</section>')
    return "".join(sections)


def guidance_group(content, *, level=4):
    """Expose only applicable guidance under one accessible heading."""
    if not content:
        return ""
    if level == 4:
        content = content.replace("<h4>", "<h5>").replace("</h4>", "</h5>")
    return (f'<section class="enabler-group"><h{level} class="enabler-group-heading">Habilitadores</h{level}>'
            f'{content}</section>')


def catalog_html(reader, page):
    return '<div class="enabler-gallery">' + "".join(
        f'<article class="enabler-card">{title_link(reader, page, key)}'
        f'<p>{escape(row["descricao"])}</p>'
        + "".join(f'<a href="{href(page, reader.enabler_pages[key])}#method-{method_id}">'
                  f'{escape(method["nome"])}</a>' for method_id, method in reader.enabler_methods.items()
                  if method["habilitador"] == key)
        + f'<small>{sum(len(v) for v in reader.enabler_inverse.get(key, {}).values())} '
          f'{"atividades com ganho" if any(key in refs for refs in reader.enabler_gains.values()) else "atividades relacionadas"}</small></article>'
        for key, row in reader.enablers.items()
    ) + '</div>'


def detail_html(reader, page, key, *, map_links=False):
    row = reader.enablers[key]
    inverse = reader.enabler_inverse.get(key, {})
    def list_section(title, values):
        return f'<h3>{title}</h3><ul>' + "".join(f'<li>{escape(v)}</li>' for v in values) + '</ul>'
    description = f'<p>{escape(row["descricao"])}</p>'
    if not map_links:
        description = (f'<div class="enabler-hero">{enabler_icon(row)}<div><h2>{escape(row["nome"])}</h2>'
                       f'{description}</div></div>')
    sections = [description,
                f'<h3>Propósito</h3><p>{escape(row["proposito"])}</p>',
                list_section("Capacidades", row["capacidades"]),
                list_section("Contribuição esperada para a produtividade", row["beneficios"]),
                f'<h3>Orientações de utilização</h3><p>{escape(row["orientacao"])}</p>',
                method_details(reader, page, key, map_links=map_links)]
    process_guidance = reader.enabler_process_guidance
    separated = (any(key in refs for refs in reader.enabler_gains.values())
                 or any(key in refs for refs in process_guidance.values()))
    if separated:
        sections.append('<h3>Orientações do processo</h3>')
        for macro, record in reader.macro_index.items():
            related = [a["atividade_id"] for a in record["subatividades"]
                       if key in process_guidance.get(a["atividade_id"], {})]
            if not related:
                continue
            target = reader.section_pages[record["secao_id"]]
            jump = f' data-map-jump="{escape(macro, quote=True)}"' if map_links else ""
            sections.append(f'<section class="enabler-phase"><h4><a href="{href(page, target)}"{jump}>'
                            f'{escape(reader.macros[macro]["nome"])}</a></h4>')
            for activity in related:
                entry = process_guidance[activity][key]
                attrs = f'{jump} data-map-activity="{escape(activity, quote=True)}"' if map_links else ""
                sections.append(f'<div class="enabler-activity"><a href="{href(page, target)}#{escape(entry["bloco"], quote=True)}"{attrs}>'
                                f'{escape(activity)} · {escape(reader.activities[activity]["nome"])}</a>'
                                f'<p>{escape(entry["texto"])}</p></div>')
            sections.append('</section>')
        sections.append('<h3>Ganhos do habilitador</h3>')
    elif inverse or not map_links:
        sections.append('<h3>Aplicação no processo</h3>')
    if map_links and inverse:
        macros = " ".join(inverse)
        activity_ids = " ".join(a for values in inverse.values() for a in values)
        sections.append(f'<button class="theme-button" type="button" data-enabler-highlight="{key}" '
                        f'data-enabler-macros="{escape(macros, quote=True)}" data-enabler-activities="{escape(activity_ids, quote=True)}">'
                        f'{"Destacar ganhos no mapa" if separated else "Destacar no mapa"}</button>')
    for macro, activities in inverse.items():
        target = reader.section_pages[reader.macro_index[macro]["secao_id"]]
        jump = f' data-map-jump="{escape(macro, quote=True)}"' if map_links else ""
        sections.append(f'<section class="enabler-phase"><h4><a href="{href(page, target)}"{jump}>'
                        f'{escape(reader.macros[macro]["nome"])}</a></h4>')
        entry = reader.enabler_guidance.get(macro, {}).get(key)
        if entry:
            sections.append(f'<p>{escape(entry["texto"])}</p>')
        for activity in activities:
            _, anchor = reader.activity_index[activity]
            attrs = f'{jump} data-map-activity="{escape(activity, quote=True)}"' if map_links else ""
            sections.append(f'<div class="enabler-activity"><a href="{href(page, target)}#{escape(anchor, quote=True)}"{attrs}>'
                            f'{escape(activity)} · {escape(reader.activities[activity]["nome"])}</a>'
                            f'<p>{escape(reader.enabler_guidance[activity][key]["texto"])}</p></div>')
        sections.append('</section>')
    sections.append(list_section("Indicadores candidatos", row["indicadores"]))
    sections.append('<p class="enabler-count">Indicadores para avaliação; não representam ganhos medidos.</p>')
    backlinks = reader.journey_backlinks(page, reader.journey_enablers.get(key))
    if backlinks:
        sections.append('<h3>Jornadas com uso demonstrado</h3>' + backlinks)
    return '<div class="enabler-detail">' + "".join(sections) + '</div>'


def index_methods(model, profile):
    """Optional editorial methods nested under an existing enabler, never new pillars."""
    def fail(message):
        raise ValueError("Métodos de habilitadores: " + message)
    process = model["processo"]
    if not isinstance(profile, dict) or (profile.get("processo_id"), profile.get("versao")) != (
            process["id"], process["versao_proposta"]):
        fail("processo ou versão divergente")
    e = model["habilitadores"]
    artifacts = {row["id"] for row in model["catalogo"]["artefatos"]}
    methods = {}
    rows = profile.get("metodos")
    if not isinstance(rows, list) or not rows:
        fail("catálogo inválido")
    for row in rows:
        if not isinstance(row, dict):
            fail("ficha inválida")
        key = row.get("id")
        parent = row.get("habilitador")
        if (not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9-]*", key)
                or key in methods or key in e["catalogo"] or not isinstance(parent, str) or parent not in e["catalogo"]):
            fail("ID ou habilitador inválido")
        for field in ("nome", "descricao", "orientacao"):
            if not isinstance(row.get(field), str) or not row[field].strip():
                fail(f"{key}: {field} ausente")
        sources = row.get("fontes")
        if not isinstance(sources, list) or not sources or not all(
                isinstance(s, dict) and isinstance(s.get("titulo"), str) and s["titulo"].strip()
                and isinstance(s.get("url"), str) and re.fullmatch(r"https://[^\s]+", s["url"])
                and urlsplit(s["url"]).netloc for s in sources):
            fail(f"{key}: fontes inválidas")
        refs = row.get("orientacoes")
        if not isinstance(refs, dict) or not refs or not all(
                parent in e["orientacoes"].get(target, {}) and isinstance(value, str) and value.strip()
                for target, value in refs.items()):
            fail(f"{key}: orientação inválida ou sem vínculo com o habilitador")
        for field in ("como_comecar", "palavras_chave", "apoio_complementar"):
            values = row.get(field, [])
            if not isinstance(values, list) or not all(isinstance(value, str) and value.strip() for value in values):
                fail(f"{key}: {field} inválido")
        if not set(row.get("apoio_complementar", ())) <= refs.keys():
            fail(f"{key}: apoio complementar sem orientação")
        related = row.get("artefatos", {})
        if not isinstance(related, dict) or not all(
                target in refs and isinstance(ids, list) and ids
                and all(isinstance(item, str) and item in artifacts for item in ids)
                for target, ids in related.items()):
            fail(f"{key}: vínculo com artefato inválido")
        methods[key] = row
    return methods


def method_context(reader, page, key, target):
    sections = []
    for method_id, row in reader.enabler_methods.items():
        if row["habilitador"] != key or target not in row["orientacoes"]:
            continue
        link = href(page, reader.enabler_pages[key]) + "#" + method_anchor(method_id, target)
        sections.append(f'<div class="enabler-method-context"><a href="{link}">'
                        f'{escape(row["nome"])}</a>{method_guidance(row, target)}</div>')
    return "".join(sections)


def method_anchor(method_id, target):
    return escape(f"method-{method_id}--{target}", quote=True)


def method_support(row, target):
    return "Apoio complementar" if target in row.get("apoio_complementar", ()) else "Apoio direto"


def method_guidance(row, target):
    return f'<p><strong>{method_support(row, target)}.</strong> {escape(row["orientacoes"][target])}</p>'


def method_artifacts(reader, page, row, target):
    links = ", ".join(
        f'<a href="{href(page, reader.artifact_pages[key])}">{escape(reader.artifacts[key]["nome"])}</a>'
        for key in row.get("artefatos", {}).get(target, ())
    )
    return f'<p>Artefatos relacionados: {links}</p>' if links else ""


def method_details(reader, page, key, *, map_links=False):
    sections = []
    for method_id, row in reader.enabler_methods.items():
        if row["habilitador"] != key:
            continue
        sections.append(f'<section class="enabler-method-detail" id="method-{method_id}" tabindex="-1">'
                        f'<h3>{escape(row["nome"])}</h3><p>{escape(row["descricao"])}</p>'
                        f'<p>{escape(row["orientacao"])}</p>')
        if steps := row.get("como_comecar"):
            sections.append('<h4>Como começar</h4><ol>' + "".join(
                f'<li>{escape(step)}</li>' for step in steps) + '</ol>')
        sections.append('<h4>Aplicação no processo</h4>')
        refs = row["orientacoes"]
        for macro, macro_row in reader.macro_index.items():
            activities = [a["atividade_id"] for a in macro_row["subatividades"] if a["atividade_id"] in refs]
            if macro not in refs and not activities:
                continue
            target = reader.section_pages[macro_row["secao_id"]]
            jump = f' data-map-jump="{macro}"' if map_links else ""
            sections.append(f'<section class="enabler-phase" id="{method_anchor(method_id, macro)}" tabindex="-1">'
                            f'<h5><a href="{href(page, target)}"{jump}>{escape(reader.macros[macro]["nome"])}</a></h5>')
            if macro in refs:
                sections.append(method_guidance(row, macro) + method_artifacts(reader, page, row, macro))
            for activity in activities:
                _, anchor = reader.activity_index[activity]
                attrs = f'{jump} data-map-activity="{activity}"' if map_links else ""
                sections.append(f'<div class="enabler-activity" id="{method_anchor(method_id, activity)}" tabindex="-1">'
                                f'<a href="{href(page, target)}#{escape(anchor, quote=True)}"{attrs}>'
                                f'{escape(reader.activities[activity]["nome"])}</a>'
                                f'{method_guidance(row, activity)}{method_artifacts(reader, page, row, activity)}</div>')
            sections.append('</section>')
        sections.append('<h4>Referências oficiais</h4><ul>' + "".join(
            f'<li><a href="{escape(s["url"], quote=True)}">{escape(s["titulo"])}</a></li>'
            for s in row["fontes"]) + '</ul></section>')
    return "".join(sections)
