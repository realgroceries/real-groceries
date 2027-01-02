"""Friday 'Open this weekend' post (rg/weekend.py + slot W in rg/pipeline.py). Run: python -m pytest tests/test_weekend.py"""
import copy
import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from rg import config, ledger, pipeline, weekend  # noqa: E402
from rg.publisher import FakeBuffer, PublishError  # noqa: E402

FRI = dt.date(2026, 12, 11)


def spot(id, days=None, nth=None, checked="2026-12-07", lat=30.27, lng=-97.74, **kw):
    s = {"id": id, "type": "market", "name": f"{id.title()} Market", "where": "Somewhere", "addr": "x",
         "lat": lat, "lng": lng, "open": "09:00", "close": "13:00", "src": f"https://{id}.example.org",
         "checked": checked}
    s.update({"days": days} if days is not None else {"nth": nth})
    s.update(kw)
    return s


def test_day_rules():
    zilker = spot("z", nth={"day": 0, "n": 2})
    assert weekend.open_on(zilker, dt.date(2026, 12, 13))        # 2nd Sunday
    assert not weekend.open_on(zilker, dt.date(2026, 12, 20))
    assert weekend.open_on(spot("s", days=[6]), dt.date(2026, 12, 12))
    assert not weekend.open_on(spot("s", days=[6]), dt.date(2026, 12, 13))
    assert weekend.holiday_weekend(dt.date(2026, 12, 26)) and not weekend.holiday_weekend(dt.date(2026, 12, 12))
    assert weekend.hours({"open": "08:30", "close": "13:00"}, FRI) == "8:30am-1pm"


def test_real_map_parses():
    checked, spots = weekend.load_spots()
    assert checked and len(spots) >= 20 and all("checked" in s for s in spots)


def test_build_fresh_stale_and_handles():
    spots = [spot("a", [6]), spot("b", [0]), spot("c", [6, 0], lat=30.8), spot("d", [6]),
             spot("old", [6], checked="2026-11-01"), spot("tue", [2])]
    handles = {"a": {"ig": "a_market"}}
    p = weekend.build({"weekend": {}}, FRI, spots, handles)
    ids = {r["id"] for s in p["slides"] if s["type"] == "spots" for r in s["rows"]}
    assert ids == {"a", "b", "c", "d"} and p["stale"] == ["old"]
    assert "@" not in p["caption"] and "@" not in p["tiktok_text"]        # default: no caption @s
    assert "a_market" in p["mentions"]
    p2 = weekend.build({"weekend": {"caption_mentions": 5}}, FRI, spots, handles)
    assert "@a_market" in p2["caption"]
    assert 2 <= len(p["slides"]) <= 10 and p["slides"][-1]["type"] == "cta"
    tags = weekend.user_tags(p)
    assert [t["handle"] for ts in tags for t in ts] == ["a_market"]
    assert weekend.build({"weekend": {}}, FRI - dt.timedelta(days=1), spots, handles) is None  # not a Friday
    assert weekend.build({"weekend": {"min_spots": 9}}, FRI, spots, handles) is None


def test_holiday_needs_fresher_data():
    xmas_fri = dt.date(2026, 12, 25)
    spots = [spot(i, [6], checked="2026-12-14") for i in "abcd"]
    assert weekend.build({"weekend": {}}, xmas_fri, spots, {}) is None           # 13 days old > 7
    spots = [spot(i, [6], checked="2026-12-22") for i in "abcd"]
    p = weekend.build({"weekend": {}}, xmas_fri, spots, {})
    assert p and "Holiday weekend" in p["caption"]


def test_weekend_hours_override_weekday_hours():
    """A store with shorter weekend hours (hrs in spots.js) must not be listed with its weekday hours."""
    spots = [spot(i, [6]) for i in "abc"]
    spots.append(spot("shop", list(range(7)), open="06:00", close="20:00", hrs={"0": ["09:00", "14:00"], "6": ["10:00", "16:00"]}))
    p = weekend.build({"weekend": {}}, FRI, spots, {})
    got = [(s["day"], r["hours"]) for s in p["slides"] if s["type"] == "spots" for r in s["rows"] if r["id"] == "shop"]
    assert got == [("SATURDAY", "10am-4pm"), ("SUNDAY", "9am-2pm")]
    assert "6am" not in p["caption"]
    assert [c["text"] for c in p["claims"] if c["id"] == "hours-shop"] == ["Shop Market open Sat 10am-4pm, Sun 9am-2pm"]


def test_real_first_post_fits():
    p = weekend.build({"weekend": {}}, FRI)
    assert p and len(p["slides"]) <= 10
    assert len(p["caption"]) + len(p["cta"]) + 200 < 2200
    assert len(p["mentions"]) <= 20


