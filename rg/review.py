"""Weekly review: compare posts at the same age (48 h) against the account
median, within format (narrated Reels, slideshow Reels and carousels each
compared only with their own kind), and write
reports/what-works.md plus data/hook_scores.json for the planner.

Guardrails:
- One breakout post never makes a "finding": a pattern needs 2+ posts above median.
- Missing metrics stay missing; ratios are computed only where both parts exist.
- Fewer than 3 posts in a format = "not enough data yet".
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

from .config import DATA, ROOT

REPORT = ROOT / "reports" / "what-works.md"
TARGET_AGE, LO, HI = 48, 40, 72
FMT_TITLES = {"reel": "Narrated Reels", "slideshow": "Slideshow Reels (music)", "carousel": "Carousels"}


def _f(v):
    try:
        return float(v) if v not in ("", None) else None
    except ValueError:
        return None


def snapshots_at_48h(path: Path) -> list[dict]:
    if not path.exists():
        return []
    best: dict[str, dict] = {}
    for r in csv.DictReader(path.open()):
        age = _f(r["age_hours"])
        if age is None or not (LO <= age <= HI):
            continue
        k = (r["post_id"], r.get("platform") or "instagram")
        cur = best.get(k)
        if cur is None or abs(age - TARGET_AGE) < abs(_f(cur["age_hours"]) - TARGET_AGE):
            best[k] = r
    return list(best.values())


def ratios(r: dict) -> dict:
    reach = _f(r.get("reach")) or _f(r.get("views"))
    out = {"reach": reach}
    for k in ("saves", "shares", "follows", "comments"):
        v = _f(r.get(k))
        out[f"{k}_rate"] = (v / reach) if (v is not None and reach) else None
    out["avg_watch_s"] = _f(r.get("avg_watch_s"))
    return out


def _fmt(k, v):
    if v is None:
        return ""
    if k.endswith("_rate"):
        return f"{v:.2%}"
    if k == "avg_watch_s":
        return f"{v:.1f}s"
    return f"{v:,.0f}"


def _med(vals):
    vals = [v for v in vals if v is not None]
    return st.median(vals) if vals else None


def roundup_candidates(path: Path, days=14, min_askers=3, today=None):
    if not path.exists():
        return []
    today = today or dt.date.today()
    askers = defaultdict(set)
    for r in csv.DictReader(path.open()):
        if (today - dt.date.fromisoformat(r["date"])).days <= days:
            askers[r["item"].strip().lower()].add(r["asker_id"])
    return sorted(((item, len(a)) for item, a in askers.items() if len(a) >= min_askers), key=lambda x: -x[1])


def tune_times(rows: list[dict], cfg: dict, current: dict) -> tuple[dict, list[str]]:
    """Move one weak weekday time per slot to the slot's best hour, from our own 48 h reach.

    Reach is compared as a ratio to the median of the same format, so Reels and carousels
    don't mix. An hour counts only with min_posts_per_hour snapshots; a move needs the best
    hour at min_lift x median and the weekday's current hour at or below max_drop x median.
    Returns (new tuned times, report lines).
    """
    from zoneinfo import ZoneInfo
    tz = ZoneInfo(cfg.get("timezone", "America/Chicago"))
    tcfg = cfg.get("time_tuning") or {}
    need, lift, drop = int(tcfg.get("min_posts_per_hour", 2)), float(tcfg.get("min_lift", 1.2)), float(tcfg.get("max_drop", 0.8))
    meds = {}
    for fmt in {r["format"] for r in rows}:
        meds[fmt] = _med([_f(r["reach"]) for r in rows if r["format"] == fmt])
    tuned = {wd: dict(v) for wd, v in current.items()}
    lines = []
    wds = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
    for slot in ("A", "B"):
        by_hour, by_wd_hour = defaultdict(list), defaultdict(list)
        for r in rows:
            reach, med = _f(r.get("reach")), meds.get(r["format"])
            if r.get("slot") != slot or not reach or not med or not r.get("published_at"):
                continue
            t = dt.datetime.fromisoformat(r["published_at"].replace("Z", "+00:00")).astimezone(tz)
            by_hour[t.hour].append(reach / med)
            by_wd_hour[(wds[t.weekday()], t.hour)].append(reach / med)
        scored = {h: _med(v) for h, v in by_hour.items() if len(v) >= need}
        if len(scored) < 2:
            lines.append(f"- Slot {slot}: not enough posts per hour yet to move times.")
            continue
        best_h = max(scored, key=scored.get)
        if scored[best_h] < lift:
            lines.append(f"- Slot {slot}: no hour beats median reach by {lift:.1f}x yet (best {best_h}:00 at "
                         f"{scored[best_h]:.2f}x). Times stay.")
            continue
        weak = sorted(((wd, h, _med(v)) for (wd, h), v in by_wd_hour.items()
                       if h != best_h and scored.get(h) is not None and scored[h] <= drop), key=lambda x: x[2])
        if not weak:
            lines.append(f"- Slot {slot}: best hour {best_h}:00 ({scored[best_h]:.2f}x); no weekday time is weak "
                         "enough to move.")
            continue
        wd, h, r = weak[0]
        tuned.setdefault(wd, {})[slot] = f"{best_h:02d}:00"
        lines.append(f"- Slot {slot}: moved {wd} from {h}:00 ({scored[h]:.2f}x median reach) to {best_h}:00 "
                     f"({scored[best_h]:.2f}x).")
    return tuned, lines


def tiktok_section(rows: list[dict]) -> list[str]:
    """TikTok gets its own table: views are its main number (reach is often blank there)."""
    out = [f"## TikTok ({len(rows)} posts with a 48 h snapshot)"]
    if len(rows) < 3:
        return out + ["Not enough data yet (need 3+).", ""]
    med = _med([_f(r.get("views")) for r in rows])
    out += [f"Median views: {_fmt('reach', med)}", "", "| post | format | slot | views | shares | comments |",
            "|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: -(_f(r.get("views")) or 0)):
        v = _f(r.get("views"))
        cell = f"**{_fmt('reach', v)}**" if v and med and v > med else _fmt("reach", v)
        out.append(f"| {r['post_id']} | {r['format']} | {r['slot']} | {cell} | {r.get('shares') or ''} | "
                   f"{r.get('comments') or ''} |")
    return out + [""]


def post_scores(rows: list[dict], today: dt.date) -> dict:
    """data/review.json for the Sunday performance task: every post's 48 h result as a ratio to the
    median of its platform and format (1.0 = typical). Score = reach-or-views ratio, nudged up by
    saves and shares, which predict reach on both apps."""
    groups = defaultdict(list)
    for r in rows:
        groups[(r.get("platform") or "instagram", r["format"])].append(r)
    posts = []
    for (platform, fmt), rs in groups.items():
        size = lambda r: _f(r.get("reach")) or _f(r.get("views"))  # noqa: E731
        med = _med([size(r) for r in rs])
        eng_med = _med([((_f(r.get("saves")) or 0) + (_f(r.get("shares")) or 0)) / size(r) for r in rs if size(r)])
        for r in rs:
            n = size(r)
            if not n or not med:
                continue
            eng = ((_f(r.get("saves")) or 0) + (_f(r.get("shares")) or 0)) / n
            score = n / med * (1 + (0.5 if eng_med and eng > eng_med else 0))
            posts.append({"post_id": r["post_id"], "platform": platform, "format": fmt, "slot": r["slot"],
                          "series": r.get("series"), "hook_style": r.get("hook_style"),
                          "published_at": r.get("published_at"), "size": n, "size_ratio": round(n / med, 2),
                          "engagement_rate": round(eng, 4), "score": round(score, 2), "group_posts": len(rs)})
    return {"generated": today.isoformat(), "note": "group_posts < 3 means too little data to call a winner",
            "posts": sorted(posts, key=lambda p: -p["score"])}


def run(live: bool = True, today: dt.date | None = None, report: Path | None = None) -> str:
    today = today or dt.date.today()
    base = DATA if live else DATA / "dryrun"
    all_rows = snapshots_at_48h(base / "metrics.csv")
    rows = [r for r in all_rows if (r.get("platform") or "instagram") == "instagram"]
    tt_rows = [r for r in all_rows if r.get("platform") == "tiktok"]
    lines = [f"# What works (week ending {today})", "",
             "Compared at 48 h after posting, within format, against the account median. "
             "A pattern counts only when 2 or more posts show it.", ""]
    hook_scores: dict = {}
    for fmt in ("reel", "slideshow", "carousel"):
        fr = [dict(r, **ratios(r)) for r in rows if r["format"] == fmt]
        lines.append(f"## {FMT_TITLES[fmt]} ({len(fr)} posts with a 48 h snapshot)")
        if len(fr) < 3:
            lines += ["Not enough data yet (need 3+).", ""]
            continue
        keys = ["reach", "saves_rate", "shares_rate", "follows_rate"] + (["avg_watch_s"] if fmt in ("reel", "slideshow") else [])
        med = {k: _med([r[k] for r in fr]) for k in keys}
        lines.append("Median: " + ", ".join(f"{k} {_fmt(k, med[k])}" for k in keys if med[k] is not None))
        lines.append("")
        lines.append("| post | series | hook style | " + " | ".join(keys) + " |")
        lines.append("|---|---|---|" + "---|" * len(keys))
        for r in sorted(fr, key=lambda r: -(r["reach"] or 0)):
            cells = []
            for k in keys:
                v, m = r[k], med[k]
                cells.append("" if v is None else (f"**{_fmt(k, v)}**" if m and v > m else _fmt(k, v)))
            lines.append(f"| {r['post_id']} | {r['series']} | {r['hook_style']} | " + " | ".join(cells) + " |")
        lines.append("")
        by_style = defaultdict(list)
        for r in fr:
            by_style[r["hook_style"]].append(r)
        scores = {}
        for style, rs in by_style.items():
            wins = sum(1 for r in rs if r["reach"] and med["reach"] and r["reach"] > med["reach"])
            ratio = _med([r["reach"] / med["reach"] for r in rs if r["reach"] and med["reach"]])
            scores[style] = {"posts": len(rs), "wins": wins, "median_ratio": ratio}
        hook_scores[fmt] = scores
        found = [f"- Hook style **{s}** beat median reach on {v['wins']} of {v['posts']} posts "
                 f"(median {v['median_ratio']:.2f}x). Keep using it; retest against a new style."
                 for s, v in scores.items() if v["wins"] >= 2 and v["median_ratio"]]
        series_saves = defaultdict(list)
        for r in fr:
            series_saves[r["series"]].append(r["saves_rate"])
        for s, vals in series_saves.items():
            above = [v for v in vals if v is not None and med["saves_rate"] and v > med["saves_rate"]]
            if len(above) >= 2:
                found.append(f"- Series **{s}** beat median save rate on {len(above)} posts. Give it a saveable slot.")
        lines += ["### Findings", *(found or ["- No repeated pattern yet. Single high posts are noted above, not "
                                             "treated as findings."]), ""]
    lines += tiktok_section(tt_rows)
    (base / "review.json").write_text(json.dumps(post_scores(all_rows, today), indent=1))
    cands = roundup_candidates(base / "austin_requests.csv", today=today)
    lines.append("## Austin demand signals")
    if cands:
        for item, n in cands:
            lines.append(f"- {n} different people asked where to buy **{item}** in the last 14 days. "
                         "Suggest a free *Shop Austin This Weekend* roundup and track clicks, signups, "
                         "returns and availability reports.")
    else:
        lines.append("- No item has 3+ distinct askers yet.")
    from .config import load as load_cfg
    cfg = load_cfg()
    tpath = base / "slot_times.json"
    try:
        current = json.loads(tpath.read_text())
    except (OSError, ValueError):
        current = {}
    tuned, tlines = tune_times(rows, cfg, current)
    lines += ["", "## Posting times", *tlines]
    if tuned != current:
        tpath.write_text(json.dumps(tuned, indent=1, sort_keys=True))
    lines += ["", "## Next week",
              "- Reuse hook styles and series with 2+ wins above.",
              "- Keep at least 2 slots for new experiments (new hook style, new series or new format).",
              "- Feature formats that send Austin shoppers to the guide or a seller, alongside reach builders.", ""]
    text = "\n".join(lines)
    (report or REPORT).parent.mkdir(parents=True, exist_ok=True)
    (report or REPORT).write_text(text)
    (base / "hook_scores.json").write_text(json.dumps(hook_scores, indent=1))
    return text
