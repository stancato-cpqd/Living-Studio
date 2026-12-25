import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.ci_pipeline import GROUPS, classify, critical, legacy_classify, plan


class SelectionTests(unittest.TestCase):
    def test_unknown_empty_and_high_risk_fail_closed(self):
        for paths in ([], ["engine/compiler.py"], ["design-system/themes.css"],
                      [".github/workflows/journey-pages.yml"], ["process-content/releases.json"],
                      ["tools/ci_pipeline.py"], ["journeys/new.journey.json"]):
            self.assertEqual(classify(paths), ("complete", list(GROUPS)))

    def test_ordinary_presentation_and_documentation(self):
        paths = ["docs/BACKLOG.md", "skills/soft-glass-journey-author/SKILL.md",
                 "tools/process_studio/playbook.css", "tools/journey_player/journey_selector.js"]
        self.assertEqual(classify(paths), ("critical", []))
        self.assertEqual(classify(paths, True), ("complete", list(GROUPS)))

    def test_directed_union_and_shared_change(self):
        paths = ["process-content/operation-flows/26.12.15.json", "process-content/relevance/26.12.15.json"]
        profile, groups = classify(paths)
        self.assertEqual(profile, "targeted")
        self.assertEqual(set(groups), {"artifact", "relevance", "process-ui"})
        self.assertEqual(classify(paths + ["tools/process_studio/releases.py"])[0], "complete")

    def test_shadow_retains_legacy_checks(self):
        paths = ["tools/process_studio/playbook.css"]
        self.assertEqual(legacy_classify(paths), ("complete", list(GROUPS)))
        with patch("tools.ci_pipeline.subprocess.run") as git:
            git.return_value.returncode = 0
            git.return_value.stdout = paths[0] + "\0"
            fast = plan("base")
            shadow = plan("base", shadow=True)
        self.assertFalse(fast["regression"])
        self.assertEqual(fast["matrix"]["include"], [])
        self.assertTrue(shadow["regression"])
        self.assertEqual([g["group"] for g in shadow["matrix"]["include"]], list(GROUPS))

    def test_all_version_shards_present(self):
        for engine in ("chromium", "webkit"):
            for theme in ("light", "dark"):
                self.assertEqual(GROUPS[f"versions-{engine}-{theme}"], engine)

    def test_failed_build_prevents_browser_gate(self):
        with patch("tools.ci_pipeline.py") as command, patch(
                "tools.ci_pipeline.build", side_effect=subprocess.CalledProcessError(1, "build")
        ) as build:
            with self.assertRaises(subprocess.CalledProcessError):
                critical(Path("/tmp/not-used"), "base")
        build.assert_called_once_with(Path("/tmp/not-used"), "base")
        # Only pre-build validator commands were called, not the smoke.
        self.assertEqual(command.call_count, 2)
