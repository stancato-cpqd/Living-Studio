"""Landing directory for the illustrated Process Studio map."""

from tools.studio_navigation import studio_header, tour_button
from html import escape
from urllib.parse import quote

from tools.process_studio.artifact_types import artifact_icon
from tools.process_studio.guides import context_html as guide_context
from tools.process_studio.relevance import disclosure
from tools.process_studio.enablers import catalog_html, detail_html, enabler_icon, guidance_html, guidance_group
from tools.process_studio.process_map import rule_card
from tools.process_studio.preview import PROCESS_STATES, artifact_actions, asset_href, href, label, ordered_macro_artifacts


ICONS = {
    "D": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4"/>',
    "A": '<path d="M4 4v16h16M8 16v-4m4 4V8m4 8V5"/>',
    "P": '<path d="m12 3 9 5-9 5-9-5 9-5ZM3 12l9 5 9-5M3 16l9 5 9-5"/>',
    "S": '<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2.5"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2"/>',
    "I": '<path d="m7 7-5 5 5 5m10-10 5 5-5 5M14 4l-4 16"/>',
    "V": '<path d="M12 3c3 2 5 2 8 3v6c0 5-5 8-8 9-3-1-8-4-8-9V6c3-1 5-1 8-3Z"/><path d="m9 12 2 2 4-4"/>',
    "R": '<path d="M9 12c3-6 7-9 12-9 0 5-3 9-9 12l-3-3Zm0 0-4 1-2 4 5-1m4-1-1 4-4 2 1-5"/><circle cx="16" cy="8" r="1.4"/>',
    "roles": '<circle cx="9" cy="7" r="3"/><path d="M3 20v-3a6 6 0 0 1 12 0v3M16 4a3 3 0 0 1 0 6m2 3a5 5 0 0 1 3 5v2"/>',
    "artifact": '<path d="M6 3h8l4 4v14H6ZM14 3v5h4M9 12h6m-6 4h6"/>',
    "arrow-right": '<path d="M5 12h14m-6-6 6 6-6 6"/>',
    "overview": '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M9 9v12"/>',
    "flow": '<rect x="9" y="2" width="6" height="5" rx="1"/><rect x="2" y="16" width="6" height="5" rx="1"/><rect x="16" y="16" width="6" height="5" rx="1"/><path d="M12 7v5M5 16v-4h14v4"/>',
    "book": '<path d="M12 6c-3-3-7-3-10-2v15c3-1 7-1 10 2 3-3 7-3 10-2V4c-3-1-7-1-10 2Zm0 0v15"/>',
    "checklist": '<path d="m3 6 2 2 4-4m-6 10 2 2 4-4m3-5h9m-9 8h9m-18 4h18"/>',
    "activity": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="m8 12 3 3 5-6"/>',
}
PHASE_SECTION_ORDER = {
    "riscos e controles": 0, "diretrizes transversais de engenharia": 1, "documentação relacionada": 2,
}
def icon(key, *, size=None):
    drawing = ICONS.get(key, '<circle cx="12" cy="12" r="6"/>')
    # Keep a safe intrinsic size for the search icon even before CSS loads.
    attrs = f' width="{size}" height="{size}" fill="none" stroke="currentColor" stroke-width="1.8"' if size else ""
    return f'<svg viewBox="0 0 24 24" aria-hidden="true"{attrs}>{drawing}</svg>'


def map_layout(profile, *, layout):
    """Arrange the entrance independently from the operational flow."""
    stations = profile["stations"]
    use_prototype = layout and {row["macroatividade_id"] for row in stations} == layout["coordinates"].keys()
    entrance = []
    for station in stations:
        key = station["macroatividade_id"]
        x, y, width = layout["coordinates"][key] if use_prototype else (station["x"], station["y"], station["width"])
        entrance.append({**station, "x": x, "y": y, "width": width, "rules": ()})
    edges = (
        [{"from": start, "to": end, "path": path, "return": False, "conditional": False,
          "bidirectional": both} for start, end, path, both in layout["paths"]]
        if use_prototype else [edge for edge in profile["edges"] if not edge["return"] and not edge["conditional"]]
    )
    world = layout["world"] if use_prototype else profile["world"]
    return {**profile, "stations": entrance, "edges": edges, "world": world, "parallel_rows": (), "has_rules": False}


