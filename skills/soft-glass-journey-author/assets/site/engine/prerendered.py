"""Opt-in, site-level visual package v1. Never calls AI or mutates the pinned compiler."""
import base64
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path
import re

from PIL import Image

MAX_MANIFEST = 256 * 1024
MAX_IMAGE = 2 * 1024 * 1024
MAX_TOTAL = 12 * 1024 * 1024
ID = re.compile(r"[a-z0-9]+(?:[-_][a-z0-9]+)*")
MARKER = b"<script>const DATA="
HOOK = b"const visualFor=i=>dim(i).scene;"
NEW_HOOK = b"const visualFor=i=>DATA.siteVisualByBeat?.[DATA.beatIds[Math.max(0,i)]]||dim(i).scene;"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_limited(path, limit):
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    require(len(raw) <= limit, "File exceeds size limit: " + path.name)
    return raw


def exact(obj, fields):
    require(isinstance(obj, dict) and set(obj) == set(fields), "Unexpected or missing visual manifest fields")


def safe_id(value):
    require(isinstance(value, str) and len(value) <= 80 and ID.fullmatch(value) is not None
            and value not in ("constructor", "prototype", "__proto__"), "Invalid visual ID")
    return value


def unique_json(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON key")
        result[key] = value
    return result


def check_anchor(value):
    require(isinstance(value, list) and len(value) == 6 and all(
        type(x) in (int, float) and math.isfinite(x) and 0 <= x <= 1 for x in value
    ), "Invalid speech anchor")
    x, y, fx, fy, w, h = value
    require(w > 0 and h > 0 and fx+w <= 1.000001 and fy+h <= 1.000001
            and fx <= x <= fx+w and fy <= y <= fy+h, "Anchor outside face or raster")


def apply_visual_package(page, folder, journey_id):
    """Only called for explicitly opted-in folders, after the canonical compile."""
    folder = Path(folder)
    manifest_path = folder / "visual-manifest.json"
    require(not folder.is_symlink() and not manifest_path.is_symlink()
            and not (folder / "scenes").is_symlink(), "Visual package symlinks forbidden")
    manifest = json.loads(read_limited(manifest_path, MAX_MANIFEST), object_pairs_hook=unique_json)
    exact(manifest, ("format", "journeyId", "images", "beats"))
    require(manifest["format"] == "soft-glass.visual-package/1" and manifest["journeyId"] == journey_id,
            "Unsupported visual package or journey mismatch")
    require(page.count(MARKER) == 1 and page.count(HOOK) == 1, "Unsupported visual integration point")
    prefix, _, raw = page.partition(MARKER)
    data, end = json.JSONDecoder().raw_decode(raw.decode("utf-8"))
    require("siteVisualByBeat" not in data, "Visual package already applied")
    detached = data["scenario"].get("speechBubble") == "detached"
    valid_actors = {b[2] for b in data["beats"] if b[2] is not None}
    speakers = dict(zip(data["beatIds"], (b[2] for b in data["beats"]), strict=True))
    images, assignments = manifest["images"], manifest["beats"]
    require(isinstance(images, list) and 0 < len(images) <= 64, "Invalid image count")
    require(isinstance(assignments, dict) and 0 < len(assignments) <= len(speakers), "Invalid beat map")
    indexed = {}
    total = 0
    for item in images:
        exact(item, ("id", "revision", "sha256", "width", "height", "anchors"))
        ident = safe_id(item["id"])
        rev = item["revision"]
        require(type(rev) is int and 1 <= rev <= 999999, "Invalid revision")
        key = f"{ident}-r{rev}"
        asset = "site-visual-" + key
        require(key not in indexed and asset not in data["scenes"], "Duplicate visual ID")
        path = folder / "scenes" / (key + ".webp")
        require(not path.is_symlink() and path.resolve().parent == (folder / "scenes").resolve(),
                "Unsafe image path")
        content = read_limited(path, MAX_IMAGE)
        total += len(content)
        require(total <= MAX_TOTAL, "Visual package exceeds total image size")
        require(isinstance(item["sha256"], str) and hashlib.sha256(content).hexdigest() == item["sha256"],
                "Visual image hash mismatch")
        with Image.open(BytesIO(content)) as im:
            require(im.format == "WEBP" and not getattr(im, "is_animated", False), "Expected static WebP")
            w, h = im.size
            require(type(item["width"]) is int and type(item["height"]) is int and (w, h) == (item["width"], item["height"])
                    and 640 <= w <= 3840 and 360 <= h <= 2160 and abs(w / h - 16 / 9) <= .025,
                    "Unexpected visual dimensions or aspect ratio")
            im.load()
            require(im.convert("RGBA").getchannel("A").getextrema() == (255,255), "Scene must be opaque")
        anchors = item["anchors"]
        require(isinstance(anchors, dict) and (detached or anchors or "narration" in data.get("beatKinds", [])) and set(anchors) <= valid_actors,
                "Unknown actor in visual anchors")
        for anchor in anchors.values():
            check_anchor(anchor)
        indexed[key] = (asset, anchors)
        data["scenes"][asset] = "data:image/webp;base64," + base64.b64encode(content).decode("ascii")
        data["presentation"]["anchors"][asset] = anchors
    mapping = {}
    used = set()
    for beat, ref in assignments.items():
        require(beat in speakers, "Unknown visual beat")
        exact(ref, ("imageId", "revision"))
        ident = safe_id(ref["imageId"])
        require(type(ref["revision"]) is int, "Invalid beat revision")
        key = f"{ident}-r{ref['revision']}"
        require(key in indexed, "Unknown visual image revision")
        asset, anchors = indexed[key]
        require(detached or speakers[beat] is None or speakers[beat] in anchors, "Missing speaker anchor")
        mapping[beat] = asset
        used.add(key)
    require(used == set(indexed), "Unused visual image")
    data["siteVisualByBeat"] = mapping
    encoded = json.dumps(data, ensure_ascii=True, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c").encode("utf-8")
    tail = raw.decode("utf-8")[end:].encode("utf-8")
    result = prefix + MARKER + encoded + tail
    result = result.replace(HOOK, NEW_HOOK, 1)
    return result if detached else apply_bubble_placement(result)

def apply_bubble_placement(page):
    """Patch only opt-in dialogue geometry, using exact pinned integration points."""
    patches = (
        (b"if(changed){if(inIntro){", b"$(\'stage\').classList.toggle(\'site-visual-dialogue\',!inIntro&&Boolean(DATA.siteVisualByBeat?.[DATA.beatIds[i]]));if(changed){if(inIntro){"),
        (b"function layoutSpeech(i){", (Path(__file__).resolve().parents[1] / "tools/journey_player/prerendered_bubbles.js").read_bytes() + b"\nfunction layoutSpeech(i){"),
        (b"for(const xx of xs)for(const yy of ys){", b"const sitePlacement=DATA.siteVisualByBeat?.[DATA.beatIds[i]];if(sitePlacement)siteExpandCandidates(xs,ys,bw,bh,stage,sr,point,P.anchors[visualFor(i)],ox,oy,iw,ih);for(const xx of xs)for(const yy of ys){"),
        (b"const score=titleOverlap*4+", b"const score=(sitePlacement?sitePlacementPenalty(x,y,bw,bh,point,stage,sr,P.anchors[visualFor(i)],ox,oy,iw,ih):0)+titleOverlap*4+"),
    )
    for old, new in patches:
        require(page.count(old) == 1, "Unsupported speech placement integration point")
        page = page.replace(old, new, 1)
    style = (Path(__file__).resolve().parents[1] / "tools/journey_player/prerendered_bubbles.css").read_bytes()
    require(page.count(b"</head>") == 1, "Unsupported speech style integration point")
    return page.replace(b"</head>", b"<style>" + style + b"</style></head>", 1)
