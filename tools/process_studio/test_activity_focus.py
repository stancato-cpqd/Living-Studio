"""Execution-focused projection, checked against the actual published catalog."""
from tools.process_studio.historical_fixture import historical_root
from html import escape
import json
from pathlib import Path
import unittest

from tools.process_studio.activity_focus import activity_focus, RESULT_OPERATIONS

ROOT = historical_root() / "process-content"
VERSION = "26.12.16"


class ActivityFocusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        catalog = json.loads((ROOT / VERSION / "process.json").read_text(encoding="utf-8"))["catalogo"]
        cls.artifacts = {a["id"]: a for a in catalog["artefatos"]}
        cls.roles = [r["id"] for r in catalog["papeis"]]
        cls.activities = {a["id"]: a for m in catalog["macroatividades"] for a in m["subatividades"]}
        from tools.process_studio.adapter import read_process
        cls.policy = read_process(ROOT / VERSION / "process.json")[0]["experience"]["activityFocus"]
        cls.relevance = json.loads((ROOT / "relevance" / f"{VERSION}.json").read_text(encoding="utf-8"))["contexts"]

    def focus(self, aid):
        return activity_focus(self.activities[aid], self.artifacts, self.roles, self.relevance[aid], policy=self.policy.get(aid))

    def test_local_ids_do_not_inherit_another_process_focus(self):
        # R.5 / ART-047 happen to match the historical software identifiers.
        activity = {"id": "R.5", "fluxo_artefatos": [
            {"artefato_id": "ART-047", "papeis_fluxo": ["entrada"]}]}
        artifacts = {"ART-047": {"interacoes": []}}
        relevance = {"artifacts": {"primary": [], "secondary": ["ART-047"]}}
        default = activity_focus(activity, artifacts, (), relevance)
        self.assertEqual(default["inputs"], [])
        self.assertEqual(default["other_inputs"], ["ART-047"])
        explicit = activity_focus(activity, artifacts, (), relevance, policy={"inputs": ["ART-047"]})
        self.assertEqual(explicit["inputs"], ["ART-047"])
        self.assertEqual(explicit["other_inputs"], [])

    def test_partitions_every_link_and_role_without_duplication(self):
        self.assertEqual(len(self.activities), 32)
        for aid, activity in self.activities.items():
            with self.subTest(activity=aid):
                focus = self.focus(aid)
                expected = [flow["artefato_id"] for flow in activity["fluxo_artefatos"]]
                all_artifacts = (focus["results"] + focus["other_results"]
                                 + focus["inputs"] + focus["other_inputs"] + focus["other_artifacts"])
                self.assertCountEqual(expected, all_artifacts)
                self.assertLessEqual(len(focus["results"]), 3)
                all_roles = focus["executors"] + focus["decisions"] + focus["other_roles"]
                expected_roles = self.relevance[aid]["roles"]
                self.assertCountEqual(all_roles, expected_roles["primary"] + expected_roles["secondary"])
                for key in focus["results"] + focus["other_results"]:
                    ops = {op["operacao"] for i in self.artifacts[key]["interacoes"]
                           if i["atividade_id"] == aid for o in i["ocorrencias"]
                           for op in o["por_operacao"]}
                    self.assertTrue(ops & RESULT_OPERATIONS)

    def test_direction_and_handoffs(self):
        for aid, activity in self.activities.items():
            focus = self.focus(aid)
            flow = {f["artefato_id"]: set(f["papeis_fluxo"]) for f in activity["fluxo_artefatos"]}
            for key in focus["inputs"] + focus["other_inputs"]:
                self.assertIn("entrada", flow[key])
                self.assertNotIn("saida", flow[key])
            for key in focus["results"] + focus["other_results"]:
                self.assertTrue(flow[key] & {"saida", "intermediario"})
        self.assertIn("ART-027", self.focus("I.3")["inputs"])  # reviewed source is not a result
        self.assertIn("ART-027", self.focus("I.4")["inputs"])
        self.assertIn("ART-047", self.focus("R.5")["inputs"])
        self.assertIn("ART-032", self.focus("V.3")["inputs"])
        self.assertIn("ART-001", self.focus("D.1")["inputs"])  # condition retained
        self.assertIn("ART-008", self.focus("I.1")["results"])
        self.assertIn("ART-048", self.focus("R.5")["results"])

    def test_consultation_review_decision_and_overflow(self):
        a1 = self.focus("A.1")
        self.assertEqual(a1["executors"], ["AN"])
        self.assertEqual(a1["results"], [])
        self.assertEqual(len(a1["inputs"]), 3)
        d1 = self.focus("D.1")
        self.assertCountEqual(d1["executors"], ["RS", "UX"])
        self.assertCountEqual(d1["conditional_executors"], ["RS", "UX"])
        self.assertEqual(a1["conditional_executors"], [])
        self.assertEqual(len(d1["results"]), 3)
        self.assertEqual(d1["other_roles"], ["AN"])
        i3 = self.focus("I.3")
        self.assertEqual(i3["executors"], ["DEV"])
        self.assertIn("REV", i3["decisions"])
        self.assertIn("QA", self.focus("R.4")["decisions"])
        self.assertIn("RS", self.focus("P.3")["decisions"])
        i1 = self.focus("I.1")
        self.assertEqual(i1["executors"], ["DEV"])
        self.assertEqual(len(i1["results"]), 3)
        self.assertTrue(i1["other_results"])
        self.assertEqual(len(i1["inputs"] + i1["other_inputs"]), 4)


class InverseFocusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.process_studio.releases import Registry
        cls.registry = Registry(ROOT / "releases.json")
        cls.reader = cls.registry.readers[VERSION]

    def test_raci_links_and_badges_follow_the_approved_version(self):
        from tools.process_studio.preview import href
        from tools.process_studio.releases import Registry

        registry = Registry(ROOT / "releases.json")
        r = registry.readers[VERSION]
        files, assets = registry.render()
        self.assertIn("raci.css", assets)
        self.assertEqual(r.accountable.keys(), r.activities.keys())
        self.assertEqual(len(r.accountable), 34)
        self.assertIn('href="' + href(r.document_index, r.raci_page) + '"', files[r.document_index])
        matrix = files[r.raci_page]
        self.assertEqual(matrix.count('class="raci-mark raci-mark-a"'), 35)  # Legend and one per row.
        for aid in r.activities:
            self.assertIn(f'id="raci-{aid}"', matrix)
        self.assertIn("C (consultado) e I (informado) estão a definir.", matrix)
        self.assertIn("Quem executa e quem responde", files[r.index])
        self.assertIn('class="phase-role-accountable" aria-label="Revisor técnico, responde pelo resultado"',
                      files[r.index])
        self.assertIn('class="phase-role-executor"', files[r.index])
        for version, edition in registry.readers.items():
            # RACI must exist in the edition that introduced it and every
            # published descendant, regardless of which edition is current.
            ancestor = version
            while ancestor and ancestor != VERSION:
                ancestor = registry.rows[ancestor].get("previousVersion")
            with self.subTest(version=version):
                if ancestor == VERSION:
                    self.assertIsNotNone(edition.raci_page)
                    self.assertEqual(edition.accountable.keys(), edition.activities.keys())
                    self.assertIn('href="' + href(edition.document_index, edition.raci_page) + '"',
                                  files[edition.document_index])
                    edition_matrix = files[edition.raci_page]
                    self.assertEqual(edition_matrix.count('class="raci-mark raci-mark-a"'),
                                     len(edition.activities) + 1)
                    for aid in edition.activities:
                        self.assertIn(f'id="raci-{aid}"', edition_matrix)
                    self.assertIn('class="phase-role-accountable"', files[edition.index])
                    self.assertIn('class="phase-role-executor"', files[edition.index])
                else:
                    self.assertIsNone(edition.raci_page)
                    self.assertNotIn('class="phase-role-accountable"', files[edition.index])

    def test_artifact_results_keep_formal_assignments(self):
        from tools.process_studio.activity_focus import DECISION_TYPES
        r = self.reader
        for aid, activity in r.activities.items():
            focus = r.focus_activity(aid)
            for key in focus["results"] + focus["other_results"]:
                for rid in r.roles:
                    actual = r.result_responsibilities(rid, aid, key)
                    expected_rows = {(row["tipo"], r.operations.get(op["operacao"], {}).get("nome", op["operacao"]))
                                     for i in r.artifacts[key]["interacoes"] if i["atividade_id"] == aid
                                     for o in i["ocorrencias"] for op in o["por_operacao"]
                                     if op["operacao"] in RESULT_OPERATIONS
                                     for row in op["responsabilidades"] if row["papel_id"] == rid
                                     and (row["tipo"] == "executa" or row["tipo"] in DECISION_TYPES)}
                    self.assertEqual({(kind, row["operation"]) for kind, rows in actual.items() for row in rows},
                                     expected_rows, (aid, key, rid))

    def test_role_and_artifact_profiles_keep_full_records_recollected(self):
        r = self.reader
        from tools.process_studio.playbook import role_dialog
        modal = role_dialog(r)
        self.assertIn('data-role-activity-detail="A.1"', modal)
        analista = modal.split('data-map-role-detail="AN"', 1)[1].split("</article>", 1)[0]
        self.assertIn('data-role-activity-detail="D.1"', analista)
        self.assertIn("Ajuda a descrever o problema", analista)
        self.assertIn("Colabora · Criar", analista)
        self.assertIn("Contribuições em artefatos", analista)
        self.assertNotIn("data-badge-context", analista)
        self.assertNotIn("data-responsibility", analista)
        self.assertNotIn("focus-profile-results", analista)
        files, _ = self.registry.render()
        for macro in r.macro_index.values():
            doc = files[r.section_pages[macro["secao_id"]]]
            topic = ""
            for bid in r.sections[macro["secao_id"]]["bloco_ids"]:
                block = r.blocks[bid]
                if block.get("estilo") == "Heading2":
                    topic = block.get("texto", "")
                legacy_table = topic == "Papéis e responsabilidades" and block.get("tipo") == "tabela"
                if block.get("modo") in {"fluxo_macro", "artefatos_macro", "responsabilidades_macro"} or legacy_table:
                    self.assertIn(f'id="{bid}" class="empty-block"', doc)
                    self.assertNotIn(f'id="{bid}" class="structured"', doc)
                    self.assertNotIn(f'class="table-scroll" id="{bid}"', doc)
                if legacy_table:
                    for line in block["linhas"]:
                        for cell in line["celulas"]:
                            for child in cell["bloco_ids"]:
                                self.assertIn(f'id="{child}" class="empty-block"', doc)
        art = files[r.artifact_pages["ART-004"]]
        primary, complete = art.split('>Mais detalhes</summary>', 1)
        self.assertEqual(primary.count("data-result-activity="), 4)
        self.assertNotIn('data-result-activity="A.1"', primary)
        self.assertIn('data-input-activity="A.1"', primary)
        self.assertIn("Onde é entrada", primary)
        self.assertIn("action-consulted", complete)
        self.assertIn("Conteúdo mínimo", complete)
        role = files[r.role_pages["AN"]]
        self.assertIn('data-role-activity-detail="D.1"', role)
        self.assertIn("Ajuda a descrever o problema", role)
        self.assertIn("Responsabilidades por atividade", role)
        architect = files[r.role_pages["AR"]]
        architect_popup = modal.split('data-map-role-detail="AR"', 1)[1].split("</article>", 1)[0]
        for profile in (architect, architect_popup):
            overview, participation = profile.split('class="map-role-responsibilities"', 1)
            self.assertIn("Descrição do papel", overview)
            self.assertIn("O Arquiteto conduz o desenho técnico da solução", overview)
            self.assertIn("Avaliar viabilidade, reutilização e restrições técnicas preliminares.", participation)
        self.assertEqual(set(r.role_descriptions), set(r.roles))
        for key, description in r.role_descriptions.items():
            popup = modal.split(f'data-map-role-detail="{key}"', 1)[1].split("</article>", 1)[0]
            for profile in (files[r.role_pages[key]], popup):
                overview, participation = profile.split('class="map-role-responsibilities"', 1)
                with self.subTest(role=key):
                    self.assertIn(f"<p>{description}</p>", overview)
                    for contributions in r.context_roles.values():
                        if key in contributions:
                            self.assertIn(escape(contributions[key]), participation)


if __name__ == "__main__":
    unittest.main()
