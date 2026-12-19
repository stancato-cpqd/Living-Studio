"""Landing directory for the illustrated Process Studio map."""

from tools.studio_navigation import studio_header
from html import escape
from urllib.parse import quote

from tools.process_studio.artifact_types import artifact_icon
from tools.process_studio.preview import PROCESS_STATES, FLOW_LABELS, artifact_actions, asset_href, href, label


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
    "activity": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="m8 12 3 3 5-6"/>',
}
SHORT_TITLES = {
    "D": "Descobrir", "A": "Analisar", "P": "Projetar", "S": "Setup",
    "I": "Implementar", "V": "Validar", "R": "Disponibilizar",
}
PROTOTYPE_COORDS = {
    "D": (200, 222, 222), "A": (99, 396, 157), "P": (301, 396, 157),
    "S": (200, 558, 176), "I": (200, 778, 190), "V": (200, 998, 190), "R": (200, 1218, 190),
}
PROTOTYPE_PATHS = (
    ("D", "A", "M200 222V233 Q200 246 186 246H113 Q99 246 99 260"),
    ("D", "P", "M200 222V233 Q200 246 214 246H287 Q301 246 301 260"),
    ("A", "P", "M181 349H219"),
    ("A", "S", "M99 396V406Q99 420 115 420H180Q200 420 200 436"),
    ("P", "S", "M301 396V406Q301 420 285 420H220Q200 420 200 436"),
    ("S", "I", "M200 558V601"), ("I", "V", "M200 778V821"), ("V", "R", "M200 998V1041"),
)
PHASE_SECTION_ORDER = {
    "riscos e controles": 0, "diretrizes transversais de engenharia": 1, "documentação relacionada": 2,
}
BOOK = """
<svg viewBox="0 0 200 110" aria-hidden="true">
  <defs>
    <linearGradient id="book-cover" x2="1" y2="1"><stop stop-color="#9a79ff"/><stop offset="1" stop-color="#4026a8"/></linearGradient>
    <linearGradient id="book-paper"><stop stop-color="#e7efff"/><stop offset=".43" stop-color="#b49df5"/><stop offset=".5" stop-color="#7968ca"/><stop offset=".57" stop-color="#d8d8ff"/><stop offset="1" stop-color="#c1faff"/></linearGradient>
  </defs>
  <g transform="rotate(-8 100 60)" stroke-linejoin="round">
    <path d="M29 48L87 26L170 46V78L103 105L29 74Z" fill="url(#book-cover)" stroke="#b690ff" stroke-width="2"/>
    <path d="M35 43L99 57L165 42V74L103 99L35 70Z" fill="#8468d9" stroke="#dbc7ff"/>
    <path id="book-page" d="M35 34Q72 23 102 54Q135 22 165 33L165 65Q137 57 102 86Q68 57 35 63Z" transform="translate(0 10)" fill="url(#book-paper)" stroke="#e6e4ff"/>
    <use href="#book-page" y="-4"/><use href="#book-page" y="-8"/>
    <path d="M102 56V87M48 42Q71 39 89 55M48 49Q71 46 89 62M48 56Q71 53 83 63M117 55Q137 39 154 41M117 62Q137 46 154 48M117 69Q137 53 154 55" stroke="#7c65cb" fill="none" stroke-width="2.2" stroke-linecap="round"/>
    <path d="M132 63L147 58V91L139 86L132 97Z" fill="#00d7bf"/>
  </g>
  <path fill="#76ffe5" d="M98 3Q98 21 115 22Q98 24 98 41Q96 24 80 22Q96 21 98 3M153 4Q154 13 163 14Q154 15 153 24Q152 15 143 14Q152 13 153 4"/>
  <circle fill="#76ffe5" cx="46" cy="28" r="3"/><circle fill="#76ffe5" cx="125" cy="20" r="2"/>
</svg>"""


def icon(key):
    drawing = ICONS.get(key, '<circle cx="12" cy="12" r="6"/>')
    return f'<svg viewBox="0 0 24 24" aria-hidden="true">{drawing}</svg>'


