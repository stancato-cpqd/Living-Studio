"""Validate the presentation-only mascot routes and publication."""
from tools.process_studio.historical_fixture import historical_root
import json
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
import unittest

from tools.process_studio.map_mascots import mascot_routes, mascot_markup, mascot_avatar


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.actors = {}

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "a" and "data-map-mascot" in data:
            self.actors[data["data-map-mascot"]] = data


class MascotTests(unittest.TestCase):
    def setUp(self):
        from tools.process_studio.adapter import read_process
        config = read_process(historical_root() / "process-content/0.12/process.json")[0]["experience"]
        root = PurePosixPath("processes/sample/1")
        self.reader = SimpleNamespace(
            index=root / "index.html", files={},
            mascot_profiles=config["mascots"],
            enablers={"jatai": {"nome": "Jataí"}, "ai-assisted": {"nome": "IA-assisted"}},
            enabler_inverse={"jatai": {"B": ["B.1"], "A": []}, "ai-assisted": {"C": ["C.1"]}},
            enabler_guidance={"A": {"jatai": {"texto": "Reusar <componentes>."}}},
            enabler_pages={key: root / "habilitadores" / (key + ".html") for key in ("jatai", "ai-assisted")},
        )
        self.projection = {"world": {"width": 400, "height": 700},
                           "stations": [{"macroatividade_id": key, "label": key, "x": 200,
                                         "y": y, "width": 100} for key, y in (("A", 150), ("B", 350), ("C", 550))]}

    def test_itineraries_are_derived_in_map_order(self):
        routes = {key: points for key, _, points in mascot_routes(self.reader, self.projection)}
        self.assertEqual([p["station"] for p in routes["jatai"]], ["A", "B"])
        self.assertEqual([p["station"] for p in routes["ai-assisted"]], ["C"])
        self.assertIn("Reusar <componentes>.", routes["jatai"][0]["label"])
        self.reader.enabler_inverse["jatai"].pop("A")
        self.assertEqual([p["station"] for p in mascot_routes(self.reader, self.projection)[0][2]], ["B"])
        for point in routes["jatai"] + routes["ai-assisted"]:
            self.assertTrue(0 < point["x"] < 100 and 0 < point["y"] < 100)

    def test_uses_existing_cards_and_trusted_character_assets(self):
        controls, markup = mascot_markup(self.reader, self.projection)
        parser = Links()
        parser.feed(markup)
        self.assertEqual(set(parser.actors), {"jatai", "ai-assisted"})
        self.assertIn("data-mascots-toggle", controls)
        self.assertIn("data-mascots-pause", controls)
        self.assertIn('aria-pressed="false" aria-label="Mostrar personagens"', controls)
        self.assertIn('aria-pressed="false" disabled aria-label="Pausar personagens"', controls)
        self.assertIn("data-map-mascots hidden>", markup)
        self.assertIn("entity-mascot-avatar", mascot_avatar(self.reader, "jatai"))
        self.assertIn("entity-mascot-avatar", mascot_avatar(self.reader, "ai-assisted"))
        self.assertEqual(mascot_avatar(self.reader, "unknown"), "")
        self.assertIn("Reusar &lt;componentes&gt;.", markup)
        for key, link in parser.actors.items():
            self.assertEqual(link["href"], f"habilitadores/{key}.html")
            self.assertTrue(json.loads(link["data-mascot-route"]))
            for state in ("body", "travel", "attention"):
                route = self.reader.index.parent / link[f"data-mascot-{state}"]
                self.assertIn(route, self.reader.files)
                self.assertTrue(self.reader.files[route].startswith(b"RIFF"))
        self.assertTrue(parser.actors["jatai"]["data-mascot-travel"].endswith("flight-side.webp"))
        self.assertTrue(parser.actors["jatai"]["data-mascot-attention"].endswith("front.webp"))

    def test_versions_without_applicable_enablers_have_no_overlay(self):
        self.reader.enabler_inverse = {}
        self.assertEqual(mascot_markup(self.reader, self.projection), ("", ""))
        self.assertFalse(self.reader.files)
