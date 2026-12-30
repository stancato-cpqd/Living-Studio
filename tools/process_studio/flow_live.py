"""Optional presentation-only workflow demonstration, bound to an exact revision.

The catalogue remains authoritative. A demonstration sequences explicitly authored
events; it neither infers a Jira transition from activity order nor runs Jira.
"""
from html import escape
import json

from tools.process_studio.flow_management import read_json, url


def load_demo(flow, binding_path):
    path = binding_path.parent / "demos" / (flow.reader.process["versao_proposta"] + ".json")
    if not path.is_file():
        return None
    demo = read_json(path)
    frames = compile_demo(flow, demo)
    flow.demo_hidden_columns = demo.get("hiddenBoardColumns", {})
    return frames


def compile_demo(flow, demo):
    reader = flow.reader
    if (demo.get("schemaVersion"), demo.get("processId"), demo.get("processVersion"), demo.get("catalogId")) != (
        1, reader.process["id"], reader.process["versao_proposta"], flow.data["catalogId"]
    ):
        raise ValueError("Demonstração de fluxo incompatível com a revisão")
    macro_of = {key: key for key in reader.macros}
    for key, macro in reader.macros.items():
        macro_of.update({child["id"]: key for child in macro["subatividades"]})
    relation_pairs = {(r["sourceId"], r["targetId"]) for r in flow.data["relations"]}
    tickets, frames = {}, []
    for step in demo["steps"]:
        if not step.get("label") or not step.get("events"):
            raise ValueError("Etapa vazia de demonstração")
        for event in step["events"]:
            ident = event["id"]
            previous = tickets.get(ident)
            if previous:
                if set(event) - {"id", "state", "activity", "mapActivity"}:
                    raise ValueError("Não é possível redefinir um ticket simulado")
                ticket = dict(previous)
            else:
                item = flow.require(event["item"], "item")
                wf = flow.require(event["workflow"], "workflow")
                if not flow.is_ticket(item["id"]) or item["id"] not in wf["itemIds"]:
                    raise ValueError("Tipo/workflow de ticket simulado incompatível")
                parents = event.get("parents", [])
                if any(parent not in tickets or (tickets[parent]["item"], item["id"]) not in relation_pairs for parent in parents):
                    raise ValueError("Relação pai/filho simulada não declarada")
                level = flow.require(event["level"], "level")
                ticket = {"id": ident, "item": item["id"], "type": item["title"],
                          "workflow": wf["id"], "level": level["id"], "parents": parents}
            state = event.get("state", ticket.get("state"))
            activity = event.get("activity", ticket.get("activity"))
            # The authored map anchor is independent of the activity executing the event.
            map_activity = event.get("mapActivity", activity)
            wf = flow.entities[ticket["workflow"]]
            if state not in flow.states[wf["id"]]:
                raise ValueError("Estado simulado desconhecido")
            if previous and state != previous["state"] and not any(
                e["to"] == state and e["from"] in ("*", previous["state"]) for e in wf["transitions"]
            ):
                raise ValueError("Transição simulada não declarada")
            if activity not in macro_of or not any(r["entityId"] == ticket["item"] for r in flow.contexts[activity]):
                raise ValueError("Atividade sem vínculo com o ticket simulado")
            if not isinstance(map_activity, str) or map_activity not in macro_of or not any(
                r["entityId"] == ticket["item"] for r in flow.contexts[map_activity]
            ):
                raise ValueError("Âncora visual sem vínculo com o ticket simulado")
            boards = [flow.entities[b] for b in flow.by_kind["board"] if flow.entities[b]["levelId"] == ticket["level"]]
            if not any(ticket["level"] == r["entityId"] for r in flow.contexts[macro_of[activity]]) and not any(
                ticket["item"] in b["itemIds"] for b in boards
            ):
                raise ValueError("Nível de ticket simulado não declarado no contexto")
            columns = [(b["id"], c) for b in boards if ticket["item"] in b["itemIds"] for c in b["columnIds"]
                       if any(m["workflowId"] == wf["id"] and state in m["stateIds"]
                              for m in flow.entities[c]["statusMappings"])]
            if len(columns) > 1 or (any(ticket["item"] in b["itemIds"] for b in boards) and not columns):
                raise ValueError("De-para de coluna simulado ausente ou ambíguo")
            board, column = columns[0] if columns else (None, None)
            # Auxiliary tickets without a mapping remain visible on the map, not as board cards.
            ticket.update(state=state, status=flow.states[wf["id"]][state]["title"], activity=activity,
                          mapActivity=map_activity, station=macro_of[map_activity], board=board, column=column)
            tickets[ident] = ticket
        frames.append({"label": step["label"], "tickets": [dict(t) for t in tickets.values()]})
    if not frames:
        raise ValueError("Demonstração de fluxo vazia")
    validate_hidden_columns(flow, demo.get("hiddenBoardColumns", {}), frames)
    return frames


