"""Project declared macroactivity flow to BPMN 2.0 and a matching SVG."""

from collections import Counter
from dataclasses import dataclass
from html import escape
from textwrap import wrap
from xml.etree import ElementTree as ET


BPMN = "http://www.omg.org/spec/BPMN/20100524/MODEL"
BPMNDI = "http://www.omg.org/spec/BPMN/20100524/DI"
DC = "http://www.omg.org/spec/DD/20100524/DC"
DI = "http://www.omg.org/spec/DD/20100524/DI"
CELL = 318
WIDTH = 268
GAP = 36
MARGIN = 26


@dataclass(frozen=True)
class Node:
    kind: str
    name: str
    column: float
    row: int


class Diagram:
    def __init__(self, catalog, macros):
        self.nodes = {}
        self.flows = []
        self.names = {f"Activity_{i}": f'{key} · {row["nome"]}'
                      for i, (key, row) in enumerate(macros.items(), 1)}
        self.ids = dict(zip(macros, self.names))
        self.columns = 1
        self.conditions = {}
        self.directions = {}
        self.node_docs = {}
        self.note = ("BPMN descritivo de macroatividades. A sequência das subatividades e as decisões "
                     "operacionais exigem modelagem complementar.")
        principal = catalog.get("fluxo_principal_mapa")
        explicit_model = catalog.get("grafo_execucao", {}).get("bpmn")
        if explicit_model:
            self.note = explicit_model["notes"] + " BPMN descritivo, não executável."
            ids = set()
            for row in explicit_model["nodes"]:
                key = row["id"]
                if key in ids:
                    raise ValueError("ID BPMN duplicado")
                ids.add(key)
                macro = row.get("macro")
                kind = row.get("kind", "task")
                if kind not in {"task", "parallelGateway", "exclusiveGateway", "startEvent", "endEvent"}:
                    raise ValueError("Tipo BPMN não suportado")
                label = row.get("label") or (self.names[self.ids[macro]] if macro else row.get("direction", kind))
                self.nodes[key] = Node(kind, label, row["column"], row["row"])
                self.directions[key] = row.get("direction", "Unspecified")
                if macro:
                    self.node_docs[key] = " · ".join(r["tipo"] + " " + r["origem"] + " → " + r["destino"] + ": " + r["condicao"] for r in catalog["grafo_execucao"]["relacoes"] if macro in (r["origem"], r["destino"]))
            self.columns = 1 + max(n.column for n in self.nodes.values())
            for row in explicit_model["flows"]:
                pair = row["source"], row["target"]
                if not set(pair) <= ids or pair in self.flows:
                    raise ValueError("Fluxo BPMN inválido")
                self.flows.append(pair)
                if row.get("condition"):
                    self.conditions[pair] = row["condition"]
        elif principal:
            _, _, row, self.columns = self.sequence(principal["etapas"], 0, 0)
            if principal.get("apoio"):
                self.note += " As macroatividades de apoio aparecem sem setas."
            for offset, key in enumerate(principal.get("apoio", [])):
                self.task(key, 0, row + offset)
        else:
            for row, key in enumerate(macros):
                self.task(key, 0, row)
            explicit = catalog.get("transicoes_macroatividades", [])
            outgoing = Counter(source for source, _ in explicit)
            incoming = Counter(target for _, target in explicit)
            self.flows = [(self.ids[source], self.ids[target]) for source, target in explicit
                          if outgoing[source] == incoming[target] == 1]
            if len(self.flows) != len(explicit):
                self.note += " Ramificações e junções sem tipo declarado ficam no mapa e nas regras."
            if not explicit:
                self.note += " O catálogo fornece a ordem de leitura, sem transições de controle declaradas."

    def task(self, key, column, row):
        identifier = self.ids[key]
        self.nodes[identifier] = Node("task", self.names[identifier], column, row)
        return identifier

    def gateway(self, column, row, direction):
        identifier = f"Gateway_{len(self.nodes) + 1}"
        self.nodes[identifier] = Node("parallelGateway", direction, column, row)
        return identifier

    def sequence(self, steps, column, row):
        first = last = None
        columns = 1
        for step in steps:
            if "macroatividade_id" in step:
                start = end = self.task(step["macroatividade_id"], column, row)
                row += 1
            elif step["tipo"] == "paralelo":
                start, end, row, width = self.parallel(step["etapas"], column, row)
                columns = max(columns, width)
            else:
                start, end, row, width = self.sequence(step["etapas"], column, row)
                columns = max(columns, width)
            if last is None:
                first = start
            else:
                self.flows.append((last, start))
            last = end
        return first, last, row, columns

    def parallel(self, steps, column, row):
        start = self.gateway(column, row, "Diverging")
        ends = []
        next_row = row + 1
        next_column = column
        for step in steps:
            branch_start, branch_end, branch_row, width = self.sequence([step], next_column, row + 1)
            self.flows.append((start, branch_start))
            ends.append(branch_end)
            next_row = max(next_row, branch_row)
            next_column += width
        center = (column + next_column - 1) / 2
        self.nodes[start] = Node("parallelGateway", "Diverging", center, row)
        end = self.gateway(center, next_row, "Converging")
        self.flows.extend((branch_end, end) for branch_end in ends)
        return start, end, next_row + 1, next_column - column

    def render(self, name):
        lines = {key: wrap(node.name, width=26) for key, node in self.nodes.items() if node.kind != "parallelGateway"}
        height = max(52, max(map(len, lines.values())) * 19 + 20)
        boxes = {}
        for key, node in self.nodes.items():
            center = MARGIN + WIDTH // 2 + node.column * CELL
            y = MARGIN + node.row * (height + GAP)
            w, h = (WIDTH, height) if node.kind == "task" else (40, 40)
            boxes[key] = (center - w / 2, y + (height - h) / 2, w, h)
        edges = self.explicit_waypoints(boxes) if self.directions else self.waypoints(boxes)
        rightmost_edge = max((x for edge in edges for x, _ in edge), default=0)
        width = max(self.columns * CELL + (100 if self.directions else 0), rightmost_edge + MARGIN)
        total_height = max(y + h for _, y, _, h in boxes.values()) + MARGIN
        return self.xml(name, boxes, edges), self.svg(lines, boxes, edges, width, total_height)

    def explicit_waypoints(self, boxes):
        """Choose short orthogonal paths avoiding unrelated BPMN shapes.

        Start/end and gateway labels are placed in the spare area of each cell.
        """
        def clear(points, ignored):
            for (x,y),(a,b) in zip(points,points[1:]):
                for key,(l,t,w,h) in boxes.items():
                    if key in ignored: continue
                    if x == a and l-5 < x < l+w+5 and min(y,b) < t+h+5 and max(y,b)>t-5:
                        return False
                    if y == b and t-5 < y < t+h+5 and min(x,a) < l+w+5 and max(x,a)>l-5:
                        return False
            return True
        result = []
        for source,target in self.flows:
            x,y,w,h=boxes[source]; a,b,tw,th=boxes[target]
            sx,sy=x+w/2,y+h/2; tx,ty=a+tw/2,b+th/2
            candidates=[]
            if b>=y+h:
                mid=(y+h+b)/2
                candidates.append(((sx,y+h),(sx,mid),(tx,mid),(tx,b)))
            if b+th<=y:
                mid=(b+th+y)/2
                candidates.append(((sx,y),(sx,mid),(tx,mid),(tx,b+th)))
            if a>=x+w:
                mid=(x+w+a)/2
                candidates.append(((x+w,sy),(mid,sy),(mid,ty),(a,ty)))
            if a+tw<=x:
                mid=(a+tw+x)/2
                candidates.append(((x,sy),(mid,sy),(mid,ty),(a+tw,ty)))
            for gutter in [min(x,a)-16,max(x+w,a+tw)+16]:
                se=x if gutter<=x else x+w
                te=a if gutter<=a else a+tw
                if gutter>=0: candidates.append(((se,sy),(gutter,sy),(gutter,ty),(te,ty)))
            valid=[pts for pts in candidates if clear(pts,{source,target})]
            if not valid:
                raise ValueError(f"Sem corredor BPMN para {source} → {target}")
            best=min(valid,key=lambda pts:sum(abs(x-a)+abs(y-b) for (x,y),(a,b) in zip(pts,pts[1:])))
            result.append(tuple(p for i,p in enumerate(best) if i==0 or p!=best[i-1]))
        return result

    def waypoints(self, boxes):
        edges = []
        gutter = MARGIN + WIDTH
        for source, target in self.flows:
            x, y, w, h = boxes[source]
            a, b, tw, th = boxes[target]
            rows_apart = self.nodes[target].row - self.nodes[source].row
            joining = self.nodes[target].kind == "parallelGateway"
            if rows_apart <= 0 or (rows_apart > 1 and not joining):
                gutter = max(gutter + 13, x + w + 15, a + tw + 15) if self.directions else gutter + 13
                edges.append(((x + w, y + h * .64), (gutter, y + h * .64),
                              (gutter, b + th * .36), (a + tw, b + th * .36)))
            elif joining and rows_apart > 1:
                # Carry a short branch down outside the longer branch's column.
                mid = b - GAP // 2
                edges.append(((x + w / 2, y + h), (x + w / 2, mid), (a + tw / 2, mid), (a + tw / 2, b)))
            elif x + w / 2 == a + tw / 2:
                edges.append(((x + w / 2, y + h), (a + tw / 2, b)))
            else:
                mid = (y + h + b) / 2
                edges.append(((x + w / 2, y + h), (x + w / 2, mid), (a + tw / 2, mid), (a + tw / 2, b)))
        return edges

    def xml(self, name, boxes, edges):
        definitions = ET.Element("bpmn:definitions", {
            "xmlns:bpmn": BPMN, "xmlns:bpmndi": BPMNDI, "xmlns:dc": DC, "xmlns:di": DI,
            "targetNamespace": "urn:living-studio:process-studio",
        })
        process = ET.SubElement(definitions, "bpmn:process", id="Process", name=name, isExecutable="false")
        ET.SubElement(process, "bpmn:documentation").text = self.note
        diagram = ET.SubElement(definitions, "bpmndi:BPMNDiagram", id="Diagram")
        plane = ET.SubElement(diagram, "bpmndi:BPMNPlane", id="Plane", bpmnElement="Process")
        for key, node in self.nodes.items():
            attribute = {"name": node.name} if node.kind != "parallelGateway" else {"gatewayDirection": self.directions.get(key, node.name)}
            el = ET.SubElement(process, f"bpmn:{node.kind}", id=key, **attribute)
            if key in self.node_docs:
                ET.SubElement(el, "bpmn:documentation").text = self.node_docs[key]
            shape = ET.SubElement(plane, "bpmndi:BPMNShape", id=f"Shape_{key}", bpmnElement=key)
            ET.SubElement(shape, "dc:Bounds", dict(zip(("x", "y", "width", "height"), map(str, boxes[key]))))
        for i, ((source, target), points) in enumerate(zip(self.flows, edges), 1):
            key = f"Flow_{i}"
            condition = self.conditions.get((source,target))
            attrs = {"name": condition} if condition else {}
            flow = ET.SubElement(process, "bpmn:sequenceFlow", id=key, sourceRef=source, targetRef=target, **attrs)
            if condition:
                ET.SubElement(flow, "bpmn:documentation").text = condition
            edge = ET.SubElement(plane, "bpmndi:BPMNEdge", id=f"Edge_{i}", bpmnElement=key)
            for x, y in points:
                ET.SubElement(edge, "di:waypoint", x=str(x), y=str(y))
        ET.indent(definitions)
        return ET.tostring(definitions, encoding="utf-8", xml_declaration=True)

    def svg(self, lines, boxes, edges, width, height):
        parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
                 f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
                 f'<title id="title">BPMN de macroatividades</title><desc id="desc">{escape(self.note)}</desc>',
                 '<style>svg{background:#f3f7fa;color:#1c3551}'
                 '.node{fill:#fff;stroke:#426480;stroke-width:1.5}'
                 'text{fill:currentColor;font:600 15px system-ui,sans-serif}'
                 '.line{fill:none;stroke:currentColor;stroke-width:1.5}'
                 '@media(prefers-color-scheme:dark){svg{background:#162538;color:#ecf5fd}'
                 '.node{fill:#213750;stroke:#a5c4df}}</style>',
                 '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
                 'markerHeight="7" orient="auto"><path fill="currentColor" d="M0 0 10 5 0 10Z"/></marker></defs>']
        for pair, points in zip(self.flows, edges):
            coords = " ".join(f"{x},{y}" for x, y in points)
            parts.append(f'<polyline class="line" points="{coords}" marker-end="url(#arrow)"/>')
            condition = self.conditions.get(pair)
            if condition and len(condition) <= 12:
                x,y=points[0]; a,b=points[1]
                label = condition
                if x == a:
                    parts.append(f'<text x="{x-8}" y="{(y+b)/2}" text-anchor="end" style="font-size:11px">{escape(label)}</text>')
                else:
                    parts.append(f'<text x="{(x+a)/2}" y="{y-8}" text-anchor="middle" style="font-size:11px">{escape(label)}</text>')
        for key, (x, y, w, h) in boxes.items():
            cx, cy = x + w / 2, y + h / 2
            if self.nodes[key].kind == "task":
                parts.append(f'<rect class="node" x="{x}" y="{y}" width="{w}" height="{h}" rx="10"/>')
                for i, line in enumerate(lines[key]):
                    baseline = cy + 5 + (i - (len(lines[key]) - 1) / 2) * 19
                    parts.append(f'<text x="{cx}" y="{baseline}" text-anchor="middle">{escape(line)}</text>')
            elif self.nodes[key].kind in {"startEvent","endEvent"}:
                parts.append(f'<circle class="node" cx="{cx}" cy="{cy}" r="20" style="stroke-width:{3 if self.nodes[key].kind=="endEvent" else 1.5}"/>')
                for i,line in enumerate(lines[key]):
                    parts.append(f'<text x="{cx+27}" y="{cy-7+i*13}" style="font-size:11px">{escape(line)}</text>')
            else:
                diamond = f"{cx},{y} {x+w},{cy} {cx},{y+h} {x},{cy}"
                parts.append(f'<polygon class="node" points="{diamond}"/>'
                             f'<path class="line" d="M{cx-8} {cy}h16 M{cx} {cy-8}v16"/>')
                if self.nodes[key].kind == "exclusiveGateway":
                    parts[-1] = f'<polygon class="node" points="{diamond}"/><path class="line" d="M{cx-7} {cy-7}l14 14 M{cx+7} {cy-7}l-14 14"/>'
                    gateway_lines = wrap(self.nodes[key].name, width=19)
                    for i,line in enumerate(gateway_lines):
                        baseline = cy + 4 + (i-(len(gateway_lines)-1)/2)*14
                        parts.append(f'<text x="{cx-27}" y="{baseline}" text-anchor="end" style="font-size:11px">{escape(line)}</text>')
        return "\n".join((*parts, "</svg>"))
