"""Execution-focused projection, checked against the actual published catalog."""
import json
from pathlib import Path
import unittest

from tools.process_studio.activity_focus import activity_focus, RESULT_OPERATIONS

ROOT = Path(__file__).resolve().parents[2] / "process-content"
VERSION = "26.12.16"


class ActivityFocusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        catalog = json.loads((ROOT / VERSION / "process.json").read_text(encoding="utf-8"))["catalogo"]
        cls.artifacts = {a["id"]: a for a in catalog["artefatos"]}
        cls.roles = [r["id"] for r in catalog["papeis"]]
        cls.activities = {a["id"]: a for m in catalog["macroatividades"] for a in m["subatividades"]}
        cls.relevance = json.loads((ROOT / "relevance" / f"{VERSION}.json").read_text(encoding="utf-8"))["contexts"]

    def focus(self, aid):
        return activity_focus(self.activities[aid], self.artifacts, self.roles, self.relevance[aid])

    def test_partitions_every_link_and_role_without_duplication(self):
        self.assertEqual(len(self.activities), 32)
        for aid, activity in self.activities.items():
            with self.subTest(activity=aid):
                focus = self.focus(aid)
                expected = [flow["artefato_id"] for flow in activity["fluxo_artefatos"]]
                all_artifacts = (focus["results"] + focus["other_results"]
                                 + focus["consulted"] + focus["other_artifacts"])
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

    def test_consultation_review_decision_and_overflow(self):
        a1 = self.focus("A.1")
        self.assertEqual(a1["executors"], ["AN"])
        self.assertEqual(a1["results"], [])
        self.assertEqual(len(a1["consulted"]), 3)
        d1 = self.focus("D.1")
        self.assertCountEqual(d1["executors"], ["RS", "UX"])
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
        self.assertEqual(len(i1["consulted"]), 4)


class InverseFocusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.process_studio.releases import Registry
        cls.registry = Registry(ROOT / "releases.json")
        cls.reader = cls.registry.readers[VERSION]

    def test_same_formal_assignments_in_all_three_perspectives(self):
        from tools.process_studio.activity_focus import DECISION_TYPES
        r = self.reader
        for aid, activity in r.activities.items():
            focus = activity_focus(activity, r.artifacts, r.roles, r.relevance.get(aid))
            expected = set(focus["executors"] + focus["decisions"])
            for rid in r.roles:
                self.assertEqual(r.role_result_activity(rid, aid), rid in expected, (aid, rid))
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
        self.assertNotIn('data-role-activity-detail="D.1"', analista)
        self.assertNotIn("role-responsibility-badge", analista)
        self.assertNotIn("Utilizar", r.role_result_detail(r.index, "RS", "D.4"))
        self.assertIn("Validar (Revisa)", r.role_result_detail(r.index, "RS", "D.4"))
        files, _ = self.registry.render()
        art = files[r.artifact_pages["ART-004"]]
        primary, complete = art.split('>Mais detalhes</summary>', 1)
        self.assertEqual(primary.count("data-result-activity="), 4)
        self.assertNotIn('data-result-activity="A.1"', primary)
        self.assertNotIn("action-consulted", primary)
        self.assertIn("action-consulted", complete)
        self.assertIn("Conteúdo mínimo", complete)
        role = files[r.role_pages["AN"]]
        main, detail = role.split('>Mais detalhes</summary>', 1)
        self.assertNotIn('data-result-activity="D.1"', main)
        self.assertIn('data-result-activity="A.1"', main)
        self.assertIn("Colabora · Iniciativa", detail)
        self.assertIn("Responsabilidades completas", detail)


if __name__ == "__main__":
    unittest.main()
