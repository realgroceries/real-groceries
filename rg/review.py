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
        cur = best.get(r["post_id"])
        if cur is None or abs(age - TARGET_AGE) < abs(_f(cur["age_hours"]) - TARGET_AGE):
            best[r["post_id"]] = r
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


def run(live: bool = True, today: dt.date | None = None, report: Path | None = None) -> str:
    today = today or dt.date.today()
    base = DATA if live else DATA / "dryrun"
    rows = snapshots_at_48h(base / "metrics.csv")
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
    cands = roundup_candidates(base / "austin_requests.csv", today=today)
    lines.append("## Austin demand signals")
    if cands:
        for item, n in cands:
            lines.append(f"- {n} different people asked where to buy **{item}** in the last 14 days. "
                         "Suggest a free *Shop Austin This Weekend* roundup and track clicks, signups, "
                         "returns and availability reports.")
    else:
        lines.append("- No item has 3+ distinct askers yet.")
    lines += ["", "## Next week",
              "- Reuse hook styles and series with 2+ wins above.",
              "- Keep at least 2 slots for new experiments (new hook style, new series or new format).",
              "- Feature formats that send Austin shoppers to the guide or a seller, alongside reach builders.", ""]
    text = "\n".join(lines)
    (report or REPORT).parent.mkdir(parents=True, exist_ok=True)
    (report or REPORT).write_text(text)
    (base / "hook_scores.json").write_text(json.dumps(hook_scores, indent=1))
    return text
