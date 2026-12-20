"""Validate complete editorial classifications and preserve formal reader output."""
from copy import deepcopy
from pathlib import Path
import unittest

from tools.process_studio.releases import Registry, load
from tools.process_studio.relevance import validate_relevance
from tools.process_studio.playbook import phase_activity_roles, phase_detail

ROOT = Path(__file__).resolve().parents[2] / "process-content"


class RelevanceTests(unittest.TestCase):
    def test_profiles_cover_every_relationship_and_preserve_formal_reader(self):
        registry = Registry(ROOT / "releases.json")
        for version, reader in registry.readers.items():
            with self.subTest(version=version):
                profile = load(ROOT / "relevance" / f"{version}.json")
                self.assertEqual(reader.relevance, validate_relevance(reader, profile))
                for key, macro in reader.macros.items():
                    html = phase_detail(reader, key, 1, len(reader.macros))
                    self.assertIn("Outros artefatos", html)
                    self.assertIn("Outros papéis", html)
                    for activity in macro["subatividades"]:
                        aid = activity["id"]
                        groups = reader.relevance[aid]
                        role_html = phase_activity_roles(reader, aid)
                        self.assertEqual('data-relevance="roles"' in role_html,
                                         bool(groups["roles"]["secondary"]))
                        for role in groups["roles"]["primary"] + groups["roles"]["secondary"]:
                            self.assertIn(f'data-map-role="{role}"', role_html)
                        map_html = reader.flow_html(reader.index, activity)
                        formal_html = reader.flow_html(reader.section_pages[reader.macro_index[key]["secao_id"]], activity)
                        self.assertEqual('data-relevance="artifacts"' in map_html,
                                         bool(groups["artifacts"]["secondary"]))
                        self.assertNotIn("phase-relevance", formal_html)
                        for art in groups["artifacts"]["primary"] + groups["artifacts"]["secondary"]:
                            self.assertIn(reader.artifacts[art]["nome"], map_html)
                invalid = deepcopy(profile)
                invalid["contexts"]["D.1"]["roles"]["secondary"].append(
                    invalid["contexts"]["D.1"]["roles"]["primary"][0])
                with self.assertRaises(ValueError):
                    validate_relevance(reader, invalid)
                invalid = deepcopy(profile)
                del invalid["contexts"]["D"]
                with self.assertRaises(ValueError):
                    validate_relevance(reader, invalid)


if __name__ == "__main__":
    unittest.main()
