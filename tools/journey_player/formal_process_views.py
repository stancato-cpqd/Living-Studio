"""Contextual journey views derived exclusively from the exact formal process."""
from html import escape

from tools.process_studio.preview import href
from tools.process_studio.guides import context_html
from tools.process_studio.process_map import main_flow_body


def attr(value):
    return escape(value, quote=True)


def activity_contexts(reader, data, route):
    """Render once per referenced activity, not once per beat."""
    indexes = {a["atividade_id"]: a for macro in reader.macro_index.values()
               for a in macro["subatividades"]}
    contexts = []
    scope_by_activity = {row["activityId"]: row for row in data["scope"]}
    for key in dict.fromkeys(row["activityId"] for row in data["scenes"] if row["activityId"]):
        activity = reader.activities[key]
        macro = next(m for m, row in reader.macros.items() if any(a["id"] == key for a in row["subatividades"]))
        index = indexes[key]
        narrative, applicability, assisted, _ = reader.activity_parts(index.get("conteudo_bloco_ids", ()))
        prefix = f"journey-context-{key}-"

        def render(ids, part):
            return reader.render_blocks(route, ids, id_prefix=prefix + part + "-")

        # Reference the authoritative descriptions and operation-level responsibilities.
        role_rows = []
        for role_id, role in reader.roles.items():
            if key not in reader.role_operations[role_id]:
                continue
            context = reader.context_roles.get(macro, {}).get(role_id)
            role_rows.append(
                f'<details class="formal-role" data-formal-role="{attr(role_id)}">'
                f'<summary>{reader.role_portrait(route, role_id, framed=True)}'
                f'<span>{escape(role["nome"])}</span></summary>'
                + (f'<p class="formal-role-context">Na macroatividade: {escape(context)}</p>' if context else "")
                + reader.role_activity_detail(route, role_id, key)
                + f'<a href="{href(route, reader.role_pages[role_id])}">Ver papel no processo</a></details>'
            )
        activity_body = render(narrative, "description")
        if not activity_body:
            activity_body = f'<p>{escape(activity.get("resultado_esperado", ""))}</p>'
        for title, ids, part in (("Aplicabilidade", applicability, "applicability"),
                                  ("Apoio AI-Assisted", assisted, "assisted")):
            if ids:
                # Source blocks start with these labels already, so do not repeat them.
                activity_body += f'<div class="formal-context-part" data-context-part="{part}">{render(ids, part)}</div>'
        if reader.enabler_guidance.get(key):
            activity_body += '<p class="formal-context-note">As orientações de habilitadores acima indicam aplicabilidade na atividade; não comprovam uso nesta cena.</p>'
        graph = reader.catalog.get("grafo_execucao")
        if graph:
            links = [r for r in graph["relacoes"] if macro in (r["origem"], r["destino"])]
            rows = ''.join(f'<li>{escape(r["tipo"].capitalize())}: {escape(reader.macros[r["origem"]]["nome"])} → {escape(reader.macros[r["destino"]]["nome"])}. {escape(r["condicao"])}</li>' for r in links)
            activity_body += '<div class="formal-context-part"><strong>Relações previstas no processo</strong><p>Possibilidades condicionais da versão vinculada; não comprovam que esta cena executou uma relação.</p><ul>' + rows + '</ul></div>'
        activity_body += context_html(reader, route, key, level=4)
        reason = scope_by_activity.get(key, {}).get("reason")
        if reason:
            activity_body += f'<div class="formal-context-part"><strong>Recorte da jornada</strong><p>{escape(reason)}</p></div>'
        role_body = ('<p class="formal-context-note">Responsabilidades previstas nesta atividade. '
                     'O papel que aparece na cena não implica execução ou aprovação.</p>' +
                     ("".join(role_rows) or "<p>Sem responsabilidades operacionais declaradas nesta atividade.</p>"))
        artifact_body = ('<p class="formal-context-note">Ações previstas pelo processo, sujeitas à aplicabilidade e às condições.</p>'
                         + (reader.flow_html(route, activity, heading=False) or "<p>Sem artefatos declarados.</p>"))
        artifact_body += f'<section class="trace-context" data-trace-context="{attr(key)}"></section>'
        tabs = ""
        for tab, body in (("activity", activity_body), ("roles", role_body), ("artifacts", artifact_body)):
            tabs += (f'<section role="tabpanel" data-formal-tab-panel="{tab}" '
                     f'id="{attr(prefix + tab)}" aria-labelledby="formal-tab-{tab}" '
                     f'{"hidden" if tab != "activity" else ""}>{body}</section>')
        contexts.append(
            f'<section data-formal-activity-context="{attr(key)}" hidden>'
            f'<p class="formal-context-macro">{escape(reader.macros[macro]["nome"])}</p>'
            f'<h3>{escape(key)} · {escape(activity["nome"])}</h3>{tabs}'
            f'<p class="formal-source-link">{reader.activity_link(route, key)}</p></section>'
        )
    return "".join(contexts)


