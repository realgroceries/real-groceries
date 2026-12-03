"""Publishing ledger and log.

data/ledger.json is the source of truth for what has been handed to Buffer.
Key = "<date>:<slot>". The pipeline writes a 'pending' entry before calling
Buffer and 'scheduled' after, so a crash or retry in between is resolved by
asking Buffer whether the post exists instead of creating it twice.

data/publish_log.csv is the human-readable history (one row per event).
Dry runs write to data/dryrun/ so they never mix with the live records.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
from pathlib import Path

from .config import DATA

LOG_FIELDS = ["logged_at_utc", "mode", "date", "slot", "post_id", "format", "series", "event",
              "buffer_id", "due_at_utc", "permalink", "hook", "content_hash", "detail"]


class Ledger:
    def __init__(self, live: bool, base: Path | None = None):
        root = base or (DATA if live else DATA / "dryrun")
        root.mkdir(parents=True, exist_ok=True)
        self.mode = "live" if live else "dryrun"
        self.path = root / "ledger.json"
        self.log_path = root / "publish_log.csv"
        self.entries: dict = json.loads(self.path.read_text()) if self.path.exists() else {}

    def save(self):
        self.path.write_text(json.dumps(self.entries, indent=1, sort_keys=True))

    def get(self, key):
        return self.entries.get(key)

    def put(self, key, **fields):
        e = self.entries.setdefault(key, {})
        e.update(fields)
        e["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        self.save()
        return e

    def log(self, **row):
        new = not self.log_path.exists()
        with self.log_path.open("a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=LOG_FIELDS)
            if new:
                w.writeheader()
            row.setdefault("logged_at_utc", dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
            row.setdefault("mode", self.mode)
            w.writerow({k: row.get(k, "") for k in LOG_FIELDS})

    def used_post_ids(self) -> set[str]:
        return {e["post_id"] for e in self.entries.values()
                if e.get("state") in ("prepared", "pending", "scheduled", "published")}
