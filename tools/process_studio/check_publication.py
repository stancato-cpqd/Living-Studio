"""CI gates for archived content and complete output."""
import json
from pathlib import Path
import subprocess
import sys
from tools.process_studio.releases import published, load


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
    root = site/"processes"/data["processId"].lower()
    if {p.name for p in root.iterdir() if p.is_dir()} != versions.keys():
        raise ValueError("Conjunto publicado diverge do registro")
    for v in versions:
        for name in ("index.html","indice.html","historico.html","documentacao.md","documentacao.zip",
                     "processo.bpmn","indice-busca.json","mapa.html","documentacao.html","processo-bpmn.svg"):
            if not (root/v/name).stat().st_size:
                raise ValueError(f"Saída vazia: {v}/{name}")
        label = "Versão vigente" if v==data["currentVersion"] else "Versão histórica"
        if label not in (root/v/"index.html").read_text():
            raise ValueError("Estado de publicação incorreto")


if __name__=="__main__":
    check(Path(sys.argv[1]),*sys.argv[2:])
