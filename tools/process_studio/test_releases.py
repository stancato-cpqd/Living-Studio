"""Exercise a synthetic successor exclusively in a temporary directory."""
from tools.process_studio.historical_fixture import historical_root
from pathlib import Path
import json
import shutil
import tempfile
import unittest
from pathlib import PurePosixPath
from types import SimpleNamespace
from unittest.mock import patch

from tools.process_studio.releases import Registry, published, PageAnchors, historical_notice
from tools.journey_player.process_links import resolve_scene_links, sidecar_path

ROOT = Path(__file__).resolve().parents[2]


def fixture(root):
    shutil.copytree(historical_root() / "process-content",root)
    path = root / "releases.json"
    data = json.loads(path.read_text())
    initial = next(x for x in data["versions"] if x["version"]=="0.12")
    v = "27.1.0"
    data["currentVersion"] = v
    data["versions"] = [initial,dict(version=v,previousVersion="0.12",publicationStatus="published",
                                     publishedAt="2027-01-03"),dict(version="27.2.0",publicationStatus="review")]
    path.write_text(json.dumps(data))
    shutil.copytree(root/"0.12",root/v,dirs_exist_ok=True)
    for file in (root/v).glob("*.json"):
        obj = json.loads(file.read_text())
        if file.name == "process.json":
            obj["processo"]["versao_proposta"] = v
            obj["catalogo"]["artefatos"][1]["nome"] = "Iniciativa de teste"
        elif file.name == "presentation.json":
            obj["reviews"] = {}
        elif file.name == "role-map.json":
            obj["processVersion"] = v
        elif file.name == "map.json":
            obj["processo"]["versao"] = v
        elif file.name == "changelog.json":
            obj["summary"] = "Revisão temporária"
        else:
            obj["versao"] = v
        file.write_text(json.dumps(obj,ensure_ascii=False))
    return path


class Releases(unittest.TestCase):
    def test_numeric_order_and_invalid_registry(self):
        data = dict(currentVersion="27.1.2",versioning="calver",versions=[])
        for v in ["27.1.2","27.1.10"]:
            row = dict(version=v,publicationStatus="published",publishedAt="2027-01-01")
            if data["versions"]:
                row["previousVersion"] = "27.1.2"
            data["versions"].append(row)
        self.assertEqual(list(published(data)),["27.1.10","27.1.2"])
        for bad in ["27.13.0","27.01.1","27.1.2"]:
            with self.assertRaises(ValueError):
                published(dict(data,versions=[*data["versions"],dict(row,version=bad)]))
        row["previousVersion"] = row["version"]
        with self.assertRaises(ValueError):
            published(data)

    def test_history_parses_only_current_destination_anchors(self):
        root = PurePosixPath("processes/example")
        old_page = root / "old" / "index.html"
        current_page = root / "current" / "index.html"
        old_missing = old_page.with_name("removed.html")
        old_html = '<div class="shell"><p id="old-anchor">Old</p></div>'
        current_html = '<div class="shell"><p id="new-anchor">New</p></div>'

        def reader(page, bundle):
            return SimpleNamespace(
                index=page, document_index=page, activity_index={}, section_pages={},
                process={"versao_proposta": page.parent.name},
                is_classic=lambda _: False,
                render_bundle=lambda **_: (page, bundle, ()),
            )

        reg = Registry.__new__(Registry)
        reg.current = "current"
        reg.states = {"old": "historical", "current": "current"}
        old = reader(old_page, {old_page: old_html, old_missing: old_html})
        current = reader(current_page, {current_page: current_html})
        reg.readers = {"old": old, "current": current}
        all_anchors = {path: PageAnchors(html).ids for path, html in
                       [(old_page, old_html), (old_missing, old_html), (current_page, current_html)]}
        expected = {path: historical_notice(reg, old, path, all_anchors) + old_html
                    for path in (old_page, old_missing)}
        with patch("tools.process_studio.releases.PageAnchors", wraps=PageAnchors) as parser:
            files, _ = reg.render()
        parser.assert_called_once_with(current_html)
        self.assertEqual(files[current_page], current_html)
        for path, html in expected.items():
            self.assertEqual(files[path], html)

    def test_versioned_history_and_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = fixture(Path(tmp)/"content")
            reg = Registry(path)
            self.assertEqual(set(reg.readers),{"27.1.0","0.12"})
            from pathlib import PurePosixPath
            for p in [ROOT/"archive/journey-regression/desenvolver-software.journey.json",
                      ROOT/"archive/journey-regression/jatai-autosservico-cap01-piloto/journey.json"]:
                scenario = json.loads(p.read_text())["scenario"]
                resolve_scene_links(sidecar_path(p),scenario,reg,PurePosixPath("journeys",scenario["id"]+".html"))
            self.assertEqual(list(reg.linked.values()),["0.12"]*2)
            self.assertFalse(reg.readers["27.1.0"].journey_activities)
            files,_ = reg.render()
            old = reg.readers["0.12"]
            current = reg.readers["27.1.0"]
            self.assertNotIn("data-release-notice", files[current.index])
            for route in (old.index, *old.artifact_pages.values(), *old.role_pages.values(),
                          *old.section_pages.values()):
                self.assertIn("data-release-notice", files[route])
                self.assertIn('data-release-state="Histórica"', files[route])
            route = next(iter(old.artifact_pages.values()))
            self.assertIn(f'data-release-target="../../27.1.0/artefatos/{route.name}"', files[route])
            anchors = {current.index: PageAnchors(files[current.index]).ids}
            absent = historical_notice(reg, old, route, anchors)
            self.assertIn('data-release-target="../../27.1.0/indice.html"', absent)
            self.assertIn('data-release-fragments="{}"', absent)
            history = files[reg.index.with_name("historico.html")]
            for expected in ("Revisão temporária","Iniciativa de teste","Revisar ART-002","0.12/indice.html"):
                self.assertIn(expected,history)
            self.assertNotIn("27.2.0",history)
            self.assertNotIn("Iniciativa de teste",files[reg.readers["0.12"].search.with_name("indice-busca.json")])
            data = json.loads(path.read_text())
            data["currentVersion"] = "0.12"
            path.write_text(json.dumps(data))
            registry = Registry(path)
            self.assertEqual(registry.index, reg.readers["0.12"].index)
            files, _ = registry.render()
            newer = registry.readers["27.1.0"]
            self.assertIn('href="../27.1.0/index.html"', files[registry.index])
            self.assertIn('data-release-state="Publicada"', files[registry.index])
            self.assertIn('data-release-state="Publicada"', files[newer.index])
            self.assertIn("Versão publicada", files[newer.index])
            self.assertNotIn("data-release-notice", files[newer.index])

