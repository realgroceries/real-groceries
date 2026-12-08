"""Read post files (content/posts/*.yaml and content/evergreen/*.yaml)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml

from .config import ROOT

POSTS_DIR = ROOT / "content" / "posts"
EVERGREEN_DIR = ROOT / "content" / "evergreen"


def _load_dir(d: Path) -> list[dict]:
    posts = []
    for p in sorted(d.glob("*.yaml")):
        post = yaml.safe_load(p.read_text())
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
