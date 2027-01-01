"""Read post files (content/posts/*.yaml and content/evergreen/*.yaml)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml

from .config import ROOT

POSTS_DIR = ROOT / "content" / "posts"
EVERGREEN_DIR = ROOT / "content" / "evergreen"


LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)  # the C parser, about 8x faster


def _load_dir(d: Path) -> list[dict]:
    posts = []
    for p in sorted(d.glob("*.yaml")):
        post = yaml.load(p.read_text(), Loader=LOADER)
        post["_path"] = str(p.relative_to(ROOT))
        posts.append(post)
    return posts


def calendar_posts() -> list[dict]:
    return _load_dir(POSTS_DIR)


def evergreen_posts() -> list[dict]:
    return _load_dir(EVERGREEN_DIR)


def find(post_id: str) -> dict:
    for p in calendar_posts() + evergreen_posts():
        if p["id"] == post_id:
            return p
    raise KeyError(post_id)


def for_slot(day: int, slot: str) -> dict | None:
    for p in calendar_posts():
        if p.get("day") == day and p.get("slot") == slot:
            return p
    return None


def content_hash(post: dict) -> str:
    """Stable hash of what would be published, used for duplicate prevention."""
    keep = {k: post.get(k) for k in ("id", "format", "caption", "beats", "slides", "chosen_hook")}
    if post.get("items"):  # "tags" Reels keep their prices here; other posts hash as before
        keep["items"] = post["items"]
    return hashlib.sha256(json.dumps(keep, sort_keys=True, default=str).encode()).hexdigest()[:16]


def reel_as_carousel(post: dict) -> dict:
    """A narrated Reel turned into a photo carousel: cover (the hook), one card per beat, a closing card.

    Dec 9, 2026: on TikTok, photo carousels out-pull our videos, and plain fact Reels lose people in 2-3 s.
    The TikTok-only slot C posts its Reel this way (config tiktok_c_photos). Same claims and sources,
    no voice, no credits.
    """
    beats = post.get("beats") or []
    title_beat = next((b for b in beats if b.get("visual") == "title"), {})
    cta_beat = next((b for b in beats if b.get("visual") == "cta"), {})
    slides = [{"type": "cover", "title": "", "sub": title_beat.get("sub") or post.get("topic", "")}]
    for b in beats:
        if b.get("visual") in ("title", "cta"):
            continue
        screen = (b.get("screen") or "").strip()
        kicker = (b.get("kicker") or "").strip()
        say = (b.get("say") or "").strip()
        title = f"{kicker}: {screen}" if kicker and screen else screen or kicker
        if not title and not say:
            continue
        spec = {"type": "text", "title": title or say}
        if title and say and say.lower() != title.lower() and _reads_well(say):
            spec["body"] = say
        slides.append(spec)
    slides = slides[:9]
    src = (post.get("first_comment") or "").strip()
    if src and len(slides) > 1:
        slides[-1]["source"] = src[:160]
    slides.append({"type": "cta", "title": cta_beat.get("screen") or "Save this for your next grocery run",
                   "body": "Follow @realgroceries for Austin grocery prices."})
    out = {k: v for k, v in post.items() if k not in ("beats", "style", "items")}
    out.update(format="carousel", slides=slides, slideshow=False, from_reel=post["id"])
    return out


_SPOKEN = ("sixty", "seventy", "eighty", "ninety", "twenty", "thirty", "forty", "fifty", "hundred", "...")


def _reads_well(say: str) -> bool:
    """Narration written for the ear (spelled-out prices, ellipses) stays off the cards."""
    low = say.lower()
    return not any(w in low for w in _SPOKEN)
