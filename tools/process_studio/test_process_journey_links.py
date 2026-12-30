"""Regression tests for opt-in formal authoring, using the actual pilot and process."""
from tools.process_studio.historical_fixture import historical_root
import copy
import json
from pathlib import Path, PurePosixPath
import unittest

from tools.journey_player.process_links import resolve_scene_links, sidecar_path
from tools.journey_player.process_validation import validate_formal_links
from tools.process_studio.adapter import read_process
from tools.process_studio.reader import ProcessReader

ROOT = Path(__file__).resolve().parents[2]
PILOT = ROOT / "archive/journey-regression/jatai-autosservico-cap01-piloto/journey.json"


class FormalLinksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader = ProcessReader(read_process(historical_root() / "process-content/0.12/process.json")[0])
        cls.scenario = json.loads(PILOT.read_text())["scenario"]
        cls.data = json.loads(sidecar_path(PILOT).read_text())

    def validate(self, data=None, scenario=None):
        return validate_formal_links(data or self.data, scenario or self.scenario, self.reader, allow_review=True)

    def test_pilot_has_only_two_explicit_historical_findings(self):
        findings = self.validate()
        self.assertEqual([f["eventId"] for f in findings], ["EV-014", "EV-023"])
        with self.assertRaisesRegex(ValueError, "EV-014"):
            validate_formal_links(self.data, self.scenario, self.reader)
        result = resolve_scene_links(sidecar_path(PILOT), self.scenario, self.reader, PurePosixPath("journeys/pilot.html"))
        self.assertEqual(len(result["rows"]), 32)
        self.assertEqual(len(result["macros"]), 7)

    def test_trace_is_derived_from_replay_and_scope(self):
        result = resolve_scene_links(sidecar_path(PILOT), self.scenario, self.reader, PurePosixPath("journeys/pilot.html"))
        trace = result["trace"]
        records = {r["id"]: r for r in trace["records"]}
        self.assertEqual(set(records), set(self.data["instances"]) | set(self.data["contextualInstances"]))
        ini = records["INI-001"]
        self.assertEqual([e["id"] for e in ini["events"] if e["formal"]], ["EV-002", "EV-014", "EV-023"])
        self.assertEqual([e["id"] for e in ini["events"] if e["review"]], ["EV-014", "EV-023"])
        self.assertEqual(ini["events"][0]["label"], "Solicitação humana")
        creation = ini["events"][1]
        self.assertEqual(creation["beat"], "B-007")
        self.assertEqual(creation["index"], 6)
        self.assertIn("Agente de IA", creation["actor"])
        self.assertIn("produto", creation["requestedBy"])
        self.assertIn("DOC-04", ini["events"][-1]["related"])
        review = records["DOC-04"]["events"][-1]
        self.assertEqual(review["label"], "Documento revisado")
        self.assertFalse(review["formal"])
        self.assertEqual(review["detail"], "Aprovado")
        self.assertEqual(records["DOC-04"]["type"], None)
        self.assertTrue(any(a["status"] == "planned" for t in trace["expected"] for a in t["activities"]))
        self.assertTrue(all(e["beat"] == self.scenario["beats"][e["index"]]["id"] for r in records.values() for e in r["events"]))

    def test_wrong_version_activity_role_artifact_and_cursor_are_rejected(self):
        for field, mutate in [
            ("version", lambda d: d.update(processVersion="0.13")),
            ("activity", lambda d: d["scenes"][0].update(activityId="D.99")),
            ("role", lambda d: d["scenes"][0].update(roleId="AR")),
            ("artifact", lambda d: d["scenes"][0].update(artifactIds=["ART-048"])),
            ("cursor", lambda d: d["scenes"][5]["actions"].append(d["scenes"][6]["actions"][0])),
            ("coverage", lambda d: d["scenes"].pop()),
            ("unmapped instance", lambda d: d["contextualInstances"].pop("DOC-01")),
            ("missing action", lambda d: d["scenes"][6]["actions"].clear()),
            ("wrong operation", lambda d: d["scenes"][6]["actions"][0].update(operation="V")),
            ("unjustified exception", lambda d: d["scenes"][14]["actions"][0].pop("reviewReason")),
        ]:
            with self.subTest(field=field):
                data = copy.deepcopy(self.data)
                mutate(data)
                with self.assertRaises(ValueError):
                    self.validate(data)

    def test_human_decision_and_delegation(self):
        scenario = copy.deepcopy(self.scenario)
        scenario["events"][9]["actor"] = {"id": "assistant", "kind": "ai"}
        with self.assertRaisesRegex(ValueError, "decisão humana"):
            self.validate(scenario=scenario)
        scenario = copy.deepcopy(self.scenario)
        scenario["events"][1]["payload"]["request"] = "missing"
        with self.assertRaisesRegex(ValueError, "solicitação humana"):
            self.validate(scenario=scenario)


if __name__ == "__main__":
    unittest.main()
