"""Keeps the feed from repeating itself (John, Jan 1 2027: "Repetitive and the topic of holiday foods").

Every post and clip names its `subject` (one place, food or question). From variety.from on:
- a subject can't come back in any slot within variety.min_gap_days;
- posts that mention a holiday don't run (variety.block_holidays).
"""
from __future__ import annotations

import datetime as dt
import re

HOLIDAY = re.compile(
    r"\b(holidays?|christmas|xmas|thanksgiving|new year'?s?(?: day| eve)?|nochebuena|hanukkah|easter|valentine'?s?|super bowl|"
    r"turkey (?:day|thaw\w*|leftovers)|thaw\w* (?:a |the |your )?turkey|leftover turkey|eggnog|(?:spiral|holiday) ham|stuffing|cranberry sauce|"
    r"black-eyed peas)\b", re.I)


def vcfg(cfg) -> dict:
    return cfg.get("variety") or {}


def active(cfg, date: dt.date) -> bool:
    start = vcfg(cfg).get("from")
    return bool(start) and date >= dt.date.fromisoformat(str(start))


def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from _strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from _strings(v)


def holiday_word(post: dict) -> str | None:
    """The first holiday word a viewer would see or hear, or None. Claims and sources don't count."""
    seen = {k: post.get(k) for k in ("topic", "hooks", "hook", "beats", "slides", "caption", "cta", "items")}
    for s in _strings(seen):
        m = HOLIDAY.search(s)
        if m:
            return m.group(0)
    return None


def index() -> tuple[dict[str, str], list[dict]]:
    """(post id -> subject, calendar posts). Reads every content file: build it once and pass it to problem()."""
    from . import clips, posts
    cal = posts.calendar_posts()
    return {p["id"]: p["subject"] for p in cal + posts.evergreen_posts() + clips.load_all() if p.get("subject")}, cal


def near(cfg, ledger, post: dict, date: dt.date, skip_key: str | None = None, idx=None) -> str | None:
    """Key of the queued, posted or planned post with this subject too close to `date`, or None."""
    from .clips import LIVE_STATES
    subject = post.get("subject")
    if not subject:
        return None
    gap = int(vcfg(cfg).get("min_gap_days", 14))
    subjects, cal = idx or index()
    for key, e in ledger.entries.items():
        if key == skip_key or not isinstance(e, dict) or e.get("state") not in LIVE_STATES or e.get("kind") == "story":
            continue
        if subjects.get(e.get("post_id")) != subject or not re.match(r"\d{4}-\d\d-\d\d:", key):
            continue
        if abs((date - dt.date.fromisoformat(key[:10])).days) < gap:
            return key
    if cfg.get("start_date"):
        day = (date - dt.date.fromisoformat(str(cfg["start_date"]))).days + 1
        for p in cal:
            if p.get("subject") == subject and p["id"] != post["id"] and abs(p["day"] - day) < gap:
                return p["id"]
    return None


def problem(cfg, ledger, post: dict, date: dt.date, skip_key: str | None = None, idx=None) -> str | None:
    """Why this post can't run on this date, or None."""
    if not active(cfg, date):
        return None
    if vcfg(cfg).get("block_holidays", True) and (w := holiday_word(post)):
        return f"holiday topic ({w})"
    other = near(cfg, ledger, post, date, skip_key, idx)
    return f"subject '{post['subject']}' runs too close to {other}" if other else None