def station_labels(nodes, *, titles):
    return {
        key: (f'{icon(key)}<span><small>{i:02}</small>'
              f'<strong>{escape(titles.get(key, title))}</strong></span>')
        for i, (key, (title, _, _)) in enumerate(nodes.items(), start=1)
    }


def phase_role_links(reader, role_ids, activity_id=None, macro_id=None):
    links = []
    for role in role_ids:
        name = escape(reader.roles[role]["nome"])
        portrait = reader.role_portrait(reader.index, role)
        context = f' data-role-activity="{escape(activity_id, quote=True)}"' if activity_id else ""
        links.append((role, f'<a data-map-role="{escape(role, quote=True)}"{context} '
                     f'href="{href(reader.index, reader.role_pages[role])}">{portrait}<span>{name}</span></a>'))
    def wrap(items):
        return '<div class="phase-roles">' + "".join(items) + '</div>' if items else ""
    return disclosure(reader, activity_id or macro_id, "roles", links, wrap)


def phase_activity_roles(reader, activity_id):
    role_ids = [role for role in reader.roles if activity_id in reader.role_operations[role]]
    links = phase_role_links(reader, role_ids, activity_id)
    return f'<div class="phase-activity-roles"><h4>Papéis envolvidos</h4>{links}</div>' if links else ""


