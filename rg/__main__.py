"""Command line: python -m rg <command> [options]

  status                         show switches, budget, queue
  verify  [--all]                check every post's sources and gaps
  prepare --date YYYY-MM-DD      choose, verify, render that day's posts
  schedule --date YYYY-MM-DD     hand prepared posts to Buffer (live only when live_mode is on)
  run-day --date YYYY-MM-DD      prepare + schedule
  confirm                        record permalinks / alert on failures after posting time
  metrics                        pull metrics snapshots
  review                         write reports/what-works.md
  cancel  (--date D | --all-future)   remove queued posts from Buffer
  render  --post ID [--engine silent]  render one post into out/preview/
  buffer-ids                     print Buffer organization and channel ids (needs BUFFER_API_KEY)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

from . import budget, metrics, pipeline, posts, render, review, verify
from .config import OUT, load
from .publisher import BufferClient, FakeBuffer


def client_for(cfg):
    if cfg["live_mode"]:
        return BufferClient()
    return FakeBuffer()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="rg")
    ap.add_argument("cmd")
    ap.add_argument("--date")
    ap.add_argument("--post")
    ap.add_argument("--engine")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--all-future", action="store_true")
    a = ap.parse_args(argv)
    cfg = load()
    live = bool(cfg["live_mode"])
    date = dt.date.fromisoformat(a.date) if a.date else dt.date.today()
    org = os.environ.get("RG_BUFFER_ORG_ID")

    if a.cmd == "status":
        print(json.dumps({"live_mode": live, "paused": cfg["paused"], "third_post": cfg["third_post_enabled"],
                          "start_date": cfg["start_date"], "spent_this_month": budget.spent(cfg),
                          "cap": cfg["budget"]["monthly_cap_usd"],
                          "evergreen_ready": sum(verify.check(p, cfg).ok for p in posts.evergreen_posts())},
                         indent=1))
    elif a.cmd == "verify":
        bad = 0
        for p in posts.calendar_posts() + posts.evergreen_posts():
            r = verify.check(p, cfg, date)
            if not r.ok:
                bad += 1
            print(f"{p['id']:<34} {r.status:<15} {'; '.join(r.errors + r.needs_approval)[:160]}")
        print(f"\n{bad} posts not ready as of {date}")
    elif a.cmd == "prepare":
        pipeline.prepare(cfg, date, live, a.engine)
    elif a.cmd == "schedule":
        pipeline.schedule(cfg, date, live, client_for(cfg), org)
    elif a.cmd == "run-day":
        pipeline.prepare(cfg, date, live, a.engine)
        pipeline.schedule(cfg, date, live, client_for(cfg), org)
    elif a.cmd == "confirm":
        pipeline.confirm(cfg, live, client_for(cfg))
    elif a.cmd == "metrics":
        print(metrics.pull(live, client_for(cfg)), "snapshots")
    elif a.cmd == "review":
        print(review.run(live))
    elif a.cmd == "cancel":
        print(pipeline.cancel(cfg, live, client_for(cfg), a.date, a.all_future))
    elif a.cmd == "buffer-ids":
        print(json.dumps(BufferClient().ids(), indent=1))
    elif a.cmd == "render":
        p = posts.find(a.post)
        from . import hooks
        idx, _ = hooks.choose(p)
        p = dict(p, chosen_hook=idx)
        out = OUT / "preview" / p["id"]
        res = render.render_reel(p, out, cfg["voice"], a.engine) if p["format"] == "reel" \
            else render.render_carousel(p, out)
        print(json.dumps(res, indent=1))
    else:
        ap.print_help()
        return 2


if __name__ == "__main__":
    sys.exit(main())
