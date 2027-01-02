"""Command line: python -m rg <command> [options]

  status                         show switches, budget, queue
  verify  [--all]                check every post's sources and gaps
  prepare --date YYYY-MM-DD      choose, verify, render that day's posts
  schedule --date YYYY-MM-DD     hand prepared posts to Buffer (live only when live_mode is on)
  run-day --date YYYY-MM-DD      prepare + schedule
  tiktok-videos                  render the TikTok fallback video for carousels still due on TikTok
  confirm                        record permalinks / alert on failures after posting time
  metrics                        pull metrics snapshots
  review                         write reports/what-works.md
  cancel  (--date D | --all-future)   remove queued posts from Buffer
  render  --post ID [--engine silent] [--slideshow]  render one post into out/preview/
  buffer-ids                     print Buffer organization and channel ids (needs BUFFER_API_KEY)
  revoice                        mark queued Reels with an old voice for re-render (prints dates)
  voices                         list ElevenLabs voices (needs ELEVENLABS_API_KEY)
  voice-samples [--post ID] [--all]  render one Reel in 4 library voices (--all: premade) into out/voice-samples/
  format-samples [--post ID]      render content/samples/*.yaml and content/clips/*.yaml (music-only) into out/format-samples/
  clips                          how many verified clip Reels are free for each of the next 14 days
  make-music [--count N]         compose N instrumental beds into brand/music/ (ElevenLabs Music)
  comments fetch|sync|send|cta   Instagram comments: fetch + keyword DMs + auto-thank, drafts issue, ticked replies, CTA comment on old posts
  basket check                   validate site/basket/basket.json and list prices to double-check (docs/basket.md)
  send-summary                   send reports/weekly-summary.md to John (ntfy push + email + GitHub issue)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
from pathlib import Path

from . import budget, metrics, pipeline, posts, render, review, tts, verify
from .config import OUT, load
from .publisher import BufferAuthError, BufferClient, FakeBuffer


def client_for(cfg):
    if cfg["live_mode"]:
        return BufferClient()
    return FakeBuffer()


BUFFER_KEY_ALERT = "Buffer key not accepted"


def buffer_key_refused(cmd: str, live: bool, err: Exception) -> int:
    """One alert a day instead of a crash per run. The hourly confirm ends green so GitHub doesn't email every
    hour; the other commands exit 1 so the steps after them don't run on a half-done job."""
    from . import alerts
    print("Buffer refused the API key:", err, file=sys.stderr)
    if not alerts.sent_within(BUFFER_KEY_ALERT, live, hours=23):
        alerts.send(BUFFER_KEY_ALERT,
                    "Buffer no longer accepts the API key, most likely because it expired. Posts already queued "
                    "should still go out, but new ones can't be added and failed ones won't be noticed.\n\n"
                    "1. https://publish.buffer.com/settings/api > Personal Access > the three dots next to the key > "
                    "Regenerate. Pick a 1-year expiration and copy the key.\n"
                    "2. Save it as BUFFER_API_KEY: https://github.com/realgroceries/real-groceries/settings/secrets/"
                    "actions/BUFFER_API_KEY", live, "error")
    return 0 if cmd == "confirm" else 1


def main(argv=None):
    try:
        return _main(argv)
    except BufferAuthError as err:
        return buffer_key_refused((argv or sys.argv[1:])[0], load()["live_mode"], err)