def validate_hidden_columns(flow, hidden, frames):
    """Optional presentation-only omission; never hide a column used by a frame."""
    if not isinstance(hidden, dict):
        raise ValueError("Colunas ocultas da demonstração inválidas")
    visited = {(t["board"], t["column"]) for frame in frames for t in frame["tickets"]}
    for board_id, columns in hidden.items():
        board = flow.require(board_id, "board")
        if (not isinstance(columns, list) or not all(isinstance(c, str) for c in columns)
                or len(columns) != len(set(columns)) or not set(columns) < set(board["columnIds"])):
            raise ValueError("Colunas ocultas incompatíveis com o quadro da demonstração")
        if any((board_id, c) in visited for c in columns):
            raise ValueError("Coluna oculta utilizada por um ticket da demonstração")


def demo_boards(flow):
    hidden = getattr(flow, "demo_hidden_columns", {})
    return [{"id": b, "title": flow.entities[b]["title"], "level": flow.entities[b]["levelId"],
             "levelTitle": flow.entities[flow.entities[b]["levelId"]]["title"],
             "columns": [{"id": c, "title": flow.entities[c]["title"]} for c in flow.entities[b]["columnIds"]
                         if c not in hidden.get(b, ())]}
            for b in flow.by_kind["board"]]


def overview_dialog(reader, demo):
    from tools.process_studio.playbook import entity_gallery
    flow = reader.flow_management
    cards = []
    for level in flow.by_kind["level"]:
        row = flow.entities[level]
        boards = [flow.entities[b] for b in flow.by_kind["board"] if flow.entities[b]["levelId"] == level]
        board_html = []
        for board in boards:
            types = "".join(flow.entity_link(reader.index, i) for i in board["itemIds"])
            related = "".join(flow.entity_link(reader.index, i) for i in board.get("relatedItemIds", ()))
            cols = "".join(f'<li>{flow.entity_link(reader.index, c)}</li>' for c in board["columnIds"])
            board_html.append(f'<div class="flow-live-board-meta"><h3>{flow.entity_link(reader.index, board["id"])}</h3>'
                              f'<div class="flow-live-types">{types}</div></div>'
                              + (f'<div class="flow-live-related"><p class="flow-live-aux">Relacionados (não são cartões do quadro)</p><div class="flow-live-types">{related}</div></div>' if related else "")
                              + f'<ol class="flow-live-columns">{cols}</ol>')
        cards.append(f'<section class="flow-live-level"><header><h2>{flow.entity_link(reader.index, level)}</h2>'
                     f'<p>{escape(row["description"])}</p></header>{"".join(board_html)}</section>')
    relations = "".join(
        f'<li>{flow.entity_link(reader.index, r["sourceId"])} <span>{escape(r["label"])} →</span> {flow.entity_link(reader.index, r["targetId"])}</li>'
        for r in flow.data["relations"] if flow.is_ticket(r["sourceId"]) and flow.is_ticket(r["targetId"])
    )
    type_links = "".join(f'<a data-flow-type="{escape(key, quote=True)}" href="{url(reader.index, flow.pages[key])}">{escape(flow.entities[key]["title"])}</a>'
                         for key in flow.by_kind["item"] if flow.is_ticket(key))
    body = ('<div class="flow-live-overview"><div class="flow-live-intro"><p>'
            + escape(flow.data["referenceStatus"]) + '</p>'
            + ('<button class="theme-button flow-live-primary" type="button" data-flow-demo-start>Simular no mapa →</button>' if demo else "")
            + f'</div>{"".join(cards)}'
            + (f'<details class="flow-live-refs"><summary>Relações entre tickets</summary><ul>{relations}</ul></details>' if relations else "")
            + f'<details class="flow-live-refs"><summary>Tipos de ticket</summary><div class="flow-live-types">{type_links}</div></details>'
            + f'<details class="flow-live-refs"><summary>Workflows, políticas, cadências e indicadores</summary>{flow.overview(reader.index)}</details>'
            + f'<a data-document-navigation href="{url(reader.index, flow.index)}">Abrir documentação clássica</a></div>')
    return entity_gallery("playbook-flow", escape(flow.data["title"], quote=True), reader, flow.index, body, body_class="flow-live-dialog-body")


