"""Exercise opt-in assembly without requiring the historical journey compiler."""

import json
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools.build_journey_site import build
from tools.journey_player.build import apply_process_link
from tools.journey_player.process_links import read_scene_links, resolve_scene_links
from tools.process_studio.adapter import read_process
from tools.process_studio.reader import ProcessReader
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
        self.assertTrue((output / "favicon.png").is_file())
        self.assertIn('rel="icon" type="image/png" sizes="32x32" href="favicon.png"',
                      (output / "index.html").read_text(encoding="utf-8"))

    def test_combined_build_links_both_modules_under_the_same_site(self):
        output = self.root / "combined"
        build(self.source, output, process_source=self.process)
        entry = "processes/emprestimos/2.0/index.html"
        self.assertIn(f'data-entry-map href="{entry}">Explorar processo', (output / "index.html").read_text(encoding="utf-8"))
        self.assertIn('href="../../../index.html">Jornadas</a>', (output / entry).read_text(encoding="utf-8"))
        classic = (output / "processes/emprestimos/2.0/secoes/reservas.html").read_text(encoding="utf-8")
        self.assertNotIn('href="../../../../index.html">Jornadas</a>', classic)
        self.assertIn('href="../../../../index.html" aria-label="Início do Living Studio"', classic)
        self.assertIn('href="../indice.html" aria-current="page">Processos</a>', classic)
        self.assertIn('href="../../../../favicon.png"',
                      (output / "processes/emprestimos/2.0/secoes/reservas.html").read_text(encoding="utf-8"))
        self.assertTrue((output / "journeys").is_dir())
        self.assertFalse((output / "processes/emprestimos/index.html").exists())
        self.assertEqual(sorted(p.name for p in output.rglob("*.json")), ["flsa-validation.json", "indice-busca.json", "site-version.json"])
        self.assertEqual(json.loads((output / "journeys/flsa-validation.json").read_text()), {})
        version = json.loads((output / "site-version.json").read_bytes())["version"]
        self.assertRegex(version, r"^[a-f0-9]{32}$")
        self.assertIn(f'src="../../../site-update.js?v={version}" data-site-version="{version}"',
                      (output / entry).read_text(encoding="utf-8"))
        self.assertIn(f'src="site-update.js?v={version}" data-site-version="{version}"',
                      (output / "index.html").read_text(encoding="utf-8"))

    def test_institutional_catalog_uses_formal_identity_not_title_or_current_version(self):
        from tools.journey_player.institutional_entry import catalog_model, write_entry, journey_metadata
        model, _ = read_process(self.process)
        reader = ProcessReader(model)
        def card(key, bindings):
            meta = journey_metadata({"beats": [{"id": "B-01", "text": "Teste de narrativa"}]}, None)
            meta["bindings"] = bindings
            return ("Empréstimos", "Uma demonstração", key, "", "violet", "Título", "Descrição", None, meta)
        cards = [card("historical", [{"processId": "emprestimos", "processVersion": "1.0"}]),
                 card("free", []), card("other", [{"processId": "outro", "processVersion": "2.0"}])]
        processes, journeys = catalog_model(cards, reader)
        self.assertEqual(len(processes), 1)
        self.assertEqual(len(journeys), 3)
        self.assertEqual(processes[0]["version"], "2.0")
        historical = next(j for j in journeys if j["id"] == "historical")
        self.assertEqual(historical["contexts"][0]["version"], "1.0")
        self.assertEqual(historical["passages"][0]["href"], "journeys/historical.html?cena=B-01")
        output = self.root / "catalog"
        output.mkdir()
        write_entry(output, cards, process_reader=reader)
        html = (output / "index.html").read_text(encoding="utf-8")
        self.assertEqual(html.count('data-entry-journey="historical"'), 1)
        self.assertNotIn('data-entry-journey="free"', html)
        self.assertNotIn('data-entry-journey="other"', html)
        self.assertIn('Processo v1.0', html)
        self.assertIn('data-entry-map href="processes/emprestimos/2.0/index.html"', html)

    def test_failed_combined_build_leaves_no_incomplete_site(self):
        output = self.root / "failed"
        with patch("tools.build_journey_site.write_process_files", side_effect=OSError("Falha de escrita")):
            with self.assertRaisesRegex(OSError, "Falha de escrita"):
                build(self.source, output, process_source=self.process)
        self.assertFalse(output.exists())
        self.assertEqual(list(self.root.glob(".living-studio-*")), [])

    def test_published_build_applies_release_state_to_the_versioned_source_in_memory(self):
        output = self.root / "published"
        release = self.root / "release.json"
        original = self.process.read_bytes()
        metadata = {"process_id": "emprestimos", "process_version": "2.0", "state": "processo_vigente"}
        release.write_text(json.dumps(metadata), encoding="utf-8")
        build(self.source, output, process_source=self.process, process_release=release)
        markdown = output / "processes/emprestimos/2.0/documentacao.md"
        self.assertIn("Versão vigente", markdown.read_text(encoding="utf-8"))
        self.assertEqual(self.process.read_bytes(), original)

        metadata["process_version"] = "2.1"
        release.write_text(json.dumps(metadata), encoding="utf-8")
        invalid_output = self.root / "wrong-release"
        with self.assertRaisesRegex(ValueError, "versão.*registro de publicação"):
            build(self.source, invalid_output, process_source=self.process, process_release=release)
        self.assertFalse(invalid_output.exists())

    def test_stable_process_route_follows_the_validated_release(self):
        data = json.loads(self.process.read_text(encoding="utf-8"))
        release = self.root / "release.json"
        route = Path("processes/emprestimos")
        for version in ("2.0", "2.1"):
            with self.subTest(version=version):
                data["processo"]["versao_proposta"] = version
                self.process.write_text(json.dumps(data), encoding="utf-8")
                release.write_text(json.dumps({
                    "process_id": "emprestimos", "process_version": version, "state": "processo_vigente",
                }), encoding="utf-8")
                output = self.root / version
                build(self.source, output, process_source=self.process, process_release=release)

                redirect = (output / route / "index.html").read_text(encoding="utf-8")
                self.assertIn(f'http-equiv="refresh" content="0; url={version}/index.html"', redirect)
                self.assertIn(f'href="{version}/index.html"', redirect)
                self.assertTrue((output / route / version / "index.html").is_file())

    def test_profile_by_itself_does_not_activate_process_studio(self):
        output = self.root / "invalid"
        with self.assertRaisesRegex(ValueError, "--map-profile requer --process-source"):
            build(self.source, output, map_profile=self.root / "profile.json")
        self.assertFalse(output.exists())

    def test_resolves_versioned_scene_links_in_both_directions(self):
        data = json.loads(self.process.read_text(encoding="utf-8"))
        data["indices_semanticos"]["macroatividades"] = [{
            "macroatividade_id": "FILA", "secao_id": "reservas",
            "subatividades": [{"atividade_id": "ENTRAR", "heading_bloco_id": "regra"}],
        }]
        self.process.write_text(json.dumps(data), encoding="utf-8")
        model, _ = read_process(self.process)
        reader = ProcessReader(model)
        activity = reader.activities["ENTRAR"]
        artifact = activity["fluxo_artefatos"][0]["artefato_id"]
        manifest = self.root / "demo.process-links.json"
        scenario = {"id": "demo", "title": "Jornada de teste", "beats": [{"id": "B-001"}]}
        row = {"beatId": "B-001", "activityId": "ENTRAR", "artifactIds": [artifact]}
        body = {"processId": "emprestimos", "processVersion": "2.0", "scenes": [row]}
        manifest.write_text(json.dumps(body), encoding="utf-8")
        route = PurePosixPath("journeys/demo.html")

        rows = resolve_scene_links(manifest, scenario, reader, route)
        self.assertEqual(rows[0][:4], ("B-001", "ENTRAR", reader.section_pages["reservas"], "regra"))
        _, pages, static = reader.render_bundle()
        self.assertIn("journey-process-links.js", static)
        for target in (reader.section_pages["reservas"], reader.artifact_pages[artifact]):
            self.assertIn("journeys/demo.html?cena=B-001&amp;skipTour=1", pages[target])

        for change, message in [
            ({"processVersion": "2.1"}, "processo e versão"),
            ({"scenes": [{**row, "activityId": "OUTRA"}]}, "atividade sem âncora"),
            ({"scenes": [{**row, "artifactIds": ["OUTRO"]}]}, "artefato inexistente"),
            ({"scenes": [{**row, "beatId": "B-002"}]}, "cena sem destino"),
            ({"scenes": [row, row]}, "cena duplicada"),
        ]:
            with self.subTest(change=change):
                manifest.write_text(json.dumps({**body, **change}), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, message):
                    resolve_scene_links(manifest, scenario, reader, route)

    def test_missing_manifest_keeps_existing_journey_unlinked(self):
        self.assertIsNone(read_scene_links(self.root / "absent.process-links.json", {}))

    def test_process_link_is_relative_from_journey_pages(self):
        original = (b'<head></head><div class="shell"><button id="soundSettings">Tema</button>'
                    b'<button class="rail-btn" id="help">?</button></div>')
        entry = PurePosixPath("processes/emprestimos/2.0/index.html")
        result = apply_process_link(original, entry)
        self.assertIn(b'href="../processes/emprestimos/2.0/index.html">Processos</a>', result)
        self.assertIn(b'class="studio-global-bar"', result)
        self.assertIn(b'href="../index.html" aria-current="page">Jornadas</a>', result)
        self.assertEqual(result.count(b'id="soundSettings"'), 1)
        self.assertEqual(result.count(b'id="help"'), 1)
        bar, shell = result.split(b'<div class="shell">', 1)
        self.assertIn(b'id="help" class="studio-help"', bar)
        self.assertNotIn(b'id="help"', shell)


if __name__ == "__main__":
    unittest.main()

