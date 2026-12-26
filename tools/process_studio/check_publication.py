"""CI gates for archived content and complete output."""
import json
from pathlib import Path
import subprocess
import sys
from tools.process_studio.preview import PROCESS_STATES
from tools.process_studio.releases import published, load, release_states


def check(site, base=""):
    path = Path("process-content/releases.json")
    data = load(path,"process-releases")
    versions = published(data)
    if base and base.strip("0"):
        old = subprocess.run(["git","show",f"{base}:{path}"],capture_output=True)
        if old.returncode == 0:
            previous = json.loads(old.stdout)
            if previous["processId"] != data["processId"]:
                raise ValueError("Identidade do processo alterada")
            for v, row in published(previous).items():
                if versions.get(v) != row:
                    raise ValueError(f"Registro publicado alterado: {v}")
                subprocess.run(["git","diff","--exit-code","--quiet",base,"HEAD","--",f"process-content/{v}"],check=True)
        else:
            subprocess.run(["git","rev-parse","--verify",base],check=True)
    states = release_states(versions, data["currentVersion"])
    root = site/"processes"/data["processId"].lower()
    if {p.name for p in root.iterdir() if p.is_dir()} != versions.keys():
        raise ValueError("Conjunto publicado diverge do registro")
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


if __name__=="__main__":
    check(Path(sys.argv[1]),*sys.argv[2:])