def markup(reader, projection):
    flow = reader.flow_management
    if not flow:
        return "", "", "", ""
    demo = getattr(flow, "demo", None)
    dialog = overview_dialog(reader, demo)
    if not demo:
        return "", "", "", dialog
    world = projection["world"]
    points = {s["macroatividade_id"]: {
        "x": round(100 * s["x"] / world["width"], 3),
        "y": round(100 * (s["y"] - s["width"] * .43) / world["height"], 3)
    } for s in projection["stations"]}
    if any(t["station"] not in points for frame in demo for t in frame["tickets"]):
        return "", "", "", overview_dialog(reader, None)
    boards = demo_boards(flow)
    data = escape(json.dumps({"frames": demo, "points": points, "boards": boards}, ensure_ascii=False, separators=(",", ":")), quote=True)
    controls = ('<button class="theme-button flow-live-toggle" type="button" data-flow-toggle aria-pressed="false" '
                'aria-label="Mostrar tickets simulados" title="Tickets simulados" aria-controls="flow-live-dock">'
                '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">'
                '<path d="M4 4h16v5a3 3 0 0 0 0 6v5H4v-5a3 3 0 0 0 0-6z"/><path d="M9 8h6m-6 4h6m-6 4h4"/></svg></button>')
    layer = f'<div class="flow-live-layer" data-flow-layer data-flow-data="{data}" hidden></div>'
    def icon(path, cls=""):
        return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
                f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{path}"/></svg>')

    levels = {}
    for board in boards:
        levels.setdefault(board["level"], board["levelTitle"])
    level_buttons = '<button type="button" data-flow-level-value="" aria-pressed="true" title="Todos os Flight Levels">Todos</button>'
    for key, title in levels.items():
        short = title.split(" — ", 1)[0]
        level_buttons += (f'<button type="button" data-flow-level-value="{escape(key, quote=True)}" aria-pressed="false" '
                          f'aria-label="{escape(title, quote=True)}" title="{escape(title, quote=True)}">{escape(short)}</button>')
    dock = ('<section class="flow-live-dock" id="flow-live-dock" data-flow-dock hidden aria-label="Simulação didática do fluxo">'
            '<div class="flow-live-controller"><div class="flow-live-toolbar"><div class="flow-live-dock-head">'
            '<span class="flow-live-dock-icon">' + icon('M3 12h4l3-7 4 14 3-7h4') + '</span>'
            '<div><strong>Fluxo simulado</strong><small>Sem conexão com Jira</small></div></div>'
            '<div class="flow-live-transport" role="group" aria-label="Reprodução do cenário">'
            '<button class="theme-button flow-live-icon-button" type="button" data-flow-reset aria-label="Reiniciar" title="Reiniciar">' + icon('M4 11a8 8 0 1 1 2 6M4 4v7h7') + '</button>'
            '<button class="theme-button flow-live-icon-button" type="button" data-flow-prev aria-label="Etapa anterior" title="Etapa anterior">' + icon('M18 5l-10 7 10 7zM5 5v14') + '</button>'
            '<button class="theme-button flow-live-play" type="button" data-flow-play aria-pressed="false" aria-label="Reproduzir" title="Reproduzir">'
            + icon('M8 5l12 7-12 7z', 'flow-icon-play') + icon('M9 5v14M15 5v14', 'flow-icon-pause') + '<span data-flow-play-label>Reproduzir</span></button>'
            '<button class="theme-button flow-live-icon-button" type="button" data-flow-next aria-label="Próxima etapa" title="Próxima etapa">' + icon('M6 5l10 7-10 7zM19 5v14') + '</button></div>'
            '<div class="flow-live-actions"><div class="flow-live-level-segments" data-flow-level role="group" aria-label="Filtrar por Flight Level">' + level_buttons + '</div>'
            '<button class="theme-button flow-live-board-button" type="button" data-flow-board-toggle aria-pressed="false" aria-controls="flow-live-board" aria-label="Mostrar ou ocultar quadro" title="Mostrar ou ocultar quadro">' + icon('M3 5h18v14H3zM9 5v14M15 5v14') + '</button></div>'
            '<button type="button" class="theme-button flow-live-icon-button flow-live-close" data-flow-hide aria-label="Ocultar simulação" title="Ocultar simulação">' + icon('M6 6l12 12M18 6L6 18') + '</button></div>'
            '<div class="flow-live-progress"><span class="flow-live-step" data-flow-step>01 / ' + str(len(demo)) + '</span>'
            '<progress data-flow-progress aria-label="Progresso do cenário" value="1" max="' + str(len(demo)) + '"></progress>'
            '<p data-flow-status role="status"></p></div></div>'
            '<div id="flow-live-board" data-flow-board hidden class="flow-live-board" role="region" aria-label="Quadros sincronizados"></div></section>')
    return controls, layer, dock, dialog