def _sandbox(tmp_path):
    import dry_run
    dry_run.sandbox()
    cfg = config.load()
    cfg.update(live_mode=False, paused=False, start_date="2026-12-08", buffer_queue_cap=1000,
               buffer_tiktok_channel_id="tt-channel", stories=dict(cfg["stories"], enabled=False), _tuned_times={})
    return cfg


class _Dec8(dt.datetime):
    """Clock frozen at Tue Dec 8, 2026, noon UTC, so FRI's 10 AM TikTok hour is still ahead."""
    @classmethod
    def now(cls, tz=None):
        t = dt.datetime(2026, 12, 8, 12, tzinfo=dt.timezone.utc)
        return t.astimezone(tz) if tz else t.replace(tzinfo=None)


def test_pipeline_friday_slot(tmp_path, monkeypatch):
    # Without a frozen clock, this test fails after FRI: TikTok's hour has passed, so the copy goes with Instagram.
    clock = {k: getattr(dt, k) for k in dir(dt) if not k.startswith("_")}
    clock["datetime"] = _Dec8
    monkeypatch.setattr(pipeline, "dt", type(dt)("dt_frozen"))
    pipeline.dt.__dict__.update(clock)
    cfg = _sandbox(tmp_path)
    assert "W" in pipeline.slots_for(cfg, FRI) and "W" not in pipeline.slots_for(cfg, FRI + dt.timedelta(days=1))
    fb = FakeBuffer()
    pipeline.prepare(cfg, FRI, False, "silent", today=dt.date(2026, 12, 8))
    pipeline.schedule(cfg, FRI, False, fb)
    e = ledger.Ledger(False).get(f"{FRI}:W")
    assert e["state"] == "scheduled" and e.get("tiktok_id")
    ig, tt = fb.queue[e["buffer_id"]], fb.queue[e["tiktok_id"]]
    assert ig["dueAt"] == "2026-12-11T15:00:00.000Z"            # 9 AM CST
    assert tt["dueAt"] == "2026-12-11T16:00:00.000Z"            # 10 AM CST
    assert ig["metadata"]["instagram"]["type"] == "post" and len(ig["assets"]) >= 3
    assert any(a["image"].get("metadata", {}).get("userTags") for a in ig["assets"])
    # Dec 10, 2026: no @mentions in the caption (spam flags); the slide tags carry the handles
    assert "Comment MAP" in ig["text"] and "@" not in ig["text"] and "@" not in tt["text"]
    assert "http" not in (ig.get("first_comment") or "") and ".com" not in (e.get("first_comment") or "")
    assert not any(a["image"].get("metadata", {}).get("userTags") for a in tt["assets"])
    if pipeline.sound_by_hand(cfg, "tiktok", {"format": "carousel"}):  # John adds a sound by hand (Dec 10 2026)
        assert tt["schedulingType"] == "notification" and ig["schedulingType"] == "notification"
    # map data changes after queueing: revoice rebuilds it
    real = weekend.load_spots
    try:
        c, spots = real()
        weekend.load_spots = lambda path=None: (c, [s for s in spots if s["id"] != "barton"])
        dates = pipeline.revoice(cfg, False, fb, now=dt.datetime(2026, 12, 8, tzinfo=dt.timezone.utc))
        assert dates == [str(FRI)]
    finally:
        weekend.load_spots = real


def test_refused_tags_still_post(tmp_path):
    cfg = _sandbox(tmp_path)

    class TagRefuser(FakeBuffer):
        def create(self, channel_id, text, due_at, assets, metadata, scheduling="automatic"):
            if any(a.get("image", {}).get("metadata", {}).get("userTags") for a in assets):
                self.create_calls += 1
                raise PublishError("Buffer error: userTags not allowed")
            return super().create(channel_id, text, due_at, assets, metadata, scheduling)

    fb = TagRefuser()
    pipeline.prepare(cfg, FRI, False, "silent", today=dt.date(2026, 12, 8))
    pipeline.schedule(cfg, FRI, False, fb)
    e = ledger.Ledger(False).get(f"{FRI}:W")
    assert e["state"] == "scheduled" and e["buffer_id"] in fb.queue


def test_caption_mentions_each_handle_once_and_at_most_20():
    import re
    post = weekend.build(config.load(), FRI)
    if post is None:
        return
    at = re.findall(r"@[\w.]+", post["caption"])
    assert len(at) == len(set(at)) and len(at) <= 20


def test_first_comment_has_no_links():
    import re
    post = weekend.build(config.load(), FRI)
    if post is None:
        return
    assert not re.search(r"https?://|\b[\w-]+\.(?:com|org|net|farm|market|gov)\b", post["first_comment"])
    assert post["mentions"]                                   # handles still go on the slides

