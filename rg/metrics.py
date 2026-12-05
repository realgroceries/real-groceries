"""Pull metrics for our own published posts and store dated snapshots.

data/metrics.csv: one row per (post, snapshot). Buffer refreshes metrics about
once a day, so a daily pull gives a snapshot near 48 h for every post.
Missing metrics stay blank, never zero.

Signals Buffer can't see go in hand-kept or form-fed files:
- data/austin_requests.csv  date,asker_id,item,post_id,note   (Austin "where do I buy X" comments/DMs)
- data/signals.csv          date,post_id,guide_visits,signups,farm_clicks,orders_confirmed,order_source
  orders_confirmed only with seller confirmation or reliable order data.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
from pathlib import Path

from .config import DATA
from .ledger import Ledger
from .pipeline import load_manifest

FIELDS = ["post_id", "platform", "date", "slot", "format", "series", "hook_style", "permalink", "published_at",
          "snapshot_at", "age_hours", "reach", "views", "impressions", "saves", "shares", "follows",
          "comments", "reactions", "avg_watch_s"]
WINDOWS = [(18, 30), (40, 56), (160, 184)]
MAP = {"reach": "reach", "views": "views", "impressions": "impressions", "saves": "saves",
       "shares": "shares", "follows": "follows", "comments": "comments", "reactions": "reactions",
       "averageTimeWatched": "avg_watch_s"}


def _upgrade_header(path: Path) -> None:
    """Older files have no platform column: rewrite them once, marking old rows Instagram."""
    if not path.exists():
        return
    rows = list(csv.DictReader(path.open()))
    with path.open() as f:
        header = f.readline().strip().split(",")
    if header == FIELDS:
        return
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            r.setdefault("platform", "instagram")
            r["platform"] = r.get("platform") or "instagram"
            w.writerow(r)


def pull(live: bool, client, now: dt.datetime | None = None, path: Path | None = None) -> int:
    now = now or dt.datetime.now(dt.timezone.utc)
    ledger = Ledger(live)
    path = path or ((DATA if live else DATA / "dryrun") / "metrics.csv")
    _upgrade_header(path)
    new = not path.exists()
    n = 0
    with path.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        for key, e in ledger.entries.items():
            if e.get("state") != "published" or not e.get("manifest"):
                continue
            sent = e.get("sent_at") or e.get("due_at_utc")
            if not sent:
                continue
            age = (now - dt.datetime.fromisoformat(sent.replace("Z", "+00:00"))).total_seconds() / 3600
            # Snapshot only near 1 day, 2 days and 7 days old. Keeps Buffer API use
            # around 6 calls a day, well under the Free plan's 1,000 a month.
            if not any(lo <= age <= hi for lo, hi in WINDOWS):
                continue
            manifest = load_manifest(e["manifest"])
            base = {"post_id": e["post_id"], "date": key[:10], "slot": key[11:],
                    "format": manifest.get("kind", manifest["format"]),
                    "series": manifest.get("series"), "hook_style": manifest["hook"].get("style"),
                    "published_at": sent, "snapshot_at": now.isoformat(timespec="seconds"),
                    "age_hours": round(age, 1)}
            main = "tiktok" if e.get("channel") == "tiktok" else "instagram"
            targets = [(main, e.get("buffer_id"), e.get("permalink"))]
            if e.get("tiktok_id"):
                targets.append(("tiktok", e["tiktok_id"], e.get("tiktok_permalink")))
            for platform, bid, link in targets:
                if not bid:
                    continue
                try:
                    m = client.metrics(bid)
                except Exception as err:  # one missing post must not stop the rest
                    print(f"metrics skipped for {e['post_id']} {platform}: {err}")
                    continue
                row = dict(base, platform=platform, permalink=link or m.get("externalLink"))
                for mt in m.get("metrics") or []:
                    if mt["type"] in MAP:
                        row[MAP[mt["type"]]] = mt["value"]
                w.writerow(row)
                n += 1
    return n