def _main(argv=None):
    ap = argparse.ArgumentParser(prog="rg")
    ap.add_argument("cmd")
    ap.add_argument("sub", nargs="?")
    ap.add_argument("--date")
    ap.add_argument("--post")
    ap.add_argument("--engine")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--all-future", action="store_true")
    ap.add_argument("--slideshow", action="store_true")
    ap.add_argument("--count", type=int, default=3)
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
    elif a.cmd == "basket":
        from . import basket
        data = basket.load()
        errs, warns = basket.validate(data), basket.warnings(data)
        for e in errs:
            print("ERROR", e)
        for w in warns:
            print("CHECK", w)
        weeks = sorted(data.get("weeks") or [], key=lambda w: w["week"])
        if weeks and not errs:
            for sid, t in basket.totals(data, weeks[-1]).items():
                print(f"{sid:<8} same {t['same_n']} items {basket.money(t['same'])}   own {t['own_n']} items {basket.money(t['own'])}")
        sys.exit(1 if errs else 0)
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
    elif a.cmd == "tiktok-videos":
        from . import tiktok_fallback
        print("tiktok videos:", tiktok_fallback.ensure_videos(cfg, live))
    elif a.cmd == "confirm":
        pipeline.confirm(cfg, live, client_for(cfg), org_id=org)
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
        track = render.pick_track(p["id"])
        if p["format"] == "reel":
            res = render.render_reel(p, out, cfg["voice"], a.engine, track, cfg["music"]["under_voice_db"])
        elif a.slideshow:
            if not track:
                raise SystemExit("no music in brand/music; run make-music first")
            res = render.render_slideshow(p, out, track, cfg["music"]["slideshow_db"])
        else:
            res = render.render_carousel(p, out)
        print(json.dumps(res, indent=1))
    elif a.cmd == "revoice":
        print(" ".join(pipeline.revoice(cfg, live, client_for(cfg))))
    elif a.cmd == "voices":
        print(json.dumps(tts.list_eleven_voices(), indent=1))
    elif a.cmd == "voice-samples":
        from . import hooks
        p = posts.find(a.post or "d01a-egg-labels")
        p = dict(p, chosen_hook=hooks.choose(p)[0])
        if a.all:  # premade voices (the first round)
            picks = [v for v in tts.list_eleven_voices() if v.get("category") == "premade"][:4]
        else:  # conversational voices from the ElevenLabs library, added to the account
            picks = []
            for v in tts.shared_voices(4):
                try:
                    picks.append({"voice_id": tts.add_shared_voice(v), "name": v.get("name"),
                                  "labels": {k: v.get(k) for k in ("gender", "age", "accent", "use_case")}})
                except tts.TTSError as err:
                    print("skip", v.get("name"), err)
            if not picks:
                print("No library voices available; using premade voices with the new one-take narration.")
                picks = [v for v in tts.list_eleven_voices() if v.get("category") == "premade"][:4]
        for v in picks:
            os.environ["RG_ELEVENLABS_VOICE_ID"] = v["voice_id"]
            name = f"{v['name']}-{v['voice_id']}".replace(" ", "_").replace("/", "_")
            res = render.render_reel(p, OUT / "voice-samples" / name, dict(cfg["voice"], elevenlabs_voice_id=v["voice_id"]), "elevenlabs",
                                     render.pick_track(p["id"]), cfg["music"]["under_voice_db"])
            print(f"{v['name']:<30} {v['voice_id']}  {res['seconds']}s  {res.get('voice_model')}  {v.get('labels')}")
    elif a.cmd == "format-samples":
        import yaml
        from . import formats
        root = Path(__file__).resolve().parent.parent / "content"
        # samples, plus calendar posts in the new formats (rendered music-only here, so no voice credits)
        files = sorted((root / "samples").glob("*.yaml")) + sorted((root / "clips").glob("*.yaml")) + [
            f for f in sorted((root / "posts").glob("*.yaml")) if "\nstyle:" in f.read_text()]
        for f in files:
            p = yaml.safe_load(f.read_text())
            if a.post and p["id"] not in a.post.split(","):
                continue
            out = OUT / "format-samples" / p["id"]
            p["end"] = pipeline.keyword_end(cfg, p)
            if p.get("style") in ("clean", "bold") and p.get("slides"):
                hook = p["hooks"][p.get("chosen_hook", 0)]
                p["slides"][0] = dict(p["slides"][0], title=hook["screen"])
                print(p["id"], render.render_carousel(p, out))
            elif p.get("style") == "tiers":
                print(p["id"], formats.render_tiers_carousel(p, out))
            else:
                from . import bold
                fn = {"just": formats.render_just, "bold": bold.render_bold}.get(p.get("style"), formats.render_tags)
                db = cfg["music"]["under_voice_db"] if p.get("voice") else -4.0
                print(p["id"], json.dumps(fn(p, out, render.pick_track(p["id"]), db,
                                                dict(cfg["voice"], **({"elevenlabs_voice_id": p["voice_id"]} if p.get("voice_id") else {})))))
    elif a.cmd == "clips":
        from . import clips
        from .ledger import Ledger
        for c in clips.load_all():
            r = verify.check(c, cfg, date)
            if not r.ok:
                print("NOT READY", c["id"], "; ".join(r.errors + r.needs_approval))
        rows = clips.supply(cfg, Ledger(live), date)
        for d, v in rows.items():
            print(d, f"free {v['free']:>3}  slots {v['need']}")
    elif a.cmd == "make-music":
        prompts = [
            "Warm upbeat acoustic guitar and soft hand percussion, friendly farmers-market morning, light and"
            " positive, steady groove, no vocals, background bed for a short food video",
            "Mellow lo-fi hip hop beat with soft Rhodes piano and vinyl texture, calm kitchen vibe, relaxed tempo,"
            " no vocals, background bed under spoken narration",
            "Bright playful indie pop with ukulele, claps and light bass, cheerful grocery shopping montage,"
            " no vocals, loopable background bed",
            "Laid-back Texas country shuffle with clean electric guitar and brushed drums, sunny Saturday"
            " market, no vocals, background bed",
        ]
        render.MUSIC_DIR.mkdir(parents=True, exist_ok=True)
        for i, prompt in enumerate(prompts[: a.count], start=1):
            path = render.MUSIC_DIR / f"bed-{i:02d}.mp3"
            if path.exists():
                print("exists", path.name)
                continue
            path.write_bytes(tts.compose_music(prompt, 60))
            print("wrote", path.name)
    elif a.cmd == "comments":
        from . import alerts, comments
        try:
            if a.sub == "check":  # token type, account and one media call; never prints the token
                ig = comments.IG()
                t = ig.token
                print("token kind:", "Facebook/unified login (EAA...)" if ig.facebook else "Instagram Login (IG...)",
                      "| length", len(t), "| starts", t[:3], "| has spaces/quotes", any(c in t for c in " \"'\n"))
                print("account:", ig.me())
                recent = ig.media(dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30))
                print("recent media:", len(recent))
                if recent:  # proves the comment permission without printing anyone's comment
                    print("comments readable on newest post:", len(ig.comments(recent[0]["id"])))
                return 0
            if a.sub == "fetch":
                stats = comments.fetch(live, auto_reply=cfg.get("comments", {}).get("auto_thank", True))
                print(json.dumps(stats))
                if stats.get("dm_failed"):
                    alerts.send("Keyword DMs not sending",
                                f"{stats['dm_failed']} MAP/GUIDE comment(s) got the link as a public reply because "
                                "Instagram refused the private DM. See data/inbox/comments.json (dm field).", live)
            elif a.sub == "cta":
                if (cfg.get("comments") or {}).get("cta_comment_old_posts", True):
                    print("cta comments on:", comments.cta_old_posts(live))
                print("sources comments on recovered posts:", comments.first_comments_for_recovered(live))
            elif a.sub == "sync":
                print(comments.sync(live))
            elif a.sub == "send":
                body = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())["issue"]["body"] or ""
                sender = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())["sender"]["login"]
                print("sent", comments.send_ticked(live, body, sender))
                print(comments.sync(live))
            else:
                ap.error("comments needs fetch, sync, send or cta")
        except RuntimeError as err:  # no token yet: say so once in the log, don't fail the run
            print("comments skipped:", err)
        except comments.IGError as err:
            print("Instagram API error:", err)
            fix = {
                "expired": ("Instagram comment token expired",
                            "The Instagram token expired. Generate a new one in the Meta app and replace the repo "
                            "secret IG_ACCESS_TOKEN. Steps: docs/agents.md."),
                "bad_token": ("Instagram comment token not accepted",
                              f"Instagram rejected the token in IG_ACCESS_TOKEN: {err.msg}. It is usually the wrong "
                              "kind of token or a copy/paste error. Steps: docs/agents.md."),
                "permission": ("Instagram comment permission missing",
                               f"Instagram says: {err.msg}. The token needs comment permissions. Steps: docs/agents.md."),
            }.get(err.kind, ("Instagram comments failed", f"Instagram says: {err.msg}"))
            alerts.send(*fix, live, "error")
            raise SystemExit(1)
    elif a.cmd == "send-summary":
        from . import alerts
        path = Path(__file__).resolve().parent.parent / "reports" / "weekly-summary.md"
        text = path.read_text()
        title = text.splitlines()[0].lstrip("# ").strip() or "Weekly review"
        alerts.send(title, text, live, level="info", label="weekly-summary")
        print("sent", title)
    else:
        ap.print_help()
        return 2


if __name__ == "__main__":
    sys.exit(main())
