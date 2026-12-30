"""CI gates for archived content and complete output."""
import json
from pathlib import Path
import subprocess
import argparse
from tools.process_studio.preview import PROCESS_STATES
from tools.process_studio.releases import published, load, release_states
from tools.process_studio.catalog import registry_paths


def check(site, base="", registry=Path("process-content/releases.json")):
    paths = registry_paths(registry)
    if base and base.strip("0"):
        check_history(paths, registry, base)
    expected = {identity.lower() for identity in paths}
    actual = {p.name for p in (site / "processes").iterdir() if p.is_dir() and p.name != "static"}
    if actual != expected:
        raise ValueError("Conjunto de processos publicado diverge do catálogo")
    for path in paths.values():
        check_family(site, path)


def read_at_head(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def check_history(paths, registry, base):
    """Protect every previously published family at its original content root.

    A first catalog may reference the existing singular release registry; once
    the catalog exists, the same path must continue to describe its families.
    """
    repo = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
    subprocess.run(["git", "rev-parse", "--verify", base], check=True)
    catalog_path = Path(registry).resolve().relative_to(repo)
    legacy = Path("process-content/releases.json")

    def read_at(path):
        result = subprocess.run(["git", "show", f"{base}:{path.as_posix()}"], capture_output=True)
        return json.loads(result.stdout) if result.returncode == 0 else None

    previous = read_at(catalog_path)
    if previous is None and catalog_path != legacy:
        catalog_path, previous = legacy, read_at(legacy)
    if previous is None:
        return
    if "processes" in previous:
        families = [(row["processId"], catalog_path.parent / row["registry"])
                    for row in previous["processes"]]
    else:
        families = [(previous["processId"], catalog_path)]
    for identity, old_path in families:
        if identity not in paths or paths[identity].resolve() != (repo / old_path).resolve():
            raise ValueError(f"Registro histórico removido ou movido: {identity}")
        old_data = read_at(old_path)
        if old_data is None or old_data["processId"] != identity:
            raise ValueError(f"Registro histórico indisponível: {identity}")
        versions = published(load(paths[identity], "process-releases"))
        old_versions = published(old_data)
        # #218 is a one-time retirement of experimental content, not general
        # permission to delete published revisions. Only the exact frozen
        # pre-retirement registry qualifies; the retained source remains protected.
        retired = set()
        retained = None
        if (identity == "CPQD-DESENVOLVER-SOFTWARE"
                and old_path == Path("process-content/releases.json")):
            approved = subprocess.run(
                ["git", "show", "220fff7530dcf0e4a42cb3b2ec21274b485a7b64:process-content/releases.json"],
                capture_output=True, cwd=repo)
            if approved.returncode == 0 and old_data == json.loads(approved.stdout):
                candidate = old_data["currentVersion"]
                removed = set(old_versions) - set(versions)
                expected_removed = set(old_versions) - {candidate}
                if removed == expected_removed and candidate in versions:
                    retired, retained = removed, candidate
        for v, row in old_versions.items():
            if v in retired:
                if (paths[identity].parent / v).exists():
                    raise ValueError(f"Fonte experimental ainda presente: {identity}/{v}")
                continue
            expected = {k: value for k, value in row.items() if k != "previousVersion"} if v == retained else row
            if versions.get(v) != expected:
                raise ValueError(f"Registro publicado alterado: {identity}/{v}")
            subprocess.run(["git", "diff", "--exit-code", "--quiet", base, "HEAD", "--",
                            (old_path.parent / v).as_posix()], check=True)
            # A replay policy may be shared by explicitly listed revisions.
            # Protect effective published policy while allowing an unchanged
            # policy to opt into a later revision (the first migration is allowed).
            binding_path = old_path.parent / "flow-management" / f"{v}.json"
            binding = read_at(binding_path)
            if binding:
                policy_path = binding_path.parent / "replay" / (binding["catalogId"] + ".json")
                previous_policy = read_at(policy_path)
                if previous_policy and v in previous_policy["revisions"]:
                    current_binding = read_at_head(repo / binding_path)
                    current_policy = read_at_head(repo / policy_path)
                    def effective(policy):
                        if not policy or v not in policy["revisions"]:
                            return None
                        return ({k: value for k, value in policy.items() if k not in ("revisions", "legacyWorkflowRefs")},
                                policy.get("legacyWorkflowRefs", {}).get(v))
                    catalog_path = binding_path.parent / "catalogs" / (binding["catalogId"] + ".json")
                    if (current_binding != binding or effective(current_policy) != effective(previous_policy)
                            or read_at_head(repo / catalog_path) != read_at(catalog_path)):
                        raise ValueError(f"Política de replay publicada alterada: {identity}/{v}")


def check_family(site, path):
    data = load(path, "process-releases")
    versions = published(data)
    states = release_states(versions, data["currentVersion"])
    root = site/"processes"/data["processId"].lower()
    if {p.name for p in root.iterdir() if p.is_dir()} != versions.keys():
        raise ValueError("Conjunto publicado diverge do registro")
    redirect = f'content="0; url={data["currentVersion"]}/index.html"'
    if redirect not in (root / "index.html").read_text(encoding="utf8"):
        raise ValueError("Redirecionamento vigente inválido")
    for v in versions:
        for name in ("index.html","indice.html","historico.html","documentacao.md","documentacao.zip",
                     "processo.bpmn","indice-busca.json","mapa.html","documentacao.html","processo-bpmn.svg"):
            if not (root/v/name).stat().st_size:
                raise ValueError(f"Saída vazia: {v}/{name}")
        guide_profile = path.parent / v / "guides.json"
        if guide_profile.is_file():
            guides = load(guide_profile)["guides"]
            for name in ["guias/index.html", *(f"guias/{g['id']}/{suffix}" for g in guides for suffix in ("index.html", "index.md"))]:
                if not (root/v/name).stat().st_size:
                    raise ValueError(f"Guia não publicado: {v}/{name}")
        flow_binding = path.parent / "flow-management" / f"{v}.json"
        if flow_binding.is_file():
            from tools.process_studio.flow_management import read_json, schema_validate
            binding = read_json(flow_binding)
            schema_validate(binding)
            catalog = read_json(flow_binding.parent / "catalogs" / (binding["catalogId"] + ".json"))
            schema_validate(catalog)
            flows = root/v/"gestao-fluxo"
            for name in ["index.html", "relacoes.json", *(e["id"] + ".html" for e in catalog["entities"])]:
                if not (flows/name).stat().st_size:
                    raise ValueError(f"Ficha de fluxo não publicada: {v}/{name}")
        # Check rendered reader outputs, not the archival source or changelog.
        editorial = path.parent / "editorial" / f"{v}.json"
        if editorial.is_file():
            profile = load(editorial)
            from html import escape
            notes = {entry["expected"] for group in ("descriptions", "paragraphs", "templateReferences")
                     for entry in profile[group]}
            for page in (root/v).rglob("*"):
                if page.name == "historico.html" or page.suffix not in (".html", ".md", ".json"):
                    continue
                rendered = page.read_text(encoding="utf8")
                for note in notes:
                    if note in rendered or escape(note) in rendered:
                        raise ValueError(f"Nota editorial publicada: {page}")
        label = PROCESS_STATES[states[v]]
        if label not in (root/v/"index.html").read_text():
            raise ValueError("Estado de publicação incorreto")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("base", nargs="?", default="")
    parser.add_argument("--registry", type=Path, default=Path("process-content/releases.json"))
    args = parser.parse_args()
    check(args.site, args.base, args.registry)
