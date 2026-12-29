"""Add a new Create candidate to an isolated Explore homologation, data only.

The archive's pre-rendered Explore and report are not trusted. The canonical
reader validates the source again; only the locally generated runtime data
is added to a prebuilt site. No official registry is written.
"""
import argparse
import base64
from datetime import date
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory, NamedTemporaryFile
from zipfile import ZipFile

from tools.process_studio.catalog import ProcessCatalog
from tools.process_studio.preview import segment
from tools.process_studio.runtime_data import DIRECTORY, encode, store, validator, write_runtime_data


def candidate_data(archive_path, output, *, allow_revision=False):
    """Validate the export contract in a temporary source tree."""
    archive_path = Path(archive_path)
    if archive_path.stat().st_size > 64 * 1024 * 1024:
        raise ValueError("Pacote candidato excede 64 MB")
    with ZipFile(archive_path) as archive, TemporaryDirectory() as temp:
        entries = archive.infolist()
        names = [i.filename for i in entries]
        if (len(entries) > 5000 or len({n.casefold() for n in names}) != len(names)
                or sum(i.file_size for i in entries) > 150 * 1024 * 1024):
            raise ValueError("Pacote candidato excede limites ou contém duplicatas")
        for entry in entries:
            path = PurePosixPath(entry.filename)
            if (path.is_absolute() or ".." in path.parts or str(path) != entry.filename
                    or "\\" in entry.filename or ":" in entry.filename or entry.is_dir()
                    or entry.flag_bits & 1):
                raise ValueError("Caminho inválido no pacote")
        manifest = json.loads(archive.read("manifest.json"))
        hashes = manifest.get("files")
        if (manifest.get("schemaVersion") != 1 or manifest.get("publicationStatus") != "draft"
                or not isinstance(hashes, dict) or set(hashes) != set(names) - {"manifest.json"}):
            raise ValueError("Manifesto candidato inválido")
        identity = segment(manifest["processId"])
        version = segment(manifest["processVersion"])
        model = json.loads(archive.read("authoring-model.json"))
        if model.get("format") != "living-studio.authoring-model/1" or (model.get("base") and not allow_revision):
            raise ValueError("Homologação aceita somente processo novo criado do zero")
        base = model.get("base")
        if base and (not isinstance(base, dict) or base.get("processId", identity) != identity
                     or base.get("processVersion") == version):
            raise ValueError("Revisão candidata incompatível com a origem")
        if model.get("processId") != identity:
            raise ValueError("Identidade divergente no modelo de autoria")
        root = Path(temp) / "process-content"
        for name, digest in hashes.items():
            data = archive.read(name)
            if sha256(data).hexdigest() != digest:
                raise ValueError(f"Hash divergente: {name}")
            if not name.startswith("process-content/"):
                continue  # Do not copy the untrusted HTML / JS / reports.
            path = PurePosixPath(name)
            if ((len(path.parts) < 3 and not (allow_revision and base and name == "process-content/experience.json"))
                    or path.name in ("releases.json", "catalog.json")):
                raise ValueError("Registro de publicação não permitido no candidato")
            target = Path(temp).joinpath(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        source = json.loads((root / version / "process.json").read_text(encoding="utf-8"))
        if (source["processo"]["id"], source["processo"]["versao_proposta"]) != (identity, version):
            raise ValueError("Identidade ou versão divergente na fonte")
        # This transient registry is solely for exercising the exact publication
        # reader; it never enters the official sources or public deployment.
        changelog = root / version / "changelog.json"
        if not changelog.exists():
            changelog.write_bytes(encode({"summary": "Primeira versão candidata (homologação)",
                "motivation": "", "impacts": [], "transition": []}))
        registry = root / "releases.json"
        registry.write_bytes(encode({
            "schemaVersion": 1, "processId": identity, "versioning": "calver",
            "currentVersion": version, "versions": [{"version": version,
                "publicationStatus": "published", "publishedAt": date.today().isoformat()}],
        }))
        return write_runtime_data(output, ProcessCatalog(registry), relationship_maps=True,
                                  illustrated_maps=True, classic_pages=True)


def browser_preview(encoded_archive):
    """Build isolated, data-only preview for new processes AND revisions."""
    with TemporaryDirectory() as temp:
        root = Path(temp)
        archive = root / "candidate.zip"
        archive.write_bytes(base64.b64decode(encoded_archive, validate=True))
        manifest = candidate_data(archive, root, allow_revision=True)
        family = manifest["processes"][0]
        revision = family["versions"][0]
        return {
            "processId": family["processId"], "version": revision["version"],
            "entry": "explore-2d.html" if revision.get("illustratedMap") else "explore-classic.html",
            "files": {path.relative_to(root).as_posix(): base64.b64encode(path.read_bytes()).decode()
                      for path in (root / DIRECTORY).rglob("*") if path.is_file()},
        }


def add_candidate(archive, site):
    """Merge immutable data into a *private* prebuilt homologation site.

    New identities only. Publish the catalog last, after checking collisions.
    The caller is responsible for isolation and serializing publication.
    """
    site = Path(site)
    for shell in ("explore-2d.html", "explore-3d.html", "explore-classic.html"):
        if not (site / shell).is_file():
            raise ValueError("Use uma homologação Explore já compilada em modo dinâmico")
    data = site / DIRECTORY
    catalog_path = data / "catalog.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    validator("process-runtime-catalog").validate(catalog)
    with TemporaryDirectory() as temp:
        candidate = candidate_data(archive, temp)
        family = candidate["processes"][0]
        if any(row["processId"].casefold() == family["processId"].casefold()
               for row in catalog["processes"]):
            raise ValueError("Processo já presente: homologação não sobrescreve família")
        catalog["processes"].append(family)
        validator("process-runtime-catalog").validate(catalog)
        root = Path(temp) / DIRECTORY
        for path in root.rglob("*"):
            if path.is_file() and path.name != "catalog.json":
                store(data, path.relative_to(root), path.read_bytes())
        # Atomic catalog replacement; a failed copy never exposes partial data.
        with NamedTemporaryFile(dir=data, delete=False) as tmp:
            tmp.write(encode(catalog))
            staged = Path(tmp.name)
        staged.replace(catalog_path)
    return family


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--private-homologation", required=True, type=Path,
                        help="Site isolado, nunca o destino de publicação oficial")
    args = parser.parse_args()
    print(json.dumps(add_candidate(args.archive, args.private_homologation),
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
