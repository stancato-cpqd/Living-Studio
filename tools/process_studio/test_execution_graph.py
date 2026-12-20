"""Versioned execution semantics, independent of the illustrated map."""
import copy
import json
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from tools.process_studio.execution_graph import (
    groups, layout_execution, projection, validate_execution_graph,
)
from tools.process_studio.releases import Registry
from tools.process_studio.bpmn import BPMN

ROOT = Path(__file__).resolve().parents[2]
VERSION = ROOT / "process-content" / "26.12.13"


class ExecutionGraphTests(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads((VERSION / "process.json").read_text())["catalogo"]
        self.presentation = json.loads((VERSION / "presentation.json").read_text())["projecao_grafo"]
        self.macros = {m["id"]: m for m in self.catalog["macroatividades"]}

    def test_catalog_and_projection(self):
        validate_execution_graph(self.catalog, self.macros)
        groups_by_id, aggregate, used = projection(self.catalog, self.presentation)
        self.assertEqual(groups_by_id["execucao"]["members"], ["I", "V"])
        self.assertEqual(len(aggregate), 2)
        self.assertEqual(used, {"S-I", "S-V", "v-r"})
        self.assertEqual(len(self.catalog["artefatos"]), 48)
        self.assertEqual(sum(len(m["subatividades"]) for m in self.macros.values()), 32)
        self.assertEqual(len(self.catalog["papeis"]), 12)
        self.assertNotIn("REL", {r["id"] for r in self.catalog["papeis"]})
        self.assertEqual(self.macros["S"]["natureza"], "habilitacao")
        self.assertEqual(self.macros["R"]["escopo_execucao"], "versao_software")
        artifacts = {a["id"]: a for a in self.catalog["artefatos"]}
        self.assertIn("investigação", artifacts["ART-002"]["aplicabilidade"])
        self.assertIn("todo o escopo", artifacts["ART-007"]["aplicabilidade"])

    def test_reject_support_sequence_and_unrelated_aggregation(self):
        changed = copy.deepcopy(self.catalog)
        changed["grafo_execucao"]["relacoes"].append(
            {"id": "bad", "origem": "S", "destino": "V", "tipo": "sequencia", "condicao": "sempre"}
        )
        with self.assertRaises(ValueError):
            validate_execution_graph(changed, self.macros)
        changed = copy.deepcopy(self.presentation)
        changed["agregacoes"][0]["relacoes"].append("p-s")
        with self.assertRaises(ValueError):
            projection(self.catalog, changed)

    def test_layout_and_individual_context(self):
        profile = {"stations": [{"macroatividade_id": k} for k in self.macros]}
        layout = layout_execution(profile, self.catalog, self.presentation)
        overview = {(e["from"], e["to"]) for e in layout["edges"]}
        self.assertIn(("S", "execucao"), overview)
        self.assertIn(("execucao", "versao"), overview)
        self.assertNotIn(("S", "I"), overview)
        self.assertNotIn(("V", "R"), overview)
        self.assertTrue({("S", "I"), ("S", "V")} <= {
            (e["from"], e["to"]) for e in layout["context_edges"]})
        self.assertIn(("R", "A"), {(r["origem"],r["destino"]) for r in layout["context_relations"]})
        by_id = {s["macroatividade_id"]:s for s in layout["stations"]}
        axis = layout["world"]["width"] / 2
        self.assertEqual({by_id[k]["x"] for k in ("D","I","V","R")}, {axis})
        self.assertEqual((by_id["A"]["x"] + by_id["P"]["x"]) / 2, axis)
        self.assertGreater(by_id["S"]["x"],by_id["I"]["x"])
        self.assertEqual(overview, {
            ("solucao","entrega"), ("entrega","execucao"), ("I","V"),
            ("S","execucao"), ("execucao","versao"),
        })
        for edge in layout["edges"]:
            if (edge["from"],edge["to"]) in {("solucao","entrega"), ("entrega","execucao"), ("execucao","versao")}:
                self.assertRegex(edge["path"], rf"^M{axis} [0-9.]+ V[0-9.]+$")
        self.assertTrue({("D","A"),("D","P"),("A","I"),("P","I")} <= {
            (r["origem"],r["destino"]) for r in layout["context_relations"]})
        self.assertGreaterEqual(by_id["S"]["x"]-by_id["S"]["width"]/2, next(g["right"] for g in layout["groups"] if g["title"]=="Execução incremental por item")+32)
        for group in layout["groups"]:
            self.assertGreaterEqual(group["x"],0)
            self.assertLessEqual(group["right"],layout["world"]["width"])

    def test_generic_zero_and_multiple_support(self):
        for support in ([], ["capA"], ["capA", "capB"]):
            main = ["a", "b"]
            catalog = {
                "macroatividades":[{"id":k} for k in main+support],
                "fluxo_principal_mapa":{"etapas":[{"id":"g","tipo":"grupo","titulo":"Grupo",
                    "etapas":[{"macroatividade_id":k} for k in main]}],"apoio":support},
                "grafo_execucao":{"relacoes":[{"id":"ab","origem":"a","destino":"b","tipo":"sequencia","condicao":"pronto"}]}
            }
            for k in support:
                catalog["grafo_execucao"]["relacoes"].append(
                    {"id":k,"origem":k,"destino":"b","tipo":"habilitacao","condicao":"lacuna"})
            config={"agregacoes":[{"origem":k,"destino":"g","relacoes":[k],"tipo":"habilitacao"} for k in support]}
            layout=layout_execution({"stations":[{"macroatividade_id":k} for k in main+support]},catalog,config)
            self.assertEqual(len(layout["stations"]),len(main+support))
            self.assertEqual(len(layout["edges"]),1+len(support))
            ys=[s["y"] for s in layout["stations"] if s["macroatividade_id"] in support]
            self.assertEqual(len(set(ys)),len(ys))

    def test_bpmn_has_independent_starts_and_authorized_delivery(self):
        from tools.process_studio.bpmn import Diagram
        xml, _ = Diagram(self.catalog,self.macros).render("Desenvolver Software")
        root=ET.fromstring(xml)
        ns={"b":BPMN}
        self.assertEqual(len(root.findall(".//b:startEvent",ns)),3)
        pairs={(e.get("sourceRef"),e.get("targetRef")) for e in root.findall(".//b:sequenceFlow",ns)}
        self.assertNotIn(("item-end","release-start"),pairs)
        self.assertNotIn(("setup-end","implement"),pairs)
        self.assertIn(("authorized","deliver"),pairs)
        self.assertIn(("fix-candidate","release"),pairs)


if __name__ == "__main__":
    unittest.main()