def phase_detail(reader, key, position, total, next_key=None):
    macro = reader.macro_index[key]
    section = reader.sections[macro["secao_id"]]
    title = escape(reader.macros[key]["nome"])
    page = reader.index

    def render(block_ids, part):
        return reader.render_blocks(page, block_ids, id_prefix=f"playbook-{key}-{part}-")

    activities, shortcuts = [], {}
    phase_id = f"playbook-{escape(key)}"
    for number, activity in enumerate(macro.get("subatividades", ()), start=1):
        identifier = activity["atividade_id"]
        name = reader.activities[identifier]["nome"]
        heading = reader.blocks[activity["heading_bloco_id"]]
        ordered = reader.activity_block_order(activity.get("conteudo_bloco_ids", ()))
        before = [block for block in ordered if reader.blocks[block].get("modo") != "fluxo_subatividade"]
        flows = [block for block in ordered if reader.blocks[block].get("modo") == "fluxo_subatividade"]
        content = (render(before, f"task-{number}") + phase_activity_roles(reader, identifier)
                   + render(flows, f"task-{number}") + guide_context(reader, page, identifier, level=4))
        activities.append(
            f'<li class="phase-activity" data-search-activity="{escape(identifier)}">'
            f'<details><summary id="{phase_id}-task-heading-{escape(heading["id"])}">{escape(name)}</summary>'
            f'{content}</details></li>'
        )
    activity_section = ""
    if activities:
        shortcuts["activities"] = f"{phase_id}-activities"
        activity_section = f"""
<section class="phase-tasks" id="{shortcuts["activities"]}">
  <h3 tabindex="-1">{icon("activity")}Atividades</h3>
  <ul>{"".join(activities)}</ul>
</section>"""

    groups = []
    for block_id in section["bloco_ids"]:
        block = reader.blocks[block_id]
        if block.get("estilo") == "Heading2":
            groups.append((block.get("texto", ""), block_id, []))
        elif groups:
            groups[-1][2].append(block_id)
    sections, overview, completion, highlights, flow_anchors = [], [], [], [], []
    for i, (heading, heading_id, block_ids) in enumerate(sorted(
        groups, key=lambda group: PHASE_SECTION_ORDER.get(group[0].strip().casefold(), len(PHASE_SECTION_ORDER))
    )):
        heading_key = heading.strip().casefold()
        if not block_ids or heading_key in {"objetivo", "atividades"}:
            continue
        heading_anchor = f'{phase_id}-section-heading-{escape(heading_id)}'
        # The legacy information-flow group repeats the per-activity lists.
        # Preserve its search destinations and semantic source in the complete document.
        flow_blocks = [block_id for block_id in block_ids if reader.blocks[block_id].get("modo") == "fluxo_macro"]
        if flow_blocks:
            flow_anchors.extend([heading_anchor] + [f"{phase_id}-flow-{escape(block_id)}" for block_id in flow_blocks])
            block_ids = [block_id for block_id in block_ids if block_id not in flow_blocks]
            if not block_ids:
                continue
            heading_anchor = f"{heading_anchor}-notes"
        special = {"responsabilidades_macro", "artefatos_macro"}
        cards = []
        role_first = False
        for block_id in block_ids:
            mode = reader.blocks[block_id].get("modo")
            if mode in special:
                anchor = f"{phase_id}-record-{escape(block_id)}"
                shortcuts.setdefault(mode, anchor)
                cards.append(phase_records(reader, key, block_id, mode, anchor))
                role_first = role_first or mode == "responsabilidades_macro"
        if cards:
            remaining = [block_id for block_id in block_ids if reader.blocks[block_id].get("modo") not in special]
            notes = ""
            if remaining:
                note_title = "Orientações de responsabilidade" if role_first else "Orientações sobre artefatos"
                notes = (f'<details class="phase-section"><summary>{note_title}</summary>'
                         f'{render(remaining, f"section-{i}")}</details>')
            highlights.append((not role_first, f'<section class="phase-records" id="{heading_anchor}">{"".join(cards)}'
                               f'{notes}</section>'))
        elif heading_key == "critérios de conclusão":
            completion.append(f'<section class="phase-completion" id="{heading_anchor}">'
                              f'<h3 tabindex="-1">{icon("checklist")} {escape(heading)}</h3>'
                              f'{render(block_ids, f"section-{i}")}</section>')
        else:
            markup = ('<details class="phase-section">'
                      f'<summary id="{heading_anchor}">{escape(heading)}</summary>'
                      f'{render(block_ids, f"section-{i}")}</details>')
            if heading_key == "aplicabilidade" or heading_key.startswith(("atividade colaborativa", "atividades colaborativas")):
                overview.append(markup)
            else:
                sections.append(markup)
    # Older/synthetic definitions may lack an explicit inventory block.
    if "artefatos_macro" not in shortcuts and flow_anchors:
        anchor = f"{phase_id}-inventory"
        shortcuts["artefatos_macro"] = anchor
        highlights.append((True, f'<section class="phase-records">{phase_records(reader, key, None, "artefatos_macro", anchor)}</section>'))
    if flow_anchors:
        aliases = "".join(f'<span class="phase-flow-anchor" id="{anchor}"></span>' for anchor in flow_anchors)
        highlights = [(kind, markup.replace('<h3 tabindex="-1">', aliases + '<h3 tabindex="-1">', 1)
                       if kind else markup) for kind, markup in highlights]
    destination = href(page, reader.section_pages[macro["secao_id"]])
    advance = ""
    if next_key is not None:
        following = href(page, reader.section_pages[reader.macro_index[next_key]["secao_id"]])
        advance = (f'<a class="phase-next" data-map-select="{escape(next_key)}" href="{following}">'
                   'Próxima fase <span aria-hidden="true">→</span></a>')
    objective = render(macro.get("objetivo_bloco_ids", ()), "objective")
    heading = f'<header class="phase-heading"><span>{position:02}/{total:02}</span><h2>{title}</h2></header>'
    guidance = (f'<section class="phase-guidance"><h3>Orientações e referências</h3>{"".join(sections)}</section>'
                if sections else "")
    enablers = guidance_group(guidance_html(reader, page, key, macro=True, prefix=f"playbook-{key}-objective-"), level=3)
    overview_markup = f'<section class="phase-overview"><div class="phase-objective">{objective}</div>{"".join(overview)}</section>' if objective or overview else ""
    return f"""
{heading}
{overview_markup}
{"".join(completion)}
{enablers}
{activity_section}
{"".join(markup for _, markup in sorted(highlights, key=lambda group: group[0]))}
{guidance}
{guide_context(reader, page, key)}
<footer class="phase-footer"><a data-station-open href="{destination}">Abrir seção completa</a>{advance}</footer>"""


