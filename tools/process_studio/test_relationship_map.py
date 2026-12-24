import json
from pathlib import Path
import tempfile
import unittest

from tools.process_studio.relationship_map import PAGE, project, write_preview
from tools.process_studio.releases import Registry


ROOT = Path(__file__).resolve().parents[2]


class RelationshipMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry(ROOT / "process-content" / "releases.json")

    def test_revisions_include_every_entity_and_close_every_edge(self):
        for version, reader in self.registry.readers.items():
            with self.subTest(version=version):
                model = project(reader)
                nodes = {row["key"]: row for row in model["nodes"]}
                self.assertEqual(len(nodes), len(reader.macros) + len(reader.activities) +
                                 len(reader.roles) + len(reader.artifacts) + len(reader.enablers))
                self.assertEqual(nodes["context:F.1"]["parents"], [])
                self.assertEqual(nodes["context:A.X"]["parents"], ["A", "P"])
                self.assertNotIn("macro:A.X", nodes)
                self.assertEqual(len(model["edges"]), len({edge["key"] for edge in model["edges"]}))
                for edge in model["edges"]:
                    self.assertIn(edge["start"], nodes)
                    self.assertIn(edge["end"], nodes)
                    self.assertTrue(edge["records"])
                    self.assertTrue(all(record["source"] for record in edge["records"]))
                self.assertEqual(model, project(reader))

    def test_enablers_link_to_their_documented_contexts(self):
        for version, reader in self.registry.readers.items():
            with self.subTest(version=version):
                model = project(reader)
                enablers = {node["id"]: node for node in model["nodes"] if node["kind"] == "enabler"}
                self.assertEqual(enablers.keys(), reader.enablers.keys())
                for key, node in enablers.items():
                    self.assertEqual(node["url"], f"habilitadores/{key}.html")
                    self.assertEqual(node["fields"]["Propósito"], reader.enablers[key]["proposito"])
                expected = {(f"enabler:{key}", f"{'macro' if target in reader.macros else 'activity'}:{target}"): entry
                            for target, entries in reader.enabler_guidance.items() for key, entry in entries.items()}
                edges = {(edge["start"], edge["end"]): edge for edge in model["edges"]
                         if edge["kind"] == "enabler-guidance"}
                self.assertEqual(edges.keys(), expected.keys())
                for endpoints, entry in expected.items():
                    edge = edges[endpoints]
                    self.assertFalse(edge["directed"])
                    record, = edge["records"]
                    self.assertEqual(record["fields"]["Orientação"], entry["texto"])
                    self.assertEqual(record["fields"].get("Blocos de origem"), entry.get("blocos"))
                    self.assertTrue(record["source"].startswith("process.json" if entry.get("blocos") else "enablers.json"))

    def test_preserves_operation_context_and_directed_input(self):
        reader = self.registry.readers[self.registry.current]
        model = project(reader)
        edges = {(edge["kind"], edge["start"], edge["end"]): edge for edge in model["edges"]}
        input_edge = edges["flow", "artifact:ART-001", "activity:D.1"]
        self.assertTrue(input_edge["directed"])
        self.assertEqual(input_edge["records"][0]["fields"]["Fluxo"], "Entrada")
        operation = edges["operation", "activity:D.1", "artifact:ART-001"]
        fields = operation["records"][0]["fields"]
        self.assertTrue(fields["Condicional"])
        self.assertTrue(fields["Condição"])
        self.assertTrue(fields["Contexto"])
        self.assertTrue(fields["Papéis"])
        assignment = edges["assignment", "role:RS", "activity:D.1"]
        self.assertTrue(any(record["fields"].get("Responsabilidade") == "executa"
                            and record["fields"].get("Artefato") == "ART-001"
                            for record in assignment["records"]))
        self.assertTrue(any(record["source"] == "raci.accountable[D.1]" for record in assignment["records"]))

    def test_preview_only_creates_its_own_routes(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            for reader in self.registry.readers.values():
                index = output / reader.index
                index.parent.mkdir(parents=True)
                index.write_text("Página existente", encoding="utf-8")
            write_preview(output, self.registry)
            for version, reader in self.registry.readers.items():
                with self.subTest(version=version):
                    self.assertEqual((output / reader.index).read_text(encoding="utf-8"), "Página existente")
                    page = (output / reader.index.with_name(PAGE)).read_text(encoding="utf-8")
                    self.assertIn('content="noindex, nofollow"', page)
                    embedded = page.split('<script id="graph-data" type="application/json">')[1].split("</script>")[0]
                    self.assertEqual(json.loads(embedded), project(reader))


if __name__ == "__main__":
    unittest.main()