def map_layout(profile, *, prototype):
    """Arrange the entrance independently from the operational flow."""
    stations = profile["stations"]
    use_prototype = prototype and {row["macroatividade_id"] for row in stations} == PROTOTYPE_COORDS.keys()
    entrance = []
    for station in stations:
        key = station["macroatividade_id"]
        x, y, width = PROTOTYPE_COORDS[key] if use_prototype else (station["x"], station["y"], station["width"])
        entrance.append({**station, "x": x, "y": y, "width": width, "rules": ()})
    edges = (
        [{"from": start, "to": end, "path": path, "return": False, "conditional": False,
          "bidirectional": (start, end) == ("A", "P")} for start, end, path in PROTOTYPE_PATHS]
        if use_prototype else [edge for edge in profile["edges"] if not edge["return"] and not edge["conditional"]]
    )
    world = {"width": 400, "height": 1252} if use_prototype else profile["world"]
    return {**profile, "stations": entrance, "edges": edges, "world": world, "parallel_rows": (), "has_rules": False}


def station_labels(nodes, *, software):
    return {
        key: (f'{icon(key)}<span><small>{i:02}</small>'
              f'<strong>{escape(SHORT_TITLES.get(key, title) if software else title)}</strong></span>')
        for i, (key, (title, _, _)) in enumerate(nodes.items(), start=1)
    }


def phase_role_links(reader, role_ids, activity_id=None):
    links = []
    for role in role_ids:
        name = escape(reader.roles[role]["nome"])
        portrait = reader.role_portrait(reader.index, role)
        context = f' data-role-activity="{escape(activity_id, quote=True)}"' if activity_id else ""
        links.append(f'<a data-map-role="{escape(role, quote=True)}"{context} '
                     f'href="{href(reader.index, reader.role_pages[role])}">{portrait}<span>{name}</span></a>')
    return '<div class="phase-roles">' + "".join(links) + '</div>' if links else ""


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
                   + render(flows, f"task-{number}"))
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
  <h3 tabindex="-1">Atividades</h3>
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
                              f'<h3 tabindex="-1">{icon("activity")} {escape(heading)}</h3>'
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
    links = "".join(
        f'<a class="theme-button" data-phase-shortcut href="#{shortcuts[mode]}" aria-label="{label}">'
        f'{icon(icon_key)}<span>{text}</span></a>'
        for mode, label, text, icon_key in (
            ("activities", "Atividades", "Atividades", "activity"),
            ("responsabilidades_macro", "Papéis e responsabilidades", "Papéis", "roles"),
            ("artefatos_macro", "Artefatos", "Artefatos", "artifact"),
        ) if mode in shortcuts
    )
    navigation = f'<nav class="phase-shortcuts" aria-label="Atalhos da macroatividade">{links}</nav>' if links else ""
    heading = f'<header class="phase-heading"><span>{position:02}/{total:02}</span><h2>{title}</h2></header>'
    guidance = (f'<section class="phase-guidance"><h3>Orientações e referências</h3>{"".join(sections)}</section>'
                if sections else "")
    overview_markup = f'<section class="phase-overview"><div class="phase-objective">{objective}</div>{"".join(overview)}</section>' if objective or overview else ""
    return f"""
<div class="phase-navigation">{heading}{navigation}</div>
{overview_markup}
{activity_section}
{"".join(markup for _, markup in sorted(highlights, key=lambda group: group[0]))}
{"".join(completion)}
{guidance}
<footer class="phase-footer"><a data-station-open href="{destination}">Abrir seção completa</a>{advance}</footer>"""


