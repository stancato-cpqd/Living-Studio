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


if __name__ == "__main__":
    unittest.main()
