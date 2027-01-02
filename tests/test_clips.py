"""Clip Reels (rg/clips.py, slots V1 and V2). Run: python -m pytest tests/test_clips.py"""
import copy
import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rg import clips, config, grids, pipeline, verify  # noqa: E402
from rg.ledger import Ledger  # noqa: E402

MON = dt.date(2027, 1, 4)
NOW = dt.date(2027, 1, 2)  # the clips' evidence was fresh then


def cfg():
    c = copy.deepcopy(config.load())
    c["_tuned_times"] = {}
    c["variety"] = dict(c["variety"], **{"from": None})  # tests/test_variety.py covers the variety rules
    c["buffer_tiktok_channel_id"] = c.get("buffer_tiktok_channel_id") or "tt"
    return c


def _mins(hhmm):
    h, m = map(int, hhmm.split(":"))
    return h * 60 + m


def test_every_clip_loads_and_verifies():
    c = cfg()
    all_clips = clips.load_all()
    assert len(all_clips) >= 18
    ids = [x["id"] for x in all_clips]
    assert len(ids) == len(set(ids))
    for x in all_clips:
        assert x["style"] in ("just", "bold") and x["music_only"] and x["claims"], x["id"]
        assert len(x["beats"]) >= 2 and x.get("subject"), x["id"]
        r = verify.check(x, c, dt.date.fromisoformat(x["post_from"]) if x.get("post_from") else NOW)
        assert r.ok, (x["id"], r.errors)


def test_slots_and_networks():
    c = cfg()
    slots = pipeline.slots_for(c, MON)
    assert slots == ["A", "B", "Q", "V1", "V2"]  # Q: Ask Austin on Mondays (rg/ask.py)
    assert not pipeline.tiktok_only(c, "V1") and not pipeline.tiktok_only(c, "V2")
    assert pipeline.tiktok_only(c, "V3")  # a clip slot not listed in instagram_slots
    c["clips"]["enabled"] = False
    assert not any(s.startswith("V") for s in pipeline.slots_for(c, MON))


def test_times_keep_posts_apart():
    """Every weekday: no two posts on the same network within 75 minutes."""
    c = cfg()
    for i in range(7):
        d = MON + dt.timedelta(days=i)
        ig, tt = [], []
        for s in pipeline.slots_for(c, d):
            t = pipeline.slot_time(c, d, s)
            if pipeline.tiktok_only(c, s):
                tt.append(_mins(t))
            else:
                ig.append(_mins(t))
                tt_t = (c.get("tiktok_times_by_weekday") or {}).get(pipeline.WEEKDAYS[d.weekday()], {}).get(s, t)
                if s == grids.SLOT:
                    tt_t = grids.tiktok_time_for(c, d) or t
                tt.append(_mins(tt_t))
        for name, times in (("instagram", ig), ("tiktok", tt)):
            times.sort()
            gaps = [b - a for a, b in zip(times, times[1:])]
            assert min(gaps) >= 75, (d, name, times)
        assert len(tt) >= 4 and len(ig) >= 4  # A, B and two clips on both apps


def test_pick_rotates_and_respects_repeat(tmp_path):
    c = cfg()
    led = Ledger(False, base=tmp_path)
    used = set()
    picked = []
    for slot in ("V1", "V2"):
        p = clips.pick(c, led, MON, slot, used)
        assert p is not None
        used.add(p["id"])
        picked.append(p)
        led.put(f"{MON}:{slot}", state="scheduled", post_id=p["id"])
    assert len({p["id"] for p in picked}) == 2
    series = [p["series"] for p in picked]
    assert max(series.count(s) for s in series) <= c["clips"]["max_per_series_per_day"]
    # next day: none of yesterday's clips come back (repeat_after_days)
    nxt = MON + dt.timedelta(days=1)
    p = clips.pick(c, led, nxt, "V1", set())
    assert p["id"] not in used


