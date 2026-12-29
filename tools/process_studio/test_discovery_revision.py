"""Validate the Discovery candidate independently of public version selection."""
import json
import unittest
from pathlib import Path

from tools.process_studio.adapter import read_process
from tools.process_studio.reader import ProcessReader
from tools.process_studio.classic import activity_html
from tools.process_studio.releases import published, PageAnchors
from tools.process_studio.relevance import validate_relevance
from tools.process_studio.operation_flows import apply_operation_flows
from tools.process_studio.flow_management import attach_flow_management

ROOT = Path(__file__).resolve().parents[2] / "process-content"
VERSION = "26.12.23"
PREVIOUS = "26.12.22"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


class DiscoveryRevisionTests(unittest.TestCase):
    def test_candidate_and_history(self):
        release = load(ROOT / "releases.json")
        entry = next(row for row in release["versions"] if row["version"] == VERSION)
        self.assertEqual(entry["previousVersion"], PREVIOUS)
        if entry["publicationStatus"] != "published":
            self.assertNotIn(VERSION, published(release))
            self.assertNotEqual(release["currentVersion"], VERSION)
        before = load(ROOT / PREVIOUS / "process.json")
        after = load(ROOT / VERSION / "process.json")
        self.assertEqual(before["catalogo"]["macroatividades"][1:],
                         after["catalogo"]["macroatividades"][1:])
        self.assertEqual(before["catalogo"]["grafo_execucao"],
                         after["catalogo"]["grafo_execucao"])
        self.assertEqual(load(ROOT / PREVIOUS / "enablers.json")["ganhos"],
                         load(ROOT / VERSION / "enablers.json")["ganhos"])

    def test_discovery_criteria_resolve_and_render(self):
        model, _ = read_process(ROOT / VERSION / "process.json")
        reader = ProcessReader(model, ROOT / VERSION / "map.json")
        reader.relevance = validate_relevance(reader, load(ROOT / "relevance" / f"{VERSION}.json"))
        reader.operation_flows = apply_operation_flows(
            reader, load(ROOT / "operation-flows" / f"{VERSION}.json"))
        attach_flow_management(reader, ROOT / "flow-management" / f"{VERSION}.json")
        macro = reader.macro_index["D"]
        self.assertEqual([row["atividade_id"] for row in macro["subatividades"]],
                         ["D.1", "D.2", "D.3", "D.4"])
        route = reader.section_pages[macro["secao_id"]]
        for record in macro["subatividades"]:
            aid = record["atividade_id"]
            self.assertEqual(reader.accountable[aid], "RS")
            criteria = record["criterios_conclusao"]
            self.assertTrue(criteria)
            self.assertEqual(len(criteria), len({row["id"] for row in criteria}))
            html = activity_html(reader, route, record)
            anchors = PageAnchors(html).ids
            for row in criteria:
                self.assertIn(row["bloco_id"], record["conteudo_bloco_ids"])
                self.assertIn(row["bloco_id"], anchors)
                if "destino_atividade_id" in row:
                    self.assertIn(row["destino_atividade_id"], reader.activities)
        d3 = macro["subatividades"][2]["criterios_conclusao"]
        self.assertTrue(any(c.get("destino_atividade_id") == "D.1" for c in d3))
        d4 = macro["subatividades"][3]["criterios_conclusao"]
        self.assertEqual({c["desfecho"] for c in d4}, {"prosseguir", "revisar", "adiar", "descartar"})
