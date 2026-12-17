"""Exercise opt-in assembly without requiring the historical journey compiler."""

import json
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools.build_journey_site import build
from tools.journey_player.build import apply_process_link
from tools.process_studio.test_adapter import document


class SiteIntegrationTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / "journeys"
        self.source.mkdir()
        data = document()
        data["estrutura"]["navegacao"][0]["titulo"] = "Operação"
        data["estrutura"]["secoes"][0]["titulo"] = "Reservas"
        data["catalogo"]["macroatividades"][0]["nome"] = "Organizar empréstimos"
        data["catalogo"]["macroatividades"][0]["subatividades"][0]["nome"] = "Registrar pedido"
        data["catalogo"]["artefatos"][0]["nome"] = "Pedido de empréstimo"
        self.process = self.root / "source.json"
        self.process.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_default_build_keeps_the_journey_entry_without_processes(self):
        output = self.root / "default"
        build(self.source, output)
        self.assertFalse((output / "processes").exists())
        self.assertIn("Nenhuma jornada publicada.", (output / "index.html").read_text(encoding="utf-8"))
        self.assertTrue((output / ".nojekyll").is_file())

    def test_combined_build_links_both_modules_under_the_same_site(self):
        output = self.root / "combined"
        build(self.source, output, process_source=self.process)
        entry = "processes/emprestimos/2.0/index.html"
        self.assertIn(f'href="{entry}">Processos</a>', (output / "index.html").read_text(encoding="utf-8"))
        self.assertIn('href="../../../index.html">Jornadas</a>', (output / entry).read_text(encoding="utf-8"))
        self.assertIn(
            'href="../../../../index.html">Jornadas</a>',
            (output / "processes/emprestimos/2.0/secoes/reservas.html").read_text(encoding="utf-8"),
        )
        self.assertTrue((output / "journeys").is_dir())
        self.assertEqual(sorted(p.name for p in output.rglob("*.json")), ["atividades-simulacao.json", "indice-busca.json"])

    def test_failed_combined_build_leaves_no_incomplete_site(self):
        output = self.root / "failed"
        with patch("tools.build_journey_site.write_process_files", side_effect=OSError("Falha de escrita")):
            with self.assertRaisesRegex(OSError, "Falha de escrita"):
                build(self.source, output, process_source=self.process)
        self.assertFalse(output.exists())
        self.assertEqual(list(self.root.glob(".living-studio-*")), [])

    def test_profile_by_itself_does_not_activate_process_studio(self):
        output = self.root / "invalid"
        with self.assertRaisesRegex(ValueError, "--map-profile requer --process-source"):
            build(self.source, output, map_profile=self.root / "profile.json")
        self.assertFalse(output.exists())

    def test_process_link_is_relative_from_journey_pages(self):
        original = b'<head></head><header><div class="top-actions"></div></header>'
        entry = PurePosixPath("processes/emprestimos/2.0/index.html")
        result = apply_process_link(original, entry)
        self.assertIn(b'href="../processes/emprestimos/2.0/index.html">Processos</a>', result)
        self.assertIn(b'<div class="top-actions"><a ', result)


if __name__ == "__main__":
    unittest.main()
