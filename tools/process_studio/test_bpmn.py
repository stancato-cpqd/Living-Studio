"""Protect declared process semantics and the matching diagram geometry."""

import unittest
from xml.etree import ElementTree as ET

from tools.process_studio.bpmn import BPMN, BPMNDI, DI, Diagram


NS = {"model": BPMN, "layout": BPMNDI, "di": DI}


class BpmnTests(unittest.TestCase):
    def setUp(self):
        self.macros = {key: {"nome": name} for key, name in zip("ABCDE", (
            "Preparar", "Criar & testar", "Revisar", "Publicar", "Apoiar",
        ))}

    def test_explicit_parallel_is_exported_with_geometry_and_without_support_edges(self):
        step = [{"macroatividade_id": key} for key in self.macros]
        source = {"fluxo_principal_mapa": {"etapas": [step[0], {
            "tipo": "paralelo", "titulo": "Produção", "etapas": step[1:3],
        }, step[3]], "apoio": ["E"]}}
        diagram = Diagram(source, self.macros)
        xml, svg = diagram.render("Processo & revisão")
        model = ET.fromstring(xml)
        self.assertEqual(model.find("model:process", NS).get("isExecutable"), "false")
        self.assertEqual(len(model.findall(".//model:task", NS)), 5)
        split, join = model.findall(".//model:parallelGateway", NS)
        self.assertEqual(split.get("gatewayDirection"), "Diverging")
        self.assertEqual(join.get("gatewayDirection"), "Converging")
        flows = {(edge.get("sourceRef"), edge.get("targetRef"))
                 for edge in model.findall(".//model:sequenceFlow", NS)}
        self.assertEqual(flows, {
            ("Activity_1", split.get("id")), (split.get("id"), "Activity_2"),
            (split.get("id"), "Activity_3"), ("Activity_2", join.get("id")),
            ("Activity_3", join.get("id")), (join.get("id"), "Activity_4"),
        })
        edges = model.findall(".//layout:BPMNEdge", NS)
        self.assertEqual(len(edges), len(flows))
        self.assertTrue(all(len(edge.findall("di:waypoint", NS)) >= 2 for edge in edges))
        self.assertIn("Criar &amp; testar", svg)
        ET.fromstring(svg)

    def test_no_inferred_sequence_or_gateway_from_unspecified_branch_type(self):
        self.assertFalse(Diagram({}, self.macros).flows)
        diagram = Diagram({"transicoes_macroatividades": [["A", "B"], ["A", "C"], ["D", "E"]]}, self.macros)
        self.assertEqual(diagram.flows, [("Activity_4", "Activity_5")])
        self.assertIn("sem tipo declarado", diagram.note)