def phase_records(reader, key, block_id, mode, anchor):
    description = reader.blocks[block_id].get("descricao") if block_id else None
    note = f'<p class="phase-record-note">{escape(description)}</p>' if description else ""
    if mode == "responsabilidades_macro":
        links = phase_role_links(reader, reader.macro_roles(key))
        return (f'<div id="{anchor}"><h3 tabindex="-1">{icon("roles")}Papéis e responsabilidades</h3>'
                f'{links}{note}</div>')
    activities = list(reader.macros[key]["subatividades"])
    contexts = [row for row in reader.catalog.get("contextos_adicionais", []) if key in row.get("macro_ids", [])]
    linked_ids = {flow["artefato_id"] for activity in activities + contexts for flow in activity.get("fluxo_artefatos", [])}
    artifacts = [(artifact, row) for artifact, row in reader.artifacts.items()
                 if key in row.get("macro_ids", []) or artifact in linked_ids]
    items = []
    for artifact, row in artifacts:
        lifecycle = []
        for activity in activities + contexts:
            activity_id = activity["id"]
            interaction = next((item for item in row.get("interacoes", []) if item["atividade_id"] == activity_id), None)
            if interaction is None:
                continue
            title = map_link(reader, key, activity["nome"], activity=activity_id) if activity_id in reader.activity_index else escape(activity["nome"])
            if activity in contexts:
                title += ' <small class="phase-context-label">Colaboração</small>'
            badges = "".join(f'<span class="artifact-action action-{tone}">{escape(name)}</span>'
                             for name, tone in artifact_actions(row, activity_id, reader.operations))
            flow = ", ".join(FLOW_LABELS.get(value, value) for value in interaction.get("papeis_fluxo", []))
            direction = f'<small class="phase-flow-label">Fluxo informacional: {escape(flow)}</small>' if flow else ""
            lifecycle.append(f'<li><div>{title}</div><div class="artifact-actions">{badges}</div>{direction}</li>')
        detail = f'<ul class="phase-lifecycle">{"".join(lifecycle)}</ul>' if lifecycle else '<p class="phase-record-note">Vínculo contextual na macroatividade; sem operação local especificada.</p>'
        link = href(reader.index, reader.artifact_pages[artifact])
        items.append(f'<li><details class="phase-artifact-detail" data-phase-artifact="{escape(artifact, quote=True)}">'
                     f'<summary>{artifact_icon(row)}<span>{escape(row["nome"])}</span></summary>'
                     f'{detail}<a class="phase-artifact-file" href="{link}">Abrir ficha do artefato</a></details></li>')
    return (f'<div id="{anchor}"><h3 tabindex="-1">{icon("artifact")}Artefatos <small>{len(artifacts)}</small></h3>'
            '<p class="phase-record-note">Interações previstas por atividade, conforme aplicabilidade. '
            'A ordem de leitura não determina uma sequência de execução.</p>'
            f'<ul class="phase-artifacts">{"".join(items)}</ul>'
            f'{note if description and not description.startswith("Inventário, interações e condições reconciliadas") else ""}</div>')


def header_for(reader):
    def header(_navigation, theme):
        search = (f'<a class="playbook-icon" data-map-search href="{href(reader.index, reader.search)}" '
                  f'aria-label="Buscar no processo" title="Buscar (Ctrl ou ⌘ + K)">{icon("D")}</a>')
        journeys = next((target for name, target in reader.navigation if name == "Jornadas"), None)
        return studio_header(reader.index, process_entry=reader.index, journeys_entry=journeys,
                             active="Processos", settings=theme, actions=search)
    return header


def sidebar(reader, nodes):
    def perspective(target, title, count, art, kind, *, library=True):
        trigger = f' data-map-library-open="{kind}"' if library else ""
        return (f'<a class="playbook-card {kind}"{trigger} href="{href(reader.index, target)}">'
                f'<div class="playbook-art" aria-hidden="true">{art}</div>'
                f'<strong>{title}</strong><small>{count}<span aria-hidden="true">↗</span></small></a>')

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
    glossary = perspective(reader.glossary, "Glossário", f"{len(reader.glossary_terms)} verbetes", BOOK, "playbook-book")
    artifact_count = len(reader.artifacts)
    artifacts = perspective(
        reader.artifact_index, "Artefatos", f"{artifact_count} {'artefato' if artifact_count == 1 else 'artefatos'}",
        icon("artifact"), "playbook-artifacts", library=False,
    ) if artifact_count else ""
    version = escape(reader.process["versao_proposta"])
    state = escape(label(reader.process["estado"], PROCESS_STATES))
    shortcuts = "".join(
        f'<a href="{href(reader.index, target)}">{name}</a>'
        for name, target in (("Visão geral", reader.overview), ("Fluxo e regras", reader.map_page))
        if target is not None
    ) + '<a href="#documentacao">Documentação</a>'
    return f"""
<div class="playbook-directory">
  <p class="playbook-meta">{escape(reader.process["nome"])} · v{version} · {state}</p>
  <h1>Explore o playbook</h1>
  <ol class="playbook-phases">{"".join(phases)}</ol>
  <h2>Explore por perspectiva</h2>
  <div class="playbook-perspectives">{roles}{glossary}{artifacts}</div>
  <nav class="playbook-context-links" aria-label="Outros recursos do processo">{shortcuts}</nav>
</div>"""


def search_dialog(reader):
    return f"""
<dialog class="playbook-search" aria-label="Buscar no mapa" data-map-finder>
  <form class="map-search-form" role="search">
    {icon("D")}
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


def map_link(reader, key, title, *, activity=None, block=None):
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
            f'<summary>{escape(name)}</summary><p>{escape(reader.glossary_definition(row))}</p>{usages}</details>'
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