def phase_records(reader, key, block_id, mode, anchor):
    description = reader.blocks[block_id].get("descricao") if block_id else None
    note = f'<p class="phase-record-note">{escape(description)}</p>' if description else ""
    if mode == "responsabilidades_macro":
        links = phase_role_links(reader, reader.macro_roles(key), macro_id=key)
        return (f'<div id="{anchor}"><h3 tabindex="-1">{icon("roles")}Papéis e responsabilidades</h3>'
                f'{links}{note}</div>')
    activities = list(reader.macros[key]["subatividades"])
    contexts = [row for row in reader.catalog.get("contextos_adicionais", []) if key in row.get("macro_ids", [])]
    artifacts = ordered_macro_artifacts(reader.macros[key], reader.artifacts, contexts, reader.operations)
    items = []
    for artifact, row in artifacts:
        lifecycle = []
        for activity in activities + contexts:
            activity_id = activity["id"]
            interaction = next((item for item in row.get("interacoes", []) if item["atividade_id"] == activity_id), None)
            if interaction is None:
                continue
            title = map_link(reader, key, activity["nome"], activity=activity_id, compact=True) if activity_id in reader.activity_index else escape(activity["nome"])
            if activity in contexts:
                title += ' <small class="phase-context-label">Colaboração</small>'
            badges = "".join(f'<span class="artifact-action action-{tone}">{escape(name)}</span>'
                             for name, tone in artifact_actions(row, activity_id, reader.operations))
            # Ações previstas são a informação principal deste inventário.
            # papeis_fluxo continua na fonte formal e não é exibido aqui.
            lifecycle.append(f'<li><div class="phase-lifecycle-title">{title}</div><div class="artifact-actions">{badges}</div></li>')
        detail = f'<ul class="phase-lifecycle">{"".join(lifecycle)}</ul>' if lifecycle else '<p class="phase-record-note">Vínculo contextual na macroatividade; sem operação local especificada.</p>'
        link = href(reader.index, reader.artifact_pages[artifact])
        items.append((artifact, f'<li><details class="phase-artifact-detail" data-phase-artifact="{escape(artifact, quote=True)}">'
                     f'<summary>{artifact_icon(row)}<span>{escape(row["nome"])}</span></summary>'
                     f'<div class="phase-artifact-body">{detail}<a class="phase-artifact-file" href="{link}">'
                     f'<span>Abrir ficha do artefato</span>{icon("arrow-right")}</a></div></details></li>'))
    def wrap(rows):
        return '<ul class="phase-artifacts">' + "".join(rows) + '</ul>'
    inventory = disclosure(reader, key, "artifacts", items, wrap)
    return (f'<div id="{anchor}"><h3 tabindex="-1">{icon("artifact")}Artefatos <small>{len(artifacts)}</small></h3>'
            '<p class="phase-record-note">Interações previstas por atividade, conforme aplicabilidade. '
            'A ordem de leitura não determina uma sequência de execução.</p>'
            f'{inventory}'
            f'{note if description and not description.startswith("Inventário, interações e condições reconciliadas") else ""}</div>')


def header_for(reader):
    def header(_navigation, theme):
        search = (f'<a class="playbook-icon" data-map-search href="{href(reader.index, reader.search)}" '
                  f'aria-label="Buscar no processo" title="Buscar (Ctrl ou ⌘ + K)">{icon("D")}</a>')
        journeys = next((target for name, target in reader.navigation if name == "Jornadas"), None)
        return studio_header(reader.index, process_entry=reader.index, journeys_entry=journeys,
                             active="Processos", settings=theme, actions=search, help_button=tour_button(process=True))
    return header


