"""Build the Living Studio catalog with the canonical journey compiler."""
import argparse
from html import escape
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "kit" / "authoring"))
from author_package import prepare, validate


def build(source, output):
    cards = []
    pages = {}
    for path in sorted(source.glob("*.journey.json")):
        try:
            data = prepare(path)
            report, page = validate(data)
            journey_id = report["id"]
            if not re.fullmatch(r"[a-z0-9]+(?:[-_][a-z0-9]+)*", journey_id):
                raise ValueError(f"ID inválido para URL: {journey_id}")
            if journey_id in pages:
                raise ValueError(f"ID duplicado: {journey_id}")
            scenario = data["scenario"]
            pages[journey_id] = page
            cards.append((scenario["title"], scenario.get("description") or "", journey_id))
        except Exception as exc:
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
