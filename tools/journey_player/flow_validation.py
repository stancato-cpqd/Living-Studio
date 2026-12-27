"""Validate Jira replay events against the exact revision's FLSA catalog.

The replay contract remains versioned independently. Its board column aliases
are a compatibility vocabulary, not a second set of workflow transitions.
"""
from pathlib import Path

# The historical reducer accepts these IDs as well as its column labels.
# Resolve those aliases to stable catalog column IDs; rules come from FLSA.
LEGACY_COLUMNS = {
    "FL3": dict(zip(("backlog", "ready-discovery", "discovery", "ready-execution", "execution", "done"),
                    ("backlog", "ready", "analysis", "to-exec", "exec", "closed"))),
    "FL2": dict(zip(("backlog", "ready", "design", "ready-development", "development",
                     "ready-homologation", "homologation", "ready-production", "production", "done"),
                    ("backlog", "ready", "analysis", "to-dev", "dev", "to-hml", "hml",
                     "to-prod", "prod", "closed"))),
    "FL1": dict(zip(("backlog", "ready", "implementation", "ready-test", "testing", "done"),
                    ("backlog", "ready", "implement", "to-test", "testing", "closed"))),
}


def fail(event, message):
    raise ValueError(f"FLSA {event['id']}: {message}")


def attach_revision_catalog(reader, process_source):
    """Use the same binding as Registry for a single-revision preview/CLI."""
    from tools.process_studio.flow_management import attach_flow_management
    binding = Path(process_source).parent.parent / "flow-management" / f"{reader.process['versao_proposta']}.json"
    if binding.is_file():
        attach_flow_management(reader, binding)


