"""Short music-only clip Reels: extra videos every day (John, Dec 14 2026: "post like 5-10 videos a day").

A clip is a 6-12 second "bold" Reel (rg/bold.py since Jan 1 2027; older ones used "just"), music only, no voice, so
it costs no ElevenLabs credits and posts automatically (no sound to add by hand). Clips live in
content/clips/*.yaml and take their claims from an already-verified post (`claims_from` + `claim_ids`),
so the evidence stays in one place and the usual verify.check gate applies on the post date.

Clip slots are V1, V2, ... (config clips.times_by_weekday). Slots listed in clips.instagram_slots post to
Instagram and mirror to TikTok at the same time; the others post to TikTok only.

Choosing a clip for a slot (pick):
- it must pass verify.check on that date (stale prices drop out on their own);
- a clip with no price claim may run again after clips.repeat_after_days; a price clip runs once;
- at most clips.max_per_series_per_day clips of one series per day, never the same clip twice a day;
- a clip whose source post (or a post in its avoid_near list) is queued within 3 days waits, so days don't repeat;
- it must lie inside post_from/post_until, and rg/variety.py must allow it: no holiday topic, and no subject that
  ran in any slot within variety.min_gap_days;
- least-used first, then priority (lower first), then file order.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import yaml

from . import posts, variety, verify
from .config import ROOT

CLIPS_DIR = ROOT / "content" / "clips"
LIVE_STATES = ("prepared", "pending", "scheduled", "published", "revoice")
DEFAULT_TAGS = ["#austin", "#atx", "#austinfood", "#groceryshopping"]
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def is_clip_slot(slot: str) -> bool:
    return slot.startswith("V") and slot[1:].isdigit()


def ccfg(cfg) -> dict:
    return cfg.get("clips") or {}


def slots_for(cfg, date: dt.date) -> list[str]:
    """Clip slots that run on a date. TikTok-only slots need the TikTok channel."""
    c = ccfg(cfg)
    if not c.get("enabled"):
        return []
    times = (c.get("times_by_weekday") or {}).get(WEEKDAYS[date.weekday()], {})
    ig = set(c.get("instagram_slots") or [])
    has_tt = bool(cfg.get("buffer_tiktok_channel_id"))
    out = [s for s in times if is_clip_slot(s) and (s in ig or has_tt)]
    return sorted(out, key=lambda s: int(s[1:]))


def on_instagram(cfg, slot: str) -> bool:
    return slot in set(ccfg(cfg).get("instagram_slots") or [])


def time_for(cfg, date: dt.date, slot: str) -> str:
    return ccfg(cfg)["times_by_weekday"][WEEKDAYS[date.weekday()]][slot]


def _post_index() -> dict[str, dict]:
    return {p["id"]: p for p in posts.calendar_posts() + posts.evergreen_posts()}


def _source_claims(src: dict, ids: list[str] | None) -> list[dict]:
    src_id = src["id"]
    claims = src.get("claims") or []
    if ids:
        by = {c.get("id"): c for c in claims}
        missing = [i for i in ids if i not in by]
        if missing:
            raise KeyError(f"{src_id} has no claim {', '.join(missing)}")
        claims = [by[i] for i in ids]
    return [dict(c) for c in claims]


def _first_comment(sources: list[dict]) -> str:
    for s in sources:
        if (s.get("first_comment") or "").strip():
            return s["first_comment"].strip()
    return ""


def normalize(raw: dict, path: Path | None = None, index: dict | None = None) -> dict:
    """Fill a clip file's defaults so the pipeline can treat it like any Reel post."""
    c = dict(raw)
    c.setdefault("format", "reel")
    c.setdefault("style", "just")
    c["music_only"] = True
    c.setdefault("series", "smart_tip")
    c.setdefault("priority", 5)
    c.setdefault("hashtags", list(DEFAULT_TAGS))
    c.setdefault("verification_gaps", [])
    c.setdefault("requires_footage_approval", False)
    index = index if index is not None else _post_index()
    src_ids = c.get("claims_from") or []
    if isinstance(src_ids, str):
        src_ids = [src_ids]
    c["claims_from"] = src_ids
    if not c.get("claims"):
        ids = c.get("claim_ids")
        claims = []
        for sid in src_ids:
            want = ids.get(sid) if isinstance(ids, dict) else ids
            if sid not in index:
                raise KeyError(f"{c['id']}: claims_from {sid} is not a post")
            claims += _source_claims(index[sid], want)
        c["claims"] = claims
    if not c.get("first_comment") and src_ids:
        c["first_comment"] = _first_comment([index[s] for s in src_ids])
    hook = c.get("hook") or {"style": "myth", "screen": c["beats"][0].get("small") or c.get("topic", "")}
    if isinstance(hook, str):
        hook = {"style": "myth", "screen": hook}
    hook.setdefault("say", hook["screen"])
    c["hooks"] = [hook, dict(hook), dict(hook)]
    c["chosen_hook"] = 0
    if path is not None:
        c["_path"] = str(path.relative_to(ROOT))
    return c


