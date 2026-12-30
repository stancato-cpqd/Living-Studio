"""Prevent disappearance of the approved RACI in subsequent releases."""
from tools.process_studio.historical_fixture import historical_root
import json
from pathlib import Path
import tempfile
import unittest

from tools.process_studio.activity_focus import activity_focus
from tools.process_studio.adapter import read_process
from tools.process_studio.playbook import phase_detail
from tools.process_studio.raci import matrix_body
from tools.process_studio.reader import ProcessReader
from tools.process_studio.releases import published, validate_raci_continuity

ROOT = historical_root() / "process-content"


class RaciContinuityTests(unittest.TestCase):
    def test_registry_rejects_successor_without_explicit_raci(self):
        versions = {
            "26.12.15": {},
            "26.12.16": {"previousVersion": "26.12.15"},
            "26.12.17": {"previousVersion": "26.12.16"},
            "26.12.18": {"previousVersion": "26.12.17"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "raci").mkdir()
            validate_raci_continuity(versions, root)  # before introduction of RACI
            (root / "raci/26.12.16.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, r"26\.12\.17: falta raci/26\.12\.17"):
                validate_raci_continuity(versions, root)
            (root / "raci/26.12.17.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, r"26\.12\.18: falta raci/26\.12\.18"):
                validate_raci_continuity(versions, root)
            (root / "raci/26.12.18.json").write_text("{}")
            validate_raci_continuity(versions, root)

    def test_published_profiles_preserve_accountability_and_derived_execution(self):
        registry = json.loads((ROOT / "releases.json").read_text())
        versions = published(registry)
        validate_raci_continuity(versions, ROOT)
        expected = None
        compared = ["26.12.16", "26.12.17"]
        if "26.12.18" in versions:
            compared.append("26.12.18")
        for version in compared:
            with self.subTest(version=version):
                model, report = read_process(ROOT / version / "process.json")
                reader = ProcessReader(model)
                self.assertEqual(len(reader.activity_index), 32)
                self.assertEqual(len(reader.activities), 34)
                self.assertEqual(len(reader.roles), 12)
                self.assertEqual(len(reader.accountable), 34)
                self.assertIn("sha256_raci", report)
                self.assertEqual(reader.accountable["I.3"], "REV")
                current = (
                    reader.accountable, reader.raci_notes,
                    {aid: {field: focus[field] for field in (
                        "executors", "conditional_executors", "decisions")}
                     for aid, activity in reader.activities.items()
                     for focus in [activity_focus(activity, reader.artifacts, reader.roles)]},
                )
                if expected is None:
                    expected = current
                else:
                    self.assertEqual(current, expected)
                self.assertIsNotNone(reader.raci_page)
                self.assertIn(("RACI", reader.raci_page), reader.navigation)
                matrix = matrix_body(reader)
                for aid in reader.activities:
                    self.assertIn(f'id="raci-{aid}"', matrix)
                self.assertIn("C (consultado) e I (informado) estão a definir.", matrix)
                phase = phase_detail(reader, "I", 5, len(reader.macros))
                activity = phase.split('data-search-activity="I.3"', 1)[1].split('</details></li>', 1)[0]
                self.assertIn('class="phase-role-accountable"', activity)
                self.assertIn("Revisor técnico avalia as alterações", activity)


if __name__ == "__main__":
    unittest.main()
