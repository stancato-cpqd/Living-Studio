"""Optional formal catalogs and published journey bindings for one process revision.

Use validated reader APIs, not independent data loaders or inferred activities.
Ticket definitions are distinct from formal artifacts and live Jira instances.
"""
from tools.process_studio.preview import href
from tools.journey_player.flow_validation import validate_jira_flow

REPRESENTATIONS = {
    "direct": "Ticket direto", "description": "Na descrição do ticket",
    "subtask": "Subtarefa",
}
FLOW_RELATIONS = {
    "contains": "Vínculo de quadro", "related-item": "Ticket relacionado ao quadro",
    "item": "Tipo de item do workflow", "state-mapping": "Mapeamento de workflow",
}


def project_layers(graph, reader, route, activity_keys):
    targets = {**activity_keys, **{key: f"macro:{key}" for key in reader.macros}}
    project_guides(graph, reader, route, targets)
    if reader.flow_management:
        project_flow(graph, reader, route, targets)
    project_journeys(graph, reader, route, targets)


def project_guides(graph, reader, route, targets):
    for key, row in reader.guides.items():
        guide = graph.node("guide", key, row["title"], href(route, reader.guide_pages[key]), {
            "Categoria": reader.guide_categories[row["category"]]["title"],
            "Resumo": row.get("summary"), "Palavras-chave": row.get("keywords"),
        })
        for kind, field in (("role", "roleIds"), ("artifact", "artifactIds")):
            for ref in row.get(field, ()):
                graph.relate("guide-reference", guide, f"{kind}:{ref}", f"guides[{key}].{field}")
    for target, guide_ids in reader.guide_links.items():
        for key in guide_ids:
            graph.relate("guide-reference", targets[target], f"guide:{key}", f"guides.links[{target}]")


def project_flow(graph, reader, route, targets):
    flow = reader.flow_management
    topology = flow.relationship_graph()
    origin = f"gestao-fluxo · {flow.data['catalogId']}"
    entities = {}
    for item in topology["nodes"]:
        key = item["id"]
        row = flow.entities[key]
        kind = "ticket" if flow.is_ticket(key) else "flow-entity"
        entities[key] = graph.node(kind, key, item["title"], href(route, flow.pages[key]), {
            "Tipo": flow.entity_label(row), "Descrição": row.get("description"),
            "Também conhecido como": row.get("aliases"),
            "Páginas de origem": row.get("sourcePages"), "Nota de origem": row.get("sourceNote"),
            **{field["label"]: field["text"] for field in row.get("fields", ())},
        })
    for key, states in flow.states.items():
        for state_id, state in states.items():
            node = graph.node("flow-state", f"{key}/{state_id}", state["title"], href(route, flow.pages[key]), {
                "Workflow": flow.entities[key]["title"], "Estado": state_id,
            })
            graph.relate("workflow-state", entities[key], node,
                         f"{origin}.entities[{key}].states[{state_id}]")
        for transition in flow.entities[key]["transitions"]:
            start = transition["from"]
            end = transition["to"]
            graph.relate("workflow-transition", entities[key] if start == "*" else f"flow-state:{key}/{start}",
                         f"flow-state:{key}/{end}", f"{origin}.entities[{key}].transitions",
                         {"Origem": "Qualquer estado" if start == "*" else states[start]["title"],
                          "Destino": states[end]["title"], "Condição": transition.get("condition")}, directed=True)
    for edge in topology["edges"]:
        start, end = edge["sourceId"], edge["targetId"]
        fields = {"Relação": edge.get("label", FLOW_RELATIONS.get(edge["kind"]))}
        if edge["kind"] == "state-mapping":
            mapping = next(m for m in flow.entities[start]["statusMappings"] if m["workflowId"] == end)
            fields["Estados"] = [flow.states[end][state]["title"] for state in mapping["stateIds"]]
            for state in mapping["stateIds"]:
                graph.relate("column-state", entities[start], f"flow-state:{end}/{state}",
                             f"{origin}.entities[{start}].statusMappings")
        graph.relate("flow-relation", entities[start], entities[end], f"{origin} · {edge['kind']}[{start}/{end}]",
                     fields, directed=edge["kind"] == "reference")
    for context in topology["contexts"]:
        activity, entity = context["activityId"], context["entityId"]
        graph.relate("flow-context", targets[activity], entities[entity],
                     f"{origin}.contexts[{activity}/{entity}]", {"Contexto": context["description"]})
    sections = dict.fromkeys([*flow.data["formalSections"], *(
        ref["targetId"] for ref in flow.data["references"] if ref["targetKind"] == "section")])
    for key in sections:
        page, title = flow.reference("section", key)
        graph.node("section", key, title, href(route, page), {})
    for ref in flow.data["references"]:
        entity, kind, key = ref["entityId"], ref["targetKind"], ref["targetId"]
        representation = ref.get("representation")
        fields = {"Representação": REPRESENTATIONS[representation]} if representation else {}
        if parent := ref.get("parentId"):
            fields["Ticket pai"] = flow.entities[parent]["title"]
        graph.relate("jira-representation" if representation else "flow-reference",
                     entities[entity], f"{kind}:{key}", f"{origin}.references[{entity}/{kind}/{key}]", fields)


def project_journeys(graph, reader, route, targets):
    if not reader.registry:
        return
    for key, (data, scenario, journey_route) in reader.registry.references.items():
        if (data["processId"], data["processVersion"]) != (graph.process_id, graph.version):
            continue
        journey = graph.node("journey", key, scenario["title"], href(route, journey_route), {
            "Revisão do processo": data["processVersion"],
            "Cenas vinculadas": len(data["scenes"]),
        })
        for scene in data["scenes"]:
            source = f"{key}.process-links.json · scenes[{scene['beatId']}]"
            refs = []
            if scene.get("activityId"):
                refs.append(targets[scene["activityId"]])
            if scene.get("roleId"):
                refs.append(f"role:{scene['roleId']}")
            for kind, field in (("artifact", "artifactIds"), ("guide", "guideIds"), ("enabler", "enablerIds")):
                refs.extend(f"{kind}:{identifier}" for identifier in scene.get(field, ()))
            for ref in refs:
                graph.relate("journey-reference", journey, ref, source, {
                    "Cena": scene["beatId"], "Atividade": scene.get("activityId"),
                })

        # Use the journey engine's validated catalog mapping, never infer Jira
        # identities from artifact names or from a simulated ticket prefix.
        report = validate_jira_flow(scenario, reader, data.get("jiraTransitions"))
        for event, record in report["events"].items():
            refs = []
            if item := record.get("itemId"):
                refs.append(f"ticket:{item}" if reader.flow_management.is_ticket(item) else f"flow-entity:{item}")
            for field in ("workflowId", "boardId", "columnId"):
                if identifier := record.get(field):
                    refs.append(f"flow-entity:{identifier}")
            workflow = record.get("workflowId")
            if workflow:
                for state in dict.fromkeys([*record.get("transitionStateIds", ()), record.get("stateId")]):
                    if state:
                        refs.append(f"flow-state:{workflow}/{state}")
            for ref in refs:
                graph.relate("journey-reference", journey, ref,
                             f"{key} · replay FLSA · events[{event}]",
                             {"Evento": event, "Instância simulada": record.get("ticketId")},
                             basis="derived")
