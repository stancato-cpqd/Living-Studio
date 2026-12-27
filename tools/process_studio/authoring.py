"""Build a local, non-publishable preview of candidate process families.

The candidate and official registries are read-only. Publication flags are
simulated only inside a disposable catalogue to exercise canonical validation.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from tools.build_journey_site import build
from tools.process_studio.catalog import registry_paths
from tools.process_studio.check_publication import check
from tools.process_studio.preview import segment
from tools.process_studio.releases import load, published

ROOT = Path(__file__).resolve().parents[2]


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def unique(rows, key):
    result = {row[key]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"Autoria: {key} duplicado")
    return result


def safe_file(root, relative):
    if not isinstance(relative, str) or any(p in ("", ".", "..") or "\\" in p or ":" in p
                                            for p in relative.split("/")):
        raise ValueError(f"Autoria: caminho de entrega inválido: {relative}")
    path = root.joinpath(*relative.split("/"))
    if not path.resolve().is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f"Autoria: entrega inexistente ou externa: {relative}")
    return path


def validate_manifest(family):
    if family.is_symlink() or any(p.is_symlink() for p in family.rglob("*")):
        raise ValueError("Autoria: família não pode conter links simbólicos")
    manifest = load(family / "authoring.json", "process-authoring")
    identity = segment(manifest["processId"])
    if identity.casefold() == "static":
        raise ValueError("Autoria: identidade reservada")
    source_ids = unique(manifest["sources"], "id")
    for source in source_ids.values():
        if source["kind"] == "fictional-brief" or (source["kind"] in ("document", "existing-revision") and not source["ref"].startswith("https://")):
            safe_file(family, source["ref"])
    decisions = unique(manifest["decisions"], "id")
    gaps = unique(manifest["gaps"], "id")
    revisions = unique(manifest["revisions"], "version")
    if manifest["previewVersion"] not in revisions:
        raise ValueError("Autoria: revisão de prévia não declarada")
    for version, revision in revisions.items():
        segment(version)
        if set(revision["sourceIds"]) - source_ids.keys():
            raise ValueError(f"Autoria: fonte desconhecida de {version}")
        for file in ("process.json", "changelog.json"):
            safe_file(family, f"{version}/{file}")
    for row in decisions.values():
        if set(row["sourceIds"]) - source_ids.keys():
            raise ValueError("Autoria: decisão referencia fonte desconhecida")
        if row["state"] == "confirmed" and (row["source"] == "agent-proposal" or row["source"] == "fictional-brief"
                                             or not row["sourceIds"]):
            raise ValueError("Autoria: proposta ou premissa fictícia não confirma norma")
    if manifest["gates"]["normative"]["status"] == "approved" and (
            manifest["fictional"] or any(g["blocking"] and g["status"] == "open" for g in gaps.values())
            or any(d["state"] in ("proposed", "to-define") for d in decisions.values())):
        raise ValueError("Autoria: aceite normativo incompatível com ficção, propostas ou lacunas bloqueantes")
    covered = {v: set() for v in revisions}
    for handoff in manifest["handoffs"]:
        version = handoff["revision"]
        if version not in revisions:
            raise ValueError("Autoria: handoff sem revisão candidata")
        if set(handoff["decisionIds"]) - decisions.keys() or set(handoff["gapIds"]) - gaps.keys():
            raise ValueError("Autoria: referências de decisão/lacuna inválidas")
        for relative in handoff["artifacts"]:
            safe_file(family, relative)
            covered[version].add(relative)
    for version in revisions:
        if not {f"{version}/process.json", f"{version}/changelog.json"} <= covered[version]:
            raise ValueError(f"Autoria: entregas formais sem handoff: {version}")
    return manifest


def digest_tree(root):
    if not root.is_dir():
        return None
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}


def same_historical_extension(old, new, relative, prior):
    """Permit adding explicit future profile bindings, not changing past policy."""
    if not new.is_file():
        return False
    if old.read_bytes() == new.read_bytes():
        return True
    if relative.as_posix() == "experience.json":
        a, b = load(old), load(new)
        if (a["processId"], a["schemaVersion"]) != (b["processId"], b["schemaVersion"]):
            return False
        def effective(data, v):
            key = data["revisions"].get(v)
            return data["profiles"].get(key) if key else None
        return all(effective(a, v) == effective(b, v) for v in prior)
    if relative.parts[:2] == ("flow-management", "replay"):
        a, b = load(old), load(new)
        def effective(data, v):
            if v not in data["revisions"]:
                return None
            return ({k: val for k, val in data.items() if k not in ("revisions", "legacyWorkflowRefs")},
                    data.get("legacyWorkflowRefs", {}).get(v))
        return all(effective(a, v) == effective(b, v) for v in prior)
    return False


def simulated_registry(family, manifest, active_path=None):
    """Validate candidate state and protect all active snapshot/profile bytes."""
    data = load(family / "releases.json", "process-releases")
    if data["processId"] != manifest["processId"]:
        raise ValueError("Autoria: identidade divergente do registro")
    rows = unique(data["versions"], "version")
    candidate = {r["version"] for r in manifest["revisions"]}
    for version in rows:
        segment(version)
    prior = {}
    if active_path:
        active = load(active_path, "process-releases")
        prior = published(active)
        if data["versioning"] != active["versioning"]:
            raise ValueError("Autoria: sistema de versionamento alterado")
        for v, row in prior.items():
            if rows.get(v) != row or digest_tree(family / v) != digest_tree(active_path.parent / v):
                raise ValueError(f"Autoria: snapshot publicado alterado: {v}")
        # Sidecars for an existing family can be added or explicitly expanded
        # for a new revision, never replace previous revision-bound files.
        for path in active_path.parent.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(active_path.parent)
            if rel.parts[0] in prior or rel.name in ("README.md", "releases.json", "authoring.json"):
                continue
            other = family / rel
            if not same_historical_extension(path, other, rel, prior):
                raise ValueError(f"Autoria: extensão histórica alterada: {rel}")
        # Do not retroactively introduce an optional component in a previously
        # published revision that had no such profile.
        revision_dirs = {"raci", "role-profiles", "editorial", "relevance", "operation-flows",
                         "enabler-methods", "flow-management"}
        for path in family.rglob("*.json"):
            rel = path.relative_to(family)
            if (active_path.parent / rel).exists():
                continue
            if len(rel.parts) == 2 and rel.parts[0] in revision_dirs and path.stem in prior:
                raise ValueError(f"Autoria: extensão introduzida em revisão histórica: {rel}")
            if rel.as_posix() == "experience.json" or rel.parts[:2] == ("flow-management", "replay"):
                policy = load(path)
                if set(policy["revisions"]) & prior.keys():
                    raise ValueError(f"Autoria: perfil introduzido em revisão histórica: {rel}")
    elif manifest["mode"] != "create":
        raise ValueError("Autoria: revisão exige família existente")
    if active_path and manifest["mode"] != "revise":
        raise ValueError("Autoria: ID já existe; use revisão da família")
    if data["currentVersion"] not in ({manifest["previewVersion"]} | ({active["currentVersion"]} if active_path else set())):
        raise ValueError("Autoria: registro indica outra revisão de prévia")
    if candidate & prior.keys() or not candidate <= rows.keys():
        raise ValueError("Autoria: revisão candidata ausente ou já publicada")
    if {v for v, row in rows.items() if row["publicationStatus"] == "published"} != prior.keys():
        raise ValueError("Autoria: candidato não pode publicar revisões")
    if any(rows[v]["publicationStatus"] not in ("draft", "review") or "publishedAt" in rows[v] for v in candidate):
        raise ValueError("Autoria: revisão de trabalho deve ser draft ou review, sem publishedAt")
    # Date is a synthetic marker only; the host registry is never rewritten.
    simulated = copy.deepcopy(data)
    simulated["currentVersion"] = manifest["previewVersion"]
    for row in simulated["versions"]:
        if row["version"] in candidate:
            row.update(publicationStatus="published", publishedAt="2000-01-01")
    published(simulated)
    return simulated


def preview(family, output, registry, journey_source=ROOT / "journeys"):
    family, output, registry = map(Path, (family, output, registry))
    if output.exists() or output.resolve().is_relative_to(family.resolve()):
        raise ValueError("Autoria: escolha uma pasta de saída nova, fora da família candidata")
    output = output.resolve()
    paths = registry_paths(registry)
    if any(family.resolve().is_relative_to(path.parent.resolve()) for path in paths.values()):
        raise ValueError("Autoria: trabalhe em cópia candidata fora das famílias oficiais")
    if any(output.is_relative_to(path.parent.resolve()) for path in paths.values()):
        raise ValueError("Autoria: saída não pode estar em família oficial")
    manifest = validate_manifest(family)
    ident = manifest["processId"]
    if any(k.casefold() == ident.casefold() and k != ident for k in paths):
        raise ValueError("Autoria: identidade colide com família existente")
    simulated = simulated_registry(family, manifest, paths.get(ident))
    before = {path.parent: digest_tree(path.parent) for path in paths.values()}
    before[family] = digest_tree(family)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".process-author-", dir=output.parent) as tmp:
        temp = Path(tmp)
        entries = []
        for number, (key, source) in enumerate(paths.items()):
            if key == ident:
                continue
            destination = temp / f"family-{number}"
            shutil.copytree(source.parent, destination)
            entries.append({"processId": key, "registry": f"family-{number}/{source.name}"})
        candidate = temp / "candidate"
        shutil.copytree(family, candidate, ignore=shutil.ignore_patterns("authoring.json", "journeys"))
        write(candidate / "releases.json", simulated)
        entries.append({"processId": ident, "registry": "candidate/releases.json"})
        catalog = temp / "catalog.json"
        write(catalog, {"schemaVersion": 1, "processes": entries})
        journeys = temp / "journeys"
        shutil.copytree(journey_source, journeys)
        extra = family / "journeys"
        if extra.is_dir():
            for path in extra.iterdir():
                dest = journeys / path.name
                if dest.exists():
                    raise ValueError(f"Autoria: jornada já existe: {path.name}")
                if path.is_dir():
                    shutil.copytree(path, dest)
                else:
                    shutil.copy2(path, dest)
        site = temp / "site"
        build(journeys, site, registry=catalog)
        check(site, registry=catalog)
        if any(digest_tree(root) != digest for root, digest in before.items()):
            raise ValueError("Autoria: fonte alterada durante a prévia; revise antes de continuar")
        report = {"status": "technical-preview-valid", "publicationAuthorized": False,
                  "processId": ident, "previewVersion": manifest["previewVersion"],
                  "revisions": [r["version"] for r in manifest["revisions"]],
                  "checks": ["authoring-schema-and-handoffs", "active-history-preserved", "integrated-build", "publication-integrity"],
                  "visualAcceptance": "not-tested", "normativeAcceptance": manifest["gates"]["normative"]["status"],
                  "entry": f"site/processes/{ident.lower()}/{manifest['previewVersion']}/index.html"}
        # Keep report outside the served site; do not deploy this preview.
        result = temp / "result"
        result.mkdir()
        site.rename(result / "site")
        write(result / "authoring-validation.json", report)
        result.rename(output)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--family", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--registry", type=Path, default=ROOT / "process-content/releases.json")
    parser.add_argument("--journeys", type=Path, default=ROOT / "journeys")
    args = parser.parse_args()
    try:
        report = preview(args.family, args.output, args.registry, args.journeys)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Prévia indisponível: {exc}\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
