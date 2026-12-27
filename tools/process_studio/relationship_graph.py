"""Normalized, revision-scoped read model; independent of ProcessReader and HTML."""

PAGE = "mapa-3d.html"

NODE_TYPES = {
    "macro": "Macroatividades", "activity": "Subatividades", "context": "Contextos adicionais",
    "role": "Papéis", "artifact": "Artefatos", "enabler": "Habilitadores",
    "ticket": "Tickets Jira (tipos)", "flow-entity": "Gestão do fluxo (FLSA)",
    "flow-state": "Estados de workflow", "guide": "Guias e técnicas",
    "section": "Seções de referência", "journey": "Jornadas",
}
EDGE_TYPES = {
    "hierarchy": "Hierarquia", "transition": "Transições", "flow": "Fluxo informacional",
    "operation": "Operações de artefato", "assignment": "Atuação na atividade",
    "macro-role": "Atuação na macroatividade", "artifact-role": "Papel no artefato",
    "dependency": "Relações entre artefatos", "enabler-guidance": "Orientações de habilitadores",
    "enabler-gain": "Ganhos de habilitadores", "enabler-process-guidance": "Orientações do processo",
    "accountability": "Responsabilidade final (RACI)",
    "guide-reference": "Referências de guias", "flow-relation": "Relações FLSA",
    "flow-context": "Contexto FLSA no processo", "flow-reference": "Referências FLSA",
    "jira-representation": "Representação Jira", "workflow-state": "Estados de workflow",
    "workflow-transition": "Transições de workflow", "column-state": "Colunas e estados",
    "journey-reference": "Referências de jornadas",
}

class RelationshipGraph:
    def __init__(self, process_id, version, node_types=None, edge_types=None):
        self.process_id, self.version = process_id, version
        self.node_types = dict(NODE_TYPES if node_types is None else node_types)
        self.edge_types = dict(EDGE_TYPES if edge_types is None else edge_types)
        self.nodes, self.edges = {}, {}

    def node(self, kind, identifier, name, url, fields, parents=()):
        key = f"{kind}:{identifier}"
        if kind not in self.node_types or key in self.nodes:
            raise ValueError(f"Mapa 3D: tipo ou identidade de nó inválido: {key}")
        self.nodes[key] = {
            "key": key, "id": identifier, "name": name, "kind": kind,
            "url": url, "parents": list(parents),
            "fields": {name: value for name, value in fields.items()
                       if value is not None and value != "" and value != []},
        }
        return key

    def relate(self, kind, start, end, source, fields=None, *, directed=False, basis="declared"):
        if kind not in self.edge_types or start not in self.nodes or end not in self.nodes:
            raise ValueError(f"Mapa 3D: vínculo inválido em {source}: {start}, {end}")
        if not source or basis not in ("declared", "derived"):
            raise ValueError("Mapa 3D: proveniência inválida")
        identity = kind, start, end, directed
        edge = self.edges.setdefault(identity, {
            "key": "|".join((kind, start, end, str(directed))), "kind": kind,
            "start": start, "end": end, "directed": directed, "records": [],
        })
        entry = {"source": source, "basis": basis, "fields": fields or {}}
        if entry not in edge["records"]:
            edge["records"].append(entry)

    def export(self):
        return {"schemaVersion": 1, "processId": self.process_id, "processVersion": self.version,
                "nodes": list(self.nodes.values()), "edges": list(self.edges.values()),
                "nodeTypes": self.node_types, "edgeTypes": self.edge_types}