def test_repeat_window(tmp_path):
    c = cfg()
    c["clips"] = dict(c["clips"], repeat_floor_days=None)  # strict rule only
    rep = c["clips"]["repeat_after_days"]
    for back, expect in ((rep, True), (rep - 1, False)):
        led = Ledger(False, base=tmp_path / str(back))
        old = MON - dt.timedelta(days=back)
        for i, x in enumerate(clips.load_all()):
            led.entries[f"{old}:V{i + 1}"] = {"state": "published", "post_id": x["id"]}
        assert (clips.pick(c, led, MON, "V1", set()) is not None) is expect, back


def test_repeat_floor_fills_slot_oldest_first(tmp_path):
    """Dec 20 2026: when no clip is free, a clip used repeat_floor_days+ ago fills the slot."""
    c = cfg()
    floor = c["clips"]["repeat_floor_days"] = 5  # off in config since Jan 1 2027
    pool = [x for x in clips.load_all() if not clips.has_price(x)]
    led = Ledger(False, base=tmp_path)
    for i, x in enumerate(clips.load_all()):
        back = floor + (i % 3)  # every clip used inside the 21-day window
        led.entries[f"{MON - dt.timedelta(days=back)}:V{i + 1}"] = {"state": "published", "post_id": x["id"]}
    p = clips.pick(c, led, MON, "V1", set())
    assert p is not None and not clips.has_price(p)
    last = max(dt.date.fromisoformat(k[:10]) for k, e in led.entries.items() if e["post_id"] == p["id"])
    assert (MON - last).days == floor + 2  # least recently used first
    led2 = Ledger(False, base=tmp_path / "recent")
    for i, x in enumerate(clips.load_all()):
        led2.entries[f"{MON - dt.timedelta(days=floor - 1)}:V{i + 1}"] = {"state": "published", "post_id": x["id"]}
    assert clips.pick(c, led2, MON, "V1", set()) is None
    assert pool


def test_source_post_nearby_blocks_clip(tmp_path, monkeypatch):
    c = cfg()
    led = Ledger(False, base=tmp_path)
    led.put(f"{MON}:A", state="scheduled", post_id="n05-72-tortillas")
    first = clips.pick(c, led, MON + dt.timedelta(days=1), "V1", set())["id"]
    orig = clips.load_all
    monkeypatch.setattr(clips, "load_all", lambda: [dict(x, avoid_near=["n05-72-tortillas"]) if x["id"] == first else x
                                                    for x in orig()])
    assert clips.pick(c, led, MON + dt.timedelta(days=1), "V1", set())["id"] != first


def test_instagram_opt_out(tmp_path):
    c = cfg()
    led = Ledger(False, base=tmp_path)
    pool = clips.load_all()
    first = pool[0]["id"]
    orig = clips.load_all
    try:
        clips.load_all = lambda: [dict(x, instagram=False) if x["id"] == first else x for x in orig()]
        p = clips.pick(c, led, MON, "V1", set())
        assert p["id"] != first
    finally:
        clips.load_all = orig


def test_prepare_and_schedule_clip_slots(tmp_path):
    """Full dry run of one Friday: clips land in V1 and V2 music-only, W keeps the weekend post,
    and both clips go to Instagram with a TikTok copy."""
    sys.path.insert(0, str(ROOT / "tests"))
    from test_weekend import FRI, _sandbox
    from rg import ledger as ledger_mod
    from rg.publisher import FakeBuffer
    c = _sandbox(tmp_path)
    pipeline.prepare(c, FRI, False, "silent", today=dt.date(2026, 12, 8))
    fb = FakeBuffer()
    pipeline.schedule(c, FRI, False, fb)
    led = ledger_mod.Ledger(False)
    assert led.get(f"{FRI}:W")["post_id"].startswith("wknd-")
    ids = set()
    for slot in ("V1", "V2"):
        e = led.get(f"{FRI}:{slot}")
        assert e and e["state"] == "scheduled" and e["post_id"].startswith("y"), (slot, e)
        ids.add(e["post_id"])
        m = pipeline.load_manifest(e["manifest"])
        assert m["format"] == "reel" and not m["ai_voice"] and m["media"]["voice_engine"] == "none"
        assert e["channel"] == "instagram" and e.get("tiktok_id")
    assert len(ids) == 2
