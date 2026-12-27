"""Validate replay events against the exact revision's flow catalog.

The replay contract remains versioned independently. Its board column aliases
are a compatibility vocabulary, not a second set of workflow transitions.
"""
from pathlib import Path

# Event operations supported by the pinned replay; domain-specific event
# meanings require explicit policy, never a name-based convention.
CREATE_EVENTS = {"solution.propose", "defect.find", "experiment.record"}
TRANSITION_EVENTS = {"initiative.cancel", "solution.decide", "defect.resolve"}
SPECIAL_EVENTS = CREATE_EVENTS | TRANSITION_EVENTS
RELATED_EVENTS = {"block.set", "block.clear", "evidence.record", "gate.open", "gate.decide"}


def is_flow_event(kind):
    return kind.startswith("issue.") or kind in SPECIAL_EVENTS | RELATED_EVENTS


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
        raise ValueError("Gestão do fluxo: jiraTransitions deve ser um objeto")
    if flow is None:
        if annotations:
            raise ValueError("Gestão do fluxo: jiraTransitions exige catálogo da revisão vinculada")
        return {"status": "not-applicable", "reason": "revision-without-catalog" if reader else "unlinked", "events": {}}
    policy = getattr(flow, "replay_policy", None)
    if policy is None:
        if annotations or any(is_flow_event(e["type"]) for e in scenario.get("events", [])):
            raise ValueError("Gestão do fluxo: eventos exigem perfil de replay explícito da revisão")
        return {"status": "not-applicable", "reason": "revision-without-replay-profile", "events": {}}
    def fail(event, message):
        raise ValueError(f"{policy['validationLabel']} {event['id']}: {message}")

    tickets, result, consumed, gates = {}, {}, set(), {}
    from tools.journey_player.flow_profile import replay_profile
    projected = replay_profile(flow)
    create_events = policy.get("createEvents", {})
    transition_events = policy.get("transitionEvents", {})
    workflows = {k: flow.entities[k] for k in flow.by_kind["workflow"]}
    boards = {k: flow.entities[k] for k in flow.by_kind["board"]}

    def create(e, ident, item, parent=None):
        if ident in tickets:
            fail(e, f"ticket duplicado {ident}")
        entity = flow.entities.get(item, {})
        if entity.get("itemType") != "ticket":
            fail(e, f"tipo de ticket desconhecido {item}")
        candidates = [k for k, row in workflows.items() if item in row["itemIds"]]
        if len(candidates) != 1:
            choices = policy.get("workflowByParent", {}).get(item, {})
            selected = choices.get(tickets.get(parent, {}).get("itemId"), choices.get("default"))
            candidates = [k for k in candidates if k == selected]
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
            raise ValueError("Gestão do fluxo: estado mapeado a múltiplas colunas")
        return next(iter(found), None)

    def state_named(e, ticket, title):
        matches = [key for key, row in flow.states[ticket["workflowId"]].items()
                   if row["title"].casefold() == title.casefold()]
        if len(matches) != 1:
            fail(e, f"estado Jira não identificado: {title}")
        return matches[0]

    def destination(e, ticket, value):
        board = boards.get(ticket["boardId"], {})
        label = value
        spec = policy["boards"].get(ticket["boardId"])
        if spec:
            aliases = projected["levels"][spec["level"]]["columns"]
            matches = [key for key, col in zip(board["columnIds"], aliases)
                       if value.casefold() in {v.casefold() for v in (col["id"], col["label"], *col["aliases"])}]
            if len(matches) > 1:
                fail(e, f"coluna ambígua: {value}")
            if matches:
                label = matches[0]
        columns = [key for key in board.get("columnIds", []) if label.casefold() in
                   (key.casefold(), flow.entities[key]["title"].casefold())]
        if columns:
            states = [s for s in flow.states[ticket["workflowId"]] if column(ticket, s) == columns[0]]
            # issue.move ends in the ordinary closed status; cancellation is a
            # distinct event, even though both Jira statuses share one column.
            states = [s for s in states if s not in policy.get("excludedStates", {}).get(ticket["workflowId"], [])]
            if len(states) == 1:
                return states[0]
            fail(e, f"coluna sem estado Jira inequívoco: {value}")
        state = state_named(e, ticket, label)
        if state in policy.get("excludedStates", {}).get(ticket["workflowId"], []):
            fail(e, "estado não autorizado em movimento ordinário")
        return state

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
            if ticket["boardId"] and column(ticket, ticket["stateId"]) != boards[ticket["boardId"]]["columnIds"][0]:
                fail(e, "estado inicial Jira incompatível com a coluna inicial do replay")
        elif kind in create_events:
            spec = create_events[kind]
            parent = p.get(spec.get("parentField"))
            if "parentItem" in spec and tickets.get(parent, {}).get("itemId") != spec["parentItem"]:
                fail(e, f"evento exige pai do tipo {spec['parentItem']}")
            if spec.get("transient"):
                ticket = create(e, e["id"], spec["item"], parent)
                tickets.pop(e["id"])
                result[e["id"]] = {"itemId": ticket["itemId"], "workflowId": ticket["workflowId"],
                                   "relatedTicketId": parent}
                continue
            ticket = create(e, ident, spec["item"], parent)
        elif is_flow_event(kind):
            if kind in SPECIAL_EVENTS and kind not in transition_events:
                fail(e, f"evento sem mapeamento no perfil: {kind}")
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
            elif kind in transition_events:
                spec = transition_events[kind]
                if ticket["itemId"] != spec["item"]:
                    fail(e, f"evento exige {spec['item']}")
                targets = spec.get("rejectedTargets", spec["targets"]) if p.get("decision") == "rejected" else spec["targets"]
                target = targets.get(ticket["workflowId"])
                if target is None:
                    fail(e, "evento sem destino declarado no workflow")
                path = move(e, ticket, target, compressed=spec.get("compressed", False))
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
        raise ValueError(f"{policy['validationLabel']}: jiraTransitions sem evento condensado: {sorted(set(annotations) - consumed)}")
    return {"status": "validated", "catalogId": flow.data["catalogId"],
            "processId": reader.process["id"], "processVersion": reader.process["versao_proposta"],
            "events": result}