def sidebar(reader, nodes):
    def perspective(target, title, count, art, kind, *, library=True):
        trigger = f' data-map-library-open="{kind}"' if library else ""
        return (f'<a class="playbook-card {kind}"{trigger} href="{href(reader.index, target)}">'
                f'<div class="playbook-art" aria-hidden="true">{art}</div>'
                f'<strong>{title}</strong><small>{count}<span aria-hidden="true">›</span></small></a>')

    phases = []
    for i, (key, (title, _, target)) in enumerate(nodes.items(), start=1):
        target_url = href(reader.index, target) if target else f"#estacao-{quote(key, safe='')}"
        phases.append(
            f'<li><a href="{target_url}" data-map-select="{escape(key, quote=True)}">{icon(key)}'
            f'<small>{i:02}</small><span>{escape(title)}</span><b aria-hidden="true">›</b></a></li>'
        )
    team = icon("roles")
    if reader.role_characters:
        team = f'<img src="{asset_href(reader.index, "role-team.webp")}" alt="" loading="lazy">'
    roles = perspective(reader.role_index, "Papéis e responsabilidades", f"{len(reader.roles)} perfis", team, "playbook-team")
    artifact_count = len(reader.artifacts)
    artifacts = perspective(
        reader.artifact_index, "Artefatos", f"{artifact_count} {'artefato' if artifact_count == 1 else 'artefatos'}",
        f'<img src="{asset_href(reader.index, "artifact-gallery.webp")}" alt="" loading="lazy">',
        "playbook-artifacts", library=False,
    ) if artifact_count else ""
    version = escape(reader.process["versao_proposta"])
    state = escape(label(reader.process["estado"], PROCESS_STATES))
    def reference(url, title, symbol, *, count="", library=None):
        trigger = f' data-map-library-open="{library}"' if library else ""
        detail = f'<small>{count}</small>' if count else ""
        return (f'<a href="{url}"{trigger}>{icon(symbol)}'
                f'<span class="playbook-reference-label"><strong>{title}</strong>{detail}</span>'
                f'<span class="playbook-reference-chevron" aria-hidden="true">›</span></a>')

    enablers = ""
    if reader.enablers:
        enabler_art = ''.join(enabler_icon(row) for row in reader.enablers.values())
        enablers = perspective(reader.enabler_index, "Habilitadores", f"{len(reader.enablers)} pilares estratégicos",
                               f'<span class="enabler-pair">{enabler_art}</span>', "playbook-enablers")
    shortcuts = reference(href(reader.index, reader.glossary), "Glossário", "book",
                          count=f"{len(reader.glossary_terms)} verbetes", library="playbook-book")
    shortcuts += reference(href(reader.index, reader.document_index), "Documentação do processo", "artifact",
                           count="Índice, leitura completa e downloads").replace("<a ", '<a data-document-navigation ', 1)
    guides = perspective(reader.guide_index, "Guias e técnicas", f"{len(reader.guides)} guias",
                         icon("book"), "playbook-guides", library=False).replace("<a ", "<a data-document-navigation ", 1) if reader.guides else ""
    flow = flow_details(reader, nodes)
    return f"""
<div class="playbook-directory">
  <p class="playbook-meta">{escape(reader.process["nome"])} · v{version} · {state}</p>
  {reader.version_menu(reader.index)}
  <h1>Explore o playbook</h1>
  <ol class="playbook-phases">{"".join(phases)}</ol>
  {flow}
  <h2>Explore por perspectiva</h2>
  <div class="playbook-perspectives">{roles}{artifacts}{enablers}{guides}</div>
  <h2 id="playbook-references-title">Referências do processo</h2>
  <nav class="playbook-context-links" aria-labelledby="playbook-references-title">{shortcuts}</nav>
</div>"""


