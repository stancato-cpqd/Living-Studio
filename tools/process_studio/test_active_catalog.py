"""Publication contracts independent of the number of official revisions."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.process_studio.catalog import ProcessCatalog
from tools.process_studio.check_publication import check

ROOT = Path(__file__).resolve().parents[2]


class ActiveCatalogTests(unittest.TestCase):
    def test_empty_experience_and_declared_revisions_only(self):
        from tools.build_journey_site import build
        registry = ROOT / "process-content/releases.json"
        catalog = ProcessCatalog(registry)
        family, = catalog.registries.values()
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "empty"
            source.mkdir()
            site = root / "site"
            build(source, site, registry=registry)
            check(site, registry=registry)
            self.assertEqual(json.loads((site / "journeys/flsa-validation.json").read_text()), {})
            self.assertFalse(list((site / "journeys").glob("*.html")))
            self.assertIn("Nenhuma jornada publicada.", (site / "index.html").read_text())
            current = family.readers[family.current]
            self.assertTrue((site / current.index).is_file())
            self.assertEqual(set(family.readers), {p.name for p in (site / current.index.parent.parent).iterdir() if p.is_dir()})



    def test_inline_secondary_projection_preserves_essential_roles_and_directions(self):
        from tools.process_studio.activity_focus import inline_activity_groups
        from tools.process_studio.playbook import phase_detail
        from tools.process_studio.classic import activity_html

        registry = ProcessCatalog(ROOT / "process-content/releases.json")
        readers = [reader for family in registry.registries.values()
                   for reader in family.readers.values()
                   if reader.experience.get("inlineSecondary")]
        if not readers:
            self.skipTest("No inline-secondary reading profile")
        for reader in readers:
            with self.subTest(version=reader.process["versao_proposta"]):
                self._assert_inline_secondary(reader, inline_activity_groups, phase_detail, activity_html)

    def _assert_inline_secondary(self, reader, inline_activity_groups, phase_detail, activity_html):
        version = reader.process["versao_proposta"]
        for position, (macro_id, macro) in enumerate(reader.macro_index.items(), 1):
            html = phase_detail(reader, macro_id, position, len(reader.macros))
            self.assertNotIn("Demais artefatos", html)
            self.assertNotIn("Artefatos resultantes</h4>", html)
            for record in macro["subatividades"]:
                aid = record["atividade_id"]
                focus = reader.focus_activity(aid)
                groups = inline_activity_groups(reader.activities[aid], reader.artifacts,
                                                reader.roles, reader.relevance[aid], focus,
                                                reader.accountable.get(aid))
                with self.subTest(activity=aid):
                    self.assertEqual(focus["inputs"], reader.experience["essentialInputs"][aid])
                    self.assertEqual(len(set(focus["inputs"] + focus["results"] + groups["inputs"] + groups["results"])),
                                     sum(map(len, (focus["inputs"], focus["results"], groups["inputs"], groups["results"]))))
                    self.assertFalse(set(groups["primary_roles"]) & set(groups["secondary_roles"]))
                    if reader.accountable.get(aid):
                        self.assertIn(reader.accountable[aid], groups["primary_roles"])
                    if aid == "D.4":
                        self.assertNotIn("ART-002", groups["inputs"])
                    if aid == "R.5" and version == "26.12.22":
                        self.assertEqual(groups["inputs"], ["ART-030", "ART-031", "ART-045"])
                        self.assertFalse(groups["results"])
                    if aid == "R.5" and version == "26.12.23":
                        self.assertEqual(groups["inputs"], ["ART-032", "ART-043", "ART-046"])
                        self.assertEqual(groups["results"], ["ART-007", "ART-008"])
                        self.assertEqual(focus["results"], ["ART-048"])
                    if aid == "I.3":
                        self.assertFalse(groups["results"])
                    classic = activity_html(reader, reader.section_pages[macro["secao_id"]], record)
                    part = html.split(f'data-search-activity="{aid}"', 1)[1].split('data-search-activity=', 1)[0]
                    for body in (classic, part):
                        self.assertNotIn("Demais artefatos", body)
                        self.assertIn("Saídas", body)
                        self.assertEqual(body.count("data-inline-secondary hidden"),
                                         sum(map(len, (groups["inputs"], groups["results"], groups["secondary_roles"]))))
                        self.assertEqual(body.count("data-inline-more="), sum(bool(groups[k]) for k in ("inputs", "results", "secondary_roles")))
