"""Audit actual embedded v1 visual assets; no production mutations."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

PAGES = "https://stancato-cpqd.github.io/Living-Studio/"
MAX_HTML = 32 * 1024 * 1024
JOURNEYS = ("antifraude-ownership-demo", "planejamento-pessoas-importado")


def decode_page(raw):
    marker = b"<script>const DATA="
    if marker not in raw:
        raise ValueError("Missing standalone DATA")
    data, _ = json.JSONDecoder().raw_decode(raw.split(marker, 1)[1].decode("utf-8"))
    return data


def extract(data, dest):
    dest.mkdir(parents=True, exist_ok=False)
    images = {}
    def save(kind, ident, uri):
        if not isinstance(ident, str) or not ident or not all(c.isascii() and (c.isalnum() or c in "-_.") for c in ident) or ident in (".", ".."):
            raise ValueError("Invalid asset id")
        mime, encoded = uri.split(",", 1)
        ext = {"data:image/webp;base64": "webp", "data:image/png;base64": "png"}[mime]
        content = base64.b64decode(encoded, validate=True)
        key = f"{kind}/{ident}"
        if key in images:
            raise ValueError("Duplicate asset id")
        path = dest / kind / f"{ident}.{ext}"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        images[key] = hashlib.sha256(content).hexdigest()
    for ident, uri in data["scenes"].items():
        save("scenes", ident, uri)
    for actor in data["cast"]:
        for field in ("avatar", "body"):
            save(field, actor["id"], actor[field])
    beats = [{"id": ident, "scene": dims["scene"]} for ident, dims in zip(data["beatIds"], data["beatDimensions"], strict=True)]
    if any("scenes/" + beat["scene"] not in images for beat in beats):
        raise ValueError("Unknown effective scene")
    return {"images": images, "beats": beats, "anchors": data["presentation"]["anchors"], "actorAvatars": data.get("actorAvatars", {})}


def live_page(journey):
    with urlopen(PAGES + "journeys/" + journey + ".html", timeout=30) as response:
        raw = response.read(MAX_HTML + 1)
    if len(raw) > MAX_HTML:
        raise ValueError("HTML exceeds audit limit")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compare-live", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    report = {}
    failed = False
    for journey in JOURNEYS:
        record = report[journey] = {}
        record["local"] = extract(decode_page((args.site / "journeys" / (journey + ".html")).read_bytes()), args.output / journey / "local")
        if args.compare_live:
            try:
                record["live"] = extract(decode_page(live_page(journey)), args.output / journey / "live")
                record["match"] = record["local"] == record["live"]
            except (OSError, ValueError, KeyError) as exc:
                record["error"] = str(exc)
                record["match"] = False
            failed |= not record["match"]
        else:
            record["match"] = None
    (args.output / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if failed:
        raise SystemExit("Published baseline not verified; inspect report.json")


if __name__ == "__main__":
    main()