def load_all() -> list[dict]:
    index = _post_index()
    return [normalize(yaml.load(p.read_text(), Loader=posts.LOADER), p, index) for p in sorted(CLIPS_DIR.glob("*.yaml"))]


def find(clip_id: str) -> dict:
    for c in load_all():
        if c["id"] == clip_id:
            return c
    raise KeyError(clip_id)


def has_price(clip: dict) -> bool:
    return any(c.get("type") == "price" for c in clip.get("claims") or [])


def in_window(clip: dict, date: dt.date) -> bool:
    """post_from / post_until: for news that goes stale (a market's opening day)."""
    lo, hi = clip.get("post_from"), clip.get("post_until")
    return not (lo and date < dt.date.fromisoformat(str(lo))) and not (hi and date > dt.date.fromisoformat(str(hi)))


def _usage(ledger) -> tuple[dict[str, list[dt.date]], dict[str, list[dt.date]]]:
    """(dates each clip id is queued or posted, dates each post id fills any slot)."""
    clip_days: dict[str, list[dt.date]] = {}
    post_days: dict[str, list[dt.date]] = {}
    for key, e in ledger.entries.items():
        if not isinstance(e, dict) or e.get("state") not in LIVE_STATES or not e.get("post_id"):
            continue
        try:
            d = dt.date.fromisoformat(key[:10])
        except ValueError:
            continue
        target = clip_days if is_clip_slot(key[11:]) else post_days
        target.setdefault(e["post_id"], []).append(d)
    return clip_days, post_days


def pick(cfg, ledger, date: dt.date, slot: str, used_today: set[str]) -> dict | None:
    """The best free clip. When none is free under repeat_after_days, a non-price clip last used
    repeat_floor_days or more ago fills the slot (least recently used first) so the slot never goes empty
    while the weekly content run catches up (Dec 20 2026: slots went empty before the first refill)."""
    c = ccfg(cfg)
    strict = _pick(cfg, ledger, date, slot, used_today, int(c.get("repeat_after_days", 21)))
    floor = c.get("repeat_floor_days", 5)
    if strict is not None or floor is None:
        return strict
    return _pick(cfg, ledger, date, slot, used_today, int(floor), oldest_first=True)


def _pick(cfg, ledger, date: dt.date, slot: str, used_today: set[str], repeat: int,
          oldest_first: bool = False) -> dict | None:
    c = ccfg(cfg)
    per_series = int(c.get("max_per_series_per_day", 2))
    ig = on_instagram(cfg, slot)
    clip_days, post_days = _usage(ledger)
    pool = load_all()
    idx = variety.index() if variety.active(cfg, date) else None
    series_today: dict[str, int] = {}
    for cl in pool:
        if cl["id"] in used_today:
            series_today[cl["series"]] = series_today.get(cl["series"], 0) + 1
    ok = []
    for cl in pool:
        if cl["id"] in used_today or (ig and cl.get("instagram") is False):
            continue
        days = clip_days.get(cl["id"], [])
        if days and (has_price(cl) or any(abs((date - d).days) < repeat for d in days)):
            continue
        if series_today.get(cl["series"], 0) >= per_series:
            continue
        near = cl["claims_from"] + list(cl.get("avoid_near") or [])
        if any(abs((date - d).days) <= 3 for s in near for d in post_days.get(s, [])):
            continue
        if not in_window(cl, date) or not verify.check(cl, cfg, date).ok:
            continue
        if variety.problem(cfg, ledger, cl, date, idx=idx):
            continue
        last = max((d for d in days if d <= date), default=dt.date.min)
        ok.append((last if oldest_first else len(days), cl.get("priority", 5), cl))
    if not ok:
        return None
    ok.sort(key=lambda t: (t[0], t[1]))
    return ok[0][2]


def supply(cfg, ledger, start: dt.date, days: int = 14) -> dict:
    """How many verified clips are free for each of the next `days` days (for the weekly content run)."""
    pool = load_all()
    idx = variety.index()
    clip_days, _ = _usage(ledger)
    repeat = int(ccfg(cfg).get("repeat_after_days", 21))
    out = {}
    for i in range(days):
        d = start + dt.timedelta(days=i)
        free = 0
        for cl in pool:
            used = clip_days.get(cl["id"], [])
            if used and (has_price(cl) or any(abs((d - u).days) < repeat for u in used)):
                continue
            if in_window(cl, d) and verify.check(cl, cfg, d).ok and not variety.problem(cfg, ledger, cl, d, idx=idx):
                free += 1
        out[str(d)] = {"free": free, "need": len(slots_for(cfg, d))}
    return out
