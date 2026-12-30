"""Regression of the separated process orientations and concrete Jataí gains."""
from tools.process_studio.historical_fixture import historical_root
import copy
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import unittest

from tools.process_studio.adapter import adapt, read_process
from tools.process_studio.enablers import detail_html, index_enablers
from tools.process_studio.playbook import phase_detail
from tools.process_studio.reader import ProcessReader

ROOT = Path(__file__).resolve().parents[2]
SOURCE = historical_root() / "process-content/26.12.18/process.json"
PREVIOUS = historical_root() / "process-content/26.12.17/process.json"
ORIENTATIONS = {
    "D.2", "D.3", "D.4", "A.2", "A.3", "A.4", "P.1", "P.2", "P.3", "P.4",
    "S.2", "S.5", "I.1", "I.4", "V.5",
}
GAINS = {
    "D.2", "D.3", "A.2", "A.3", "A.4", "P.1", "P.2", "P.3", "P.4",
    "S.1", "S.2", "S.3", "S.4", "S.5", "I.1", "I.4", "V.3", "V.5",
}


class TextContent(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.parts = []
        self.badges = {}
        self.feed(markup)

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "a" and "data-enabler-link" in data:
            self.badges.setdefault(data["data-enabler-link"], []).append(data)

    def text(self):
        return " ".join("".join(self.parts).split())


class JataiRevisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model, cls.report = read_process(SOURCE)
        cls.profile = json.loads(SOURCE.with_name("enablers.json").read_text(encoding="utf8"))
        cls.reader = ProcessReader(cls.model)

    def test_matrix_and_independence(self):
        e = self.model["habilitadores"]
        all_activities = set(self.reader.activity_index)
        self.assertEqual(len(all_activities), 32)
        self.assertEqual(set(e["ganhos"]), GAINS)
        self.assertEqual(set(e["orientacoes_processo"]), ORIENTATIONS)
        self.assertEqual({a for ids in e["inverso"]["jatai"].values() for a in ids}, GAINS)
        self.assertEqual(set(e["inverso"]["jatai"]), {"D", "A", "P", "S", "I", "V"})
        self.assertEqual(len(e["blocos_ia"]), 32)
        self.assertNotIn("jatai", e["orientacoes"]["D.4"])
        self.assertNotIn("S.3", e["orientacoes_processo"])
        self.assertFalse(any(a.startswith("R.") for a in GAINS | ORIENTATIONS))
        self.assertEqual(len(all_activities - (GAINS | ORIENTATIONS)), 13)
        for activity, refs in e["orientacoes_processo"].items():
            entry = refs["jatai"]
            self.assertEqual(self.reader.blocks[entry["bloco"]]["texto"], "Jataí: " + entry["texto"])

    def test_published_history_preserves_legacy_guidance(self):
        previous = json.loads(PREVIOUS.read_text(encoding="utf8"))
        profile = json.loads(PREVIOUS.with_name("enablers.json").read_text(encoding="utf8"))
        model, _ = adapt(previous)
        e = index_enablers(model, profile)
        self.assertFalse(e["ganhos"])
        self.assertFalse(e["orientacoes_processo"])
        self.assertIn("D.4", e["inverso"]["jatai"]["D"])
        self.assertEqual(len(e["blocos_ia"]), 32)
        self.assertEqual(previous["catalogo"]["macroatividades"], self.model["catalogo"]["macroatividades"])

    def test_invalid_reference_or_duplicate_guidance_rejected(self):
        for mutate in (
            lambda p: p["ganhos"].update({"D.99": {"jatai": "Ganho"}}),
            lambda p: p["ganhos"]["D.2"].update(jatai=" "),
            lambda p: p["ganhos"]["D.2"].update(unknown="Inválido"),
            lambda p: p["orientacoes"].update({"D": {"jatai": "Orientação antiga"}}),
            lambda p: p["orientacoes_processo"]["D.2"].update(jatai=p["orientacoes_processo"]["D.3"]["jatai"]),
            lambda p: p["orientacoes_processo"]["D.2"].update(jatai="SEC-02-B0025"),
        ):
            with self.subTest(mutate=mutate):
                profile = copy.deepcopy(self.profile)
                mutate(profile)
                with self.assertRaises(ValueError):
                    index_enablers(self.model, profile)

    def test_activity_and_enabler_detail_use_one_source(self):
        e, r = self.model["habilitadores"], self.reader
        for position, (macro, record) in enumerate(r.macro_index.items(), start=1):
            phase = phase_detail(r, macro, position, len(r.macro_index))
            for item in record["subatividades"]:
                aid = item["atividade_id"]
                fragment = phase.split(f'data-search-activity="{aid}"', 1)[1].split('</details></li>', 1)[0]
                with self.subTest(activity=aid):
                    parsed = TextContent(fragment)
                    self.assertNotIn('class="enabler-context-details"', fragment)
                    self.assertNotIn('class="enabler-guidance"', fragment)
                    self.assertEqual(fragment.count('class="enabler-group"'), 1)
                    self.assertEqual(set(parsed.badges), {"ai-assisted", "jatai"} if aid in GAINS else {"ai-assisted"})
                    ai, = parsed.badges["ai-assisted"]
                    self.assertEqual(json.loads(ai["data-badge-context"])[0]["description"],
                                     e["orientacoes"][aid]["ai-assisted"]["texto"])
                    self.assertTrue(ai["id"].endswith(e["orientacoes"][aid]["ai-assisted"]["blocos"][0]))
                    self.assertEqual('data-enabler-link="jatai"' in fragment, aid in GAINS)
                    if aid in ORIENTATIONS:
                        entry = e["orientacoes_processo"][aid]["jatai"]
                        self.assertEqual(parsed.text().count(entry["texto"]), 1)
                        self.assertRegex(fragment, r'<li><p id="[^"]+' + entry["bloco"] + r'">.*?</p></li>')
                    if aid in GAINS:
                        gain = e["ganhos"][aid]["jatai"]["texto"]
                        badge, = parsed.badges["jatai"]
                        self.assertEqual(json.loads(badge["data-badge-context"]),
                                         [{"operation": "Jataí — ganho", "description": gain}])
                        self.assertNotIn(gain, parsed.text(), "Ganho aparece somente no tooltip da atividade")
        for page, map_links in ((r.enabler_pages["jatai"], False), (r.index, True)):
            detail = detail_html(r, page, "jatai", map_links=map_links)
            orientations, gains = detail.split("<h3>Orientações do processo</h3>", 1)[1].split(
                "<h3>Ganhos do habilitador</h3>", 1)
            for aid in ORIENTATIONS:
                value = escape(e["orientacoes_processo"][aid]["jatai"]["texto"])
                self.assertIn(value, orientations)
                self.assertNotIn(value, gains)
            for aid in GAINS:
                value = escape(e["ganhos"][aid]["jatai"]["texto"])
                self.assertIn(value, gains)
                self.assertNotIn(value, orientations)
            self.assertIn("D.4 ·", orientations)
            self.assertNotIn("D.4 ·", gains)
            self.assertNotIn("S.3 ·", orientations)
            self.assertIn("S.3 ·", gains)
            if map_links:
                self.assertIn('data-map-activity="D.4"', orientations)
                self.assertIn('data-map-activity="S.3"', gains)
                self.assertIn("Destacar ganhos no mapa", gains)

    def test_legacy_focused_versions_keep_original_tooltip_without_duplicate_section(self):
        for version in ("26.12.16", "26.12.17"):
            with self.subTest(version=version):
                model, _ = read_process(historical_root() / "process-content" / version / "process.json")
                r = ProcessReader(model)
                phase = phase_detail(r, "P", 3, len(r.macros))
                fragment = phase.split('data-search-activity="P.1"', 1)[1].split('</details></li>', 1)[0]
                parsed = TextContent(fragment)
                badge, = parsed.badges["jatai"]
                self.assertEqual(json.loads(badge["data-badge-context"]), [{
                    "operation": "Jataí", "description": r.enabler_guidance["P.1"]["jatai"]["texto"],
                }])
                self.assertNotIn(r.enabler_guidance["P.1"]["jatai"]["texto"], parsed.text())
                self.assertNotIn("Orientações dos habilitadores", fragment)
                self.assertNotIn('class="enabler-context-details"', fragment)
                ai, = parsed.badges["ai-assisted"]
                self.assertTrue(ai["href"].endswith("#method-bmad--P.1"))
                self.assertTrue(any(row["operation"] == "BMAD Method"
                                    for row in json.loads(ai["data-badge-context"])))

    def test_documentation_and_search_include_both(self):
        paths = self.reader.render()
        e, r = self.model["habilitadores"], self.reader
        doc = paths[r.section_pages[r.macro_index["P"]["secao_id"]]]
        md = paths[r.exports.markdown]
        orientation = e["orientacoes_processo"]["P.1"]["jatai"]["texto"]
        gain = e["ganhos"]["P.1"]["jatai"]["texto"]
        self.assertIn(orientation, TextContent(doc).text())
        self.assertIn(gain, doc)
        self.assertIn(orientation, md)
        self.assertIn(gain, md)
        self.assertIn("Jataí — ganho do habilitador", md)
        self.assertTrue(any(row["id"] == "jatai" and row["tipo"] == "Habilitador" for row in r.search_rows()))


if __name__ == "__main__":
    unittest.main()
