"""Publish a data-only view of validated, published process revisions (#181)."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from jsonschema import Draft202012Validator

from tools.process_studio.catalog import ProcessCatalog
from tools.process_studio.preview import segment

CONTRACTS = Path(__file__).resolve().parents[2] / "contracts"
DIRECTORY = "process-data"


def encode(data):
    # Preserve semantic array and catalog order. No timestamps or source paths.
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def validator(name):
    return Draft202012Validator(json.loads((CONTRACTS / f"{name}.schema.json").read_text(encoding="utf-8")))


def store(root, path, content):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        if target.read_bytes() != content:
            raise ValueError(f"Colisão de recurso: {path}")
    else:
        target.write_bytes(content)


def revision_data(reader, root):
    """Use the same normalized objects and extensions that feed the current UI.

    Called before HTML rendering: reader.files contains only validated resources
    (images, portraits, map art and guide files). Binary bytes are addressed by
    hash, not duplicated in every revision JSON.
    """
    assets = {}
    for route, content in reader.files.items():
        if not isinstance(content, bytes):
            continue  # Guide Markdown is carried in the guide record.
        relative = route.relative_to(reader.index.parent)
        if ".." in relative.parts or relative.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".gif"}:
            raise ValueError(f"Recurso de processo inválido: {relative}")
        digest = sha256(content).hexdigest()
        path = f"assets/{digest}{relative.suffix.lower()}"
        store(root, path, content)
        assets[relative.as_posix()] = {"url": path, "sha256": digest}

    # Keep the normative catalog and its presentation overrides distinct.
    artifact_display = {row["id"]: reader.artifacts[row["id"]]
                        for row in reader.catalog["artefatos"]
                        if reader.artifacts[row["id"]] != row}
    enablers = {
        "catalog": reader.enablers, "guidance": reader.enabler_guidance,
        "gains": reader.enabler_gains, "processGuidance": reader.enabler_process_guidance,
        "aiBlocks": reader.enabler_ai_blocks, "methods": reader.enabler_methods,
    }
    return {
        "schemaVersion": 1,
        "processId": reader.process["id"],
        "processVersion": reader.process["versao_proposta"],
        "sourceSha256": reader.source_sha256,
        "process": reader.process,
        "structure": reader.structure,
        "catalog": reader.catalog,
        "semantic": reader.semantic,
        "enablers": enablers,
        "guides": {"catalog": reader.guides, "categories": reader.guide_categories,
                   "links": reader.guide_links},
        "raci": {"accountable": reader.accountable, "notes": reader.raci_notes,
                 "consulted": reader.raci_consulted},
        "presentation": {
            "profile": reader.presentation, "experience": reader.experience,
            "map": reader.map_profile if reader.map_page is not None else None,
            "relevance": reader.relevance, "roleDescriptions": reader.role_descriptions,
            "contextRoles": reader.context_roles, "artifactOverrides": artifact_display,
            "operationFlows": getattr(reader, "operation_flows", {}),
        },
        "flowManagement": reader.flow_management.data if reader.flow_management else None,
        "resources": {
            "assets": assets,
            "images": {key: {"path": route.relative_to(reader.index.parent).as_posix(), "name": name}
                       for key, (route, name) in reader.images.items()},
            "portraits": {key: [{"path": route.relative_to(reader.index.parent).as_posix(), "label": label}
                                for route, label in rows] for key, rows in reader.portraits.items()},
        },
    }


def relationship_data(reader, root, package):
    """Reuse the canonical 3D projection; portraits are data-publication assets."""
    from tools.process_studio.relationship_projection import project
    from tools.process_studio.relationship_visuals import mascot_assets
    from tools.process_studio.preview import href

    graph = project(reader)
    assets = {key: row["url"] for key, row in package["resources"]["assets"].items()}
    for target, source in mascot_assets(reader).values():
        content = source.read_bytes()
        digest = sha256(content).hexdigest()
        path = f"assets/{digest}{source.suffix.lower()}"
        store(root, path, content)
        assets[href(reader.index, target)] = path
    for node in graph["nodes"]:
        if portraits := node["visual"].get("portraits"):
            node["visual"]["portraits"] = [assets[path] for path in portraits]
    content = encode(graph)
    digest = sha256(content).hexdigest()
    path = f"relationships/{segment(graph['processId'])}/{segment(graph['processVersion'])}/{digest}.json"
    store(root, path, content)
    return {"url": path, "sha256": digest, "bytes": len(content)}


def write_runtime_data(output, catalog, *, relationship_maps=False, illustrated_maps=False, classic_pages=False):
    """Write a new process-data directory atomically; leave existing HTML alone."""
    destination = Path(output) / DIRECTORY
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    package_validator = validator("process-runtime-package")
    catalog_validator = validator("process-runtime-catalog")
    with TemporaryDirectory(dir=destination.parent) as tmp:
        root = Path(tmp) / DIRECTORY
        root.mkdir()
        families = []
        for identity, registry in catalog.registries.items():
            revisions = []
            for version, reader in registry.readers.items():
                package = revision_data(reader, root)
                package_validator.validate(package)
                content = encode(package)
                digest = sha256(content).hexdigest()
                path = f"packages/{segment(identity)}/{segment(version)}/{digest}.json"
                store(root, path, content)
                revision = {
                    "version": version, "publishedAt": registry.rows[version]["publishedAt"],
                    "url": path, "sha256": digest, "bytes": len(content),
                }
                if relationship_maps:
                    revision["relationshipMap"] = relationship_data(reader, root, package)
                if illustrated_maps:
                    from tools.process_studio.runtime_illustrated import projection
                    illustrated = projection(reader, root, relationships=relationship_maps)
                    if illustrated is not None:
                        revision["illustratedMap"] = illustrated
                if classic_pages:
                    from tools.process_studio.runtime_classic import projection as classic_projection
                    revision["classic"] = classic_projection(reader, root)
                revisions.append(revision)
            families.append({"processId": identity, "name": registry.readers[registry.current].process["nome"],
                             "currentVersion": registry.current, "versions": revisions})
        manifest = {"schemaVersion": 1, "processes": families}
        catalog_validator.validate(manifest)
        store(root, "catalog.json", encode(manifest))
        root.rename(destination)
    return manifest


def write_explore_site(output, catalog, *, create_dist=None):
    """Build a standalone, data-only Explore homologation (no legacy URLs)."""
    from shutil import copytree
    from tools.process_studio.preview import write_preview
    from tools.process_studio.runtime_illustrated import STATIC_ASSETS, write_shell as illustrated
    from tools.process_studio.runtime_classic import STATIC_ASSETS as CLASSIC_ASSETS, write_shell as classic
    from tools.process_studio.relationship_map import write_shell as relationship
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp) / "site"
        write_preview(stage, {}, extra_assets=sorted(set(STATIC_ASSETS) | set(CLASSIC_ASSETS)))
        manifest = write_runtime_data(stage, catalog, relationship_maps=True,
                                      illustrated_maps=True, classic_pages=True)
        illustrated(stage)
        classic(stage)
        relationship(stage)
        (stage / "runtime-process.mjs").write_bytes(Path(__file__).with_name("runtime-process.mjs").read_bytes())
        create_link = ""
        if create_dist is not None:
            create_dist = Path(create_dist)
            required = ("index.html", "candidate-explore/sw.js", "validator/core.json")
            if not all((create_dist / name).is_file() for name in required):
                raise ValueError("Informe o dist compilado do Create")
            copytree(create_dist, stage / "create")
            create_link = '<li><a href="create/">Editor de processos (Create)</a></li>'
        (stage / "index.html").write_text(
            '<!doctype html><html lang="pt-BR"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="robots" content="noindex"><title>Explore · Homologação</title>'
            '<link rel="stylesheet" href="processes/static/tokens.css">'
            '<link rel="stylesheet" href="processes/static/themes.css">'
            '<body><main><h1>Explore · Homologação</h1><p>Somente leitura dinâmica.</p>'
            '<ul><li><a href="explore-2d.html">Mapa ilustrado</a></li>'
            '<li><a href="explore-3d.html">Mapa de relacionamentos</a></li>'
            '<li><a href="explore-classic.html">Documentação clássica</a></li>'
            + create_link + '</ul></main></body></html>',
            encoding="utf-8")
        stage.rename(output)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="Pasta de destino; cria process-data/")
    parser.add_argument("--relationship-maps", action="store_true", help="Inclui grafos 3D para o piloto Explore")
    parser.add_argument("--illustrated-maps", action="store_true", help="Inclui projeções 2D para o piloto Explore")
    parser.add_argument("--classic-pages", action="store_true", help="Inclui documentação Clássica em JSON")
    parser.add_argument("--explore-only", action="store_true", help="Site isolado com shells genéricos, sem HTML por revisão ou jornadas")
    parser.add_argument("--create-dist", type=Path, help="Inclui Create compilado na homologação isolada")
    args = parser.parse_args()
    if args.create_dist and not args.explore_only:
        parser.error("--create-dist requer --explore-only")
    catalog = ProcessCatalog(args.registry)
    if args.explore_only:
        manifest = write_explore_site(args.output, catalog, create_dist=args.create_dist)
    else:
        manifest = write_runtime_data(args.output, catalog, relationship_maps=args.relationship_maps,
                                      illustrated_maps=args.illustrated_maps, classic_pages=args.classic_pages)
    print(f"{len(manifest['processes'])} processos em {args.output / DIRECTORY}")


if __name__ == "__main__":
    main()
