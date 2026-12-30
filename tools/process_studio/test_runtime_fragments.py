"""Verify the pilot moves the exact existing view, without rewriting its content."""
from hashlib import sha256
import json
from pathlib import Path
import re
import unittest

from tools.process_studio.catalog import ProcessCatalog

ROOT = Path(__file__).resolve().parents[2]


class RuntimeFragmentTests(unittest.TestCase):
    def test_current_views_preserved_and_initial_markup_reduced(self):
        registry = ROOT / "process-content/releases.json"
        original = ProcessCatalog(registry).current_readers[0]
        pilot = ProcessCatalog(registry).current_readers[0]
        old = original.playbook_body()
        pilot.runtime_details = True
        new = pilot.playbook_body()
        fragments = {str(route.relative_to(pilot.index.parent)): data
                     for route, data in pilot.files.items() if route.parent.name == "fragments"}
        self.assertTrue(fragments)
        urls = re.findall(r'data-fragment-url="([^"]+)"', new)
        self.assertEqual(set(urls), fragments.keys())
        self.assertEqual(len(urls), len(fragments))
        counts = {"station": 0, "entity": 0}
        for url, raw in fragments.items():
            self.assertEqual(url, f"fragments/{sha256(raw).hexdigest()}.json")
            data = json.loads(raw)
            self.assertEqual(data["processId"], pilot.process["id"])
            self.assertEqual(data["processVersion"], pilot.process["versao_proposta"])
            self.assertIn(data["html"], old)
            counts[data["kind"]] += 1
        self.assertEqual(counts["station"], len(pilot.macro_index))
        self.assertEqual(counts["entity"], len(pilot.roles) + len(pilot.artifacts) +
                         len(pilot.enablers) + len(pilot.flow_management.entities))
        self.assertLess(len(new.encode()), len(old.encode()))
        self.assertIn('data-document-navigation', new)
        self.assertNotIn('data-runtime-fragment', old)
        print(f"Mapa HTML: {len(old.encode())} -> {len(new.encode())} bytes; fragmentos {counts}")
