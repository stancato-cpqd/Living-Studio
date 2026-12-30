"""Independent process families, exercised with temporary fictitious sources."""
from contextlib import chdir
from io import BytesIO
import multiprocessing
from zipfile import ZipFile
import json
import subprocess
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
import unittest

from tools.build_journey_site import build
from tools.journey_player.process_links import resolve_scene_links
from tools.process_studio.catalog import ProcessCatalog, registry_paths
from tools.process_studio.classic import contain_links
from tools.process_studio.check_publication import check, check_history
from tools.process_studio.test_adapter import document


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def family(root, identity, title):
    rows = []
    for version in ("26.12.0", "26.12.1"):
        row = dict(version=version, publicationStatus="published", publishedAt="2026-12-26")
        if rows:
            row["previousVersion"] = rows[-1]["version"]
        rows.append(row)
        source = document()
        source["processo"].update(id=identity, nome=title, versao_proposta=version)
        source["estrutura"]["navegacao"][0]["titulo"] = "Operação"
        source["estrutura"]["secoes"][0]["titulo"] = title
        source["estrutura"]["blocos"]["regra"]["texto"] = f"Orientação própria: {title} {version}"
        macro = source["catalogo"]["macroatividades"][0]
        macro["nome"] = "Organizar pedidos"
        macro["subatividades"][0]["nome"] = "Registrar pedido"
        source["catalogo"]["artefatos"][0]["nome"] = "Pedido"
        source["indices_semanticos"]["macroatividades"] = [
            {"macroatividade_id": "FILA", "secao_id": "reservas", "objetivo_bloco_ids": ["regra"],
             "subatividades": [{"atividade_id": "ENTRAR", "heading_bloco_id": "regra",
                                "conteudo_bloco_ids": ["regra"]}]}
        ]
        write(root / version / "process.json", source)
        write(root / version / "map.json", {"schema_version": 1,
              "processo": {"id": identity, "versao": version}, "rig_artboard": [1, 1],
              "effects_artboard": [1, 1], "stations": []})
        write(root / version / "changelog.json",
              {"summary": f"Revisão {title}", "motivation": "", "impacts": [], "transition": []})
    rows.append({"version": "26.12.2", "publicationStatus": "review"})
    write(root / "releases.json", {"schemaVersion": 1, "processId": identity,
          "versioning": "calver", "currentVersion": "26.12.1", "versions": rows})


class CatalogTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "journeys"
        self.source.mkdir()
        family(self.root / "library", "emprestimos", "Empréstimos")
        family(self.root / "events", "eventos", "Eventos")
        self.path = self.root / "catalog.json"
        self.data = {"schemaVersion": 1, "processes": [
            {"processId": "emprestimos", "registry": "library/releases.json"},
            {"processId": "eventos", "registry": "events/releases.json"},
        ]}
        write(self.path, self.data)

    def test_independent_families_and_exact_journey_resolution(self):
        catalog = ProcessCatalog(self.path)
        self.assertEqual(catalog.index, PurePosixPath("index.html"))
        for identity in ("emprestimos", "eventos"):
            context = {"processId": identity, "processVersion": "26.12.0"}
            scenario = {"id": identity, "title": identity,
                        "beats": [{"id": "b", "kind": "dialogue"}]}
            link = self.root / f"{identity}.json"
            write(link, {**context, "scenes": [{"beatId": "b", "activityId": "ENTRAR",
                                                "artifactIds": ["PEDIDO"]}]})
            route = PurePosixPath("journeys", identity + ".html")
            rows = resolve_scene_links(link, scenario, catalog, route)
            self.assertEqual(rows[0][2], PurePosixPath("processes", identity, "26.12.0", "secoes/reservas.html"))
            self.assertEqual(catalog.journey_entry(identity), PurePosixPath("processes", identity, "26.12.1/index.html"))
            reader = catalog.lookup(context)
            self.assertIn(route, [r[0] for r in reader.journey_activities["ENTRAR"]])
            self.assertIsNone(reader.flow_management)
            self.assertFalse(reader.enablers)
        with self.assertRaises(ValueError):
            catalog.lookup({"processId": "ausente", "processVersion": "26.12.0"})
        with self.assertRaises(ValueError):
            catalog.lookup({"processId": "eventos", "processVersion": "26.12.2"})

        # Promote/rollback only one family; equal version numbers are not global.
        releases = self.root / "events/releases.json"
        data = json.loads(releases.read_text())
        data["currentVersion"] = "26.12.0"
        write(releases, data)
        catalog = ProcessCatalog(self.path)
        self.assertEqual(catalog.registries["emprestimos"].current, "26.12.1")
        self.assertEqual(catalog.registries["eventos"].current, "26.12.0")

    def test_classic_link_containment_respects_root_components(self):
        catalog = ProcessCatalog(self.path)
        registry = catalog.registries["eventos"]
        reader = registry.readers[registry.current]
        page = reader.index.with_name("overview.html")
        html = contain_links(reader, page, (
            '<a href="../26.12.0/valid.html">valid</a>'
            '<a href="../26.12.0-other/invalid.html">prefix</a>'
            '<a href="%2e%2e/%2e%2e/emprestimos/26.12.0/index.html">escape</a>'
            '<a href="https://example.invalid/">external</a>'
            '<a href="#local">local</a>'
        ))
        self.assertIn('<a href="../26.12.0/valid.html">valid</a>', html)
        self.assertIn('<a href="#local">local</a>', html)
        for label in ("prefix", "escape", "external"):
            self.assertIn(f'>{label}</span>', html)

    @unittest.skipUnless("fork" in multiprocessing.get_all_start_methods(), "POSIX render workers")
    def test_parallel_render_preserves_all_routes_and_content(self):
        def render(workers):
            catalog = ProcessCatalog(self.path)
            # Include a semantic journey reference before rendering histories.
            context = {"processId": "eventos", "processVersion": "26.12.0"}
            scenario = {"id": "example", "title": "Example", "beats": [{"id": "b", "kind": "dialogue"}]}
            link = self.root / "parallel-link.json"
            write(link, {**context, "scenes": [{"beatId": "b", "activityId": "ENTRAR",
                                               "artifactIds": ["PEDIDO"]}]})
            resolve_scene_links(link, scenario, catalog, PurePosixPath("journeys/example.html"))
            files, assets = catalog.render(relationship_map=True, workers=workers)
            # ZIP timestamps are generated at build time; compare entry contents.
            for route, value in list(files.items()):
                if route.suffix == ".zip":
                    with ZipFile(BytesIO(value)) as archive:
                        files[route] = [(name, archive.read(name)) for name in archive.namelist()]
            return files, assets

        self.assertEqual(render(1), render(2))

    def test_two_process_build_catalog_history_and_publication(self):
        output = self.root / "site"
        build(self.source, output, registry=self.path)
        check(output, registry=self.path)
        html = (output / "index.html").read_text()
        self.assertNotIn("data-entry-create", html)
        self.assertFalse((output / "create").exists())
        self.assertIn('data-entry-process="emprestimos"', html)
        self.assertIn('data-entry-process="eventos"', html)
        self.assertEqual(html.count("Nenhuma jornada publicada."), 2)
        for identity, title, other in (("emprestimos", "Empréstimos", "Eventos"),
                                        ("eventos", "Eventos", "Empréstimos")):
            root = output / "processes" / identity
            self.assertIn('url=26.12.1/index.html', (root / "index.html").read_text())
            self.assertFalse((root / "26.12.2").exists())
            current = root / "26.12.1"
            page = (current / "index.html").read_text()
            self.assertIn(title, page)
            self.assertNotIn(f"Orientação própria: {other}", page)
            self.assertNotIn("data-map-mascot=", page)
            self.assertNotIn("gestao-fluxo/index.html", page)
            history = (current / "historico.html").read_text()
            self.assertIn(f"Revisão {title}", history)
            self.assertNotIn(f"Revisão {other}", history)
            self.assertIn("data-release-notice", (root / "26.12.0/index.html").read_text())
            self.assertIn(title, (current / "indice-busca.json").read_text())

    def test_create_publication_requires_complete_bundle_and_preserves_bytes(self):
        output = self.root / "site-with-create"
        dist = self.root / "create-dist"
        dist.mkdir()
        with self.assertRaisesRegex(ValueError, "Build Create incompleto"):
            build(self.source, output, registry=self.path, create_dist=dist)
        self.assertFalse(output.exists())
        files = {
            "index.html": b"<html><head></head><body>Create</body></html>",
            "official/manifest.json": b"{}",
            "official/package.json": b"{}",
            "validator/base.json": b"{}",
            "pyodide/pyodide.asm.wasm": b"wasm",
            "candidate-explore/sw.js": b"// scoped worker",
        }
        for name, content in files.items():
            path = dist / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        with self.assertRaisesRegex(ValueError, "--create-dist requer --registry"):
            build(self.source, output, create_dist=dist)
        build(self.source, output, registry=self.path, create_dist=dist)
        html = (output / "index.html").read_text()
        self.assertNotIn("data-entry-create", html)
        self.assertNotIn('href="create/"', html)
        self.assertEqual(
            {p.relative_to(output / "create").as_posix(): p.read_bytes()
             for p in (output / "create").rglob("*") if p.is_file()}, files)

    def test_profiles_and_optional_features_are_explicit_and_revision_bound(self):
        from tools.process_studio.adapter import read_process
        from tools.process_studio.experience import validate_experience

        root = self.root / "events"
        source = root / "26.12.1/process.json"
        data = json.loads(source.read_text())
        data["catalogo"]["papeis"] = [{"id": "AT", "nome": "Organizador"}]
        data["estrutura"]["blocos"]["regra"]["texto"] = "IA-assisted: texto da equipe, não é ficha obrigatória."
        write(source, data)
        (root / "26.12.1/map.json").unlink()
        enabler = {"id": "jatai", "nome": "Apoio local", "descricao": "Orientação da equipe",
                   "proposito": "Apoiar eventos", "orientacao": "Consultar quando preciso",
                   "capacidades": ["Consulta"], "beneficios": ["Compreensão"],
                   "indicadores": ["Satisfação"], "icone": "blocks", "tom": "neutral"}
        write(source.with_name("enablers.json"), {
            "processo_id": "eventos", "versao": "26.12.1", "habilitadores": [enabler],
            "ganhos": {"ENTRAR": {"jatai": "Apoio específico da equipe de eventos."}}
        })
        # Without a profile, even a coincidentally equal enabler ID adds no mascot.
        catalog = ProcessCatalog(self.path)
        reader = catalog.lookup({"processId": "eventos", "processVersion": "26.12.1"})
        self.assertEqual(set(reader.roles), {"AT"})
        self.assertFalse(reader.role_characters)
        self.assertEqual(set(reader.enablers), {"jatai"})
        self.assertFalse(reader.mascot_profiles)
        self.assertFalse(reader.enabler_ai_blocks)
        self.assertIn("regra", reader.activity_parts(["regra"])[0])
        files, _ = reader.render_bundle()[1:]
        self.assertNotIn("data-map-mascot=", files[reader.index])
        self.assertIn("Apoio local", files[reader.index])

        # Configure an explicit local policy. No renderer code or other family changes.
        profile = {"schemaVersion": 1, "processId": "eventos",
                   "revisions": {"26.12.1": "local"},
                   "profiles": {"local": {
                       "activityFocus": {"ENTRAR": {"inputs": ["PEDIDO"]}},
                       "mascots": {"jatai": {"character": "architect", "side": 1,
                           "motion": "steady", "scale": 80, "animationDelay": 0,
                           "highlight": "#aabbcc80"}}
                   }}}
        write(root / "experience.json", profile)
        catalog = ProcessCatalog(self.path)
        reader = catalog.lookup({"processId": "eventos", "processVersion": "26.12.1"})
        files, _ = reader.render_bundle()[1:]
        self.assertIn('data-mascot-motion="steady"', files[reader.index])
        self.assertIn('data-mascot-highlight="#aabbcc80"', files[reader.index])
        self.assertFalse(catalog.lookup({"processId": "eventos", "processVersion": "26.12.0"}).mascot_profiles)
        self.assertFalse(catalog.lookup({"processId": "emprestimos", "processVersion": "26.12.1"}).mascot_profiles)
        model, report = read_process(source)
        self.assertIn("sha256_experience", report)
        policy = profile["profiles"]["local"]
        policy["activityFocus"]["ENTRAR"] = {"results": ["PEDIDO"]}
        with self.assertRaisesRegex(ValueError, "direção correspondente"):
            validate_experience(model, profile)
        policy["activityFocus"] = {}
        policy["mascots"]["jatai"]["character"] = "unknown"
        with self.assertRaisesRegex(ValueError, "personagem desconhecido"):
            validate_experience(model, profile)

    def test_catalog_rejects_ambiguous_paths_and_ids(self):
        for row in (
            {"processId": "EMPRESTIMOS", "registry": "events/releases.json"},
            {"processId": "eventos", "registry": "library/releases.json"},
            {"processId": "eventos", "registry": "../events/releases.json"},
            {"processId": "outro", "registry": "events/releases.json"},
            {"processId": "eventos", "registry": "/events/releases.json"},
            {"processId": "static", "registry": "events/releases.json"},
        ):
            with self.subTest(row=row):
                write(self.path, {**self.data, "processes": [self.data["processes"][0], row]})
                with self.assertRaises(ValueError):
                    registry_paths(self.path)


    def test_history_protects_snapshots_of_each_family(self):
        def git(*args):
            return subprocess.check_output(["git", *args], text=True, stderr=subprocess.PIPE).strip()

        with chdir(self.root):
            git("init", "-q")
            git("config", "user.name", "Fixture")
            git("config", "user.email", "fixture@example.invalid")
            binding = {"processId": "eventos", "processVersion": "26.12.0", "catalogId": "local"}
            write(self.root / "events/flow-management/26.12.0.json", binding)
            policy_path = self.root / "events/flow-management/replay/local.json"
            policy = {"revisions": ["26.12.0"], "id": "local", "metricsLevel": "OPS"}
            write(policy_path, policy)
            git("add", ".")
            git("commit", "-qm", "Baseline catalog")
            base = git("rev-parse", "HEAD")
            paths = registry_paths(self.path)
            check_history(paths, self.path, base)

            # A shared replay policy can opt into a later revision, but existing
            # effective settings cannot be rewritten or inherited implicitly.
            write(policy_path, {**policy, "revisions": ["26.12.0", "26.12.1"]})
            check_history(paths, self.path, base)
            write(policy_path, {**policy, "metricsLevel": "OTHER"})
            with self.assertRaisesRegex(ValueError, "Política de replay publicada alterada"):
                check_history(paths, self.path, base)
            write(policy_path, policy)

            # Independent currentVersion is movable, published snapshots aren't.
            second = self.root / "events/releases.json"
            data = json.loads(second.read_text())
            data["currentVersion"] = "26.12.0"
            write(second, data)
            git("add", ".")
            git("commit", "-qm", "Promote previous revision")
            check_history(paths, self.path, base)

            source = self.root / "events/26.12.0/process.json"
            data = json.loads(source.read_text())
            data["processo"]["nome"] = "Alteração retroativa"
            write(source, data)
            git("add", ".")
            git("commit", "-qm", "Change archived source")
            with self.assertRaises(subprocess.CalledProcessError):
                check_history(paths, self.path, base)

            write(self.path, {**self.data, "processes": [self.data["processes"][0]]})
            with self.assertRaisesRegex(ValueError, "histórico removido"):
                check_history(registry_paths(self.path), self.path, base)

    def test_legacy_registry_still_opens_as_single_family(self):
        catalog = ProcessCatalog(self.root / "library/releases.json")
        self.assertEqual(len(catalog.current_readers), 1)
        self.assertEqual(catalog.index, PurePosixPath("processes/emprestimos/26.12.1/index.html"))
