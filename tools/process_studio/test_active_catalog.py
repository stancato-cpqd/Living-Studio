"""Publication contracts independent of the number of official revisions."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.process_studio.catalog import ProcessCatalog
from tools.build_journey_site import build
from tools.process_studio.check_publication import check

ROOT = Path(__file__).resolve().parents[2]


class ActiveCatalogTests(unittest.TestCase):
    def test_empty_experience_and_declared_revisions_only(self):
        registry = ROOT / "process-content/releases.json"
        catalog = ProcessCatalog(registry)
        family, = catalog.registries.values()
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "empty"
            source.mkdir()
            site = root / "site"
            build(source, site, registry=registry)
            check(site, registry=registry)
            self.assertEqual(json.loads((site / "journeys/flsa-validation.json").read_text()), {})
            self.assertFalse(list((site / "journeys").glob("*.html")))
            self.assertIn("Nenhuma jornada publicada.", (site / "index.html").read_text())
            current = family.readers[family.current]
            self.assertTrue((site / current.index).is_file())
            self.assertEqual(set(family.readers), {p.name for p in (site / current.index.parent.parent).iterdir() if p.is_dir()})
