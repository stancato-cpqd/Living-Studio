"""Build the Living Studio catalog with the canonical journey compiler."""
import argparse
from html import escape
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
# Map an exact package, schema and event contract to the trusted commit that
# contains its compiler, schemas, profiles, assets and embedded player.
COMPILER_REVISIONS = {
    ("soft-glass.journey/1", 1, "1.0"): "5c8c8b14563a28debb5a5d414252a1e588889fe4",
}
MAX_PACKAGE_BYTES = 2 * 1024 * 1024


def compiler_revision(path):
    with path.open("rb") as package:
        raw = package.read(MAX_PACKAGE_BYTES + 1)
    if len(raw) > MAX_PACKAGE_BYTES:
        raise ValueError("Pacote excede 2 MiB")
    data = json.loads(raw)
    if not isinstance(data, dict) or not isinstance(data.get("scenario"), dict):
        raise ValueError("Pacote sem objeto scenario")
    scenario = data["scenario"]
    package_format = data.get("format")
    schema = scenario.get("schemaVersion")
    contract = scenario.get("contractVersion")
    if not isinstance(package_format, str) or type(schema) is not int or not isinstance(contract, str):
        raise ValueError("Informe format, schemaVersion inteiro e contractVersion")
    key = (package_format, schema, contract)
    if key not in COMPILER_REVISIONS:
        raise ValueError(f"Contrato não suportado: {package_format}, schema {schema}, contrato {contract}")
    return data, COMPILER_REVISIONS[key]


def prepare_compiler(revision, workspace):
    destination = workspace / revision
    if not destination.exists():
        archive = workspace / f"{revision}.tar"
        subprocess.run(
            ["git", "archive", "--output", str(archive), revision, "kit"],
            cwd=ROOT,
            check=True,
        )
        destination.mkdir()
        with tarfile.open(archive) as snapshot:
            snapshot.extractall(destination, filter="data")
        archive.unlink()
    return destination / "kit" / "authoring" / "author_package.py"


def compile_journey(path, workspace):
    data, revision = compiler_revision(path)
    compiler = prepare_compiler(revision, workspace)
    with TemporaryDirectory(dir=workspace) as temp:
        work = Path(temp)
        report = work / "validation.json"
        preview = work / "preview.html"
        result = subprocess.run(
            [sys.executable, str(compiler), str(path.resolve()), "--package",
             str(work / "validated.journey.json"), "--report", str(report),
             "--preview", str(preview)],
            capture_output=True, text=True,
        )
        if result.returncode:
            raise ValueError(result.stderr.strip() or result.stdout.strip() or "Falha no compilador")
        return data["scenario"], json.loads(report.read_text(encoding="utf-8")), preview.read_bytes()


def build(source, output):
    cards = []
    pages = {}
    with TemporaryDirectory(prefix="journey-compilers-") as temp:
        workspace = Path(temp)
        for path in sorted(source.glob("*.journey.json")):
            try:
                scenario, report, page = compile_journey(path, workspace)
                journey_id = report["id"]
                if not re.fullmatch(r"[a-z0-9]+(?:[-_][a-z0-9]+)*", journey_id):
                    raise ValueError(f"ID inválido para URL: {journey_id}")
                if journey_id in pages:
                    raise ValueError(f"ID duplicado: {journey_id}")
                pages[journey_id] = page
                cards.append((scenario["title"], scenario.get("description") or "", journey_id))
            except (OSError, ValueError, subprocess.CalledProcessError) as exc:
                raise SystemExit(f"{path}: {exc}") from exc

    output.mkdir(parents=True)
    (output / "journeys").mkdir()
    for journey_id, page in pages.items():
        (output / "journeys" / f"{journey_id}.html").write_bytes(page)
    items = "\n".join(
        f'<li><a href="journeys/{journey_id}.html"><h2>{escape(title)}</h2>'
        f'<p>{escape(description)}</p></a></li>'
        for title, description, journey_id in sorted(cards, key=lambda card: card[0].casefold())
    )
    body = f"<ul>{items}</ul>" if cards else "<p>Nenhuma jornada publicada.</p>"
    (output / "index.html").write_text(f"""<!doctype html>
<html lang="pt-BR">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Living Studio · Jornadas</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; color: #26233d; background: #f5f2fb; font: 1rem/1.55 system-ui, sans-serif; }}
  main {{ width: min(68rem, 100% - 2rem); margin: 4rem auto; }}
  h1 {{ font-size: clamp(2rem, 7vw, 4rem); line-height: 1.1; }}
  ul {{ list-style: none; padding: 0; display: grid; gap: 1rem;
        grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr)); }}
  a {{ display: block; height: 100%; padding: 1.4rem; border: 1px solid #dcd3ef;
       border-radius: 1.2rem; background: #fff; color: inherit; text-decoration: none; }}
  a:hover, a:focus-visible {{ border-color: #6747a5; outline: 2px solid #6747a5; }}
  h2 {{ margin: 0; font-size: 1.25rem; }}
  p {{ margin-bottom: 0; color: #514961; }}
</style>
<main><header><p>Living Studio</p><h1>Jornadas</h1></header>{body}</main>
</html>
""", encoding="utf-8")
    (output / ".nojekyll").touch()
    print(f"{len(cards)} jornada(s) compilada(s).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "journeys")
    parser.add_argument("--output", type=Path, required=True, help="Diretório novo para o site")
    args = parser.parse_args()
    if not args.source.is_dir():
        parser.error(f"Pasta de jornadas inexistente: {args.source}")
    if args.output.exists():
        parser.error(f"Escolha uma pasta de saída nova: {args.output}")
    build(args.source, args.output)
