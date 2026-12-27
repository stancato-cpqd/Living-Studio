"""FLSA integration against real version bindings and existing replay vocabulary."""
import copy
import json
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
import unittest

from tools.journey_player.flow_validation import validate_jira_flow
from tools.journey_player.process_links import resolve_scene_links, sidecar_path
from tools.process_studio.releases import Registry

ROOT = Path(__file__).resolve().parents[2]


def event(event_id, event_type, **payload):
    return {"id": event_id, "type": event_type, "payload": payload}


class FlowValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry(ROOT / "process-content/releases.json")
        cls.reader = cls.registry.readers["26.12.18"]

    def validate(self, events, paths=None):
        return validate_jira_flow({"events": events}, self.reader, paths)

    def test_exact_version_binding_and_historical_compatibility(self):
        for version in ("26.12.16", "26.12.18"):
            report = validate_jira_flow({"events": []}, self.registry.readers[version])
            self.assertEqual(report["processVersion"], version)
            self.assertEqual(report["catalogId"], "flsa-2026")
        for version in ("0.12", "26.12.17"):
            self.assertEqual(validate_jira_flow({"events": []}, self.registry.readers[version])["reason"],
                             "revision-without-catalog")
        self.assertEqual(validate_jira_flow({"events": []}, None)["reason"], "unlinked")
        with self.assertRaisesRegex(ValueError, "catálogo"):
            validate_jira_flow({"events": []}, self.registry.readers["0.12"], {"e": ["s0"]})

    def test_state_column_and_cancellation_are_distinct(self):
        events = [event("a", "issue.create", id="INI", kind="initiative")]
        events += [event("b", "issue.move", id="INI", to="ready-discovery"),
                   event("c", "issue.move", id="INI", to="Em análise/discovery"),
                   event("d", "initiative.cancel", id="INI", reason="cancel")]
        rows = self.validate(events)["events"]
        self.assertEqual(rows["b"]["stateId"], "s1")
        self.assertEqual(rows["b"]["columnId"], "products-fl3-ready")
        self.assertEqual(rows["d"]["stateId"], "cancel")
        self.assertEqual(rows["d"]["columnId"], "products-fl3-closed")
        self.assertEqual(rows["d"]["workflowId"], "wf-initiative-products")

    def test_invalid_type_state_transition_and_annotation(self):
        for kind in ("unknown", "checklist", "idea"):
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "FLSA"):
                self.validate([event("a", "issue.create", id="I", kind=kind)])
        start = event("a", "issue.create", id="I", kind="initiative")
        for target in ("missing", "Em execução"):
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, "FLSA b"):
                self.validate([start, event("b", "issue.move", id="I", to=target)])
        with self.assertRaisesRegex(ValueError, "evento condensado"):
            self.validate([start, event("b", "issue.move", id="I", to="ready-discovery")], {"b": ["s1"]})

    def test_solution_and_defect_paths_are_validated_not_inferred(self):
        events = [event("a", "issue.create", id="I", kind="initiative"),
                  event("b", "solution.propose", id="S", initiative="I"),
                  event("c", "experiment.record", solution="S", result="evidence"),
                  event("d", "solution.decide", id="S", decision="validated")]
        with self.assertRaisesRegex(ValueError, "transição incompatível"):
            self.validate(events)
        rows = self.validate(events, {"d": ["s1", "s2", "s3", "s4", "s5"]})["events"]
        self.assertEqual(rows["c"]["itemId"], "subtask")
        self.assertEqual(rows["c"]["workflowId"], "wf-experiment")
        self.assertIsNone(rows["d"]["boardId"])
        with self.assertRaisesRegex(ValueError, "transição incompatível"):
            self.validate(events, {"d": ["s1", "s5"]})
        rows = self.validate(events[:-1] + [event("d", "solution.decide", id="S", decision="rejected")])["events"]
        self.assertEqual(rows["d"]["stateId"], "cancel")

    def test_real_journey_with_explicit_catalog_selection(self):
        path = ROOT / "journeys/desenvolver-software.journey.json"
        scenario = json.loads(path.read_text())["scenario"]
        # Historical source is never changed. This fixture exercises a future
        # explicit revision selection and the condensed replay events.
        annotations = {}
        for e in scenario["events"]:
            if e["type"] == "solution.decide" and e["payload"]["decision"] == "validated":
                annotations[e["id"]] = ["s1", "s2", "s3", "s4", "s5"]
            if e["type"] == "defect.resolve":
                annotations[e["id"]] = ["s1", "s2", "s3", "s4"]
        data = {"processId": self.registry.identity, "processVersion": "26.12.18",
                "scenes": [{"beatId": scenario["beats"][0]["id"], "activityId": "D.1", "artifactIds": []}],
                "jiraTransitions": annotations}
        route = PurePosixPath("journeys/example.html")
        with TemporaryDirectory() as temp:
            source = Path(temp) / "links.json"
            source.write_text(json.dumps(data))
            reports = {}
            rows = resolve_scene_links(source, scenario, self.registry, route, flow_reports=reports)
            self.assertTrue(rows)
            report = reports[scenario["id"]]
            self.assertEqual(report["processVersion"], "26.12.18")
            self.assertEqual(report["events"]["EV-023"]["stateId"], "s1")
            self.assertEqual(report["events"]["EV-023"]["columnId"], "products-fl2-ready")
            self.assertEqual(report["events"]["EV-093"]["workflowId"], "wf-initiative-products")
            broken = copy.deepcopy(scenario)
            next(e for e in broken["events"] if e["id"] == "EV-023")["payload"]["to"] = "Em produção"
            with self.assertRaisesRegex(ValueError, "EV-023"):
                resolve_scene_links(source, broken, self.registry, route)

    def test_every_published_example_preserves_revision(self):
        for path in sorted([*ROOT.glob("journeys/*.journey.json"), *ROOT.glob("journeys/*/journey.json")]):
            scenario = json.loads(path.read_text())["scenario"]
            source = sidecar_path(path)
            readers = self.registry if source.exists() else None
            reports = {}
            resolve_scene_links(source, scenario, readers, PurePosixPath("journeys/example.html"), flow_reports=reports)
            expected = (self.registry.readers[json.loads(source.read_text())["processVersion"]]
                        if source.exists() else None)
            self.assertEqual(reports[scenario["id"]]["status"],
                             "validated" if expected and expected.flow_management else "not-applicable")


if __name__ == "__main__":
    unittest.main()