def synchronous_map(reader, data, route):
    """Reuse the same flow hierarchy, station artwork, rules and support as Process Studio."""
    if reader.map_page is None or reader.main_map_flow is None:
        return ""  # No invented operational topology for other process versions.
    nodes = reader.map_nodes()
    scopes = {r["activityId"]: r for r in data["scope"]}
    first = {}
    for row in data["scenes"]:
        if row["activityId"]:
            first.setdefault(row["activityId"], row["beatId"])
    root = reader.map_page.parent
    stations = {s["macroatividade_id"]: s for s in reader.map_profile["stations"]}

    def journey_station(key):
        title, _, _ = nodes[key]
        station = stations[key]
        illustration = (f'<img src="{href(route, root / "mapa-assets" / (key + ".webp"))}" alt="" loading="lazy">'
                        if station["illustrated"] else "")
        activities = []
        for a in reader.macros[key]["subatividades"]:
            aid = a["id"]
            target = first.get(aid)
            scope = scopes.get(aid)
            status = "represented" if target else scope["status"] if scope else "unselected"
            labels = {"represented": "A percorrer", "planned": "Planejada", "omitted": "Omitida",
                      "unselected": "Fora do recorte"}
            reason = scope.get("reason", "") if scope else ""
            activities.append(
                f'<li><button type="button" class="journey-map-activity" data-map-activity="{attr(aid)}" '
                f'data-target="{attr(target or "")}" data-scope="{status}" '
                f'{"disabled" if not target else ""} title="{attr(reason or a["nome"])}">'
                f'<span>{escape(aid)} · {escape(a["nome"])}</span>'
                f'<small data-map-state>{labels[status]}</small></button>'
                + (f'<small class="journey-map-reason">{escape(reason)}</small>' if reason and not target else "")
                + '</li>')
        represented = any(a["id"] in first for a in reader.macros[key]["subatividades"])
        return (
            f'<article class="flow-node journey-map-node" data-flow-station="{attr(key)}" '
            f'data-represented="{str(represented).lower()}">'
            f'<button type="button" class="journey-map-station" data-map-macro="{attr(key)}" '
            f'aria-expanded="false" aria-controls="journey-map-activities-{attr(key)}">'
            f'{illustration}<strong><small>{escape(key)}</small> {escape(title)}</strong>'
            f'<span class="journey-map-station-state" data-map-state>{"A percorrer" if represented else "Fora do recorte"}</span>'
            '</button>'
            f'<ul id="journey-map-activities-{attr(key)}" class="journey-map-activities" hidden>'
            + "".join(activities) + "</ul></article>"
        )

    # Let the process renderer own forks, groups, support and rule links.
    sources = {rule["bloco_id"]: reader.block_link(route, rule["bloco_id"]) for rule in reader.map_rules}
    level_links = {level["id"]: href(route, reader.section_pages[level["secao_id"]])
                   for level in reader.semantic.get("flight_levels", [])}
    graph = reader.catalog.get("grafo_execucao")
    flow_profile = reader.map_profile
    if graph:
        # No untyped navigation edges interpreted as execution in a version-bound journey.
        flow_profile = {**flow_profile, "edges":[]}
    flow = main_flow_body(route, flow_profile, nodes, reader.main_map_flow,
                          reader.map_rules, sources, level_links, station_renderer=journey_station)
    if graph:
        flow = ('<p class="formal-context-note">Agrupamentos representam escopos, não beats. Habilitação técnica é condicional; a candidata consolida somente itens selecionados. Item validado pode aguardar uma release futura.</p>' + flow)
    return (
        '<dialog id="journeyProcessMap" class="journey-process-dialog journey-map-dialog" aria-labelledby="journeyMapTitle">'
        '<header class="journey-process-header"><div><h2 id="journeyMapTitle">Mapa do processo</h2>'
        f'<p>{escape(reader.process["nome"])} · v{escape(data["processVersion"])}</p></div>'
        '<form method="dialog"><button type="submit" class="journey-dialog-close" aria-label="Fechar mapa">×</button></form></header>'
        '<div class="journey-process-body"><div class="journey-map-trail">'
        '<h3>Caminho percorrido na jornada</h3><p id="journeyMapTrail">Ainda não iniciado</p>'
        '<p class="formal-context-note">Percorrido indica passagem na narrativa, não conclusão da atividade. '
        'Selecione uma atividade representada para ir ao seu primeiro momento.</p></div>'
        + flow + f'<p class="formal-source-link"><a href="{href(route, reader.map_page)}">Abrir mapa completo no Process Studio</a></p>'
        '</div></dialog>'
    )