def flow_details(reader, nodes):
    """Show the formal control flow alongside the illustrated navigation map."""
    def station(key):
        title, _, target = nodes[key]
        return (f'<a data-map-select="{escape(key, quote=True)}" href="{href(reader.index, target)}">{escape(title)}</a>'
                if target else escape(title))

    def sequence(items):
        return '<ol>' + ''.join(f'<li>{node(item)}</li>' for item in items) + '</ol>'

    def node(item):
        if "macroatividade_id" in item:
            return station(item["macroatividade_id"])
        children = item["etapas"]
        title = escape(item["titulo"])
        if item["tipo"] == "paralelo":
            return f'<strong>{title}</strong><ul>' + ''.join(f'<li>{node(child)}</li>' for child in children) + '</ul>'
        return f'<strong>{title}</strong>{sequence(children)}'

    flow = reader.main_map_flow
    content = ""
    if flow:
        content += sequence(flow["etapas"])
        if flow.get("apoio"):
            content += '<h3>Apoio, quando necessário</h3><ul>' + ''.join(f'<li>{station(key)}</li>' for key in flow["apoio"]) + '</ul>'
    else:
        groups = reader.catalog.get("grupos_paralelos_macroatividades", [])
        if groups:
            content += '<h3>Em paralelo</h3><ul>' + ''.join('<li>' + ' e '.join(station(key) for key in group) + '</li>' for group in groups) + '</ul>'
    rules = ''.join(rule_card(rule, reader.block_link(reader.index, rule["bloco_id"])) for rule in reader.map_rules)
    if rules:
        content += '<h3>Regras operacionais</h3><ul>' + rules + '</ul>'
    graph = reader.catalog.get("grafo_execucao")
    if graph:
        content += '<p>Linhas contínuas representam sequência ou consolidação; pontilhadas representam habilitação condicional. Selecione uma estação para ver as relações individuais.</p>'
        if graph.get("politica"):
            content += '<ul>' + ''.join(f'<li>{escape(text)}</li>' for text in graph["politica"].values()) + '</ul>'
        connections = [
            f'<li>{station(r["origem"])} → {station(r["destino"])} <strong>({escape(r["tipo"])})</strong> — {escape(r["condicao"])}</li>'
            for r in graph["relacoes"]
        ]
        content += '<details><summary>Relações semânticas</summary><ul>' + ''.join(connections) + '</ul></details>'
    elif reader.map_profile["explicit_transitions"]:
        connections = []
        for edge in reader.map_profile["edges"]:
            kinds = [name for key, name in (("return", "retorno"), ("conditional", "condicional")) if edge[key]]
            note = f' ({", ".join(kinds)})' if kinds else ""
            connections.append(f'<li>{escape(nodes[edge["from"]][0])} → {escape(nodes[edge["to"]][0])}{note}</li>')
        if connections:
            content += '<details><summary>Conexões declaradas</summary><ul>' + ''.join(connections) + '</ul></details>'
    for guide, row in reader.guides.items():
        if row.get("showFlow"):
            content += f'<p><a data-document-navigation class="theme-button" href="{href(reader.index, reader.guide_pages[guide])}">Explorar o guia completo</a></p>'
    if not content:
        return ""
    return ('<details class="playbook-flow"><summary>' + icon("flow") + '<span>Como o processo flui</span></summary>'
            '<p>O mapa ilustrado organiza a navegação. A sequência operacional, os paralelismos, as condições e os retornos são descritos aqui.</p>'
            + content + '</details>')


def search_dialog(reader):
    return f"""
<dialog class="playbook-search" aria-label="Buscar no mapa" data-map-finder>
  <form class="map-search-form" role="search">
    {icon("D", size=20)}
    <input type="search" name="q" aria-label="Buscar no processo" placeholder="Buscar no processo…" autocomplete="off">
    <button type="button" data-search-close aria-label="Fechar busca">×</button>
  </form>
  <div class="map-search-filters" role="group" aria-label="Tipos de resultado"></div>
  <div class="map-search-body">
    <p class="map-search-status" role="status"></p>
    <div data-map-search-results></div>
    <button type="button" data-map-search-more hidden>Mais resultados</button>
  </div>
</dialog>"""


