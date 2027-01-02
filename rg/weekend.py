"""Friday "Open this weekend" post, built from the market-day map (site/map/spots.js).

Every Friday the pipeline adds slot W: an Instagram carousel (mirrored to TikTok as a photo post)
listing the markets, farm stands and preorder pickups open that Saturday and Sunday, with hours.

Rules:
- Only spots whose `checked` date is fresh enough make the post: weekend.max_age_days (14) counted
  to the Sunday, or weekend.holiday_max_age_days (7) when the weekend touches Dec 24 to Jan 1,
  when markets change hours. Stale spots are left out and named in an alert so someone rechecks them.
- Fewer than weekend.min_spots fresh spots: no post that Friday, and an alert.
- Instagram handles come from content/weekend/handles.yaml. Each one was read off the market's or
  farm's own website (source + date in that file); a spot without a verified handle is listed by name.
  Handles go in the caption as @mentions and as user tags on the slide that lists the spot.
- TikTok gets names only: Instagram handles don't map to TikTok accounts.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import re
from pathlib import Path

import yaml

from .config import ROOT

SPOTS_JS = ROOT / "site" / "map" / "spots.js"
HANDLES = ROOT / "content" / "weekend" / "handles.yaml"
DOWNTOWN = (30.2672, -97.7431)
NEAR_MILES = 12          # "In Austin" vs "Worth the drive"
ROWS_PER_SLIDE = 6
MAX_SLIDES = 10
JS_DAY = {6: "Sat", 0: "Sun"}  # spots.js days: 0=Sun ... 6=Sat
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


# ---- data -----------------------------------------------------------------

def _js_to_json(src: str) -> str:
    """Turn the object-literal JS in spots.js into JSON: quote bare and numeric keys, drop comments and trailing commas."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c == '"':
            j = i + 1
            while src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            out.append(src[i:j + 1])
            i = j + 1
        elif src.startswith("//", i):
            i = src.find("\n", i)
            i = n if i < 0 else i
        elif c.isdigit():
            # Numbers, or numeric keys such as the weekday keys in hrs: { 0: [...], 6: [...] }.
            word = re.match(r"\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", src[i:]).group(0)
            rest = src[i + len(word):].lstrip(" \t")
            out.append(f'"{word}"' if rest.startswith(":") else word)
            i += len(word)
        elif c.isalpha() or c == "_":
            m = re.match(r"[A-Za-z_]\w*", src[i:])
            word = m.group(0)
            rest = src[i + len(word):].lstrip(" \t")
            out.append(f'"{word}"' if rest.startswith(":") else word)
            i += len(word)
        else:
            out.append(c)
            i += 1
    s = "".join(out)
    return re.sub(r",(\s*[\]}])", r"\1", s)


def load_spots(path: Path = SPOTS_JS) -> tuple[str, list[dict]]:
    src = path.read_text()
    checked = re.search(r'RG_CHECKED\s*=\s*"([^"]+)"', src).group(1)
    body = src[src.index("RG_SPOTS"):]
    body = body[body.index("["):body.rindex("]") + 1]
    return checked, json.loads(_js_to_json(body))


def load_handles(path: Path = HANDLES) -> dict:
    data = yaml.safe_load(path.read_text()) if path.exists() else {}
    return {k: v for k, v in (data or {}).items() if v and v.get("ig") and v.get("source") and v.get("checked")}


# ---- day rules --------------------------------------------------------------

def _js_weekday(d: dt.date) -> int:
    return (d.weekday() + 1) % 7


def open_on(spot: dict, d: dt.date) -> bool:
    wd = _js_weekday(d)
    if "days" in spot:
        return wd in spot["days"]
    nth = spot.get("nth") or {}
    return nth.get("day") == wd and (d.day - 1) // 7 + 1 == nth.get("n")


def holiday_weekend(sat: dt.date) -> bool:
    for d in (sat, sat + dt.timedelta(days=1)):
        if (d.month == 12 and d.day >= 24) or (d.month == 1 and d.day == 1):
            return True
    return False


