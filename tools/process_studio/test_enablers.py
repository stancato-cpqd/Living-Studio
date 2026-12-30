"""Regression of the strategic enabler model, both perspectives and journey annotations."""
from tools.process_studio.historical_fixture import historical_root
import copy
import json
from pathlib import Path, PurePosixPath
import unittest

from tools.process_studio.adapter import read_process
from tools.process_studio.enablers import index_enablers, index_methods
from tools.process_studio.reader import ProcessReader
from tools.process_studio.playbook import phase_detail
from tools.journey_player.process_links import resolve_scene_links
from tools.journey_player.process_validation import validate_formal_links

ROOT = Path(__file__).resolve().parents[2]
SOURCE = historical_root() / "process-content/0.12/process.json"
PILOT = ROOT / "archive/journey-regression/jatai-autosservico-cap01-piloto"


class EnablerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model, cls.report = read_process(SOURCE)
        cls.profile = json.loads(SOURCE.with_name("enablers.json").read_text())

    def test_inverse_is_derived_from_source_and_preserves_every_ai_block(self):
        e = self.model["habilitadores"]
        self.assertEqual(set(e["catalogo"]), {"ai-assisted", "jatai"})
        self.assertEqual(len(e["blocos_ia"]), 32)
        self.assertEqual(set(e["inverso"]["ai-assisted"]), {"D", "A", "P", "S", "I", "V", "R"})
        self.assertEqual(sum(map(len, e["inverso"]["ai-assisted"].values())), 32)
        self.assertEqual(sum(map(len, e["inverso"]["jatai"].values())), 28)
        self.assertNotIn("jatai", e["orientacoes"]["D.1"])
        # Editing a relationship automatically changes the reverse index.
        p = copy.deepcopy(self.profile)
        del p["orientacoes"]["D.2"]
        self.assertNotIn("D.2", index_enablers(self.model, p)["inverso"]["jatai"]["D"])

    def test_invalid_profile_rejected(self):
        for mutate in (
            lambda p: p.update(versao="9"),
            lambda p: p["orientacoes"].update({"D.99": {"jatai": "Orientação"}}),
            lambda p: p["orientacoes"].update({"D.2": {"unknown": "Orientação"}}),
            lambda p: p["orientacoes"].update({"D.2": {"jatai": " "}}),
            lambda p: p["orientacoes"]["D.2"].update({"ai-assisted": "Duplicada"}),
            lambda p: p["habilitadores"].append(p["habilitadores"][0]),
        ):
            p = copy.deepcopy(self.profile)
            mutate(p)
            with self.assertRaises(ValueError):
                index_enablers(self.model, p)

    def test_render_uses_same_content_in_activity_detail_and_document(self):
        reader = ProcessReader(self.model)
        phase = phase_detail(reader, "D", 1, 7)
        first, second = phase.split('data-search-activity="D.1"', 1)[1].split('data-search-activity="D.2"', 1)
        self.assertEqual(first.count('class="enabler-group"'), 1)
        self.assertIn('data-enabler-link="ai-assisted"', first)
        self.assertNotIn('data-enabler-link="jatai"', first)
        second = second.split('data-search-activity="D.3"', 1)[0]
        self.assertEqual(second.count('class="enabler-group"'), 1)
        self.assertLess(second.index('data-enabler-link="ai-assisted"'), second.index('data-enabler-link="jatai"'))
        self.assertLess(second.index('class="artifact-heading"'), second.index('data-enabler-link="jatai"'))
        paths = reader.render()
        jatai = paths[reader.enabler_pages["jatai"]]
        guide = reader.enabler_guidance["D.2"]["jatai"]["texto"]
        self.assertIn(guide, jatai)
        self.assertIn(guide, second)
        self.assertIn(guide, paths[reader.section_pages[reader.macro_index["D"]["secao_id"]]])
        self.assertIn(guide, paths[reader.exports.markdown])
        self.assertIn('data-map-jump="D" data-map-activity="D.2"', paths[reader.index])
        self.assertIn('data-enabler-link="jatai"', paths[reader.glossary])
        self.assertTrue(any(r["tipo"] == "Habilitador" and r["id"] == "jatai" for r in reader.search_rows()))

    def test_bmad_is_optional_nested_and_revision_bound(self):
        for version in ("26.12.15", "26.12.16"):
            with self.subTest(version=version):
                self.assert_bmad_revision(version)

    def assert_bmad_revision(self, version):
        source = historical_root() / f"process-content/{version}/process.json"
        model, report = read_process(source)
        reader = ProcessReader(model)
        self.assertEqual(set(reader.enablers), {"ai-assisted", "jatai"})
        self.assertNotIn("enabler_methods", self.model)
        method = reader.enabler_methods["bmad"]
        self.assertEqual(method["habilitador"], "ai-assisted")
        self.assertEqual(set(method["orientacoes"]) & set(reader.macros), set(reader.macros))
        self.assertIn("sha256_enabler_methods", report)
        phase = phase_detail(reader, "D", 1, 7)
        self.assertIn(method["orientacoes"]["D.4"], phase)
        self.assertIn('#method-bmad--D.4', phase)
        paths = reader.render()
        self.assertIn('id="method-bmad"', paths[reader.enabler_pages["ai-assisted"]])
        detail = paths[reader.enabler_pages["ai-assisted"]]
        for target in method["orientacoes"]:
            self.assertEqual(detail.count(f'id="method-bmad--{target}"'), 1)
        self.assertIn('href="../artefatos/ART-004.html"', detail)
        self.assertIn("Apoio complementar.", detail)
        self.assertIn("Como começar", detail)
        self.assertNotIn('id="method-bmad"', paths[reader.enabler_pages["jatai"]])
        self.assertIn(method["orientacoes"]["D.4"], paths[reader.exports.markdown])
        self.assertIn(method["orientacoes"]["D.4"], paths[reader.section_pages[reader.macro_index["D"]["secao_id"]]])
        self.assertTrue(any(r["id"] == "bmad" and r["href"].endswith("ai-assisted.html#method-bmad")
                            for r in reader.search_rows()))
        profile = json.loads((historical_root() / f"process-content/enabler-methods/{version}.json").read_text())
        for mutate in (
            lambda p: p.update(versao="0.12"),
            lambda p: p["metodos"][0].update(habilitador="unknown"),
            lambda p: p["metodos"][0]["orientacoes"].update({"D.99": "Inválido"}),
            lambda p: p["metodos"][0]["fontes"][0].update(url="javascript:alert(1)"),
            lambda p: p["metodos"][0]["apoio_complementar"].append("D.99"),
            lambda p: p["metodos"][0]["artefatos"].update({"D.4": ["ART-999"]}),
        ):
            invalid = copy.deepcopy(profile)
            mutate(invalid)
            with self.assertRaises(ValueError):
                index_methods(model, invalid)

    def test_story_outline_accepts_optional_enablers_without_breaking_legacy(self):
        from jsonschema import Draft202012Validator
        path = ROOT / "skills/soft-glass-story-director/references/STORY_OUTLINE_SCHEMA.json"
        schema = json.loads(path.read_text())
        validator = Draft202012Validator(schema)
        outline = {
            "format": "soft-glass.story-outline/1", "journeyId": "pilot", "arc": "Piloto",
            "chapters": [{"id": "cap1", "title": "Capítulo", "purpose": "Exemplo", "processStepId": "D"}],
            "events": [], "beats": [{"id": "beat1", "chapterId": "cap1", "sceneId": None,
                "speakerId": "leader", "text": "Uma hipótese", "throughEvent": None, "purpose": "Explorar",
                "processActivityId": "D.2", "formalRoleId": "leader", "artifactIds": []}],
            "artifacts": [], "indicators": [], "decisions": [], "gaps": [],
        }
        validator.validate(outline)
        outline["beats"][0]["enablerIds"] = ["ai-assisted", "jatai"]
        validator.validate(outline)
        outline["beats"][0]["enablerIds"] = ["jatai", "jatai"]
        self.assertFalse(validator.is_valid(outline))

    def test_pilot_demonstrates_ai_without_inventing_jatai_reuse(self):
        reader = ProcessReader(self.model)
        scenario = json.loads((PILOT / "journey.json").read_text())["scenario"]
        source = PILOT / "journey.process-links.json"
        result = resolve_scene_links(source, scenario, reader, PurePosixPath("journeys/pilot.html"))
        self.assertEqual(len(reader.journey_enablers["ai-assisted"]), 6)
        self.assertFalse(reader.journey_enablers["jatai"])
        self.assertIn("não comprovam uso nesta cena", result["contexts"])
        data = json.loads(source.read_text())
        data["scenes"][0]["enablerIds"] = ["jatai"]
        with self.assertRaisesRegex(ValueError, "habilitador fora"):
            validate_formal_links(data, scenario, reader, allow_review=True)


if __name__ == "__main__":
    unittest.main()
