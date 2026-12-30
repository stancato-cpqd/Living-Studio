"""Landing directory for the illustrated Process Studio map."""

from tools.studio_navigation import studio_header, tour_button
from html import escape
from tools.process_studio.flow_management import context_html as flow_context
import json
import re
from urllib.parse import quote

from tools.process_studio.artifact_types import artifact_icon
from tools.process_studio.guides import context_html as guide_context, links_html as guide_links
from tools.process_studio.relevance import disclosure, inline_disclosure
from tools.process_studio.activity_focus import inline_activity_groups
from tools.process_studio.map_mascots import mascot_avatar
from tools.process_studio.enablers import catalog_html, detail_html, enabler_icon, guidance_html, guidance_group, method_anchor, method_support
from tools.process_studio.preview import badge_context, PROCESS_STATES, artifact_action_badges, artifact_condition_legend, asset_href, href, label, ordered_macro_artifacts, paragraph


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
    "guide": '<path d="M5 3h14v18H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Zm0 14h14M9 3v9l3-2 3 2V3"/>',
    "book": '<path d="M12 6c-3-3-7-3-10-2v15c3-1 7-1 10 2 3-3 7-3 10-2V4c-3-1-7-1-10 2Zm0 0v15"/>',
    "checklist": '<path d="m3 6 2 2 4-4m-6 10 2 2 4-4m3-5h9m-9 8h9m-18 4h18"/>',
    "collaboration": '<circle cx="6" cy="5" r="2"/><circle cx="6" cy="19" r="2"/><circle cx="18" cy="9" r="2"/><path d="M6 7v10m0-2c0-4 4-6 10-6"/>',
    "filter": '<path d="M4 4h16l-6 7v6l-4 3v-9Z"/>',
    "blocks": '<rect x="3" y="3" width="8" height="8" rx="1"/><rect x="13" y="3" width="8" height="8" rx="1"/><rect x="3" y="13" width="8" height="8" rx="1"/><rect x="13" y="13" width="8" height="8" rx="1"/>',
    "shield": '<path d="M12 3 20 6v6c0 5-4 8-8 9-4-1-8-4-8-9V6Z"/><path d="m9 12 2 2 4-4"/>',
    "layers": '<path d="m12 3 9 5-9 5-9-5ZM3 12l9 5 9-5M3 16l9 5 9-5"/>',
    "activity": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="m8 12 3 3 5-6"/>',
}
RELATED_DOCUMENTATION = "documentação relacionada"
PHASE_SECTION_ORDER = {
    "riscos e controles": 0, "diretrizes transversais de engenharia": 1, RELATED_DOCUMENTATION: 2,
}
PHASE_TABLE_SECTIONS = {
    "aplicabilidade": ("filter", "contexto", "contextos"),
    "riscos e controles": ("shield", "registro", "registros"),
    "diretrizes transversais de engenharia": ("checklist", "diretriz", "diretrizes"),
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


def phase_role_links(reader, role_ids, activity_id=None, macro_id=None, *, classify=True, accountable=None, secondary_ids=()):
    links = []
    for role in dict.fromkeys([*role_ids, *secondary_ids]):
        name = escape(reader.roles[role]["nome"])
        portrait = reader.role_portrait(reader.index, role)
        context = f' data-role-activity="{escape(activity_id, quote=True)}"' if activity_id else ""
        if macro_id:
            context += f' data-role-macro="{escape(macro_id, quote=True)}"'
            if not activity_id:
                contribution = reader.context_roles.get(macro_id, {}).get(role, "").strip()
                if contribution:
                    context += f' data-role-contribution="{escape(contribution, quote=True)}"'
        if activity_id and reader.show_responsibility_badges:
            details = reader.activity_role_details(activity_id, role)
            if details:
                context += f' data-role-responsibility="{escape(json.dumps(details, ensure_ascii=False), quote=True)}"'
        kind = ' class="phase-role-accountable"' if role == accountable else (
            ' class="phase-role-executor"' if accountable and role not in secondary_ids else "")
        assignment = (' <span class="phase-accountable-letter" aria-hidden="true">A</span>'
                      if role == accountable else "")
        accessible = f' aria-label="{name}, responde pelo resultado"' if role == accountable else ""
        link = (f'<a data-map-role="{escape(role, quote=True)}"{context}{kind}{accessible} '
                f'href="{href(reader.index, reader.role_pages[role])}">{portrait}<span>{name}</span>{assignment}</a>')
        links.append((role, link))
    def wrap(items):
        return '<div class="phase-roles">' + "".join(items) + '</div>' if items else ""
    if secondary_ids:
        return inline_disclosure(links, secondary_ids, wrap, tag="a", kind="roles", label="papéis")
    return (disclosure(reader, activity_id or macro_id, "roles", links, wrap)
            if classify else wrap([link for _, link in links]))


def phase_activity_roles(reader, activity_id, macro_id=None):
    role_ids = [role for role in reader.roles if activity_id in reader.role_operations[role]]
    links = phase_role_links(reader, role_ids, activity_id, macro_id)
    return f'<div class="phase-activity-roles"><h4>{icon("roles")}Papéis envolvidos</h4>{links}</div>' if links else ""


def phase_subsection(title, symbol, content, *, css="phase-subsection", collapsible=False, count=None, anchor=""):
    """One visual level; preserve content anchors and native disclosure semantics."""
    if not content:
        return ""
    label = f'{icon(symbol)}<span>{escape(title)}</span>'
    if count is not None:
        label += f'<small class="phase-count">{count}</small>'
    identifier = f' id="{anchor}"' if anchor else ""
    if collapsible:
        return (f'<details class="{css}"{identifier}><summary>{label}</summary>'
                f'<div class="phase-subsection-body">{content}</div></details>')
    return (f'<section class="{css}"{identifier}><h4>{label}</h4>'
            f'<div class="phase-subsection-body">{content}</div></section>')


def phase_flow_context(reader, page, context_id):
    """Use the same native disclosure hierarchy as every other playbook section."""
    css = "phase-section" if context_id in reader.macros else "phase-subsection"
    return flow_context(reader, page, context_id,
                        render_section=lambda title, body: phase_subsection(
                            title, "flow", body, css=f"{css} flow-disclosure", collapsible=True))


def phase_guides(reader, page, ids):
    # Preserve the existing guide section contract for links and tests.
    markup = guide_links(reader, page, ids)
    if not markup:
        return ""
    items = re.sub(r'^<section class="guide-links"><h3>.*?</h3>(.*)</section>$', r'\1', markup)
    return ('<section class="guide-links">' +
            phase_subsection("Guias e técnicas", "guide", items, collapsible=True, count=len(ids)) +
            '</section>')


def phase_enablers(content, *, is_macro=False):
    if not content:
        return ""
    if not is_macro:
        content = content.replace("<h4>", "<h5>").replace("</h4>", "</h5>")
    return ('<section class="enabler-group">' +
            phase_subsection("Habilitadores", "blocks", content, collapsible=True) +
            '</section>')


def phase_enabler_badges(reader, page, target, *, prefix=""):
    """One badge per applicable enabler; its tooltip carries the local context."""
    links = []
    for key, row in reader.enablers.items():
        # In split revisions, a process instruction alone must never create a
        # badge or appear in the Jataí tooltip. Legacy guidance stays version-bound.
        gain = reader.enabler_gains.get(target, {}).get(key)
        entry = gain or reader.enabler_guidance.get(target, {}).get(key)
        if not entry:
            continue
        operation = row["nome"] + (" — ganho" if gain else "")
        details = [{"operation": operation, "description": entry["texto"]}]
        destination = href(page, reader.enabler_pages[key])
        methods = []
        for method_id, method in reader.enabler_methods.items():
            if not gain and method["habilitador"] == key and target in method["orientacoes"]:
                methods.append(method_id)
                details.append({"operation": method["nome"], "responsibility": method_support(method, target),
                                "description": method["orientacoes"][target]})
        # Retain the direct contextual method link in the existing badge rather
        # than in a second disclosure. Multiple methods remain in the parent fiche.
        if len(methods) == 1:
            destination += "#" + method_anchor(methods[0], target)
        block_ids = entry.get("blocos", ())
        anchor_id = block_ids[0] if block_ids else f"enabler-{target}-{key}"
        anchor = f' id="{escape(prefix + anchor_id, quote=True)}"'
        aliases = "".join(f'<span id="{escape(prefix + block, quote=True)}"></span>' for block in block_ids[1:])
        links.append(f'<a class="enabler-badge enabler-{row["tom"]}" data-enabler-link="{key}" '
                     f'href="{destination}"{anchor}{badge_context(details)}>'
                     f'{aliases}{enabler_icon(row)}<span>{escape(row["nome"])}</span></a>')
    if not links:
        return ""
    return (f'<section class="enabler-group"><h4>{icon("blocks", size=18)}Habilitadores</h4>'
            f'<div class="enabler-badge-list">{"".join(links)}</div></section>')


def phase_navigation(key, order, nodes, relations):
    """Reading order is independent of execution dependencies and returns."""
    index = order.index(key)
    by_station = {other: [] for other in order}
    for relation in relations:
        start, end = relation["origem"], relation["destino"]
        if key not in (start, end):
            continue
        other = end if start == key else start
        direction = "Saída" if start == key else "Entrada"
        if start == end:
            direction = "Retorno"
        by_station[other].append(
            f'<span data-relation-other="{escape(other)}"><b>{direction} · '
            f'{escape(relation["tipo"])}</b> — {escape(relation["condicao"])}</span>')

    def link(other, content, style):
        return (f'<a class="{style}" href="#estacao-{quote(other, safe="")}" '
                f'data-map-select="{escape(other)}">{content}</a>')

    def step(offset, label, style, arrow):
        if not 0 <= index + offset < len(order):
            return ""
        other = order[index + offset]
        caption = f'<span><small>{label}</small>{escape(nodes[other][0])}</span>'
        glyph = f'<span aria-hidden="true">{arrow}</span>'
        return link(other, glyph + caption if offset < 0 else caption + glyph, style)

    previous = step(-1, "Atividade anterior", "phase-previous", "←")
    following = step(1, "Próxima atividade", "phase-next", "→")
    rows = []
    for other in order:
        title, description, _ = nodes[other]
        context = "".join(by_station[other]) or escape(description)
        current = ' <small>Atual</small>' if other == key else ''
        content = (f'{icon(other, size=20)}<span><strong>{escape(title)}</strong>{current}'
                   f'<span class="phase-context">{context}</span></span>')
        row = (f'<span aria-current="step">{content}</span>' if other == key
               else link(other, content, "phase-option"))
        rows.append(f'<li>{row}</li>')
    menu_id = f"phase-options-{escape(key)}"
    label = "" if following else "Todas as atividades"
    return (f'<nav class="phase-footer" aria-label="Navegar pelo processo">'
            f'<div class="phase-controls">{previous}<div class="phase-split">{following}'
            f'<button type="button" aria-controls="{menu_id}" aria-expanded="false" '
            f'aria-label="Todas as atividades e conexões" data-phase-toggle>{label}'
            '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="2" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></button></div></div>'
            f'<div id="{menu_id}" class="phase-options" hidden><strong>Navegar pelo processo</strong>'
            f'<ul>{"".join(rows)}</ul></div></nav>')


def phase_focused_activity(reader, key, identifier, prefix, flow_id, description, applies,
                           orientation, exceptions, guides):
    """Keep execution visible and disclose additional context in its own section."""
    activity = reader.activities[identifier]
    focus = reader.focus_activity(identifier)

    def role_group(title, role_ids, *, accountable=None, note=None, secondary_ids=()):
        links = phase_role_links(reader, role_ids, identifier, key, classify=False, accountable=accountable,
                                 secondary_ids=secondary_ids)
        detail = f'<p class="phase-result-note">{escape(note)}</p>' if note else ""
        return (f'<div class="phase-activity-roles"><h4>{icon("roles")}{title}</h4>{links}{detail}</div>'
                if links else "")

    def more_artifacts(kind, ids, *, input_text=False):
        if not ids:
            return ""
        content = reader.flow_html(reader.index, activity, heading=False,
                                   artifact_ids=ids, result_text=not input_text, input_text=input_text)
        noun = ("entrada" if input_text else "artefato") + ("s" if len(ids) != 1 else "")
        condition = ", conforme aplicabilidade" if input_text else ""
        return (f'<details class="phase-relevance phase-more" data-activity-more="{kind}">'
                f'<summary><span class="relevance-closed">Mais {len(ids)} {noun}{condition}</span>'
                f'<span class="relevance-open">Menos {"entradas" if input_text else "artefatos"}</span></summary>'
                f'{content}</details>')

    accountable = reader.accountable.get(identifier)
    executors = focus["executors"]
    inline = reader.experience.get("inlineSecondary", False)
    groups = (inline_activity_groups(activity, reader.artifacts, reader.roles,
                                    reader.relevance.get(identifier, {}), focus, accountable) if inline else {})
    if accountable:
        title = "Quem executa" if accountable in executors else "Quem executa e quem responde"
        main_roles = role_group(
            title, [accountable, *(role for role in executors if role != accountable)],
            accountable=accountable, note=reader.raci_notes.get(identifier),
        )
    else:
        main_roles = role_group("Quem executa", executors)
    decision_roles = role_group("Revisão e decisões", [role for role in focus["decisions"] if role != accountable])
    if reader.experience.get("essentialOnly"):
        primary = reader.relevance.get(identifier, {}).get("roles", {}).get("primary", [])
        essential = list(dict.fromkeys(([accountable] if accountable else []) + primary))
        main_roles = role_group("Papéis essenciais", essential, accountable=accountable,
                                note=reader.raci_notes.get(identifier))
        decision_roles = ""
        if inline:
            main_roles = role_group("Papéis e Responsabilidades", groups["primary_roles"],
                                    accountable=accountable, note=reader.raci_notes.get(identifier),
                                    secondary_ids=groups["secondary_roles"])
    results = reader.flow_html(reader.index, activity, heading=False,
                               artifact_ids=focus["results"], result_text=True,
                               secondary_ids=groups.get("results", ()))
    if not results:
        empty = ("Nenhum novo artefato previsto." if reader.experience.get("essentialOnly")
                 else "Sem artefato resultante previsto.")
        results = f'<p class="phase-result-note">{empty}</p>'
    flow_note = reader.blocks[flow_id].get("descricao")
    if flow_note == f"Fluxo informacional e condições aprovados para {identifier}.":
        flow_note = None
    inputs = reader.flow_html(reader.index, activity, heading=False,
                              artifact_ids=focus["inputs"], input_text=True,
                              secondary_ids=groups.get("inputs", ()))
    more_inputs = more_artifacts("inputs", focus["other_inputs"], input_text=True)
    input_markup = (f'<section class="phase-focused-inputs"><h4 class="artifact-heading">{icon("artifact", size=18)}Entradas</h4>'
                    f'{inputs}{more_inputs}</section>' if inputs or more_inputs else "")
    if inline:
        references = ""
    elif reader.experience.get("essentialOnly"):
        # Preserve access to every formal artifact without repeating its operations
        # in Orientações or changing the editorial inputs/results selection.
        visible = set(focus["inputs"] + focus["results"])
        remaining = list(dict.fromkeys(row["artefato_id"] for row in activity.get("fluxo_artefatos", ())
                                       if row["artefato_id"] not in visible))
        references = phase_subsection("Demais artefatos", "artifact",
                                      reader.flow_html(reader.index, activity, heading=False,
                                                       artifact_ids=remaining, context_text=True),
                                      collapsible=True)
    else:
        references = phase_subsection("Referências contextuais", "artifact",
                                      reader.flow_html(reader.index, activity, heading=False,
                                                       artifact_ids=focus["other_artifacts"], input_text=True),
                                      collapsible=True)
    # Inputs follow the explicit information direction; collaboration stays in the complete record.
    anchor = escape(prefix + flow_id, quote=True)
    result_title = "Saídas" if inline else "Artefatos resultantes"
    return (description + main_roles + decision_roles
            + f'<section id="{anchor}" class="activity-artifacts phase-focused-results">'
            + input_markup
            + f'<h4 class="artifact-heading">{icon("artifact")}{result_title}</h4>{results}'
            + more_artifacts("results", focus["other_results"])
            + references + '</section>'
            + phase_enabler_badges(reader, reader.index, identifier, prefix=prefix)
            + phase_subsection("Aplicabilidade", "filter", applies, collapsible=True)
            + phase_subsection("Orientações", "checklist", paragraph(flow_note) + orientation, collapsible=True)
            + phase_subsection("Regras de exceção", "checklist", exceptions, collapsible=True)
            + guides)


def phase_detail(reader, key, position, total):
    macro = reader.macro_index[key]
    section = reader.sections[macro["secao_id"]]
    title = escape(reader.macros[key]["nome"])
    page = reader.index

    def render(block_ids, part):
        return reader.render_blocks(page, block_ids, id_prefix=f"playbook-{key}-{part}-")

    activities, shortcuts = [], {}
    guide_ids = dict.fromkeys(reader.guide_links.get(key, ()))
    phase_id = f"playbook-{escape(key)}"
    for number, activity in enumerate(macro.get("subatividades", ()), start=1):
        identifier = activity["atividade_id"]
        guide_ids.update(dict.fromkeys(reader.guide_links.get(identifier, ())))
        name = reader.activities[identifier]["nome"]
        heading = reader.blocks[activity["heading_bloco_id"]]
        narrative, applicability, assisted, flows = reader.activity_parts(activity.get("conteudo_bloco_ids", ()))
        prefix = f"playbook-{key}-task-{number}-"
        def local(ids):
            return reader.render_blocks(page, ids, id_prefix=prefix, include_enablers=False)
        description = local(narrative[:1])
        orientation = local(narrative[1:])
        applies = local(applicability)
        # The label is rendered once, as the subsection heading; keep the source paragraph ID.
        applies = re.sub(r'(<p id="[^"]+">)(?:<strong>Aplicabilidade:?</strong>|Aplicabilidade:)\s*:?\s*',
                         r'\1', applies, flags=re.IGNORECASE)
        exceptions = reader.exception_details(page, identifier, prefix=prefix)
        guides = phase_guides(reader, page, reader.guide_links.get(identifier, ()))
        if reader.show_responsibility_badges and len(flows) == 1:
            content = phase_focused_activity(reader, key, identifier, prefix, flows[0],
                                             description, applies, orientation, exceptions, guides)
        else:
            # Older layouts without contextual tooltips retain their historical
            # reading experience and full guidance.
            ai = "".join(reader.block_html(page, aid, id_prefix=prefix) for aid in assisted)
            enablers = phase_enablers(ai + guidance_html(reader, page, identifier,
                                       exclude=("ai-assisted",) if assisted else (), prefix=prefix))
            artifacts = local(flows).replace('<h4 class="artifact-heading">', f'<h4 class="artifact-heading">{icon("artifact")}')
            content = (description
                       + phase_subsection("Aplicabilidade", "filter", applies)
                       + phase_subsection("Orientações", "checklist", orientation)
                       + phase_activity_roles(reader, identifier, key) + artifacts + enablers
                       + phase_subsection("Regras de exceção", "checklist", exceptions, collapsible=True)
                       + guides)
        content += phase_flow_context(reader, page, identifier) + reader.authoring_associations(page, identifier)
        activities.append(
            f'<li class="phase-activity" data-search-activity="{escape(identifier)}">'
            f'<details><summary id="{phase_id}-task-heading-{escape(heading["id"])}"><span class="phase-step-number">{number}.</span><span>{escape(name)}</span></summary>'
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
    sections, overview, collaboration, completion, highlights, flow_anchors = [], [], [], [], [], []
    for i, (heading, heading_id, block_ids) in enumerate(sorted(
        groups, key=lambda group: PHASE_SECTION_ORDER.get(group[0].strip().casefold(), len(PHASE_SECTION_ORDER))
    )):
        heading_key = heading.strip().casefold()
        if (not block_ids or heading_key in {"objetivo", "atividades"}
                or (reader.guides and heading_key == RELATED_DOCUMENTATION)):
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
        record_ids = [block_id for block_id in block_ids if reader.blocks[block_id].get("modo") in special]
        if reader.show_responsibility_badges and record_ids:
            # Role and artifact inventories belong to the formal reader and
            # catalog, not the macroactivity panel.
            continue
        if record_ids:
            remaining = [block_id for block_id in block_ids if block_id not in record_ids]
            role_first = any(reader.blocks[block_id]["modo"] == "responsabilidades_macro" for block_id in record_ids)
            # Attach the original contextual guidance to its parent inventory rather
            # than presenting it as an independent resource. Preserve all block IDs.
            owner_mode = "responsabilidades_macro" if role_first else "artefatos_macro"
            owner_id = next(block_id for block_id in record_ids if reader.blocks[block_id]["modo"] == owner_mode)
            note_title = "Orientações de responsabilidade" if role_first else "Orientações sobre artefatos"
            notes = phase_subsection(note_title, "checklist", render(remaining, f"section-{i}"),
                                     css="phase-subsection phase-record-notes", collapsible=True)
            cards = []
            for block_id in record_ids:
                mode = reader.blocks[block_id]["modo"]
                anchor = f"{phase_id}-record-{escape(block_id)}"
                shortcuts.setdefault(mode, anchor)
                cards.append(phase_records(reader, key, block_id, mode, anchor,
                                           notes=notes if block_id == owner_id else ""))
            highlights.append((not role_first, f'<section class="phase-records" id="{heading_anchor}">{"".join(cards)}</section>'))
        elif heading_key == "critérios de conclusão":
            count = sum(bool(reader.blocks[bid].get("texto", "").strip()) for bid in block_ids)
            completion.append(phase_subsection(heading, "checklist", render(block_ids, f"section-{i}"),
                              css="phase-completion phase-section", collapsible=True,
                              count=f"{count} {'critério' if count == 1 else 'critérios'}" if count else None, anchor=heading_anchor))
        elif heading_key.startswith(("atividade colaborativa", "atividades colaborativas")):
            # Keep collaborative context in the description, with the original heading
            # and block anchors; resolve the related macro from the version's catalog.
            heading_text = escape(heading)
            for other in reader.macro_index:
                name = reader.macros[other]["nome"]
                if other != key and heading_key.endswith(name.casefold()):
                    heading_text = escape(heading.strip()[:-len(name)]) + map_link(reader, other, name)
                    break
            collaboration.append(
                f'<div class="phase-collaboration" id="{heading_anchor}">'
                f'<p class="phase-collaboration-label">{icon("collaboration")}<span>{heading_text}</span></p>'
                f'{render(block_ids, f"section-{i}")}</div>')
        else:
            symbol, singular, plural = PHASE_TABLE_SECTIONS.get(heading_key, ("book", "", ""))
            count = None
            if heading_key in PHASE_TABLE_SECTIONS:
                rows = sum(len(block["linhas"][int(bool(block.get("primeira_linha_cabecalho"))):])
                           for block in (reader.blocks[bid] for bid in block_ids)
                           if block["tipo"] == "tabela")
                if rows:
                    count = f"{rows} {singular if rows == 1 else plural}"
            markup = phase_subsection(heading, symbol, render(block_ids, f"section-{i}"),
                                      css="phase-section", collapsible=True, count=count, anchor=heading_anchor)
            if heading_key == "aplicabilidade":
                overview.append(markup)
            else:
                sections.append(markup)
    # Older/synthetic definitions may lack an explicit inventory block.
    if not reader.show_responsibility_badges and "artefatos_macro" not in shortcuts and flow_anchors:
        anchor = f"{phase_id}-inventory"
        shortcuts["artefatos_macro"] = anchor
        highlights.append((True, f'<section class="phase-records">{phase_records(reader, key, None, "artefatos_macro", anchor)}</section>'))
    if flow_anchors:
        aliases = "".join(f'<span class="phase-flow-anchor" id="{anchor}"></span>' for anchor in flow_anchors)
        highlights = [(kind, markup.replace('</summary>', '</summary>' + aliases, 1)
                       if kind else markup) for kind, markup in highlights]
    destination = href(page, reader.section_pages[macro["secao_id"]])
    objective = render(macro.get("objetivo_bloco_ids", ()), "objective")
    heading = (
        '<header class="phase-heading">'
        '<button class="theme-button playbook-back" data-map-clear type="button" '
        'aria-label="Voltar ao índice"><span aria-hidden="true">←</span></button>'
        f'<span>{position:02}/{total:02}</span><h2>{title}</h2></header>'
    )
    guidance = f'<section class="phase-guidance">{"".join(sections)}</section>' if sections else ""
    # The focused macro is a coordination view, not an aggregate of the
    # subactivities' resources. Catalogs and historical layouts remain intact.
    enablers = "" if reader.show_responsibility_badges else phase_enablers(
        guidance_html(reader, page, key, macro=True, prefix=f"playbook-{key}-objective-"), is_macro=True)
    macro_guides = "" if reader.show_responsibility_badges else phase_guides(reader, page, guide_ids)
    overview_markup = f'<div class="phase-objective">{objective}{"".join(collaboration)}</div>'
    context_markup = "".join(overview) + "".join(completion)
    if reader.show_responsibility_badges:
        overview_markup += activity_section
        activity_section = ""
    resources = ("".join(markup for _, markup in sorted(highlights, key=lambda group: group[0]))
                 + enablers + macro_guides + guidance + phase_flow_context(reader, page, key) + reader.authoring_associations(page, key))
    if reader.show_responsibility_badges:
        resources += (f'<p class="phase-document-link"><a href="{destination}" data-document-navigation>'
                      'Documentação da macroatividade</a></p>')
    # Layout-only wrapper: the resource disclosures are peers, not a titled group.
    resources_markup = f'<div class="phase-resources">{resources}</div>' if resources else ""
    return f"""
{heading}
{overview_markup}
{context_markup}
{activity_section}
{resources_markup}
<a hidden data-station-open href="{destination}"></a>"""


def phase_records(reader, key, block_id, mode, anchor, *, notes=""):
    description = reader.blocks[block_id].get("descricao") if block_id else None
    note = f'<p class="phase-record-note">{escape(description)}</p>' if description else ""
    if mode == "responsabilidades_macro":
        links = phase_role_links(reader, reader.macro_roles(key), macro_id=key)
        return phase_subsection("Papéis e responsabilidades", "roles", links + note + notes,
                                css="phase-section", collapsible=True, anchor=anchor)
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
            badges = artifact_action_badges(row, activity_id, reader.operations)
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
    content = ('<p class="phase-record-note">Interações previstas por atividade, conforme aplicabilidade. '
               'A ordem de leitura não determina uma sequência de execução.</p>' + inventory + artifact_condition_legend(inventory)
               + (note if description and not description.startswith("Inventário, interações e condições reconciliadas") else "") + notes)
    return phase_subsection("Artefatos", "artifact", content, css="phase-section", collapsible=True,
                            count=len(artifacts), anchor=anchor)



def header_for(reader):
    def header(_navigation, theme):
        search = (f'<a class="playbook-icon" data-map-search href="{href(reader.index, reader.search)}" '
                  f'aria-label="Buscar no processo" title="Buscar (Ctrl ou ⌘ + K)">{icon("D")}</a>')
        journeys = next((target for name, target in reader.navigation if name == "Jornadas"), None)
        return studio_header(reader.index, process_entry=reader.index, journeys_entry=journeys,
                             active="Processos", settings=theme, actions=search, help_button=tour_button(process=True),
                             home_entry=journeys)
    return header


def sidebar_header(reader):
    name = escape(reader.process["nome"])
    menu = reader.version_menu(reader.index, compact=True)
    if not menu:
        version = escape(reader.process["versao_proposta"])
        state = escape(label(reader.process["estado"], PROCESS_STATES))
        menu = f'<span class="release-label"><strong>v{version}</strong> <span class="release-status">{state}</span></span>'
    return (f'<header class="playbook-panel-header"><div><p class="playbook-meta">{name}</p>'
            f'<h1>Explore o playbook</h1></div>{menu}</header>')


def sidebar(reader, nodes):
    def perspective(target, title, count, art, kind):
        return (f'<a class="playbook-card {kind}" data-map-library-open="{kind}" href="{href(reader.index, target)}">'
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
        "playbook-artifacts",
    ) if artifact_count else ""
    def reference(url, title, symbol, *, count="", library=None, kind="", art=None, document=False):
        trigger = f' data-map-library-open="{library}"' if library else ""
        if document:
            trigger += ' data-document-navigation'
        if kind:
            trigger += f' class="{kind}"'
        detail = f'<small>{count}</small>' if count else ""
        glyph = icon(symbol) if art is None else art
        return (f'<a href="{url}"{trigger}>{glyph}'
                f'<span class="playbook-reference-label"><strong>{title}</strong>{detail}</span>'
                f'<span class="playbook-reference-chevron" aria-hidden="true">›</span></a>')

    support = ""
    if reader.enablers:
        enabler_art = ''.join(enabler_icon(row) for row in reader.enablers.values())
        support += reference(href(reader.index, reader.enabler_index), "Habilitadores", None,
                             count=f"{len(reader.enablers)} pilares estratégicos",
                             library="playbook-enablers", kind="playbook-enablers",
                             art=f'<span class="playbook-support-icon enabler-pair" aria-hidden="true">{enabler_art}</span>')
    if reader.guides:
        support += reference(href(reader.index, reader.guide_index), "Guias e técnicas", "guide",
                             count=f"{len(reader.guides)} guias", kind="playbook-guides", document=True,
                             art=f'<span class="playbook-support-icon" aria-hidden="true">{icon("guide")}</span>')
    flow = getattr(reader, "flow_management", None)
    if flow:
        support += reference(href(reader.index, flow.index), escape(flow.data["title"]), None,
                             library="playbook-flow", kind="playbook-flow-management",
                             art=f'<span class="playbook-support-icon" aria-hidden="true">{icon("flow")}</span>')
    if support:
        support = (
            '<h2 id="playbook-resources-title">Explore os recursos</h2>'
            f'<nav class="playbook-support-links" aria-labelledby="playbook-resources-title">{support}</nav>'
        )
    shortcuts = reference(href(reader.index, reader.glossary), "Glossário", "book",
                          count=f"{len(reader.glossary_terms)} verbetes", library="playbook-book")
    shortcuts += reference(href(reader.index, reader.document_index), "Documentação do processo", "artifact",
                           count="Índice, leitura completa e downloads", document=True)
    return f"""
<div class="playbook-directory">
  <ol class="playbook-phases">{"".join(phases)}</ol>
  <h2>Explore por perspectiva</h2>
  <div class="playbook-perspectives">{roles}{artifacts}</div>
  {support}
  <h2 id="playbook-references-title">Referências do processo</h2>
  <nav class="playbook-context-links" aria-labelledby="playbook-references-title">{shortcuts}</nav>
</div>"""



def search_dialog(reader):
    flow = getattr(reader, "flow_management", None)
    flow_filter = f' data-flow-filter="{escape(flow.data["title"], quote=True)}"' if flow else ""
    if flow and any(row.get("itemType") == "ticket" for row in flow.entities.values()):
        flow_filter += ' data-ticket-filter=""'
    return f"""
<dialog class="playbook-search" aria-label="Buscar no mapa" data-map-finder{flow_filter}>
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


def map_link(reader, key, title, *, activity=None, block=None, compact=False, icon_only=False, route=None):
    section = reader.macro_index[key]["secao_id"]
    target = href(route or reader.index, reader.section_pages[section])
    if block:
        target += "#" + quote(block, safe="")
    if activity:
        target += "#" + quote(reader.activity_index[activity][1], safe="")
    attrs = f' data-map-jump="{escape(key, quote=True)}"'
    if activity:
        attrs += f' data-map-activity="{escape(activity, quote=True)}"'
    if block:
        attrs += f' data-map-block="{escape(block, quote=True)}"'
    if icon_only:
        destination = "Abrir no mapa" if route in (None, reader.index) else "Ler na documentação"
        return (f'<a href="{target}"{attrs} class="map-role-jump" '
                f'aria-label="{destination}: {escape(title, quote=True)}" title="{destination}">'
                '<span aria-hidden="true">↗</span></a>')
    if compact:
        return f'<a href="{target}"{attrs} class="phase-lifecycle-link"><span>{escape(title)}</span>{icon("arrow-right")}</a>'
    return f'<a href="{target}"{attrs}>{escape(title)} <span aria-hidden="true">↗</span></a>'


def role_profile(reader, route, key):
    role = reader.roles[key]
    description = role.get("proposito") or role.get("descricao") or reader.role_descriptions.get(key)
    operations = reader.role_operations[key]
    phases = []
    mapped = set()
    for macro_key, macro in reader.macro_index.items():
        title = reader.macros[macro_key]["nome"]
        context = reader.context_roles.get(macro_key, {}).get(key)
        activity_ids = [item["atividade_id"] for item in macro.get("subatividades", ())
                        if item["atividade_id"] in operations]
        if not activity_ids and not context:
            continue
        mapped.update(activity_ids)
        activities = []
        for activity in activity_ids:
            name = reader.activities[activity]["nome"]
            link = map_link(reader, macro_key, name, activity=activity, icon_only=True, route=route)
            activities.append(role_activity(reader, route, key, activity, link))
        narrative = f'<p class="map-role-description">{escape(context)}</p>' if context else ""
        listing = f'<ul class="map-role-activities">{"".join(activities)}</ul>' if activities else ""
        phase_link = map_link(reader, macro_key, title, icon_only=True, route=route)
        phases.append(
            f'<details class="map-role-phase" data-role-macro-detail="{escape(macro_key, quote=True)}">'
            f'<summary tabindex="0">{icon(macro_key)}<span class="map-role-heading">{escape(title)}'
            '<small class="map-role-current" hidden>Macroatividade atual</small></span>'
            f'{phase_link}<span class="map-role-chevron" aria-hidden="true"></span></summary>'
            f'<div class="map-role-phase-body">{narrative}{listing}</div></details>'
        )
    related = "".join(role_activity(reader, route, key, activity, "") for activity in operations if activity not in mapped)
    extras = reader.profile_disclosure("Outras participações", f'<ul class="map-role-activities">{related}</ul>' if related else "")
    if description:
        overview = f'<section class="map-role-overview"><h3>Descrição do papel</h3>{paragraph(description)}</section>'
    else:
        overview = ""
    participation = "".join(phases)
    current = ('<button type="button" class="theme-button map-role-context-link" data-role-context-link hidden>'
               'Ir ao contexto atual</button>' if route == reader.index else "")
    responsibilities = ('<section class="map-role-responsibilities"><header>'
                        f'<h3>Responsabilidades por atividade</h3>{current}</header>'
                        f'{participation}{extras}</section>') if participation or extras else ""
    references = reader.role_references(route, key)
    resources = (f'<section class="map-role-resources"><h3>Materiais de referência</h3>'
                 f'<div>{references}</div></section>') if references else ""
    body = overview + responsibilities + resources
    return f'<div class="map-role-content">{body or "<p>Sem vínculos no catálogo desta versão.</p>"}</div>', len(phases)


def role_activity(reader, route, key, activity, link):
    name = escape(reader.activities[activity]["nome"])
    detail = reader.role_profile_activity_detail(route, key, activity)
    return (f'<li><details class="map-role-activity" data-role-activity-detail="{escape(activity, quote=True)}">'
            '<summary tabindex="0"><span class="map-role-chevron" aria-hidden="true"></span>'
            f'<span class="map-role-heading">{name}<small class="map-role-current" hidden>Atividade atual</small></span>'
            f'{link}</summary><div class="map-role-activity-body">{detail}</div></details></li>')


def role_dialog(reader):
    cards, profiles = [], []
    for key, role in sorted(reader.roles.items(), key=lambda pair: pair[1]["nome"].casefold()):
        name = escape(role["nome"])
        picture = reader.role_portrait(reader.index, key, framed=True)
        avatars = f'<span class="map-role-avatars">{picture}</span>' if picture else ""
        profile, total = role_profile(reader, reader.index, key)
        count = f'{total} {"macroatividade" if total == 1 else "macroatividades"}'
        classic = href(reader.index, reader.role_pages[key])
        cards.append(
            f'<a class="map-role-card" data-map-role="{escape(key, quote=True)}" href="{classic}">'
            f'{avatars}<strong>{name}</strong><small>{count}</small></a>'
        )
        profiles.append(entity_card(
            reader, "Papel", key, role["nome"], classic, avatars or icon("roles", size=28), profile,
            attributes=f' class="map-role-profile" data-map-role-detail="{escape(key, quote=True)}"',
            reference_label="Abrir este perfil em página própria",
        ))
    gallery = f'<div class="map-role-gallery" data-role-gallery>{"".join(cards)}</div>'
    return entity_gallery("playbook-team", "Papéis e responsabilidades", reader, reader.role_index, gallery) + "".join(profiles)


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
        entity_card(reader, "Habilitador", key, row["nome"], href(reader.index, reader.enabler_pages[key]), mascot_avatar(reader, key) or enabler_icon(row),
                    detail_html(reader, reader.index, key, map_links=True),
                    attributes=f' data-enabler-detail="{escape(key, quote=True)}"')
        for key, row in reader.enablers.items())
    gallery = f'<div data-enabler-gallery>{catalog_html(reader, reader.index)}</div>'
    return entity_gallery("playbook-enablers", "Habilitadores", reader, reader.enabler_index, gallery,
                          body_class="map-enabler-body") + details


def artifact_cards(reader):
    if not reader.artifacts:
        return ""
    gallery = f'<div class="map-reader-body">{reader.catalog_body(reader.index)}</div>'
    cards = "".join(
        entity_card(reader, "Artefato", key, artifact["nome"], href(reader.index, reader.artifact_pages[key]),
                    artifact_icon(artifact), reader.artifact_content(reader.index, key, artifact, in_dialog=True))
        for key, artifact in reader.artifacts.items()
    )
    return entity_gallery("playbook-artifacts", "Artefatos", reader, reader.artifact_index, gallery) + cards


def entity_gallery(kind, title, reader, route, content, *, body_class=""):
    return (f'<dialog class="playbook-search playbook-library" aria-label="{title}" data-map-library="{kind}" '
            f'data-library-route="{href(reader.index, route)}"><header class="map-library-bar"><strong>{title}</strong>'
            f'<button type="button" data-library-close aria-label="Fechar">×</button></header>'
            f'<div class="map-library-body {body_class}">{content}</div></dialog>')


def entity_card(reader, kind, key, name, classic, glyph, content, *, attributes="",
                reference_label="Abrir na documentação clássica"):
    article = (f'<article{attributes}>'
            f'<div class="entity-heading"><div class="entity-glyph">{glyph}</div><div>'
            f'<p>{kind} · {escape(key)}</p><h2 tabindex="-1" data-entity-title>{escape(name)}</h2>'
            f'</div></div><div class="entity-content">{content}</div>'
            f'<footer class="entity-references"><a href="{classic}" data-document-navigation>'
            f'{reference_label}</a></footer></article>')
    if reader.runtime_details:
        from tools.process_studio.runtime_fragments import fragment_attributes
        attrs = fragment_attributes(reader, 'entity', classic, article)
        return f'<template data-entity-route="{classic}"{attrs}></template>'
    return f'<template data-entity-route="{classic}">{article}</template>'


def entity_dialog():
    return """
<dialog class="playbook-search playbook-library entity-dialog" data-entity-dialog aria-label="Ficha contextual">
  <header class="entity-header">
    <div class="entity-header-main">
      <div data-entity-heading></div>
      <button type="button" class="entity-close" data-entity-close aria-label="Fechar ficha" title="Fechar ficha">
        <svg aria-hidden="true" viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></svg>
      </button>
    </div>
    <div class="entity-header-navigation">
      <button type="button" data-entity-back aria-label="Voltar à ficha anterior" hidden>‹ Voltar</button>
      <nav aria-label="Percurso das fichas" class="entity-trail" hidden><ol></ol></nav>
    </div>
  </header>
  <div class="entity-body" data-entity-body></div>
</dialog>"""