def search_navigation():
    return f"""
<nav class="playbook-find-bar" aria-label="Navegar pelos resultados da busca" data-find-bar hidden>
  <div class="playbook-find-controls">
    <button type="button" data-find-query aria-label="Voltar à busca">{icon("D")}<span></span></button>
    <button type="button" data-find-previous aria-label="Resultado anterior">‹</button>
    <output data-find-position aria-live="polite"></output>
    <button type="button" data-find-next aria-label="Próximo resultado">›</button>
    <button type="button" data-find-clear aria-label="Encerrar navegação da busca">×</button>
  </div>
</nav>"""


def map_link(reader, key, title, *, activity=None, block=None, compact=False):
    section = reader.macro_index[key]["secao_id"]
    target = href(reader.index, reader.section_pages[section])
    if block:
        target += "#" + quote(block, safe="")
    if activity:
        target += "#" + quote(reader.activity_index[activity][1], safe="")
    attrs = f' data-map-jump="{escape(key, quote=True)}"'
    if activity:
        attrs += f' data-map-activity="{escape(activity, quote=True)}"'
    if block:
        attrs += f' data-map-block="{escape(block, quote=True)}"'
    if compact:
        return f'<a href="{target}"{attrs} class="phase-lifecycle-link"><span>{escape(title)}</span>{icon("arrow-right")}</a>'
    return f'<a href="{target}"{attrs}>{escape(title)} <span aria-hidden="true">↗</span></a>'


def role_dialog(reader):
    order = {key: i for i, key in enumerate(reader.macros, start=1)}

    cards, profiles = [], []
    for key, role in sorted(reader.roles.items(), key=lambda pair: pair[1]["nome"].casefold()):
        name = escape(role["nome"])
        picture = reader.role_portrait(reader.index, key, framed=True)
        avatars = f'<span class="map-role-avatars">{picture}</span>' if picture else ""
        operations = reader.role_operations[key]
        phases = []
        mapped = set()
        for macro_key, macro in reader.macro_index.items():
            context = reader.context_roles.get(macro_key, {}).get(key)
            activity_ids = [item["atividade_id"] for item in macro.get("subatividades", ())]
            activity_ids = [activity for activity in activity_ids if activity in operations]
            if not context and not activity_ids:
                continue
            mapped.update(activity_ids)
            activities = []
            for activity in activity_ids:
                link = map_link(reader, macro_key, reader.activities[activity]["nome"], activity=activity)
                detail = reader.role_activity_detail(reader.index, key, activity)
                activities.append(f'<li data-role-activity-detail="{escape(activity, quote=True)}" tabindex="-1">{link}{detail}</li>')
            heading = f'{order[macro_key]:02} · {reader.macros[macro_key]["nome"]}'
            phase_link = map_link(reader, macro_key, heading)
            description = f'<p><strong>Como atua:</strong> {escape(context)}</p>' if context else ""
            phases.append(
                f'<section class="map-role-phase">{icon(macro_key)}<div><h3>{phase_link}</h3>'
                f'{description}<ul>{"".join(activities)}</ul></div></section>'
            )
        contexts = []
        for activity in sorted(operations.keys() - mapped):
            item = reader.activities[activity]
            links = " · ".join(map_link(reader, macro_key, reader.macros[macro_key]["nome"])
                               for macro_key in item.get("macro_ids", ()) if macro_key in reader.macro_index)
            reference = f'<p>{links}</p>' if links else ""
            detail = reader.role_activity_detail(reader.index, key, activity)
            contexts.append(f'<li>{escape(item["nome"])}{reference}{detail}</li>')
        extras = "".join(contexts)
        extra_list = f'<h3>Outras participações</h3><ul>{extras}</ul>' if extras else ""
        count = f'{len(phases)} {"etapa" if len(phases) == 1 else "etapas"}'
        classic = href(reader.index, reader.role_pages[key])
        cards.append(
            f'<a class="map-role-card" data-map-role="{escape(key, quote=True)}" href="{classic}">'
            f'{avatars}<strong>{name}</strong><small>{count}</small></a>'
        )
        profile = (
            '<h2>Responsabilidades por etapa</h2>' + "".join(phases)
            if phases else '<p>Sem participação vinculada às etapas do mapa nesta versão.</p>'
        )
        profiles.append(
            f'<article class="map-role-profile" data-map-role-detail="{escape(key, quote=True)}" hidden>'
            f'<div class="map-role-hero">{avatars}<div><h2>{name}</h2><p>{count}</p></div></div>'
            f'<div class="map-role-content">{profile}{extra_list}<a href="{classic}">Ver responsabilidades completas</a></div></article>'
        )
    return f"""
<dialog class="playbook-search playbook-library playbook-role-dialog" aria-label="Papéis e responsabilidades" data-map-library="playbook-team">
  <header class="map-library-bar"><strong data-library-title>Papéis e responsabilidades</strong>
    <button type="button" data-role-back hidden>‹ Voltar à galeria</button>
    <button type="button" data-library-close aria-label="Fechar">×</button></header>
  <div class="map-library-body">
    <div class="map-role-gallery" data-role-gallery>{"".join(cards)}</div>
    {"".join(profiles)}
  </div>
</dialog>"""


