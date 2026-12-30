from tools.process_studio.historical_fixture import historical_root
import json
from pathlib import Path
import tempfile
import shutil
import unittest
from zipfile import ZipFile

from tools.process_studio.relationship_map import PAGE, project, write_preview
from tools.process_studio.catalog import ProcessCatalog
from tools.process_studio.authoring import simulated_registry, validate_manifest, write
from tools.process_studio.relationship_graph import RelationshipGraph
from tools.process_studio.process_map import relationship_map_link
from tools.build_journey_site import build


ROOT = Path(__file__).resolve().parents[2]


class RelationshipMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = ProcessCatalog(historical_root() / "process-content" / "releases.json")
        cls.registry, = cls.catalog.registries.values()

    def test_revisions_include_every_entity_and_close_every_edge(self):
        for version, reader in self.registry.readers.items():
            with self.subTest(version=version):
                model = project(reader)
                self.assertEqual((model["processId"], model["processVersion"]), (reader.process["id"], version))
                nodes = {row["key"]: row for row in model["nodes"]}
                base = {key for key, node in nodes.items() if node["kind"] in
                        ("macro", "activity", "context", "role", "artifact", "enabler")}
                self.assertEqual(len(base), len(reader.macros) + len(reader.activities) +
                                 len(reader.roles) + len(reader.artifacts) + len(reader.enablers))
                self.assertEqual({n["id"] for n in nodes.values() if n["kind"] == "guide"}, set(reader.guides))
                flow = reader.flow_management
                self.assertEqual({n["id"] for n in nodes.values() if n["kind"] in ("ticket", "flow-entity")},
                                 set(flow.entities) if flow else set())
                self.assertEqual({n["id"] for n in nodes.values() if n["kind"] == "flow-state"},
                                 {f"{wf}/{s}" for wf, states in flow.states.items() for s in states} if flow else set())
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

    def test_visuals_reuse_revision_assets_without_mixing_artifacts_and_tickets(self):
        from tools.process_studio.relationship_visuals import SYMBOLS, mascot_assets
        for reader in self.registry.readers.values():
            nodes = project(reader)["nodes"]
            for node in nodes:
                visual = node["visual"]
                self.assertIn(visual["symbol"], SYMBOLS)
                if node["kind"] == "artifact":
                    self.assertTrue(visual["symbol"].startswith("artifact-"))
                    self.assertNotEqual(visual["symbol"], "ticket")
                if node["kind"] == "ticket":
                    self.assertEqual(visual["symbol"], "ticket")
                    self.assertTrue(visual["badge"])
                if node["kind"] == "role":
                    self.assertEqual(len(visual["portraits"]), len(reader.portraits.get(node["id"], [])))
                if node["kind"] == "enabler" and node["id"] in mascot_assets(reader):
                    self.assertTrue(visual["portraits"][0].endswith(".webp"))

    def test_optional_layers_preserve_formal_bindings(self):
        reader = self.registry.readers[self.registry.current]
        flow = reader.flow_management
        model = project(reader)
        nodes = {node["key"]: node for node in model["nodes"]}
        edges = {(e["kind"], e["start"], e["end"]): e for e in model["edges"]}
        self.assertIn("ticket:initiative", nodes)
        self.assertIn("artifact:ART-002", nodes)
        self.assertNotIn("ticket:ART-002", nodes)
        for row in flow.data["references"]:
            kind = "ticket" if flow.is_ticket(row["entityId"]) else "flow-entity"
            category = "jira-representation" if row.get("representation") else "flow-reference"
            self.assertIn((category, f"{kind}:{row['entityId']}", f"{row['targetKind']}:{row['targetId']}"), edges)
        expected = {(f"{'macro' if r['activityId'] in reader.macros else 'activity'}:{r['activityId']}",
                     f"{'ticket' if flow.is_ticket(r['entityId']) else 'flow-entity'}:{r['entityId']}")
                    for r in flow.data["contexts"]}
        self.assertEqual({(e["start"], e["end"]) for e in model["edges"] if e["kind"] == "flow-context"}, expected)
        if "A.5" in reader.activities:
            self.assertIn(("guide-reference", "activity:A.5", "guide:bdd"), edges)
        else:
            self.assertNotIn("activity:A.5", nodes)
            self.assertIn(("guide-reference", "macro:A", "guide:bdd"), edges)
            previous = self.registry.readers["26.12.21"]
            historical = {(e["kind"], e["start"], e["end"]) for e in project(previous)["edges"]}
            self.assertIn(("guide-reference", "activity:A.5", "guide:bdd"), historical)
        self.assertIn(("column-state", "flow-entity:products-fl1-backlog", "flow-state:wf-operational/s0"), edges)
        self.assertIn(("workflow-transition", "flow-entity:wf-operational", "flow-state:wf-operational/cancel"), edges)

    def test_journey_edges_are_scoped_to_the_exact_revision(self):
        from pathlib import PurePosixPath
        from tools.journey_player.process_links import resolve_scene_links, sidecar_path
        catalog = ProcessCatalog(historical_root() / "process-content/releases.json")
        family, = catalog.registries.values()
        source = historical_root() / "journeys/reserva-salas-flsa.journey.json"
        scenario = json.loads(source.read_text())["scenario"]
        data = json.loads(sidecar_path(source).read_text())
        route = PurePosixPath("journeys", scenario["id"] + ".html")
        resolve_scene_links(sidecar_path(source), scenario, catalog, route)
        key = "journey:" + scenario["id"]
        for version, reader in family.readers.items():
            graph = project(reader)
            journey = [n for n in graph["nodes"] if n["kind"] == "journey"]
            if version != data["processVersion"]:
                self.assertFalse(journey)
                continue
            self.assertEqual([n["key"] for n in journey], [key])
            edges = {e["end"] for e in graph["edges"] if e["start"] == key}
            self.assertEqual({e for e in edges if e.startswith("activity:")},
                             {f"activity:{scene['activityId']}" for scene in data["scenes"] if scene["activityId"]})
            self.assertIn("ticket:initiative", edges)
            self.assertIn("flow-entity:wf-operational", edges)
            self.assertIn("artifact:ART-002", edges)

    def test_enablers_link_to_their_documented_contexts(self):
        for version, reader in self.registry.readers.items():
            with self.subTest(version=version):
                model = project(reader)
                enablers = {node["id"]: node for node in model["nodes"] if node["kind"] == "enabler"}
                self.assertEqual(enablers.keys(), reader.enablers.keys())
                for key, node in enablers.items():
                    self.assertEqual(node["url"], f"habilitadores/{key}.html")
                    self.assertEqual(node["fields"]["Propósito"], reader.enablers[key]["proposito"])
                for kind, index, field in (
                    ("enabler-guidance", reader.enabler_guidance, "Orientação"),
                    ("enabler-gain", reader.enabler_gains, "Ganho"),
                    ("enabler-process-guidance", reader.enabler_process_guidance, "Orientação do processo"),
                ):
                    expected = {(f"enabler:{key}",
                                 next(node["key"] for node in model["nodes"]
                                      if node["id"] == target and node["kind"] in ("activity", "macro", "context"))): entry
                                for target, entries in index.items() for key, entry in entries.items()
                                if kind != "enabler-guidance" or key not in reader.enabler_gains.get(target, {})}
                    edges = {(edge["start"], edge["end"]): edge for edge in model["edges"] if edge["kind"] == kind}
                    self.assertEqual(edges.keys(), expected.keys())
                    for endpoints, entry in expected.items():
                        edge = edges[endpoints]
                        self.assertFalse(edge["directed"])
                        record, = edge["records"]
                        self.assertEqual(record["fields"][field], entry["texto"])
                        self.assertEqual(record["fields"].get("Blocos de origem"), entry.get("blocos"))
                        if kind == "enabler-gain":
                            self.assertIn("ganhos[", record["source"])
                        elif kind == "enabler-process-guidance":
                            self.assertIn(entry["bloco"], record["source"])
                        else:
                            self.assertTrue(record["source"].startswith("process.json" if entry.get("blocos") else "enablers.json"))

    def test_preserves_operation_context_and_directed_input(self):
        # The historical Idea entry is intentionally preserved in its exact revision.
        reader = self.registry.readers["26.12.19"]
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
        self.assertFalse(any(record["source"].startswith("raci.") for record in assignment["records"]))
        self.assertTrue(any(record["basis"] == "derived" for record in assignment["records"]))
        revised = self.registry.readers.get("26.12.20")
        if revised:
            graph = project(revised)
            revised_edges = {(edge["kind"], edge["start"], edge["end"]): edge for edge in graph["edges"]}
            self.assertNotIn("artifact:ART-001", {node["key"] for node in graph["nodes"]})
            initiative = revised_edges["flow", "artifact:ART-002", "activity:D.1"]
            self.assertTrue(initiative["directed"])
            self.assertEqual(initiative["records"][0]["fields"]["Fluxo"], "Entrada")
            for artifact in ("ART-004", "ART-049", "ART-051", "ART-007"):
                self.assertIn(("operation", "activity:D.4", f"artifact:{artifact}"), revised_edges)
                for earlier in ("D.1", "D.2", "D.3"):
                    self.assertNotIn(("operation", f"activity:{earlier}", f"artifact:{artifact}"), revised_edges)
        for version, current in self.registry.readers.items():
            graph = project(current)
            actual = {(edge["start"], edge["end"]) for edge in graph["edges"]
                      if edge["kind"] == "accountability"}
            expected = {(f"role:{rid}", next(node["key"] for node in graph["nodes"]
                                             if node["id"] == aid and node["kind"] in ("activity", "context")))
                        for aid, rid in current.accountable.items()}
            self.assertEqual(actual, expected, version)
            by_activity = {edge["end"].split(":", 1)[1]: edge["records"][0]["fields"]
                           for edge in graph["edges"] if edge["kind"] == "accountability"}
            for aid, note in current.raci_notes.items():
                self.assertEqual(by_activity[aid]["Nota de responsabilidade"], note)

    def test_preview_only_creates_its_own_routes(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            for reader in self.registry.readers.values():
                index = output / reader.index
                index.parent.mkdir(parents=True)
                index.write_text("Página existente", encoding="utf-8")
            write_preview(output, self.catalog)
            for version, reader in self.registry.readers.items():
                with self.subTest(version=version):
                    self.assertEqual((output / reader.index).read_text(encoding="utf-8"), "Página existente")
                    page = (output / reader.index.with_name(PAGE)).read_text(encoding="utf-8")
                    self.assertIn('content="noindex, nofollow"', page)
                    embedded = page.split('<script id="graph-data" type="application/json">')[1].split("</script>")[0]
                    self.assertEqual(json.loads(embedded), project(reader))

    def test_independent_family_preview_and_public_build_isolation(self):
        # Use the already-approved authoring fixture, simulated in temporary storage
        # (never promote the source registry). The IDs/architecture differ from CPQD.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            family = root / "oficina"
            shutil.copytree(ROOT / "tools/process_studio/fixtures/process-author/oficina-bicicletas", family)
            write(family / "releases.json", simulated_registry(family, validate_manifest(family)))
            from tools.process_studio.test_catalog import family as make_family
            make_family(root / "events", "eventos", "Eventos")
            catalog_path = root / "catalog.json"
            write(catalog_path, {"schemaVersion": 1, "processes": [
                {"processId": "oficina-bicicletas", "registry": "oficina/releases.json"},
                {"processId": "eventos", "registry": "events/releases.json"},
            ]})
            catalog = ProcessCatalog(catalog_path)
            source = root / "journeys"
            source.mkdir()
            public, preview = root / "public", root / "preview"
            build(source, public, registry=catalog_path, preview_relationship_map=False)
            build(source, preview, registry=catalog_path)
            links = {Path(r.index): relationship_map_link(r.index).encode()
                     for f in catalog.registries.values() for r in f.readers.values()}
            def files(directory):
                return {p.relative_to(directory) for p in directory.rglob("*") if p.is_file()}
            public_files = files(public)
            added = files(preview) - public_files
            self.assertEqual({p for p in added if p.suffix == ".html"},
                             {Path(r.index.with_name(PAGE)) for f in catalog.registries.values() for r in f.readers.values()})
            self.assertFalse(any("relationship-map" in str(p) or p.name == PAGE for p in public_files))
            self.assertTrue(all((preview / p).exists() for p in public_files))
            # Ignore only the new entry link, unique build marker and ZIP timestamps.
            old_version = json.loads((public / "site-version.json").read_text())["version"].encode()
            new_version = json.loads((preview / "site-version.json").read_text())["version"].encode()
            for path in public_files:
                if path.suffix == ".zip":
                    # Two builds can straddle a DOS time tick. Compare every
                    # archive entry, its contents and non-time metadata instead
                    # of treating the generated timestamp as a product change.
                    with ZipFile(public / path) as old, ZipFile(preview / path) as new:
                        self.assertEqual(old.namelist(), new.namelist(), str(path))
                        self.assertEqual(old.comment, new.comment, str(path))
                        for name in old.namelist():
                            a, b = old.getinfo(name), new.getinfo(name)
                            for attr in ("compress_type", "external_attr", "internal_attr",
                                         "flag_bits", "comment", "extra", "CRC", "file_size", "compress_size"):
                                self.assertEqual(getattr(a, attr), getattr(b, attr), f"{path}/{name}: {attr}")
                            self.assertEqual(old.read(name), new.read(name), f"{path}/{name}")
                else:
                    old = (public / path).read_bytes()
                    new = (preview / path).read_bytes()
                    if path in links:
                        self.assertNotIn(b"data-map-3d-link", old)
                        self.assertEqual(new.count(links[path]), 1)
                        self.assertIn(b'href="mapa-3d.html"', links[path])
                        new = new.replace(links[path], b"", 1)
                    self.assertEqual(old.replace(old_version, b"BUILD"),
                                     new.replace(new_version, b"BUILD"), str(path))
            for identity, registry in catalog.registries.items():
                for version, reader in registry.readers.items():
                    page = preview / reader.index.with_name(PAGE)
                    html = page.read_text()
                    graph = project(reader)
                    self.assertEqual(graph["processId"], identity)
                    self.assertEqual(graph["processVersion"], version)
                    self.assertTrue(graph["nodes"])
                    self.assertFalse(any(n["id"] == "D.1" for n in graph["nodes"]))
                    self.assertNotIn("26.12.2/mapa-3d.html", html)
                    for node in graph["nodes"]:
                        self.assertTrue((page.parent / node["url"].split("#")[0]).is_file(), node)
                        for portrait in node["visual"].get("portraits", []):
                            self.assertTrue((page.parent / portrait).is_file(), node)
                        self.assertTrue((preview / "processes/static/relationship-map/symbols" /
                                         (node["visual"]["symbol"] + ".svg")).is_file(), node)
                    for other in registry.readers:
                        if other != version:
                            self.assertIn(f"../{other}/mapa-3d.html", html)

    def test_graph_builder_rejects_orphans_and_deduplicates_records(self):
        graph = RelationshipGraph("local", "1")
        key = graph.node("macro", "M", "Macro", "index.html", {})
        with self.assertRaises(ValueError):
            graph.node("macro", "M", "Outra", "index.html", {})
        with self.assertRaises(ValueError):
            graph.relate("hierarchy", key, "activity:missing", "source")
        child = graph.node("activity", "A", "Atividade", "index.html", {})
        for _ in range(2):
            graph.relate("hierarchy", key, child, "source", directed=True)
        graph.relate("hierarchy", key, child, "other", directed=True, basis="derived")
        edge, = graph.export()["edges"]
        self.assertEqual(len(edge["records"]), 2)


if __name__ == "__main__":
    unittest.main()
