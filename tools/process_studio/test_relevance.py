"""Validate complete editorial classifications and preserve formal reader output."""
from tools.process_studio.historical_fixture import historical_root
from copy import deepcopy
from pathlib import Path
import unittest
import re
import json
from html import unescape

from tools.process_studio.releases import Registry, load
from tools.process_studio.relevance import validate_relevance
from tools.process_studio.playbook import phase_activity_roles, phase_detail
from tools.process_studio.preview import href, artifact_action_details, RESULT_ACTION_LABELS

ROOT = historical_root() / "process-content"


class RelevanceTests(unittest.TestCase):
    def test_essential_input_selection_is_complete_and_formal(self):
        from tools.process_studio.adapter import read_process
        from tools.process_studio.experience import validate_experience
        model, _ = read_process(ROOT / "26.12.20" / "process.json")
        source = load(ROOT / "experience.json")
        key = source["revisions"]["26.12.20"]
        for mutate in (
            lambda p: p["essentialInputs"].pop("D.1"),
            lambda p: p["essentialInputs"]["D.1"].append("ART-050"),  # created here
            lambda p: p["essentialInputs"]["D.1"].append("ART-002"),  # duplicate
            lambda p: p["essentialInputs"]["D.1"].append("UNKNOWN"),
            lambda p: p.update(essentialOnly=False),
        ):
            invalid = deepcopy(source)
            mutate(invalid["profiles"][key])
            with self.assertRaises(ValueError):
                validate_experience(model, invalid)
        selection = validate_experience(model, source)["essentialInputs"]
        self.assertEqual(selection["D.1"], ["ART-002"])
        self.assertTrue(all("ART-002" not in selection[a] for a in ("D.2", "D.3", "D.4")))
        self.assertIn("ART-050", selection["D.4"])
        # Preserve indispensable execution context even when inherited or conditional.
        for aid, required in {
            "A.1": {"ART-009"}, "S.2": {"ART-016"}, "S.4": {"ART-033"}, "S.5": {"ART-022"},
            "I.4": {"ART-008"}, "V.2": {"ART-008"}, "V.3": {"ART-008", "ART-010", "ART-033"},
            "V.5": {"ART-008", "ART-033", "ART-040"}, "R.4": {"ART-033", "ART-041", "ART-040"},
            "R.5": {"ART-007", "ART-008", "ART-047"},
        }.items():
            self.assertTrue(required <= set(selection[aid]), aid)

    def test_integrated_revision_uses_formal_relationships(self):
        registry = Registry(ROOT / "releases.json")
        reader = registry.readers["26.12.21"]
        previous = registry.readers["26.12.20"]
        self.assertTrue(reader.experience["essentialResultReuse"])
        self.assertFalse(previous.experience["essentialResultReuse"])
        self.assertEqual(sum(len(macro['subatividades']) for macro in reader.macros.values()), 32)
        for aid in ("D.1", "D.2", "D.3", "D.4"):
            self.assertEqual(reader.focus_activity(aid), previous.focus_activity(aid))
        focus = reader.focus_activity("A.2")
        self.assertTrue({"ART-007", "ART-008"} <= set(focus["results"]))
        self.assertFalse(set(focus["inputs"]) & set(focus["results"]))
        self.assertTrue({"ART-004", "ART-015"} <= set(focus["inputs"]))
        for art in ("ART-007", "ART-008"):
            actions = artifact_action_details(reader.artifacts[art], "A.2", reader.operations)
            self.assertTrue(any(item["tone"] == "created" and any(c["conditional"] for c in item["conditions"])
                                for item in actions))
        for aid in ("V.1", "V.5", "R.3"):
            self.assertIn("DEV", reader.relevance[aid]["roles"]["primary"])
        self.assertNotIn("IMP", reader.relevance["R.5"]["roles"]["primary"])
        self.assertTrue({"ART-029", "ART-032"} <= set(reader.focus_activity("V.5")["inputs"]))
        for aid in ("A.1", "V.5", "R.5"):
            self.assertEqual(reader.focus_activity(aid)["results"], [])
        from tools.process_studio.preview import artifact_result_context
        actions = artifact_action_details(reader.artifacts["ART-033"], "P.4", reader.operations)
        self.assertIn("Consultar", artifact_result_context(actions, include_consulted=True))
        self.assertNotIn("Consultar", artifact_result_context(actions))

    def test_analisar_successor_inherits_inputs_and_keeps_criteria(self):
        registry = Registry(ROOT / "releases.json")
        reader = registry.readers["26.12.22"]
        self.assertEqual([a["id"] for a in reader.macros["A"]["subatividades"]], ["A.1", "A.2", "A.3", "A.4"])
        self.assertEqual(reader.activities["A.1"]["nome"], "Contextualizar a entrega de valor")
        self.assertEqual(reader.focus_activity("A.1")["inputs"], ["ART-007", "ART-004", "ART-051"])
        for aid, outputs in {"A.1": set(), "A.2": {"ART-007", "ART-008"},
                             "A.3": {"ART-009", "ART-013"}, "A.4": {"ART-014", "ART-015"}}.items():
            if aid != "A.1":
                self.assertEqual(reader.focus_activity(aid)["inputs"], [])
            self.assertEqual(set(reader.focus_activity(aid)["results"]), outputs)
        self.assertNotIn("A.5", reader.activities)
        self.assertNotIn('class="phase-collaboration"', phase_detail(reader, "A", 2, 7))
        criteria = artifact_action_details(reader.artifacts["ART-010"], "A.X", reader.operations)
        self.assertTrue(any(x["tone"] == "created" for x in criteria))
        self.assertFalse(any(i["atividade_id"] == "A.X" for i in reader.artifacts["ART-038"]["interacoes"]))
        self.assertTrue(artifact_action_details(reader.artifacts["ART-038"], "P.4", reader.operations))

    def test_profiles_cover_every_relationship_and_preserve_formal_reader(self):
        registry = Registry(ROOT / "releases.json")
        for version, reader in registry.readers.items():
            with self.subTest(version=version):
                profile = load(ROOT / "relevance" / f"{version}.json")
                self.assertEqual(reader.relevance, validate_relevance(reader, profile))
                for key, macro in reader.macros.items():
                    html = phase_detail(reader, key, 1, len(reader.macros))
                    if reader.show_responsibility_badges:
                        self.assertNotIn("Mais detalhes", html)
                        self.assertNotIn('class="phase-records"', html)
                        self.assertIn("Documentação da macroatividade", html)
                        self.assertIn("Artefatos resultantes", html)
                    else:
                        self.assertIn("Outros artefatos", html)
                        self.assertIn("Outros papéis", html)
                    if reader.show_responsibility_badges:
                        self.assertLess(html.index('class="phase-tasks"'),
                                        html.index('class="phase-completion'))
                    for activity in macro["subatividades"]:
                        aid = activity["id"]
                        groups = reader.relevance[aid]
                        if reader.experience.get("essentialOnly"):
                            focus = reader.focus_activity(aid)
                            part = html.split(f'data-search-activity="{aid}"', 1)[1].split("</details></li>", 1)[0]
                            self.assertNotIn('data-activity-more=', part)
                            self.assertEqual(focus["inputs"], reader.experience["essentialInputs"][aid])
                            cards = re.findall(r'<li class="compact-badge[^"]*">.*?</li>', part, re.S)
                            formal_ids = {row["artefato_id"] for row in reader.activities[aid]["fluxo_artefatos"]}
                            remaining = formal_ids - set(focus["inputs"] + focus["results"])
                            self.assertEqual(len(cards), len(formal_ids))
                            for card in cards:
                                self.assertIn(" is-filled", card)
                                self.assertNotIn(" is-created", card)
                                self.assertNotIn("artifact-actions", card)
                                self.assertIn("data-badge-context", card)
                            self.assertNotIn("Operações e condições dos artefatos", part)
                            self.assertEqual(part.count('class="artifact-context-link"'), len(remaining))
                            for art in remaining:
                                path = href(reader.index, reader.artifact_pages[art])
                                payload = re.search(re.escape(f'class="artifact-context-link" href="{path}"')
                                                    + r' data-badge-context="([^"]+)"', part)
                                self.assertIsNotNone(payload, (aid, art))
                                rows = json.loads(unescape(payload.group(1)))
                                expected = [(item["label"], c["condition"], c["context"])
                                            for item in artifact_action_details(reader.artifacts[art], aid, reader.operations)
                                            for c in item["conditions"]]
                                self.assertCountEqual([(r["operation"], r["condition"], r["context"]) for r in rows], expected)
                            self.assertEqual(part.count('class="artifact-result-link"'), len(focus["results"]))
                            self.assertEqual(part.count('class="artifact-input-link"'), len(focus["inputs"]))
                            for art in focus["results"]:
                                self.assertTrue(any(item["tone"] == "created" and any(c["flow"] == "normal" for c in item["conditions"])
                                                    for item in artifact_action_details(reader.artifacts[art], aid, reader.operations)))
                            secondary = set(groups["roles"]["secondary"]) - {reader.accountable.get(aid)}
                            for role in secondary:
                                self.assertNotRegex(part, f'data-map-role="{role}"[^>]*data-role-activity="{aid}"')
                            continue
                        if reader.show_responsibility_badges:
                            # Focused map contains only result-producing artifacts and formal roles.
                            focus = reader.focus_activity(aid)
                            part = html.split(f'data-search-activity="{aid}"', 1)[1].split("</details></li>", 1)[0]
                            self.assertIn('class="activity-artifacts phase-focused-results"', part)
                            self.assertNotIn('phase-complementary', part)
                            visible = re.sub(r'<details class="phase-relevance phase-more".*?</details>', '', part, flags=re.S)
                            visible = re.sub(r'<details class="phase-subsection"><summary>.*?</details>', '', visible, flags=re.S)
                            for kind, ids, link_class in (
                                ("inputs", focus["other_inputs"], "artifact-input-link"),
                                ("results", focus["other_results"], "artifact-result-link"),
                            ):
                                additional = re.findall(r'<details class="phase-relevance phase-more" data-activity-more="' + kind + r'">(.*?)</details>', part, re.S)
                                self.assertEqual(len(additional), bool(ids), (aid, kind))
                                if ids:
                                    self.assertEqual(additional[0].count(f'class="{link_class}"'), len(ids))
                                    self.assertIn(f"Mais {len(ids)} ", additional[0])
                            self.assertLessEqual(visible.count('class="artifact-result-link"'), 3)
                            self.assertEqual(part.count('class="artifact-result-link"'),
                                             len(focus["results"] + focus["other_results"]))
                            self.assertNotIn(">Consultado<", part)
                            self.assertEqual(visible.count('class="artifact-input-link"'), len(focus["inputs"]))
                            self.assertEqual(part.count('class="artifact-input-link"'), len(focus["inputs"] + focus["other_inputs"] + focus["other_artifacts"]))
                            self.assertNotIn("artifact-condition-legend", part)
                            self.assertNotIn('data-relevance="roles"', part)
                            self.assertNotIn("Artefatos apenas consultados", part)
                            for role in focus["executors"] + focus["decisions"]:
                                self.assertEqual(len(re.findall(f'data-map-role="{role}"[^>]*data-role-activity="{aid}"', part)), 1)
                            for role in focus["other_roles"]:
                                self.assertNotRegex(part, f'data-map-role="{role}"[^>]*data-role-activity="{aid}"')
                            for art in focus["results"] + focus["other_results"]:
                                link = href(reader.index, reader.artifact_pages[art])
                                markup = re.search(r'<li class="compact-badge[^"]*">(?:(?!</li>).)*?'
                                                   + re.escape(f'class="artifact-result-link" href="{link}"')
                                                   + r'(?:(?!</li>).)*?</li>', part, re.S)
                                self.assertIsNotNone(markup, (aid, art))
                                badge = markup.group()
                                self.assertNotIn('class="artifact-actions"', badge)
                                payload = re.search(r'data-badge-context="([^"]+)"', badge)
                                self.assertIsNotNone(payload, (aid, art))
                                context_rows = json.loads(unescape(payload.group(1)))
                                expected = [(RESULT_ACTION_LABELS[item["tone"]], c["condition"], c["context"],
                                             ("Fluxo alternativo · " if c["flow"] == "alternativo" else "") +
                                             ("Quando aplicável" if c["conditional"] else "Operação prevista"))
                                            for item in artifact_action_details(reader.artifacts[art], aid, reader.operations)
                                            if item["tone"] in RESULT_ACTION_LABELS for c in item["conditions"]]
                                self.assertCountEqual([(d["operation"], d["condition"], d["context"], d["responsibility"])
                                                       for d in context_rows], expected)
                                self.assertEqual(" is-created" in badge, any(r[0] == "Criar" for r in expected))
                            for art in focus["inputs"] + focus["other_inputs"] + focus["other_artifacts"]:
                                link = href(reader.index, reader.artifact_pages[art])
                                self.assertNotIn(f'class="artifact-result-link" href="{link}"', part)
                            self.assertNotIn("Aplicabilidade</span>", visible)
                            self.assertIn("Aplicabilidade</span>", part)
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
