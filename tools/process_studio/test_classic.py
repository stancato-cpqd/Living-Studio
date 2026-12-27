"""Regression of the isolated classic reader on the actual current and latest revisions."""
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
from posixpath import normpath
from urllib.parse import unquote, urlsplit
import unittest

from tools.process_studio.adapter import read_process
from tools.process_studio.reader import ProcessReader
from tools.process_studio.releases import Registry, historical_notice, PageAnchors

ROOT = Path(__file__).resolve().parents[2]


class Markup(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids = Counter()
        self.links = []
        self.badges = {}
        self.activities = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids[a["id"]] += 1
        if tag == "a" and a.get("href"):
            self.links.append(a)
        if "data-classic-activity" in a:
            self.activities.append(a["data-classic-activity"])
        if "data-enabler-link" in a and "data-badge-context" in a:
            self.badges[a["id"]] = json.loads(a["data-badge-context"])


class ClassicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readers = {}
        for v in ("26.12.16", "26.12.18"):
            model, _ = read_process(ROOT / "process-content" / v / "process.json")
            reader = ProcessReader(model)
            cls.readers[v] = reader, reader.render()

    def test_all_activities_and_source_anchors(self):
        for v, (r, files) in self.readers.items():
            seen = []
            for macro in r.macro_index.values():
                route = r.section_pages[macro["secao_id"]]
                html = files[route]
                parsed = Markup(html)
                seen.extend(parsed.activities)
                for item in macro["subatividades"]:
                    aid = item["atividade_id"]
                    with self.subTest(version=v, activity=aid):
                        for key in [item["heading_bloco_id"], *item["conteudo_bloco_ids"]]:
                            self.assertEqual(parsed.ids[key], 1, key)
                        for rule in r.exceptions_by_activity[aid]:
                            self.assertEqual(parsed.ids[rule["id"]], 1)
                        part = html.split(f'data-classic-activity="{aid}"', 1)[1].split('data-classic-activity=', 1)[0]
                        p = Markup(part)
                        self.assertNotIn(">Mais detalhes</summary>", part)
                        self.assertNotIn("<h5>Orientações</h5>", part)
                        self.assertIn('class="classic-index"', html)
                        self.assertIn(f'data-classic-target="{item["heading_bloco_id"]}"', html)
                        self.assertNotIn('class="record-id"', html.split('class="page-heading">', 1)[1].split('</header>', 1)[0])
                        if r.relevance.get(aid):
                            from tools.process_studio.activity_focus import activity_focus
                            focus = activity_focus(r.activities[aid], r.artifacts, r.roles, r.relevance[aid])
                            if focus["other_inputs"]:
                                self.assertIn("Mais entradas, conforme aplicabilidade", part)
                            if focus["other_results"]:
                                self.assertIn("Mais artefatos resultantes", part)
                        expected = set(r.enabler_guidance.get(aid, {}))
                        self.assertEqual(len(p.badges), len(expected))
                        self.assertNotIn('class="enabler-guidance"', part)
                        for entry in r.enabler_gains.get(aid, {}).values():
                            self.assertTrue(any(x[0]["description"] == entry["texto"] for x in p.badges.values()))
                        for entry in r.enabler_process_guidance.get(aid, {}).values():
                            self.assertEqual(p.ids[entry["bloco"]], 1)
                        # Full operation payloads remain reachable; every artifact is represented once
                        # in its primary or overflow group, not in both.
                        flow = r.activities[aid]["fluxo_artefatos"]
                        for key in dict.fromkeys(x["artefato_id"] for x in flow):
                            self.assertIn(f'href="../artefatos/{key}.html"', part)
            self.assertEqual(len(seen), 32)
            self.assertEqual(set(seen), set(r.activity_index))

    def test_all_classic_links_stay_in_classic(self):
        for v, (r, files) in self.readers.items():
            for page, html in files.items():
                if page.suffix != ".html" or not r.is_classic(page):
                    continue
                parsed = Markup(html)
                exits = []
                for a in parsed.links:
                    url = urlsplit(a["href"])
                    self.assertFalse(url.scheme or url.netloc, (page, a))
                    if not url.path:
                        continue
                    target = PurePosixPath(normpath(str(page.parent / unquote(url.path))))
                    self.assertTrue(target.is_relative_to(r.index.parent), (page, a))
                    if target in (r.index, r.map_page):
                        exits.append(a)
                    self.assertIn(target, files, (page, a))
                self.assertEqual(len(exits), 1, page)
                self.assertIn("studio-map-return", exits[0].get("class", ""), page)
                self.assertIn("classic.js", html)
            self.assertNotIn("classic.js", files[r.index])
            self.assertNotIn("classic.js", files[r.map_page])

    def test_release_switch_and_historical_fallback_remain_classic(self):
        current, current_files = self.readers["26.12.16"]
        newer, newer_files = self.readers["26.12.18"]
        registry = Registry.__new__(Registry)
        registry.current = "26.12.16"
        registry.readers = {"26.12.18": newer, "26.12.16": current}
        registry.states = {"26.12.18": "published", "26.12.16": "processo_vigente"}
        registry.notes = {v: {"summary": v} for v in registry.readers}
        from tools.process_studio.classic import contain_links
        current.registry = newer.registry = registry
        try:
            picker = contain_links(current, current.document_index, registry.menu(current, current.document_index))
            self.assertIn('href="../26.12.18/indice.html"', picker)
            self.assertNotIn('href="../26.12.18/index.html"', picker)
            self.assertIn('href="../26.12.18/index.html"', registry.menu(current, current.index, compact=True))
            route = next(iter(newer.artifact_pages.values()))
            notice = historical_notice(registry, newer, route, {current.document_index: PageAnchors(current_files[current.document_index]).ids})
            self.assertIn('data-release-target="../../26.12.16/indice.html"', notice)
        finally:
            current.registry = newer.registry = None

    def test_registry_classic_links_and_fragments(self):
        registry = Registry(ROOT / "process-content/releases.json")
        files, _ = registry.render()
        parsed = {p: Markup(html) for p, html in files.items()
                  if p.suffix == ".html" and isinstance(html, str)}
        map_routes = {p for reader in registry.readers.values() for p in (reader.index, reader.map_page)}
        for reader in registry.readers.values():
            for page, doc in parsed.items():
                if not page.is_relative_to(reader.index.parent) or not reader.is_classic(page):
                    continue
                returns = 0
                for a in doc.links:
                    u = urlsplit(a["href"])
                    target = PurePosixPath(normpath(str(page.parent / unquote(u.path)))) if u.path else page
                    self.assertFalse(u.scheme or u.netloc, (page, a))
                    if target == PurePosixPath("index.html"):
                        self.assertIn("studio-home-link", a.get("class", ""), (page, a))
                        continue
                    self.assertIn(target, files, (page, a))
                    if target in map_routes:
                        self.assertEqual(target, reader.index)
                        self.assertIn("studio-map-return", a.get("class", ""), (page, a))
                        returns += 1
                    if u.fragment and target in parsed:
                        self.assertIn(unquote(u.fragment), parsed[target].ids, (page, a))
                self.assertEqual(returns, 1, page)

    def test_index_and_flow(self):
        for r, files in self.readers.values():
            index = files[r.document_index]
            self.assertNotIn('class="enabler-gallery"', index)
            self.assertNotIn('class="process-bpmn"', index)
            self.assertEqual(index.count("Visualizar documentação completa"), 1)
            self.assertIn('href="visao-geral.html"', index)
            self.assertIn('class="process-bpmn"', files[r.overview])
            self.assertIn("Regras e relações do processo", files[r.overview])
            self.assertIn("Matriz RACI", files[r.raci_page])


if __name__ == "__main__":
    unittest.main()