def glossary_dialog(reader):
    macros = {row["secao_id"]: key for key, row in reader.macro_index.items()}
    entries = []
    for _, row in sorted(reader.glossary_terms.items()):
        name = row["termo"]
        occurrences = set()
        links = []
        for section, block in sorted(reader.glossary_occurrences[row["id"]]):
            key = macros.get(section)
            if not key or key in occurrences:
                continue
            occurrences.add(key)
            links.append(f'<li>{map_link(reader, key, reader.macros[key]["nome"], block=block)}</li>')
        usages = f'<h3>Onde aparece no mapa</h3><ul>{"".join(links)}</ul>' if links else ""
        entries.append(
            f'<details class="map-glossary-entry" id="map-term-{escape(row["id"])}" data-map-term>'
            f'<summary>{escape(name)}</summary><p>{escape(reader.glossary_definition(row))}</p>{reader.glossary_enabler_link(reader.index, row)}{usages}</details>'
        )
    return f"""
<dialog class="playbook-search playbook-library" aria-label="Glossário do processo" data-map-library="playbook-book">
  <header class="map-library-bar"><strong>Glossário</strong><button type="button" data-library-close aria-label="Fechar">×</button></header>
  <div class="map-search-form">{icon("D")}<input type="search" data-glossary-filter aria-label="Filtrar verbetes"
    placeholder="Filtrar verbetes…" autocomplete="off"></div>
  <div class="map-library-body map-glossary-body">
    <p class="map-search-status" role="status" data-glossary-count></p>
    {"".join(entries)}
  </div>
</dialog>"""


def document_dialog():
    return """
<dialog class="playbook-search playbook-library playbook-reader" aria-labelledby="map-reader-title" data-map-reader>
  <header class="map-library-bar">
    <button type="button" data-reader-back hidden>‹ Voltar</button>
    <strong id="map-reader-title" tabindex="-1">Documentação</strong>
    <button type="button" data-library-close aria-label="Fechar documentação">×</button>
  </header>
  <div class="map-library-body map-reader-body" data-reader-body></div>
</dialog>"""

def enabler_dialog(reader):
    if not reader.enablers:
        return ""
    details = "".join(
        f'<article data-enabler-detail="{key}" hidden>{detail_html(reader, reader.index, key, map_links=True)}</article>'
        for key in reader.enablers)
    return ('<dialog class="playbook-search playbook-library" data-map-library="playbook-enablers" aria-label="Habilitadores">'
            '<header class="map-library-bar"><button type="button" data-enabler-back hidden>‹ Voltar à galeria</button>'
            '<strong data-enabler-title>Habilitadores</strong><button type="button" data-library-close aria-label="Fechar">×</button></header>'
            f'<div class="map-library-body map-enabler-body"><div data-enabler-gallery>{catalog_html(reader, reader.index)}</div>{details}</div></dialog>')
