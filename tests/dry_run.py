"""End-to-end dry run. Nothing leaves this machine: FakeBuffer stands in for
Buffer, alerts go to a log, and every file lands in a throwaway sandbox.

Run:  python tests/dry_run.py            (silent narration, fast)
      python tests/dry_run.py --voice    (real Kokoro narration)
Writes reports/dry-run-report.md and exits non-zero if any check fails.
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import yaml  # noqa: E402

from rg import (alerts, budget, config, hooks, ledger, metrics, pipeline, posts, render, review,  # noqa: E402
                tts, verify)
from rg.publisher import FakeBuffer  # noqa: E402

ENGINE = None if "--voice" in sys.argv else "silent"
RESULTS: list[tuple[str, bool, str]] = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail else ""))


def sandbox():
    tmp = Path(tempfile.mkdtemp(prefix="rg-dry-"))
    data, out = tmp / "data", tmp / "out"
    data.mkdir()
    for mod in (config, ledger, pipeline, alerts, budget, verify, metrics, review, hooks):
        if hasattr(mod, "DATA"):
            mod.DATA = data
        if hasattr(mod, "OUT"):
            mod.OUT = out
    verify.APPROVALS = data / "approvals.yaml"
    budget.PATH = data / "budget.json"
    hooks.SCORES = data / "hook_scores.json"
    return tmp, data


def _fake_eleven(path, body=None, method="POST"):
    """Offline stand-in for ElevenLabs: silence sized to the text, with even character timestamps."""
    import base64
    import io as _io
    import soundfile as sf
    import numpy as np
    text = (body or {}).get("text", "")
    secs = max(0.5, len(text) / 15)
    buf = _io.BytesIO()
    sf.write(buf, np.zeros(int(24000 * secs), dtype="float32"), 24000, format="WAV")
    if "with-timestamps" in path:
        step = secs / max(len(text), 1)
        return json.dumps({"audio_base64": base64.b64encode(buf.getvalue()).decode(),
                           "alignment": {"characters": list(text),
                                         "character_start_times_seconds": [i * step for i in range(len(text))],
                                         "character_end_times_seconds": [(i + 1) * step for i in range(len(text))]}
                           }).encode()
    return buf.getvalue()


def alerts_logged(data):
    p = data / "dryrun" / "alerts.log"
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


def main():
    # How It Was Raised was retired from the calendar (Dec 6) but its hold logic still needs testing:
    # put the retired post back on the calendar for this dry run only.
    real_cal = posts.calendar_posts
    posts.calendar_posts = lambda: real_cal() + posts._load_dir(posts.ROOT / "content" / "retired")
    real_data = ROOT / "data"
    live_files_before = {p: p.stat().st_mtime for p in real_data.rglob("*") if p.is_file()}
    cfg = config.load()
    cfg["buffer_tiktok_channel_id"] = None  # Instagram-only by default; test 20 covers TikTok
    cfg["tiktok_extra_slot"], cfg["variety"] = True, {}  # slot C and the old calendar; tests/test_variety.py covers the new rules
    cfg["clips"] = dict(cfg.get("clips") or {}, enabled=False)  # clip slots V1-V4 are covered by tests/test_clips.py
    cfg["grids"] = dict(cfg.get("grids") or {}, enabled=False)  # grid slot G is covered by tests/test_grids.py
    cfg.update(live_mode=False, paused=False, start_date="2026-12-08")
    # Fixed noon/6 PM times and no Stories by default; test 22 covers weekday times and Stories.
    weekday_times, cfg["slots_by_weekday"], cfg["_tuned_times"] = cfg.get("slots_by_weekday"), {}, {}
    tiktok_times = cfg.pop("tiktok_times_by_weekday", None)
    cfg["buffer_queue_cap"] = 1000  # test 25 covers the Buffer Free cap
    cfg["stories"] = dict(cfg.get("stories") or {}, enabled=False)
    cfg["weekend"] = dict(cfg.get("weekend") or {}, enabled=False)  # tests/test_weekend.py covers the Friday post
    cfg["ask"] = dict(cfg.get("ask") or {}, enabled=False)  # tests/test_ask.py covers the Ask Austin post
    cfg["basket"] = dict(cfg.get("basket") or {}, enabled=False)  # tests/test_basket.py covers the Tuesday basket post
    d1 = dt.date(2026, 12, 8)
    tmp, data = sandbox()
    fb = FakeBuffer()

    # 1. Normal day: two posts prepared and queued, hooks recorded.
    ms = pipeline.prepare(cfg, d1, live=False, engine=ENGINE, today=dt.date(2026, 12, 8))
    pipeline.schedule(cfg, d1, False, fb)
    lg = ledger.Ledger(False)
    states = {k: v["state"] for k, v in lg.entries.items()}
    check("Day 1 prepares and queues 2 posts", list(states.values()) == ["scheduled", "scheduled"], str(states))
    m = ms[0]
    saved = all(k in m for k in ("hook", "hook_options", "format", "topic", "beats", "caption", "cta", "sources",
                                 "due_at_utc"))
    check("Manifest saves hook (1 of 3), format, topic, script, caption, CTA, sources, time", saved,
          f"hook='{m['hook']['screen']}', due {m['due_at_utc']}")
    check("Noon Central = 18:00 UTC in December", m["due_at_utc"] == "2026-12-08T18:00:00.000Z", m["due_at_utc"])
    q = list(fb.queue.values())
    check("Reel goes out as Reel with AI label; carousel without",
          q[0]["metadata"]["instagram"]["type"] == "reel" and q[0]["metadata"]["instagram"]["isAiGenerated"]
          and q[1]["metadata"]["instagram"]["type"] == "post" and not q[1]["metadata"]["instagram"]["isAiGenerated"])

    # 2. Duplicate prevention: re-running prepare + schedule creates nothing new.
    calls = fb.create_calls
    pipeline.prepare(cfg, d1, False, ENGINE)
    pipeline.schedule(cfg, d1, False, fb)
    check("Re-run of the same day creates no duplicate", fb.create_calls == calls and len(fb.queue) == 2,
          f"create calls {fb.create_calls}, queue {len(fb.queue)}")

    # 3. Crash between 'pending' and Buffer's reply: retry reconciles instead of re-creating.
    d2 = d1 + dt.timedelta(days=1)
    pipeline.prepare(cfg, d2, False, ENGINE)
    lg = ledger.Ledger(False)
    key = f"{d2}:A"
    man = json.loads(Path(lg.get(key)["manifest"]).read_text())
    fb.create("dry-channel", man["caption"], man["due_at_utc"], [], {})  # Buffer got it...
    lg.put(key, state="pending")                                         # ...but we crashed before recording
    before = fb.create_calls
    pipeline.schedule(cfg, d2, False, fb)
    lg = ledger.Ledger(False)
    check("Interrupted run is reconciled, not duplicated",
          lg.get(key)["state"] == "scheduled" and fb.create_calls == before + 1,  # +1 is slot B only
          f"slot A {lg.get(key)['state']}, new create calls {fb.create_calls - before}")

    # 4. Failed upload: one transient failure retries cleanly; persistent failure alerts.
    d3 = d1 + dt.timedelta(days=2)
    pipeline.prepare(cfg, d3, False, ENGINE)
    fb.fail_next_create = 1
    pipeline.schedule(cfg, d3, False, fb)
    lg = ledger.Ledger(False)
    check("Transient upload failure retries once and schedules one copy",
          lg.get(f"{d3}:A")["state"] == "scheduled"
          and sum(1 for p in fb.queue.values() if p["dueAt"].startswith(str(d3))) == 2)
    d4 = d1 + dt.timedelta(days=3)
    pipeline.prepare(cfg, d4, False, ENGINE)
    fb.fail_next_create = 3
    pipeline.schedule(cfg, d4, False, fb)
    lg = ledger.Ledger(False)
    al = alerts_logged(data)
    check("Persistent upload failure marks failed and alerts",
          lg.get(f"{d4}:A")["state"] == "failed" and any(a["title"] == "Upload failed" for a in al))
    fb.fail_next_create = 0

    # 5. Missing source: a post with an unsourced claim is swapped for a sourced evergreen post.
    broken = copy.deepcopy(posts.for_slot(5, "A"))
    broken["claims"][0]["sources"] = []
    orig_for_slot = posts.for_slot
    posts.for_slot = lambda day, slot: broken if (day, slot) == (5, "A") else orig_for_slot(day, slot)
    d5 = d1 + dt.timedelta(days=4)
    ms = pipeline.prepare(cfg, d5, False, ENGINE)
    posts.for_slot = orig_for_slot
    a = ms[0]
    check("Missing source swaps to evergreen and alerts",
          a["swapped_from"] == broken["id"] and a["post_id"].startswith("e0")
          and any(x["title"] == "Swapped to evergreen" for x in alerts_logged(data)),
          f"{broken['id']} -> {a['post_id']}: {a['swap_reason']}")

    # 6. Footage approval: How It Was Raised (day 60 B, retired, so no real post shares the slot) is held, never queued, and an evergreen post fills the slot.
    d9 = d1 + dt.timedelta(days=59)
    ms = pipeline.prepare(cfg, d9, False, ENGINE)
    b = [x for x in ms if x["slot"] == "B"][0]
    pend = yaml.safe_load((data / "dryrun" / "pending_approvals.yaml").read_text())
    check("Footage post held for approval; evergreen fills the slot",
          b["swapped_from"] == "d09b-how-raised-outdoor-access" and "d09b-how-raised-outdoor-access" in pend
          and any(x["title"] == "Needs your decision" for x in alerts_logged(data)), f"B -> {b['post_id']}")
    p9 = posts.find("d09b-how-raised-outdoor-access")
    (data / "approvals.yaml").write_text(yaml.safe_dump({p9["id"]: {
        "approved": True, "approved_by": "John", "approved_at": "2026-12-14", "footage_source": "Farm X (test)",
        "location": "test", "recorded_on": "2026-12-10", "permission": "written, test"}}))
    r = verify.check(p9, cfg, d9)
    check("Approval entry clears the footage hold (claims still need sources)",
          not r.needs_approval and r.errors, "; ".join(r.errors))
    (data / "approvals.yaml").unlink()

    # 7. Stale price: d11a uses Dec 2 prices; on Dec 18 the 7-day rule swaps it.
    r = verify.check(posts.find("d11a-sale-tag"), cfg, dt.date(2026, 12, 18))
    check("Price older than 7 days blocks the post", r.status == "failed", r.errors[0] if r.errors else "")

    # 8. Pause switch: nothing new is prepared or queued, one alert.
    cfg_p = dict(cfg, paused=True)
    d10 = d1 + dt.timedelta(days=9)
    calls = fb.create_calls
    ms = pipeline.prepare(cfg_p, d10, False, ENGINE)
    pipeline.schedule(cfg_p, d10, False, fb)
    pipeline.prepare(cfg_p, d10, False, ENGINE)
    check("Pause prepares and queues nothing, alerts once",
          ms == [] and fb.create_calls == calls and sum(x["title"] == "Paused" for x in alerts_logged(data)) == 1)

    # 9. Cancel: queued posts are removed from Buffer.
    n_before = len(fb.queue)
    cancelled = pipeline.cancel(cfg, False, fb, all_future=True)
    check("Cancel removes every queued post", len(fb.queue) == n_before - len(cancelled) and len(fb.queue) == 0
          or all(p["status"] != "scheduled" for p in fb.queue.values()), f"cancelled {len(cancelled)}")

    # 10. Confirm + permalink logging after publish time.
    tmp2, data2 = sandbox()
    fb2 = FakeBuffer()
    pipeline.prepare(cfg, d1, False, ENGINE)
    pipeline.schedule(cfg, d1, False, fb2)
    for pid in list(fb2.queue):
        fb2.mark_sent(pid)
    pipeline.confirm(cfg, False, fb2, now=dt.datetime(2026, 12, 9, 2, 0, tzinfo=dt.timezone.utc))
    lg = ledger.Ledger(False)
    check("Publication verified and permalink logged",
          all(e["state"] == "published" and e.get("permalink") for e in lg.entries.values()))

    # 11. Budget cap: a paid engine is refused once the cap is reached.
    cfg_b = copy.deepcopy(cfg)
    cfg_b["budget"]["monthly_cap_usd"] = 5
    cfg_b["budget"]["fixed_monthly_usd"]["elevenlabs"] = 6  # ElevenLabs Starter on, cap set below it
    try:
        budget.permission(cfg_b, "paid_tts_reel", live=False)
        check("Budget cap blocks paid calls", False)
    except budget.OverBudget as e:
        check("Budget cap blocks paid calls", True, str(e))

    # 12. Third post switch: off = 2 slots, on = 3.
    check("Third post stays off unless enabled",
          pipeline.slots_for(cfg) == ["A", "B"] and pipeline.slots_for(dict(cfg, third_post_enabled=True)) == ["A", "B", "C"])

    # 13. Metrics + weekly review on synthetic numbers (clearly fake, dry-run only).
    mp = data2 / "dryrun" / "metrics.csv"
    rows = [("r1", "reel", "label_breakdown", "myth", 1200, 30, 12, 9, 11.0),
            ("r2", "reel", "smart_tip", "number", 800, 12, 4, 2, 9.0),
            ("r3", "reel", "label_breakdown", "myth", 1500, 41, 20, 14, 12.5),
            ("r4", "reel", "smart_tip", "question", 600, 5, 2, 1, 7.0),
            ("c1", "carousel", "smart_tip", "number", 500, 40, 6, 3, None),
            ("c2", "carousel", "ask_austin", "question", 450, 8, 2, 2, None)]
    with mp.open("w") as f:
        f.write(",".join(metrics.FIELDS) + "\n")
        for pid, fmt, ser, sty, reach, saves, shares, follows, w in rows:
            f.write(f"{pid},instagram,2026-12-08,A,{fmt},{ser},{sty},,2026-12-08T18:00:00Z,2026-12-10T18:00:00Z,48.0,"
                    f"{reach},,,{saves},{shares},{follows},,,{'' if w is None else w}\n")
    (data2 / "dryrun" / "austin_requests.csv").write_text(
        "date,asker_id,item,post_id,note\n2026-12-10,a1,farm eggs,x,\n2026-12-11,a2,Farm eggs,x,\n"
        "2026-12-12,a3,farm eggs,y,\n2026-12-12,a3,farm eggs,y,dup asker\n")
    rep = tmp2 / "what-works-dryrun.md"
    text = review.run(live=False, today=dt.date(2026, 12, 14), report=rep)
    check("Weekly review compares within format at 48 h and needs 2+ wins",
          "Hook style **myth** beat median reach on 2 of 2" in text and "Not enough data yet" in text)
    check("3 distinct Austin askers trigger a weekend roundup suggestion", "3 different people asked" in text)
    shutil.copy(rep, ROOT / "reports" / "what-works.dryrun-example.md")

    # 15. Paid voice failure falls back to the free engine with an alert (no key in the sandbox).
    saved_key = os.environ.pop("ELEVENLABS_API_KEY", None)
    cfg_v = copy.deepcopy(cfg)
    cfg_v["voice"]["fallback_engine"] = ENGINE or "kokoro"
    p_v = dict(posts.find("d01a-egg-labels"), chosen_hook=0)
    seen_alerts, real_send = [], alerts.send
    alerts.send = lambda title, body, live, level="warning": seen_alerts.append(title)
    try:
        res_v = pipeline._render_narrated(cfg_v, p_v, Path(tmp) / "voice-fallback", "elevenlabs", None,
                                          False, dt.date(2026, 12, 8), "2026-12-08:A")
    finally:
        alerts.send = real_send
    check("ElevenLabs failure falls back to free voice and alerts",
          res_v["voice_engine"] == (ENGINE or "kokoro") and any("fell back" in t for t in seen_alerts),
          f"fell back to {res_v['voice_engine']}")
    if saved_key:
        os.environ["ELEVENLABS_API_KEY"] = saved_key

    # 16. Music: slideshow Reel from a carousel, and a music bed ducked under narration.
    mdir = Path(tmp) / "music"
    mdir.mkdir()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=330:duration=20",
                    "-ac", "2", str(mdir / "test-bed.mp3")], check=True)  # synthetic tone, test only
    real_music_dir, render.MUSIC_DIR = render.MUSIC_DIR, mdir
    try:
        car = dict(posts.find("d01b-carton-size-math"), chosen_hook=0)
        ss = render.render_slideshow(car, Path(tmp) / "slideshow", render.pick_track("x"), -6)
        probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height",
                                "-of", "json", ss["video"]], capture_output=True, text=True).stdout
        streams = json.loads(probe)["streams"]
        check("Slideshow Reel renders 1080x1920 with music and no AI-voice label",
              ss["length_ok"] and {s_["codec_type"] for s_ in streams} == {"video", "audio"}
              and any(s_.get("height") == 1920 for s_ in streams) and render.slideshow_ok(car)
              and "Narration: AI voice" not in pipeline.caption_text(dict(car, format="reel", ai_voice=False)),
              f"{ss['seconds']}s")
        rr = render.render_reel(p_v, Path(tmp) / "reel-music", cfg["voice"], ENGINE, render.pick_track("y"), -20)
        check("Narrated Reel mixes a music bed under the voice", rr["music"] == "test-bed.mp3" and
              Path(rr["video"]).stat().st_size > 0, f"{rr['seconds']}s")
        check("Carousels that say 'swipe' stay carousels", not render.slideshow_ok(posts.find("d03b-egg-cheat-sheet")))
    finally:
        render.MUSIC_DIR = real_music_dir

    # 17. Switching voices re-renders Reels already queued in Buffer, in the same slot.
    fb2, d_rv = FakeBuffer(), dt.date(2026, 12, 21)
    pipeline.prepare(cfg, d_rv, False, ENGINE, today=dt.date(2026, 12, 8))
    pipeline.schedule(cfg, d_rv, False, fb2)
    lg = ledger.Ledger(False)
    reel_key = next(k for k, e in lg.entries.items() if k.startswith(str(d_rv)) and e.get("state") == "scheduled"
                    and pipeline.load_manifest(e["manifest"])["format"] == "reel")
    old_id = lg.get(reel_key)["buffer_id"]
    env_before = {k: os.environ.get(k) for k in ("RG_VOICE_ENGINE", "RG_ELEVENLABS_VOICE_ID")}
    os.environ.update(RG_VOICE_ENGINE="elevenlabs", RG_ELEVENLABS_VOICE_ID="testvoice123")
    real_req = tts._eleven_request
    tts._eleven_request = _fake_eleven  # stand-in for the ElevenLabs API, no network
    cfg_saved, cfg = cfg, dict(cfg, voice=dict(cfg["voice"], elevenlabs_voice_id="testvoice123",
                                                     elevenlabs_voice_pool=[]))  # config wins over env; no pool rotation here
    try:
        dates = pipeline.revoice(cfg, False, fb2, now=dt.datetime(2026, 12, 20, tzinfo=dt.timezone.utc))
        still_queued = old_id in fb2.queue  # old post stays until the new render is ready
        for d in dates:
            pipeline.prepare(cfg, dt.date.fromisoformat(d), False, None, today=dt.date(2026, 12, 8))
            pipeline.schedule(cfg, dt.date.fromisoformat(d), False, fb2)
        e_new = ledger.Ledger(False).get(reel_key)
        m_new = pipeline.load_manifest(e_new["manifest"])
        again = pipeline.revoice(cfg, False, fb2, now=dt.datetime(2026, 12, 20, tzinfo=dt.timezone.utc))
        check("Voice switch re-renders queued Reels and swaps them in Buffer",
              dates == [str(d_rv)] and still_queued and old_id not in fb2.queue and e_new["state"] == "scheduled"
              and e_new["buffer_id"] in fb2.queue and m_new["media"]["voice_engine"] == "elevenlabs"
              and m_new["files"][0].endswith(f"-eltestvo-{render.STYLE}.mp4") and again == [],
              f"{reel_key}: {old_id} -> {e_new['buffer_id']}")
    finally:
        tts._eleven_request = real_req
        cfg = cfg_saved
        for k, v in env_before.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)

    # 18. One-take narration: line timings come from ElevenLabs' character timestamps,
    #     and a rejected model falls back to multilingual v2.
    calls = []
    tts._eleven_request = lambda path, body=None, method="POST": (calls.append(body.get("model_id")),
                                                                  _fake_eleven(path, body, method))[1]
    tts._model_ok.clear()
    try:
        audio, starts, model = tts.speak_script(["First line here.", "Second line.", "Third."], cfg["voice"])
        ok_one = starts[0] == 0 and starts[1] > 0.4 and starts[2] > starts[1] and len(audio) > 0
        reject = {"n": 0}

        def picky(path, body=None, method="POST"):
            if body and body.get("model_id") == "eleven_v4":
                reject["n"] += 1
                raise tts.TTSError("ElevenLabs HTTP 400: unsupported model", 400)
            return _fake_eleven(path, body, method)
        tts._eleven_request = picky
        tts._model_ok.clear()
        _, _, model2 = tts.speak_script(["Hello there."], cfg["voice"])
        check("One-take narration uses timestamps and falls back to a supported model",
              ok_one and model == "eleven_v4" and model2 == "eleven_multilingual_v2" and reject["n"] == 1,
              f"starts {[round(x, 2) for x in starts]}, models {model} then {model2}")
    finally:
        tts._eleven_request = real_req
        tts._model_ok.clear()

    # 19. Stock photos: generic queries, labelled, never on How It Was Raised, graphics when unavailable.
    from rg import photos
    from PIL import Image
    saved_px = os.environ.pop("PIXABAY_API_KEY", None)
    reel = dict(posts.find("d01a-egg-labels"), chosen_hook=0)
    no_key = photos.for_post(reel, reel["beats"])
    real_search, real_dl = photos._search, photos._download
    img_path = Path(tmp) / "stock.jpg"
    Image.new("RGB", (900, 1600), (180, 140, 90)).save(img_path)
    photos._search = lambda q: [{"id": hash(q) % 10_000 + k, "url": "x", "tags": q, "page": ""} for k in range(5)]
    photos._download = lambda h: img_path
    try:
        got = photos.for_post(reel, reel["beats"])
        raised = posts.find("d09b-how-raised-outdoor-access")
        none_raised = photos.for_post(dict(raised, chosen_hook=0), raised.get("beats") or raised.get("slides") or [])
        rr = render.render_reel(reel, Path(tmp) / "reel-photos", cfg["voice"], ENGINE)
        check("Reels get labelled stock photos; How It Was Raised never does; no key = graphics",
              no_key == {} and len(got) >= 3 and all(v["source"] == "stock" for v in got.values())
              and none_raised == {} and len(rr["photos"]) == len(got)
              and photos.query_for({"say": "Hens can move around inside a barn"}, {}) == "chickens in barn",
              f"{len(got)} photo beats")
    finally:
        photos._search, photos._download = real_search, real_dl
        if saved_px:
            os.environ["PIXABAY_API_KEY"] = saved_px

    # 20. TikTok: every post mirrors to TikTok in the same slot (videos as videos, carousels as
    #     photo posts); captions keep 5 hashtags; the TikTok-only slot C never burns evergreen posts;
    #     cancelling removes both.
    from rg.publisher import tiktok_caption
    fb3, d_tt = FakeBuffer(), dt.date(2027, 1, 9)  # calendar day 33 (test start Dec 8): written A and B; its C post is hidden below
    cfg_tt = dict(cfg, buffer_tiktok_channel_id="tt-channel", tiktok_extra_slot=True)
    ever_before = len(ledger.Ledger(False).used_post_ids())
    real_for_slot = posts.for_slot  # hide any written C post so the day stands for "no written slot-C post"
    posts.for_slot = lambda day, slot: None if slot == "C" else real_for_slot(day, slot)
    try:
        pipeline.prepare(cfg_tt, d_tt, False, ENGINE, today=dt.date(2026, 12, 8))
        pipeline.schedule(cfg_tt, d_tt, False, fb3)
    finally:
        posts.for_slot = real_for_slot
    lg = ledger.Ledger(False)
    day = {k: e for k, e in lg.entries.items() if k.startswith(str(d_tt)) and e.get("state") == "scheduled"}
    tt_posts = [fb3.queue[e["tiktok_id"]] for e in day.values() if e.get("tiktok_id") in fb3.queue]
    photo = [p for p in tt_posts if p["assets"] and "image" in p["assets"][0]]
    cap = tiktok_caption("Hi #a #b #c #d #e #f #g", True)
    no_c = f"{d_tt}:C" not in day and len(lg.used_post_ids()) - ever_before == len(day)
    keys = sorted(day)
    pipeline.cancel(cfg_tt, False, fb3, str(d_tt))
    check("TikTok mirrors every post (carousels as photos), 5 hashtags max, slot C skips without a written post, cancel removes both",
          len(day) == 2 and len(tt_posts) == 2 and all(p["text"].count("#") <= 5 for p in tt_posts)
          and cap.count("#") == 5 and no_c and not fb3.queue,
          f"{len(tt_posts)} mirrored, {len(photo)} as photos, slots {keys}, no_c {no_c}, left {len(fb3.queue)}")

    # 21. A reshuffled calendar replaces a post already queued in Buffer, in the same slot.
    fb3, d_mv = FakeBuffer(), dt.date(2026, 12, 22)
    pipeline.prepare(cfg, d_mv, False, ENGINE, today=dt.date(2026, 12, 8))
    pipeline.schedule(cfg, d_mv, False, fb3)
    key_mv = f"{d_mv}:B"
    e_old = ledger.Ledger(False).get(key_mv)
    real_for_slot = posts.for_slot
    newcomer = posts.find("d17b-label-myths")
    posts.for_slot = lambda day, slot: newcomer if slot == "B" else real_for_slot(day, slot)
    try:
        mv_dates = pipeline.revoice(cfg, False, fb3, now=dt.datetime(2026, 12, 20, tzinfo=dt.timezone.utc))
        for d in mv_dates:
            pipeline.prepare(cfg, dt.date.fromisoformat(d), False, ENGINE, today=dt.date(2026, 12, 8))
            pipeline.schedule(cfg, dt.date.fromisoformat(d), False, fb3)
        e_mv = ledger.Ledger(False).get(key_mv)
        pipeline.revoice(cfg, False, fb3, now=dt.datetime(2026, 12, 20, tzinfo=dt.timezone.utc))
        again_mv = ledger.Ledger(False).get(key_mv)["state"]  # the swapped-in post is not flagged again
    finally:
        posts.for_slot = real_for_slot
    check("Calendar reshuffle swaps an already-queued post for the new one",
          str(d_mv) in mv_dates and e_mv["post_id"] == "d17b-label-myths" and e_mv["state"] == "scheduled"
          and e_old["buffer_id"] not in fb3.queue and e_mv["buffer_id"] in fb3.queue and again_mv == "scheduled",
          f"{e_old.get('post_id')} -> {e_mv.get('post_id')}")

    # 22. Weekday posting times, and Stories made from the day's posts and queued a day ahead.
    from rg import stories
    cfg = dict(cfg, slots_by_weekday=weekday_times, stories=dict(cfg["stories"], enabled=True, lead_hours=36))
    d_st = dt.date(2026, 12, 30)  # a Wednesday
    fb4 = FakeBuffer()
    pipeline.prepare(cfg, d_st, False, ENGINE, today=dt.date(2026, 12, 8))
    eA = ledger.Ledger(False).get(f"{d_st}:A")
    st_far = stories.schedule(cfg, d_st, False, fb4, now=dt.datetime(2026, 12, 27, tzinfo=dt.timezone.utc))
    st_done = stories.schedule(cfg, d_st, False, fb4, now=dt.datetime(2026, 12, 29, 20, tzinfo=dt.timezone.utc))
    lg4 = ledger.Ledger(False)
    st_entries = [lg4.get(f"{d_st}:{s_}") for s_ in ("S1", "S2", "S3")]
    metas = [fb4.queue[e_["buffer_id"]]["metadata"]["instagram"]["type"] for e_ in st_entries if e_ and e_.get("buffer_id")]
    check("Weekday times apply and Stories queue about a day ahead as Instagram stories",
          eA["due_at_utc"].startswith("2026-12-30T18:00") and st_far == [] and len(st_done) >= 2
          and set(metas) == {"story"} and all(Path(e_["story_file"]).exists() for e_ in st_entries if e_),
          f"{len(st_done)} stories, A due {eA['due_at_utc']}")

    # 23. A post moved later in Buffer follows Buffer's time and raises no "Post late" alarm.
    tmp5, data5 = sandbox()
    fb5 = FakeBuffer()
    d_mv = dt.date(2026, 12, 9)
    pipeline.prepare(cfg, d_mv, False, ENGINE, today=dt.date(2026, 12, 8))
    pipeline.schedule(cfg, d_mv, False, fb5)
    eB = ledger.Ledger(False).get(f"{d_mv}:B")
    old_due = dt.datetime.fromisoformat(eB["due_at_utc"].replace("Z", "+00:00"))
    fb5.queue[eB["buffer_id"]]["dueAt"] = (old_due + dt.timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    pipeline.confirm(cfg, False, fb5, now=old_due + dt.timedelta(hours=2))
    eB2 = ledger.Ledger(False).get(f"{d_mv}:B")
    check("A post moved in Buffer updates its due time without a late alarm",
          not any(x["title"] == "Post late" and f"{d_mv}:B" in x.get("body", x.get("message", "")) for x in alerts_logged(data5))
          and eB2["due_at_utc"] == fb5.queue[eB["buffer_id"]]["dueAt"] and eB2["state"] == "scheduled",
          eB2["due_at_utc"])

    # 24. TikTok copies go out at TikTok's own best hour for the weekday.
    cfg_tt = dict(cfg, tiktok_times_by_weekday=tiktok_times)
    check("TikTok copy of a Saturday Reel goes out at 5 PM Central",
          pipeline.tiktok_due_utc(cfg_tt, dt.date(2026, 12, 12), "A") == "2026-12-12T23:00:00.000Z"
          and pipeline.tiktok_due_utc(cfg_tt, dt.date(2026, 12, 13), "A") == "2026-12-13T15:00:00.000Z")

    # 25. Buffer Free cap: a full queue defers posts to the next run instead of failing them.
    tmp6, data6 = sandbox()
    fb6 = FakeBuffer()
    cfg_cap = dict(cfg, buffer_queue_cap=1)
    d_cap = dt.date.today() + dt.timedelta(days=2)  # queue_room counts posts due after the real clock
    pipeline.prepare(cfg_cap, d_cap, False, ENGINE, today=d_cap - dt.timedelta(days=1))
    pipeline.schedule(cfg_cap, d_cap, False, fb6)
    lg6 = ledger.Ledger(False)
    states = [lg6.get(f"{d_cap}:{s_}")["state"] for s_ in ("A", "B")]
    check("A full Buffer queue leaves the next post prepared for the next run, not failed",
          states == ["scheduled", "prepared"] and len(fb6.queue) == 1, str(states))

    # 26. True/false posts: comment poll in the caption, and the TRUE/FALSE Story goes to Buffer as a
    #     reminder (so a Poll sticker can be added by hand) with an ntfy push before it.
    d_poll = dt.date(2026, 12, 10)  # day 3 here (start Dec 8): d17b label myths carousel in slot B
    fb7 = FakeBuffer()
    cfg_p = dict(cfg, buffer_queue_cap=1000, stories=dict(cfg["stories"], enabled=True, lead_hours=48))
    pipeline.prepare(cfg_p, d_poll, False, ENGINE, today=dt.date(2026, 12, 8))
    pipeline.schedule(cfg_p, d_poll, False, fb7)
    stories.schedule(cfg_p, d_poll, False, fb7, now=dt.datetime(2026, 12, 9, 20, tzinfo=dt.timezone.utc))
    lg7 = ledger.Ledger(False)
    eA7, eS2 = lg7.get(f"{d_poll}:B"), lg7.get(f"{d_poll}:S2") or {}
    cap7 = fb7.queue[eA7["buffer_id"]]["text"] if eA7.get("buffer_id") else ""
    s2_post = fb7.queue.get(eS2.get("buffer_id") or "", {})
    pushed = stories.poll_reminders(cfg_p, False, now=dt.datetime(2026, 12, 10, 14, 40, tzinfo=dt.timezone.utc))
    check("True/false posts ask for TRUE or FALSE in comments; the Story poll goes out as a Buffer reminder with a push",
          "TRUE or FALSE?" in cap7 and eS2.get("post_id", "").startswith("story-myth:") and eS2.get("poll")
          and s2_post.get("schedulingType") == "notification" and pushed == [f"{d_poll}:S2"],
          f"S2={eS2.get('post_id')} sched={s2_post.get('schedulingType')} pushed={pushed}")

    # 13c. New formats from John's favorite posts (Dec 8 2026): "tags"/"just" Reels and the "tiers" carousel
    # render through rg/formats.py, end on the comment keyword, and stay out of slideshow conversion.
    with tempfile.TemporaryDirectory() as tmp:
        tg = dict(posts.find("f01-tags-heb-breakfast"), chosen_hook=0)
        mt = pipeline._render_narrated(cfg, tg, Path(tmp) / "tags", "silent", None, False, d1, "2026-12-15:A")
        js = dict(posts.find("f02-just-labels-hormones-gluten"), chosen_hook=0)
        mj = pipeline._render_narrated(cfg, js, Path(tmp) / "just", "silent", None, False, d1, "2026-12-17:A")
        tr = dict(posts.find("f03-tiers-heb-breakfast"), chosen_hook=0)
        mc = render.render_carousel(tr, Path(tmp) / "tiers")
        check("New formats render: tags + just Reels with keyword end, tiers carousel stays a carousel",
              Path(mt["video"]).stat().st_size > 0 and mt["format_style"] == "tags" and mt["style"] == render.STYLE
              and Path(mj["video"]).stat().st_size > 0 and mj["format_style"] == "just"
              and pipeline.keyword_end(cfg, tg)["keyword"] == "GUIDE" and pipeline.keyword_end(cfg, js)["keyword"] == "GUIDE"
              and len(mc["images"]) == 5 and tr.get("style") == "tiers",
              f"tags {mt['seconds']}s, just {mj['seconds']}s, tiers {len(mc['images'])} slides")

    # 14. Dry run never touched live records.
    after = {p: p.stat().st_mtime for p in real_data.rglob("*") if p.is_file()}
    check("Dry run left live data untouched", after == live_files_before)

    # Report
    passed = sum(ok for _, ok, _ in RESULTS)
    lines = [f"# Dry-run report ({dt.date.today()})", "",
             f"{passed} of {len(RESULTS)} checks passed. Narration engine: {ENGINE or 'kokoro'}. "
             "Buffer was simulated; nothing was published or scheduled.", "",
             "| Check | Result | Detail |", "|---|---|---|"]
    lines += [f"| {n} | {'PASS' if ok else 'FAIL'} | {d.replace('|', '/')} |" for n, ok, d in RESULTS]
    lines += ["", "## Alerts raised during the dry run", ""]
    lines += [f"- **{a['title']}**: {a['body']}" for a in alerts_logged(data)]
    shutil.copy(data / "dryrun" / "publish_log.csv", ROOT / "reports" / "publish_log.dryrun.csv")
    (ROOT / "reports" / "dry-run-report.md").write_text("\n".join(lines) + "\n")
    print(f"\n{passed}/{len(RESULTS)} passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