def max_age(cfg: dict, sat: dt.date) -> int:
    w = cfg.get("weekend") or {}
    return int(w.get("holiday_max_age_days", 7) if holiday_weekend(sat) else w.get("max_age_days", 14))


def fresh(spot: dict, sun: dt.date, days: int) -> bool:
    return (sun - dt.date.fromisoformat(spot["checked"])).days <= days


def miles(spot: dict) -> float:
    la1, lo1 = map(math.radians, DOWNTOWN)
    la2, lo2 = math.radians(spot["lat"]), math.radians(spot["lng"])
    a = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 3958.8 * 2 * math.asin(math.sqrt(a))


# ---- text -----------------------------------------------------------------

def hhmm(t: str) -> str:
    h, m = map(int, t.split(":"))
    ap = "am" if h < 12 else "pm"
    h = h % 12 or 12
    return f"{h}{ap}" if m == 0 else f"{h}:{m:02d}{ap}"


def open_close(spot: dict, d: dt.date) -> tuple[str, str]:
    """Hours on that day: the per-day override in hrs (0=Sun) when there is one, as on the map page."""
    o, c = (spot.get("hrs") or {}).get(str(_js_weekday(d))) or (spot["open"], spot["close"])
    return o, c


def hours(spot: dict, d: dt.date) -> str:
    o, c = open_close(spot, d)
    return f"{hhmm(o)}-{hhmm(c)}"


def short_date(d: dt.date) -> str:
    return f"{MONTHS[d.month - 1]} {d.day}"


def kind_label(spot: dict) -> str:
    if spot.get("nth"):
        nth = spot["nth"]
        return f"{['', '1st', '2nd', '3rd', '4th', '5th'][nth['n']]} Sunday only" if nth["day"] == 0 else "monthly"
    if "store" in spot["name"].lower():
        return "Farm store"
    label = {"stand": "Farm stand", "pickup": "Farm pickup"}.get(spot.get("type"), "")
    return "" if label.lower() in (spot.get("where") or "").lower() else label


# ---- the post -------------------------------------------------------------

def friday_weekend(friday: dt.date) -> tuple[dt.date, dt.date]:
    return friday + dt.timedelta(days=1), friday + dt.timedelta(days=2)


def pick(cfg: dict, friday: dt.date, spots: list[dict] | None = None) -> dict:
    """Spots open Sat and Sun, split fresh vs stale, each group sorted near-first."""
    sat, sun = friday_weekend(friday)
    if spots is None:
        _, spots = load_spots()
    limit = max_age(cfg, sat)
    out = {"sat": [], "sun": [], "stale": []}
    for s in spots:
        days = [k for k, d in (("sat", sat), ("sun", sun)) if open_on(s, d)]
        if not days:
            continue
        if not fresh(s, sun, limit):
            out["stale"].append(s)
            continue
        for k in days:
            out[k].append(s)
    for k, d in (("sat", sat), ("sun", sun)):
        out[k].sort(key=lambda s: (miles(s) > NEAR_MILES, open_close(s, d)[0], miles(s)))
    return out


MAX_CAPTION_MENTIONS = 20  # Instagram's hard limit; weekend.caption_mentions picks how many we use (default 0)


def _rows(group: list[dict], handles: dict, d: dt.date) -> list[dict]:
    rows = []
    for s in group:
        h = handles.get(s["id"], {}).get("ig")
        rows.append({"id": s["id"], "name": s["name"], "where": s["where"], "hours": hours(s, d),
                     "tag": kind_label(s), "ig": h, "far": miles(s) > NEAR_MILES})
    return rows


def _chunks(rows: list[dict], size: int) -> list[list[dict]]:
    if not rows:
        return []
    k = math.ceil(len(rows) / size)
    per = math.ceil(len(rows) / k)  # spread evenly: 7 rows -> 4 + 3, not 6 + 1
    return [rows[i:i + per] for i in range(0, len(rows), per)]


