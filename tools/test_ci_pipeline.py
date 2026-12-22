import unittest
from tools.ci_pipeline import BASE_GROUPS, GROUPS, classify


class SelectionTests(unittest.TestCase):
    def test_unknown_empty_and_critical_fail_closed(self):
        for paths in ([], ["engine/compiler.py"], ["design-system/themes.css"],
                      [".github/workflows/journey-pages.yml"], ["process-content/releases.json"],
                      ["tools/ci_pipeline.py"], ["journeys/new.journey.json"]):
            self.assertEqual(classify(paths), ("complete", list(GROUPS)))

    def test_quick_and_forced(self):
        paths = ["docs/BACKLOG.md", "skills/soft-glass-journey-author/SKILL.md"]
        self.assertEqual(classify(paths), ("quick", list(BASE_GROUPS)))
        self.assertEqual(classify(paths, True), ("complete", list(GROUPS)))

    def test_directed_union_and_shared_change(self):
        paths = ["process-content/operation-flows/26.12.15.json", "process-content/relevance/26.12.15.json"]
        profile, groups = classify(paths)
        self.assertEqual(profile, "targeted")
        self.assertTrue(set(BASE_GROUPS) | {"artifact", "relevance", "process-ui"} <= set(groups))
        self.assertEqual(classify(paths + ["tools/process_studio/releases.py"])[0], "complete")

    def test_all_version_shards_present(self):
        for engine in ("chromium", "webkit"):
            for theme in ("light", "dark"):
                self.assertEqual(GROUPS[f"versions-{engine}-{theme}"], engine)
        self.assertIn("artifact", GROUPS)