def validate_jira_flow(scenario, reader, annotations=None):
    """Return event-level catalog identities and validated Jira states.

    A legacy solution decision, defect resolution or experiment result is not
    itself a sequence of Jira moves. Explicit state paths may be supplied for
    these compressed events; without them, no intermediate states are inferred.
    """
    flow = getattr(reader, "flow_management", None) if reader is not None else None
    annotations = annotations if annotations is not None else {}
    if not isinstance(annotations, dict):
        raise ValueError("FLSA: jiraTransitions deve ser um objeto")
    if flow is None:
        if annotations:
            raise ValueError("FLSA: jiraTransitions exige catálogo da revisão vinculada")
        return {"status": "not-applicable", "reason": "revision-without-catalog" if reader else "unlinked", "events": {}}
    tickets, result, consumed, gates = {}, {}, set(), {}
    configured = scenario.get("config", {}).get("workflow")
    workflows = {k: flow.entities[k] for k in flow.by_kind["workflow"]}
    boards = {k: flow.entities[k] for k in flow.by_kind["board"]}

    def create(e, ident, item, parent=None, experiment=False):
        if ident in tickets:
            fail(e, f"ticket duplicado {ident}")
        entity = flow.entities.get(item, {})
        if entity.get("itemType") != "ticket":
            fail(e, f"tipo de ticket desconhecido {item}")
        candidates = [k for k, row in workflows.items() if item in row["itemIds"]]
        if len(candidates) != 1:
            # Subtarefa genérica uses the experiment workflow only under Solução.
            candidates = [k for k in candidates if (k == "wf-experiment") == (experiment or
                          tickets.get(parent, {}).get("itemId") == "solution")]
        if len(candidates) != 1:
            fail(e, f"workflow não confirmado ou ambíguo para {item}")
        wf = candidates[0]
        matching_boards = [k for k, b in boards.items() if item in b["itemIds"]]
        if len(matching_boards) > 1:
            fail(e, f"quadro ambíguo para {item}")
        initial = workflows[wf]["states"][0]["id"]
        ticket = {"itemId": item, "workflowId": wf, "stateId": initial,
                  "boardId": next(iter(matching_boards), None)}
        tickets[ident] = ticket
        return ticket

    def column(ticket, state):
        board = boards.get(ticket["boardId"], {})
        found = [key for key in board.get("columnIds", []) if any(
            m["workflowId"] == ticket["workflowId"] and state in m["stateIds"]
            for m in flow.entities[key]["statusMappings"])]
        if len(found) > 1:
            raise ValueError("FLSA: estado mapeado a múltiplas colunas")
        return next(iter(found), None)

    def state_named(e, ticket, title):
        matches = [key for key, row in flow.states[ticket["workflowId"]].items()
                   if row["title"].casefold() == title.casefold()]
        if len(matches) != 1:
            fail(e, f"estado Jira não identificado: {title}")
        return matches[0]

    def destination(e, ticket, value):
        board = boards.get(ticket["boardId"], {})
        # Custom replay profiles may rename an ID but not its FLSA column.
        level = board.get("levelId", "").upper()
        label = value
        if configured:
            matches = [c["label"] for l in configured["levels"].values()
                       if ticket["itemId"] in l.get("kinds", []) for c in l["columns"]
                       if value in (c["id"], c["label"], *c.get("aliases", []))]
            if len(matches) == 1:
                label = matches[0]
        else:
            suffix = LEGACY_COLUMNS.get(level, {}).get(value)
            candidate = f"{ticket['boardId']}-{suffix}"
            if suffix and candidate in board.get("columnIds", []):
                label = candidate
        columns = [key for key in board.get("columnIds", []) if label.casefold() in
                   (key.casefold(), flow.entities[key]["title"].casefold())]
        if columns:
            states = [s for s in flow.states[ticket["workflowId"]] if column(ticket, s) == columns[0]]
            # issue.move ends in the ordinary closed status; cancellation is a
            # distinct event, even though both Jira statuses share one column.
            states = [s for s in states if flow.states[ticket["workflowId"]][s]["title"].casefold() != "cancelado"]
            if len(states) == 1:
                return states[0]
            fail(e, f"coluna sem estado Jira inequívoco: {value}")
        return state_named(e, ticket, label)

    def move(e, ticket, target, *, compressed=False):
        path = annotations.get(e["id"], [target])
        if e["id"] in annotations:
            if not compressed:
                fail(e, "jiraTransitions permitido apenas para evento condensado")
            consumed.add(e["id"])
        if not isinstance(path, list) or not path or path[-1] != target:
            fail(e, "caminho de estados deve terminar no estado do evento")
        wf = ticket["workflowId"]
        edges = {(r["from"], r["to"]) for r in workflows[wf]["transitions"]}
        origin = ticket["stateId"]
        for dest in path:
            if not isinstance(dest, str) or dest not in flow.states[wf]:
                fail(e, f"estado Jira desconhecido: {dest}")
            if origin == dest or ((origin, dest) not in edges and ("*", dest) not in edges):
                fail(e, f"transição incompatível {wf}: {origin} → {dest}")
            origin = dest
        ticket["stateId"] = origin
        return path

    for e in scenario.get("events", []):
        kind, p = e["type"], e["payload"]
        ident = p.get("id")
        path = []
        if kind == "issue.request" and p.get("operation") == "create":
            # Requests precede their actual creation; link below once resolved.
            continue
        if kind == "issue.create":
            ticket = create(e, ident, p["kind"], p.get("parent"))
            # The pinned board replay always creates in its first column. A
            # Failure begins in Iniciar, not Backlog; do not silently relabel it.
            if ticket["boardId"]:
                if configured:
                    levels = [l for l in configured["levels"].values() if p["kind"] in l.get("kinds", [])]
                    if len(levels) != 1 or destination(e, ticket, levels[0]["columns"][0]["label"]) != ticket["stateId"]:
                        fail(e, "estado inicial Jira incompatível com a coluna inicial do replay")
                elif column(ticket, ticket["stateId"]) != boards[ticket["boardId"]]["columnIds"][0]:
                    fail(e, "estado inicial Jira incompatível com a coluna inicial do replay")
        elif kind == "solution.propose":
            ticket = create(e, ident, "solution")
        elif kind == "defect.find":
            if tickets.get(p["parent"], {}).get("itemId") != "story":
                fail(e, "Defeito exige História como pai")
            ticket = create(e, ident, "defect", p["parent"])
        elif kind == "experiment.record":
            if tickets.get(p["solution"], {}).get("itemId") != "solution":
                fail(e, "Experimento exige Solução")
            # The old event has no ticket ID; a result is not a move.
            ticket = create(e, e["id"], "subtask", p["solution"], experiment=True)
            tickets.pop(e["id"])
            result[e["id"]] = {"itemId": ticket["itemId"], "workflowId": ticket["workflowId"],
                               "relatedTicketId": p["solution"]}
            continue
        elif kind.startswith("issue.") or kind in ("initiative.cancel", "solution.decide", "defect.resolve", "block.set", "block.clear", "evidence.record", "gate.open", "gate.decide"):
            if kind == "gate.open":
                ident = p["issue"]
                gates[p["id"]] = ident
            elif kind == "gate.decide":
                ident = gates.get(p["id"])
            if ident not in tickets:
                fail(e, f"ticket inexistente {ident}")
            ticket = tickets[ident]
            if kind == "issue.move":
                target = destination(e, ticket, p["to"])
                path = move(e, ticket, target)
            elif kind == "gate.open":
                target = destination(e, ticket, p["before"])
                edges = workflows[ticket["workflowId"]]["transitions"]
                if not any(edge["from"] in (ticket["stateId"], "*") and edge["to"] == target for edge in edges):
                    fail(e, "gate aponta para transição incompatível")
            elif kind == "initiative.cancel":
                if ticket["itemId"] != "initiative":
                    fail(e, "cancelamento de iniciativa exige Iniciativa")
                path = move(e, ticket, state_named(e, ticket, "Cancelado"))
            elif kind in ("solution.decide", "defect.resolve"):
                expected = "solution" if kind == "solution.decide" else "defect"
                if ticket["itemId"] != expected:
                    fail(e, f"evento exige {expected}")
                target = state_named(e, ticket, "Cancelado" if p.get("decision") == "rejected" else "Fechado")
                path = move(e, ticket, target, compressed=True)
        else:
            continue
        result[e["id"]] = dict(ticket, ticketId=ident, columnId=column(ticket, ticket["stateId"]))
        if path:
            result[e["id"]]["transitionStateIds"] = path
    # A create request must identify the same catalog ticket as its execution.
    for e in scenario.get("events", []):
        if e["type"] == "issue.request" and e["payload"].get("operation") == "create":
            created = next((row for row in scenario["events"] if row["type"] == "issue.create"
                            and row["payload"].get("request") == e["id"]), None)
            if created:
                record = result[created["id"]]
                result[e["id"]] = {k: record[k] for k in ("ticketId", "itemId", "workflowId")}
    if set(annotations) != consumed:
        raise ValueError(f"FLSA: jiraTransitions sem evento condensado: {sorted(set(annotations) - consumed)}")
    return {"status": "validated", "catalogId": flow.data["catalogId"],
            "processId": reader.process["id"], "processVersion": reader.process["versao_proposta"],
            "events": result}
