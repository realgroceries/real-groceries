"""Auto-tag farms, markets and shops that a post names (John, Dec 9 2026).

Any post whose text names a spot in content/tags/handles.yaml gets a "Featuring @handle" line in its
Instagram caption, and carousel slides that name a spot get an Instagram user tag for it. Handles come
only from each spot's own website (see the yaml). TikTok gets no handles: Instagram handles don't map
to TikTok accounts. The Friday weekend post tags its own way (rg/weekend.py) and is skipped here.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
HANDLES = ROOT / "content" / "tags" / "handles.yaml"
MAX_MENTIONS = 10  # Instagram allows 20 per caption; more than this reads as spam
SKIP_KEYS = {"id", "_path", "hashtags", "verification_gaps", "mentions", "auto_mentions", "url", "series",
             "series_label", "style", "format", "photo", "photo_search", "query"}


def load(path: Path = HANDLES) -> dict:
    data = yaml.safe_load(path.read_text()) if path.exists() else {}
    return {k: v for k, v in (data or {}).items()
            if v and v.get("ig") and v.get("names") and v.get("source") and v.get("checked")}


def _pattern(name: str) -> re.Pattern:
    # Whole words, case-sensitive (these are proper nouns), never inside a hashtag, @handle or longer domain.
    return re.compile(r"(?<![\w#@.])" + re.escape(name) + r"(?![\w])")


def _strings(obj, key: str = ""):
    if key in SKIP_KEYS:
        return
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _strings(v, str(k))
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v, key)


def handles_in(text: str, handles: dict | None = None) -> list[str]:
    """Handles of the spots this text names, in the order they first appear."""
    handles = load() if handles is None else handles
    hits = []
    for v in handles.values():
        pos = [m.start() for n in v["names"] for m in _pattern(str(n)).finditer(text or "")]
        if pos:
            hits.append((min(pos), v["ig"]))
    out = []
    for _, h in sorted(hits):
        if h not in out:
            out.append(h)
    return out


def find(post: dict, handles: dict | None = None) -> list[str]:
    """Handles for every spot the post names anywhere (caption, slides, beats, sources)."""
    if post.get("series") == "weekend":
        return []
    text = "\n".join(_strings(post))
    already = set(re.findall(r"@([\w.]+)", post.get("caption") or ""))
    return [h for h in handles_in(text, handles) if h not in already][:MAX_MENTIONS]


def mention_line(handles: list[str]) -> str:
    return ("Featuring " + " ".join("@" + h for h in handles)) if handles else ""


def slide_tags(post: dict, handles: dict | None = None, max_per_image: int = 20) -> list[list[dict]]:
    """Instagram user tags per carousel slide: each spot the slide names, near the bottom of the image."""
    allowed = set(post.get("auto_mentions") or [])
    out = []
    for s in post.get("slides") or []:
        found = [h for h in handles_in("\n".join(_strings(s)), handles) if h in allowed][:max_per_image]
        out.append([{"handle": h, "x": round(0.2 + 0.6 * (i % 4) / 3, 3), "y": round(0.88 - 0.06 * (i // 4), 3)}
                    for i, h in enumerate(found)])
    return out