def build(cfg: dict, friday: dt.date, spots: list[dict] | None = None, handles: dict | None = None) -> dict | None:
    """The W-slot post for this Friday, or None when there isn't enough fresh data."""
    w = cfg.get("weekend") or {}
    if friday.weekday() != 4:
        return None
    sat, sun = friday_weekend(friday)
    handles = load_handles() if handles is None else handles
    got = pick(cfg, friday, spots)
    n_spots = len({s["id"] for s in got["sat"] + got["sun"]})
    if n_spots < int(w.get("min_spots", 4)):
        return None
    checked = max(dt.date.fromisoformat(s["checked"]) for s in got["sat"] + got["sun"])
    oldest = min(dt.date.fromisoformat(s["checked"]) for s in got["sat"] + got["sun"])
    span = f"Sat {short_date(sat)} + Sun {short_date(sun)}"
    slides = [{"type": "cover", "title": "", "sub": f"{span}. Hours checked with each market"}]
    for day, label in (("sat", "SATURDAY"), ("sun", "SUNDAY")):
        rows = _rows(got[day], handles, sat if day == "sat" else sun)
        near = [r for r in rows if not r["far"]]
        far = [r for r in rows if r["far"]]
        for part, sub in ((near, "In Austin"), (far, "Worth the drive")):
            chunks = _chunks(part, ROWS_PER_SLIDE)
            for i, ch in enumerate(chunks):
                more = f" ({i + 1}/{len(chunks)})" if len(chunks) > 1 else ""
                slides.append({"type": "spots", "day": label, "date": short_date(sat if day == "sat" else sun),
                               "title": f"{sub}{more}", "rows": ch})
    slides.append({"type": "cta", "title": "Every market, every day of the week",
                   "body": "Our free map shows what's open any day. Comment MAP and we'll DM it, "
                           "or tap the link in our bio."})
    while len(slides) > MAX_SLIDES:  # drop the farthest "worth the drive" slide first
        far_idx = [i for i, s in enumerate(slides) if s.get("type") == "spots" and "drive" in s["title"]]
        slides.pop(far_idx[-1] if far_idx else -2)
    shown = [r for s in slides if s.get("type") == "spots" for r in s["rows"]]
    shown_ids = {r["id"] for r in shown}
    for s in slides:
        if s.get("type") == "spots":
            s["source"] = "Hours from each market's own site. Holidays and weather can change them."

    hooks = [
        {"style": "local", "say": "Open this weekend around Austin", "screen": "Open this weekend around Austin"},
        {"style": "number", "say": f"{len(shown_ids)} Austin markets open this weekend",
         "screen": f"{len(shown_ids)} farmers markets & farm stands open this weekend"},
        {"style": "question", "say": "Where are you shopping local this weekend?",
         "screen": "Where to buy local food in Austin this weekend"},
    ]
    week = friday.isocalendar()[1]
    # Dec 10, 2026: Instagram flagged carousels as "potential spam"; mass @mentions and links are on
    # Buffer's list of spam triggers. The slide user tags still tag (and notify) every spot.
    cap_mentions = min(MAX_CAPTION_MENTIONS, int(w.get("caption_mentions", 0)))

    def line(r, where=True, seen=None):
        # Each handle once per caption, at most cap_mentions.
        h = ""
        if r.get("ig") and seen is not None and r["ig"] not in seen and len(seen) < cap_mentions:
            seen.add(r["ig"])
            h = f" @{r['ig']}"
        w = f", {r['where']}" if where else ""
        return f"• {r['name']}{h}{w}, {r['hours']}"

    def tline(r):
        return f"• {r['name']}, {r['hours']}"

    def body(where):
        ig, tt, seen = [], [], set()
        for day, label in (("sat", "SATURDAY"), ("sun", "SUNDAY")):
            rows = [r for r in _rows(got[day], handles, sat if day == "sat" else sun) if r["id"] in shown_ids]
            if rows:
                ig += ["", label] + [line(r, where, seen) for r in rows]
                tt += ["", label] + [tline(r) for r in rows]
        return ig, tt

    body_ig, body_tt = body(True)
    holiday = holiday_weekend(sat)
    warn = ("Holiday weekend: check the market's page before you go." if holiday
            else "Hours change with holidays and weather, so check the market's page before you go.")
    caption = "\n".join([f"Open this weekend around Austin, {span}. Hours checked with each market's own site "
                         f"({short_date(oldest)}{'' if oldest == checked else '-' + short_date(checked)})."]
                        + body_ig + ["", warn])
    if len(caption) > 1700:  # keep room for CTA, sources line and hashtags under Instagram's 2,200
        caption = "\n".join([f"Open this weekend around Austin, {span}."] + body(False)[0] + ["", warn])
    if len(caption) > 1700:  # still long: drop the last spots of the longer day, then point to the map
        lines, dropped = body(False)[0], 0
        while len("\n".join(lines)) > 1500:
            bullets = [i for i, x in enumerate(lines) if x.startswith("• ")]
            sun_at = lines.index("SUNDAY") if "SUNDAY" in lines else len(lines)
            sat_b = [i for i in bullets if i < sun_at]
            sun_b = [i for i in bullets if i > sun_at]
            lines.pop((sat_b if len(sat_b) >= len(sun_b) else sun_b)[-1])
            dropped += 1
        caption = "\n".join([f"Open this weekend around Austin, {span}."] + lines
                             + ["", f"Plus {dropped} more on the slides and our free map.", warn])
    when = {}  # id -> (spot, "Sat 10am-4pm, Sun 10am-4pm")
    for day, d in (("sat", sat), ("sun", sun)):
        for s in got[day]:
            if s["id"] in shown_ids:
                when.setdefault(s["id"], (s, []))[1].append(f"{d:%a} {hours(s, d)}")
    claims = [{"id": f"hours-{i}", "text": f"{s['name']} open {', '.join(hh)}", "type": "general",
               "sources": [{"url": s["src"], "checked": s["checked"], "kind": "market_organizer",
                            "evidence": f"{s['name']}: {', '.join(hh)} per its own page"}]}
              for i, (s, hh) in when.items()]
    tags_used = sorted({r["ig"] for r in shown if r.get("ig")})
    return {
        "id": f"wknd-{sat.isoformat()}",
        "format": "carousel",
        "series": "weekend",
        "series_label": "OPEN THIS WEEKEND",
        "topic": "Austin farmers markets and farm stands open this weekend",
        "hooks": hooks,
        "chosen_hook": week % 3,
        "slides": slides,
        "caption": caption,
        "cta": "Want every day, not just the weekend? Comment MAP and we'll DM you our free market map. "
               "It's the link in our bio too.",
        "cta_keyword": "MAP",
        # No links here: Instagram treats URLs in a caption or first comment as spam. Every source
        # link is on the map page (site/map/) and in the manifest's claims.
        "first_comment": "Sources: each market's own site, checked " + short_date(oldest)
                         + ("" if oldest == checked else f" to {short_date(checked)}")
                         + ". Each market's page is linked on our free map (link in bio).",
        "tiktok_text": "\n".join([f"Open this weekend around Austin: farmers markets and farm stands, {span}."]
                                 + body_tt + ["", warn,
                                              "#austin #atx #farmersmarket #austintx #shoplocal"])[:2200],
        "hashtags": ["#austin", "#atx", "#austinfarmersmarket", "#farmersmarket", "#shoplocal"],
        "claims": claims,
        "verification_gaps": [],
        "requires_footage_approval": False,
        "mentions": tags_used,
        "stale": [s["id"] for s in got["stale"]],
    }


def user_tags(post: dict, max_per_image: int = 20) -> list[list[dict]]:
    """Instagram user tags per slide: each verified handle on the slide that lists it, beside its row."""
    out = []
    for s in post["slides"]:
        tags = []
        if s.get("type") == "spots":
            for i, r in enumerate(s["rows"]):
                if r.get("ig") and r["ig"] not in [t["handle"] for t in tags]:
                    y = row_y(i, len(s["rows"])) / 1350
                    tags.append({"handle": r["ig"], "x": 0.5, "y": round(min(0.95, y + 0.03), 3)})
        out.append(tags[:max_per_image])
    return out


# Layout shared with render.slide_spots so tags land on their rows.
ROW_TOP = 330
ROW_H = 150


def row_y(i: int, n: int) -> int:
    return ROW_TOP + i * ROW_H
