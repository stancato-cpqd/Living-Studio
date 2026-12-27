"""Regression tests for formal authoring (no publication or renderer changes)."""
import copy
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from tools.process_studio.authoring import (digest_tree, preview, simulated_registry,
                                            validate_manifest, write)
from tools.process_studio.releases import Registry, load

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tools/process_studio/fixtures/process-author/oficina-bicicletas"


class AuthoringTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.family = self.root / "candidate"
        shutil.copytree(FIXTURE, self.family)
        self.manifest = validate_manifest(self.family)

    def test_candidate_isolated_and_optional_profiles(self):
        before = digest_tree(self.family)
        data = simulated_registry(self.family, self.manifest)
        self.assertEqual(digest_tree(self.family), before)
        self.assertEqual(data["currentVersion"], "26.12.1")
        staged = self.root / "staged"
        shutil.copytree(self.family, staged)
        write(staged / "releases.json", data)
        registry = Registry(staged / "releases.json")
        first, second = (registry.readers[v] for v in ("26.12.0", "26.12.1"))
        self.assertIsNone(first.flow_management)
        self.assertIsNotNone(second.flow_management)
        self.assertIsNone(second.flow_management.replay_policy)
        for reader in (first, second):
            self.assertFalse(reader.enablers)
            self.assertFalse(reader.mascot_profiles)
            self.assertFalse(reader.role_characters)
            self.assertTrue(reader.guides)
            self.assertEqual(set(reader.roles), {"ATD", "MEC", "RES"})
            self.assertEqual(len(reader.activities), 5)

    def test_reject_unsupported_approval_and_dangling_refs(self):
        path = self.family / "authoring.json"
        for mutation in (
            lambda d: d["gates"].update(normative={"status": "approved", "evidence": "inventada"}),
            lambda d: d["decisions"][0].update(state="confirmed"),
            lambda d: d["decisions"][0].update(sourceIds=["missing"]),
            lambda d: d["handoffs"][0].update(artifacts=["../outside.json"]),
            lambda d: d["handoffs"][0].update(revision="other"),
            lambda d: d["sources"][0].update(ref="sources/missing.md"),
        ):
            data = copy.deepcopy(self.manifest)
            mutation(data)
            write(path, data)
            with self.assertRaises(ValueError):
                validate_manifest(self.family)

    def test_reject_publication_and_collision(self):
        path = self.family / "releases.json"
        data = load(path)
        data["versions"][0].update(publicationStatus="published", publishedAt="2026-12-27")
        write(path, data)
        with self.assertRaisesRegex(ValueError, "não pode publicar"):
            simulated_registry(self.family, self.manifest)
        with self.assertRaises(ValueError):
            preview(self.family, self.family / "site", ROOT / "process-content/releases.json")

    def test_revision_preserves_historical_registry_and_source(self):
        old = self.root / "active"
        shutil.copytree(self.family, old)
        initial = load(old / "releases.json")
        initial["versions"] = [initial["versions"][0]]
        initial["versions"][0].update(publicationStatus="published", publishedAt="2026-12-27")
        initial["currentVersion"] = "26.12.0"
        write(old / "releases.json", initial)
        candidate = load(self.family / "releases.json")
        candidate["versions"][0] = initial["versions"][0]
        write(self.family / "releases.json", candidate)
        manifest = {**self.manifest, "mode": "revise", "revisions": [self.manifest["revisions"][1]]}
        self.assertEqual(simulated_registry(self.family, manifest, old / "releases.json")["currentVersion"], "26.12.1")
        original = digest_tree(old)
        source = self.family / "26.12.0/process.json"
        changed = load(source)
        changed["processo"]["nome"] = "Alteração no passado"
        write(source, changed)
        with self.assertRaisesRegex(ValueError, "snapshot publicado alterado"):
            simulated_registry(self.family, manifest, old / "releases.json")
        self.assertEqual(digest_tree(old), original)


if __name__ == "__main__":
    unittest.main()
