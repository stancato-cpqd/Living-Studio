"""Data-only publication preserves the reader's exact revision and assets."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.process_studio.catalog import ProcessCatalog
from tools.process_studio.runtime_data import write_runtime_data
from tools.process_studio.test_catalog import family, write


class RuntimeDataTests(unittest.TestCase):
    def test_create_candidate_data_only_and_rejection(self):
        from zipfile import ZipFile, ZIP_DEFLATED
        from tools.process_studio.runtime_create import add_candidate
        fixture = Path(__file__).with_name("fixtures") / "runtime-create/candidate.zip"
        with TemporaryDirectory() as temp:
            root = Path(temp)
            family(root / "original", "eventos", "Eventos")
            site = root / "site"
            write_runtime_data(site, ProcessCatalog(root / "original/releases.json"),
                               relationship_maps=True, illustrated_maps=True, classic_pages=True)
            frontend = {}
            for name in ("explore-2d.html", "explore-3d.html", "explore-classic.html", "runtime.mjs"):
                (site / name).write_text(name)
                frontend[name] = (site / name).read_bytes()
            catalog = site / "process-data/catalog.json"
            prior = json.loads(catalog.read_bytes())
            result = add_candidate(fixture, site)
            self.assertEqual(result["name"], "Atendimento de manutenção predial")
            self.assertEqual(json.loads(catalog.read_bytes())["processes"], prior["processes"] + [result])
            row = result["versions"][0]
            for view in ("relationshipMap", "illustratedMap", "classic"):
                self.assertTrue((site / "process-data" / row[view]["url"]).is_file())
            package = json.loads((site / "process-data" / row["url"]).read_bytes())
            self.assertEqual(len(package["catalog"]["macroatividades"]), 2)
            self.assertEqual(len(package["catalog"]["artefatos"]), 1)
            self.assertEqual(len(package["raci"]["accountable"]), 3)
            self.assertEqual({p.name: p.read_bytes() for p in site.iterdir() if p.is_file()}, frontend)
            self.assertFalse((site / "explore").exists())
            saved = catalog.read_bytes()
            with self.assertRaisesRegex(ValueError, "já presente"):
                add_candidate(fixture, site)
            tampered = root / "tampered.zip"
            with ZipFile(fixture) as src, ZipFile(tampered, "w", ZIP_DEFLATED) as dst:
                for item in src.infolist():
                    content = src.read(item)
                    if item.filename == "authoring-model.json":
                        content += b" "
                    dst.writestr(item.filename, content)
            with self.assertRaisesRegex(ValueError, "Hash divergente"):
                add_candidate(tampered, site)
            self.assertEqual(catalog.read_bytes(), saved)

    def test_explore_only_uses_generic_shells_and_data(self):
        from tools.process_studio.runtime_data import write_explore_site
        with TemporaryDirectory() as temp:
            root = Path(temp)
            family(root / "original", "eventos", "Eventos")
            site = root / "site"
            manifest = write_explore_site(site, ProcessCatalog(root / "original/releases.json"))
            self.assertEqual({p.relative_to(site).as_posix() for p in site.rglob("*.html")},
                             {"index.html", "explore-2d.html", "explore-3d.html", "explore-classic.html"})
            self.assertTrue((site / "runtime-process.mjs").is_file())
            self.assertTrue((site / "processes/static/relationship-map/runtime-map.js").is_file())
            self.assertEqual(manifest, json.loads((site / "process-data/catalog.json").read_bytes()))
            self.assertFalse((site / "processes/eventos").exists())
            with self.assertRaises(FileExistsError):
                write_explore_site(site, ProcessCatalog(root / "original/releases.json"))

    def test_multiprocess_deterministic_and_isolated(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            family(root / "a", "emprestimos", "Empréstimos")
            family(root / "b", "eventos", "Eventos")
            write(root / "catalog.json", {"schemaVersion": 1, "processes": [
                {"processId": "emprestimos", "registry": "a/releases.json"},
                {"processId": "eventos", "registry": "b/releases.json"},
            ]})
            catalog = ProcessCatalog(root / "catalog.json")
            first = write_runtime_data(root / "first", catalog, relationship_maps=True, illustrated_maps=True, classic_pages=True)
            second = write_runtime_data(root / "second", catalog, relationship_maps=True, illustrated_maps=True, classic_pages=True)
            self.assertEqual(first, second)
            for entry in first["processes"]:
                self.assertEqual(entry["currentVersion"], "26.12.1")
                self.assertEqual({r["version"] for r in entry["versions"]}, {"26.12.0", "26.12.1"})
                for row in entry["versions"]:
                    reader = catalog.lookup({"processId": entry["processId"], "processVersion": row["version"]})
                    path = root / "first/process-data" / row["url"]
                    raw = path.read_bytes()
                    self.assertEqual(raw, (root / "second/process-data" / row["url"]).read_bytes())
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), row["sha256"])
                    self.assertEqual(len(raw), row["bytes"])
                    package = json.loads(raw)
                    self.assertEqual(package["processId"], entry["processId"])
                    self.assertEqual(package["processVersion"], row["version"])
                    self.assertEqual(package["catalog"], reader.catalog)
                    self.assertEqual(package["structure"], reader.structure)
                    self.assertFalse(package["enablers"]["catalog"])
                    self.assertIsNone(package["flowManagement"])
                    self.assertNotIn("conteudo_base64", raw.decode())
                    from tools.process_studio.relationship_projection import project
                    resource = row["relationshipMap"]
                    graph_bytes = (root / "first/process-data" / resource["url"]).read_bytes()
                    self.assertEqual(hashlib.sha256(graph_bytes).hexdigest(), resource["sha256"])
                    self.assertEqual(graph_bytes, (root / "second/process-data" / resource["url"]).read_bytes())
                    self.assertEqual(json.loads(graph_bytes), project(reader))
                    view = row["illustratedMap"]
                    raw_view = (root / "first/process-data" / view["url"]).read_bytes()
                    self.assertEqual(hashlib.sha256(raw_view).hexdigest(), view["sha256"])
                    self.assertEqual(raw_view, (root / "second/process-data" / view["url"]).read_bytes())
                    projection = json.loads(raw_view)
                    self.assertEqual(projection["processId"], entry["processId"])
                    self.assertEqual(projection["processVersion"], row["version"])
                    self.assertIn("playbook-home", projection["body"])
                    self.assertIn("data-map-select", projection["body"])
                    search = projection["search"]
                    raw_search = (root / "first/process-data" / search["url"]).read_bytes()
                    self.assertEqual(hashlib.sha256(raw_search).hexdigest(), search["sha256"])
                    self.assertEqual(json.loads(raw_search), reader.search_rows())
                    fragments = list((root / "first/process-data/illustrated-fragments" /
                                      entry["processId"] / row["version"]).glob("*.json"))
                    classic = row["classic"]
                    raw_classic = (root / "first/process-data" / classic["url"]).read_bytes()
                    self.assertEqual(hashlib.sha256(raw_classic).hexdigest(), classic["sha256"])
                    index = json.loads(raw_classic)
                    self.assertEqual(index["processId"], entry["processId"])
                    self.assertEqual(index["processVersion"], row["version"])
                    self.assertIn(index["index"], index["pages"])
                    for route, desc in index["pages"].items():
                        raw_page = (root / "first/process-data" / desc["url"]).read_bytes()
                        self.assertEqual(hashlib.sha256(raw_page).hexdigest(), desc["sha256"])
                        page = json.loads(raw_page)
                        self.assertEqual(page["page"], route)
                        self.assertEqual(page["processVersion"], row["version"])
                        self.assertIn('data-process-root', page["body"])
                    self.assertTrue(fragments)
                    for fragment in fragments:
                        self.assertEqual(hashlib.sha256(fragment.read_bytes()).hexdigest(), fragment.stem)
            self.assertFalse((root / "first/index.html").exists())
            with self.assertRaises(FileExistsError):
                write_runtime_data(root / "first", catalog)

    def test_published_software_integrity_and_extensions(self):
        registry = Path(__file__).resolve().parents[2] / "process-content/releases.json"
        catalog = ProcessCatalog(registry)
        with TemporaryDirectory() as temp:
            root = Path(temp)
            manifest = write_runtime_data(root, catalog, relationship_maps=True)
            for family_row in manifest["processes"]:
                for row in family_row["versions"]:
                    reader = catalog.lookup({"processId": family_row["processId"], "processVersion": row["version"]})
                    package = json.loads((root / "process-data" / row["url"]).read_bytes())
                    self.assertEqual(package["raci"]["accountable"], reader.accountable)
                    self.assertEqual(package["enablers"]["gains"], reader.enabler_gains)
                    self.assertEqual(package["enablers"]["processGuidance"], reader.enabler_process_guidance)
                    self.assertEqual(package["presentation"]["relevance"], reader.relevance)
                    from tools.process_studio.relationship_projection import project
                    resource = row["relationshipMap"]
                    graph_bytes = (root / "process-data" / resource["url"]).read_bytes()
                    self.assertEqual(len(graph_bytes), resource["bytes"])
                    self.assertEqual(hashlib.sha256(graph_bytes).hexdigest(), resource["sha256"])
                    graph = json.loads(graph_bytes)
                    expected = project(reader)
                    for node, original in zip(graph["nodes"], expected["nodes"], strict=True):
                        for path in node["visual"].get("portraits", []):
                            picture = root / "process-data" / path
                            self.assertEqual(hashlib.sha256(picture.read_bytes()).hexdigest(), picture.stem)
                        node["visual"] = original["visual"]
                    self.assertEqual(graph, expected)
                    for asset in package["resources"]["assets"].values():
                        self.assertEqual(hashlib.sha256((root / "process-data" / asset["url"]).read_bytes()).hexdigest(),
                                         asset["sha256"])
                    for image in package["resources"]["images"].values():
                        self.assertIn(image["path"], package["resources"]["assets"])
