"""Pictures for Reels.

Two sources, in this order:
1. John's own photos in content/photos/<post_id>/ (shelf shots, price tags, market stalls).
2. Free stock photos from Pixabay (needs the PIXABAY_API_KEY secret). Pixabay's content
   license allows modification and use without attribution. Images are downloaded and
   cached (the API asks for 24 h caching and no hotlinking).

Stock photos are generic illustrations. They are labelled "Stock photo" on screen and are
never used in How It Was Raised posts, so nothing passes as footage of a real farm or store.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
OWN_DIR = ROOT / "content" / "photos"
CACHE = Path(os.environ.get("RG_PHOTO_CACHE", Path.home() / ".cache" / "rg-photos"))
API = "https://pixabay.com/api/"
PHOTO_VISUALS = ("title", "fact")
NO_STOCK_SERIES = {"how_raised"}

# First match wins. Generic subjects only: no brands, stores or specific farms.
QUERIES = [
    (r"sweet potato", "sweet potatoes"),
    (r"farmers? market|market", "farmers market produce"),
    (r"pasture|outdoor|outside|grass", "chickens on grass"),
    (r"cage|barn|indoors", "chickens in barn"),
    (r"\bhens?\b|chicken", "hens farm"),
    (r"organic", "organic eggs"),
    (r"pack date|julian|carton date", "egg carton"),
    (r"price|cents|\$|cheap|cost|per egg|dozen", "grocery shopping eggs"),
    (r"label|carton", "egg carton"),
    (r"egg", "brown eggs"),
    (r"preorder|farm", "small farm"),
    (r"store|aisle|shop", "grocery store aisle"),
]


# Decorative or off-topic shots read as "generic AI video". Skip any hit tagged with these.
BAD_TAGS = {"easter", "easter egg", "easter eggs", "painted", "decoration", "decorative", "chocolate",
            "christmas", "illustration", "art", "toy", "cartoon", "nest", "bird", "quail", "holiday",
            "bunny", "rabbit", "pastel", "colorful", "colourful", "spring", "dye", "dyed", "3d",
            "render", "background", "texture", "wallpaper", "isolated", "white background"}


def _relevant(hit: dict, q: str) -> bool:
    tags = {t.strip().lower() for t in hit.get("tags", "").split(",") if t.strip()}
    if tags & BAD_TAGS or any(w in BAD_TAGS for t in tags for w in t.split()):
        return False
    words = {w.rstrip("s") for w in q.lower().split() if len(w) > 3}
    tag_words = {w.rstrip("s") for t in tags for w in t.split()}
    return bool(words & tag_words)


def query_for(beat: dict, post: dict) -> str:
    if beat.get("photo_query"):
        return beat["photo_query"]
    text = " ".join(str(beat.get(k, "")) for k in ("screen", "say", "kicker", "sub")) + " " + str(post.get("topic", ""))
    for pat, q in QUERIES:
        if re.search(pat, text, re.I):
            return q
    return "fresh groceries"


def _get_json(url: str) -> dict:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "real-groceries-pipeline"}),
                                timeout=30) as r:
        return json.loads(r.read())


def _search(q: str) -> list[dict]:
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        return []
    CACHE.mkdir(parents=True, exist_ok=True)
    cpath = CACHE / f"q-{hashlib.sha1(q.encode()).hexdigest()[:12]}.json"
    if cpath.exists() and time.time() - cpath.stat().st_mtime < 24 * 3600:
        return json.loads(cpath.read_text())
    params = {"key": key, "q": q, "image_type": "photo", "orientation": "vertical", "safesearch": "true",
              "per_page": 30, "min_height": 1200, "order": "popular"}
    try:
        hits = _get_json(API + "?" + urllib.parse.urlencode(params)).get("hits", [])
    except Exception as e:  # noqa: BLE001  network or quota: Reels fall back to graphics
        print(f"pixabay search failed for {q!r}: {e}")
        return json.loads(cpath.read_text()) if cpath.exists() else []
    hits = [{"id": h["id"], "url": h["largeImageURL"], "tags": h.get("tags", ""), "page": h.get("pageURL")}
            for h in hits if h.get("largeImageURL")]
    cpath.write_text(json.dumps(hits))
    return hits


def by_id(pid: int | str) -> dict | None:
    """One Pixabay photo picked by hand (its id from the pixabay.com page URL)."""
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        return None
    CACHE.mkdir(parents=True, exist_ok=True)
    cpath = CACHE / f"id-{pid}.json"
    if cpath.exists() and time.time() - cpath.stat().st_mtime < 24 * 3600:
        return json.loads(cpath.read_text())
    try:
        hits = _get_json(API + "?" + urllib.parse.urlencode({"key": key, "id": pid})).get("hits", [])
    except Exception as e:  # noqa: BLE001
        print(f"pixabay id lookup failed for {pid}: {e}")
        return None
    if not hits:
        return None
    h = hits[0]
    hit = {"id": h["id"], "url": h["largeImageURL"], "tags": h.get("tags", ""), "page": h.get("pageURL")}
    cpath.write_text(json.dumps(hit))
    return hit


def _download(hit: dict) -> Path | None:
    p = CACHE / f"img-{hit['id']}.jpg"
    if not p.exists():
        try:
            req = urllib.request.Request(hit["url"], headers={"User-Agent": "real-groceries-pipeline"})
            with urllib.request.urlopen(req, timeout=60) as r:
                p.write_bytes(r.read())
        except Exception as e:  # noqa: BLE001
            print(f"pixabay download failed for {hit['id']}: {e}")
            return None
    return p


def _own(post_id: str) -> list[Path]:
    d = OWN_DIR / post_id
    if not d.is_dir():
        return []
    return sorted(p for p in d.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".heic"))


def for_post(post: dict, beats: list[dict]) -> dict[int, dict]:
    """Map beat index -> {"image": PIL.Image, "source": "own"|"stock", "credit": str}."""
    slots = [i for i, b in enumerate(beats) if b.get("visual") in PHOTO_VISUALS and not b.get("no_photo")]
    out: dict[int, dict] = {}
    own = _own(post["id"])
    for i, path in zip(slots, own):
        try:
            out[i] = {"image": ImageOps.exif_transpose(Image.open(path)).convert("RGB"), "source": "own",
                      "credit": f"own:{path.name}"}
        except Exception as e:  # noqa: BLE001
            print(f"could not open {path}: {e}")
    if post.get("series") in NO_STOCK_SERIES or post.get("requires_footage_approval"):
        return out
    used: set[int] = set()
    for i in slots:
        if i in out:
            continue
        q = query_for(beats[i], post)
        hits = [h for h in _search(q) if h["id"] not in used and _relevant(h, q)]
        if not hits:
            continue
        # Vary the pick by post and beat, from the 10 most popular results.
        h = hits[int(hashlib.sha1(f"{post['id']}:{i}".encode()).hexdigest(), 16) % min(10, len(hits))]
        path = _download(h)
        if path is None:
            continue
        used.add(h["id"])
        out[i] = {"image": Image.open(path).convert("RGB"), "source": "stock", "credit": f"pixabay:{h['id']}"}
    return out
