import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch, call

from tools.ci_pipeline import GROUPS, FULL_GROUPS, classify, critical, execute_plan, legacy_classify, plan, run, ROUTINE_GROUPS


class SelectionTests(unittest.TestCase):
    def test_unknown_empty_and_high_risk_fail_closed(self):
        for paths in ([], ["engine/compiler.py"], ["design-system/themes.css"],
                      [".github/workflows/journey-pages.yml"], ["process-content/releases.json"],
                      ["tools/ci_pipeline.py"], ["journeys/new.journey.json"]):
            self.assertEqual(classify(paths), ("complete", list(FULL_GROUPS)))

    def test_ordinary_presentation_and_documentation(self):
        paths = ["docs/BACKLOG.md", "skills/soft-glass-journey-author/SKILL.md",
                 "tools/process_studio/playbook.css", "tools/journey_player/journey_selector.js"]
        self.assertEqual(classify(paths), ("critical", []))
        self.assertEqual(classify(paths, True), ("complete", list(FULL_GROUPS)))

    def test_directed_union_and_shared_change(self):
        paths = ["process-content/operation-flows/26.12.15.json", "process-content/relevance/26.12.15.json"]
        profile, groups = classify(paths)
        self.assertEqual(profile, "targeted")
        self.assertEqual(set(groups), {"artifact-current", "relevance", "process-ui"})
        self.assertEqual(classify(paths + ["tools/process_studio/releases.py"])[0], "complete")

    def test_shadow_retains_legacy_checks(self):
        paths = ["tools/process_studio/playbook.css"]
        self.assertEqual(legacy_classify(paths), ("complete", list(FULL_GROUPS)))
        with patch("tools.ci_pipeline.subprocess.run") as git:
            git.return_value.returncode = 0
            git.return_value.stdout = paths[0] + "\0"
            fast = plan("base")
            shadow = plan("base", shadow=True)
        self.assertFalse(fast["regression"])
        self.assertEqual(fast["matrix"]["include"], [])
        self.assertTrue(shadow["regression"])
        self.assertEqual([g["group"] for g in shadow["matrix"]["include"]], list(FULL_GROUPS))

    def test_process_render_and_create_are_targeted(self):
        for path in ("tools/process_studio/reader.py", "tools/process_studio/classic.py"):
            self.assertEqual(set(classify([path])[1]), {"process-current", "process-ui", "contracts"})
        self.assertEqual(classify(["prototypes/create/src/App.tsx"]), ("targeted", ["create"]))
        self.assertEqual(classify(["prototypes/create/src/App.tsx", "engine/core.py"])[0], "complete")

    def test_historical_build_only_when_needed_and_shadow_covers_targeted(self):
        with patch("tools.ci_pipeline.subprocess.run") as git:
            git.return_value.returncode = 0
            git.return_value.stdout = "process-content/operation-flows/26.12.15.json\0"
            fast = plan("base")
            shadow = plan("base", shadow=True)
        self.assertFalse(fast["historical"])
        self.assertIn("artifact-current", fast["candidate_groups"])
        self.assertTrue(shadow["historical"])
        self.assertNotIn("artifact-current", [g["group"] for g in shadow["matrix"]["include"]])

    def test_create_present_full_and_deleted_fail_closed(self):
        with patch("tools.ci_pipeline.Path.is_file", return_value=True):
            full = plan("", force_full=True)
        self.assertIn("create", full["candidate_groups"])
        with patch("tools.ci_pipeline.subprocess.run") as git, patch("tools.ci_pipeline.Path.is_file", return_value=False):
            git.return_value.returncode = 0
            git.return_value.stdout = "prototypes/create/package.json\0engine/core.py\0"
            deleted = plan("base")
        self.assertIn("create", deleted["candidate_groups"])

    def test_targeted_groups_do_not_run_historical_trace(self):
        with patch("tools.ci_pipeline.journey") as journey, patch("tools.ci_pipeline.Path.is_dir", return_value=True):
            site = Path("/tmp/site")
            run("artifact-current", site)
            journey.assert_called_once_with("artifact_flow_site", site, "--current-only")
            journey.reset_mock()
            run("process-current", site)
            journey.assert_called_once_with("versions", site, "--engine", "chromium", "--theme", "light", "--current-only")

    def test_create_group_reuses_published_bundle(self):
        site = Path("/tmp/site")
        with patch("tools.ci_pipeline.command") as command, patch(
            "tools.ci_pipeline.shutil.copytree"
        ) as copy, patch("tools.ci_pipeline.py") as python:
            run("create", site)
        self.assertEqual(command.call_args_list, [
            call("npm", "--prefix", "prototypes/create/", "ci", "--no-audit", "--no-fund"),
            call("npm", "--prefix", "prototypes/create/", "--ignore-scripts", "test"),
        ])
        self.assertEqual([entry.args[0] for entry in copy.call_args_list],
                         [site / "create" / name for name in ("official", "validator", "pyodide")])
        python.assert_called_once_with("-m", "tools.process_studio.test_create_preview_browser", str(site))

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



    def test_routine_profiles_do_not_select_historical_or_webkit(self):
        cases = [
            ("docs/CI.md", []),
            ("tools/process_studio/reader.py", ["routine-versions"]),
            ("process-content/operation-flows/26.12.15.json", ["routine-versions", "routine-artifact"]),
            ("prototypes/create/src/App.tsx", ["routine-create"]),
            ("engine/core.py", list(ROUTINE_GROUPS)),
        ]
        for path, expected in cases:
            with self.subTest(path=path), patch("tools.ci_pipeline.subprocess.run") as git:
                git.return_value.returncode = 0
                git.return_value.stdout = path + "\0"
                selection = plan("base", routine=True)
                self.assertFalse(selection["historical"])
                self.assertFalse(selection["shadow"])
                self.assertEqual(selection["matrix"]["include"],
                                 [{"group": g, "browsers": "chromium"} for g in expected])
        self.assertTrue(plan("", force_full=True)["historical"])
        self.assertIn("smoke-webkit", plan("", force_full=True)["candidate_groups"])
        self.assertFalse(set(ROUTINE_GROUPS) & set(plan("", force_full=True)["candidate_groups"]))
        with self.assertRaises(ValueError):
            plan("", force_full=True, routine=True)

    def test_routine_browser_commands_are_desktop_only(self):
        site = Path("/tmp/site")
        with patch("tools.ci_pipeline.journey") as journey:
            run("routine-versions", site)
            run("routine-artifact", site)
            run("routine-relevance", site)
        self.assertEqual(journey.call_args_list, [
            call("versions", site, "--engine", "chromium", "--theme", "light", "--current-only", "--desktop-only"),
            call("artifact_flow_site", site, "--current-only", "--desktop-only"),
            call("relevance", site, "--desktop-only"),
        ])
        with patch("tools.ci_pipeline.py") as py, patch("tools.ci_pipeline.build"):
            critical(site)
            py.assert_called_with("tools/ci_smoke.py", site, "chromium", "--functional", "--desktop-only")
            critical(site, full=True)
            py.assert_called_with("tools/ci_smoke.py", site, "chromium", "--functional")

    def test_single_runner_stops_gate_on_failure(self):
        site = Path("/tmp/site")
        selection = {"matrix": {"include": [{"group": g} for g in ROUTINE_GROUPS]}}
        with patch("tools.ci_pipeline.run") as runner:
            execute_plan(selection, site)
            self.assertEqual(runner.call_args_list, [call(g, site) for g in ROUTINE_GROUPS])
        with patch("tools.ci_pipeline.run", side_effect=RuntimeError("failed")) as runner:
            with self.assertRaises(RuntimeError):
                execute_plan(selection, site)
            runner.assert_called_once_with(ROUTINE_GROUPS[0], site)
