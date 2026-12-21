"""Daily 3x3 food photo grid carousel, slot G (John, Dec 14 2026: "create more like this and generate one per day").

A grid post is a carousel of `food_grid` slides (rg/formats.py): a big title on white pills, a subtitle and nine
labelled AI food photos on a pastel background, modeled on a cookingimprovement carousel John liked (format only).
Posts live in content/grids/*.yaml with their own claims and sources, like calendar posts, but they are not tied
to a calendar day: each day the pipeline picks one for slot G.

Choosing a post for a day (pick):
- it must pass verify.check on that date (price grids drop out once their prices are older than allowed);
- `post_from` / `post_until` (ISO dates, optional) limit seasonal posts ("in season in Texas in December");
- a post with no price claim may run again after grids.repeat_after_days; a price post runs once;
- least-used first, then priority (lower first), then file order.
"""
from __future__ import annotations

import datetime as dt

import yaml

from . import verify
from .config import ROOT

GRIDS_DIR = ROOT / "content" / "grids"
SLOT = "G"
LIVE_STATES = ("prepared", "pending", "scheduled", "published", "revoice")
DEFAULT_TAGS = ["#austin", "#atx", "#austinfood", "#groceryshopping"]
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def gcfg(cfg) -> dict:
    return cfg.get("grids") or {}


def runs_on(cfg, date: dt.date) -> bool:
    g = gcfg(cfg)
    return bool(g.get("enabled")) and WEEKDAYS[date.weekday()] in (g.get("times_by_weekday") or {})


def time_for(cfg, date: dt.date) -> str:
    return gcfg(cfg)["times_by_weekday"][WEEKDAYS[date.weekday()]]


def tiktok_time_for(cfg, date: dt.date) -> str | None:
    return (gcfg(cfg).get("tiktok_times_by_weekday") or {}).get(WEEKDAYS[date.weekday()])


def normalize(raw: dict, path=None) -> dict:
    p = dict(raw)
    p.setdefault("format", "carousel")
    p.setdefault("style", "grid")
    p.setdefault("series", "smart_tip")
    p.setdefault("priority", 5)
    p.setdefault("hashtags", list(DEFAULT_TAGS))
    p.setdefault("verification_gaps", [])
    p.setdefault("requires_footage_approval", False)
    p.setdefault("cta_keyword", "GUIDE")
    if not p.get("hooks"):
        t = p["slides"][0].get("title") or p.get("topic", "")
        p["hooks"] = [{"style": "number", "say": t, "screen": t}]
    while len(p["hooks"]) < 3:  # hooks.choose wants three options; grids use the first
        p["hooks"].append(dict(p["hooks"][0]))
    p["hooks"] = p["hooks"][:3]
    p["chosen_hook"] = 0
    if path is not None:
        p["_path"] = str(path.relative_to(ROOT))
    return p


def load_all() -> list[dict]:
    return [normalize(yaml.safe_load(f.read_text()), f) for f in sorted(GRIDS_DIR.glob("*.yaml"))]


def find(post_id: str) -> dict:
    for p in load_all():
        if p["id"] == post_id:
            return p
    raise KeyError(post_id)


def has_price(post: dict) -> bool:
    return any(c.get("type") == "price" for c in post.get("claims") or [])


def in_window(post: dict, date: dt.date) -> bool:
    lo, hi = post.get("post_from"), post.get("post_until")
    if lo and date < dt.date.fromisoformat(str(lo)):
        return False
    return not (hi and date > dt.date.fromisoformat(str(hi)))


def _usage(ledger) -> dict[str, list[dt.date]]:
    days: dict[str, list[dt.date]] = {}
    for key, e in ledger.entries.items():
        if not isinstance(e, dict) or e.get("state") not in LIVE_STATES or not e.get("post_id"):
            continue
        if key[11:] != SLOT:
            continue
        try:
            days.setdefault(e["post_id"], []).append(dt.date.fromisoformat(key[:10]))
        except ValueError:
            continue
    return days


def _free(post, date, used, repeat) -> bool:
    if used and (has_price(post) or any(abs((date - d).days) < repeat for d in used)):
        return False
    return in_window(post, date)


def pick(cfg, ledger, date: dt.date, exclude: set[str] = frozenset()) -> dict | None:
    """The best free grid post. When none is free under repeat_after_days, a non-price grid last used
    repeat_floor_days or more ago fills the slot (least recently used first), so slot G doesn't go empty
    while the weekly content run catches up (Dec 20 2026)."""
    strict = _pick(cfg, ledger, date, exclude, int(gcfg(cfg).get("repeat_after_days", 60)))
    floor = gcfg(cfg).get("repeat_floor_days", 7)
    if strict is not None or floor is None:
        return strict
    return _pick(cfg, ledger, date, exclude, int(floor), oldest_first=True)


def _pick(cfg, ledger, date: dt.date, exclude, repeat: int, oldest_first: bool = False) -> dict | None:
    usage = _usage(ledger)
    ok = []
    for p in load_all():
        used = usage.get(p["id"], [])
        if p["id"] in exclude or not _free(p, date, used, repeat):
            continue
        if not verify.check(p, cfg, date).ok:
            continue
        last = max((d for d in used if d <= date), default=dt.date.min)
        ok.append((last if oldest_first else len(used), p.get("priority", 5), p))
    if not ok:
        return None
    ok.sort(key=lambda t: (t[0], t[1]))
    return ok[0][2]


def supply(cfg, ledger, start: dt.date, days: int = 14) -> dict:
    """Verified grid posts free on each of the next `days` days (for the weekly content run)."""
    pool = load_all()
    usage = _usage(ledger)
    repeat = int(gcfg(cfg).get("repeat_after_days", 60))
    out = {}
    for i in range(days):
        d = start + dt.timedelta(days=i)
        free = sum(1 for p in pool if _free(p, d, usage.get(p["id"], []), repeat) and verify.check(p, cfg, d).ok)
        out[str(d)] = {"free": free, "need": 1 if runs_on(cfg, d) else 0}
    return out
