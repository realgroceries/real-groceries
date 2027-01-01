"""No holiday topics, no repeats (rg/variety.py), and queued posts that were retired leave Buffer.
Run: python -m pytest tests/test_variety.py"""
import copy
import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rg import bold, clips, config, pipeline, posts, variety, verify  # noqa: E402
from rg.ledger import Ledger  # noqa: E402
from rg.publisher import FakeBuffer  # noqa: E402

START = dt.date(2026, 12, 3)
SAT = dt.date(2027, 1, 2)


def cfg():
    c = copy.deepcopy(config.load())
    c.update(_tuned_times={}, start_date=str(START), buffer_tiktok_channel_id="tt", paused=False)
    return c


def new_posts():
    first = (dt.date.fromisoformat(str(cfg()["variety"]["from"])) - START).days + 1
    return [p for p in posts.calendar_posts() if p["day"] >= first]


def test_calendar_has_no_holidays_and_no_repeated_subject():
    gap, seen = cfg()["variety"]["min_gap_days"], {}
    assert new_posts()
    for p in sorted(new_posts(), key=lambda p: p["day"]):
        assert p.get("subject"), p["id"]
        assert not variety.holiday_word(p), (p["id"], variety.holiday_word(p))
        last = seen.get(p["subject"])
        assert last is None or p["day"] - last >= gap, (p["id"], p["subject"])
        seen[p["subject"]] = p["day"]


def test_new_posts_verify_on_their_dates():
    c = cfg()
    for p in new_posts():
        r = verify.check(p, c, START + dt.timedelta(days=p["day"] - 1))
        assert r.ok, (p["id"], r.errors)


def test_holiday_words():
    for bad in ("Leftover turkey keeps four days", "How long does eggnog last?", "Christmas breakfast for $34"):
        assert variety.holiday_word({"topic": bad}), bad
    for good in ("Deli turkey for lunch", "72 corn tortillas", "Ham or bacon?"):
        assert not variety.holiday_word({"topic": good}), good


def test_every_bold_photo_exists():
    def names(x):
        if isinstance(x, dict):
            yield from (x[k] for k in ("photo",) if isinstance(x.get(k), str))
            yield from x.get("photos") or []
            for v in x.values():
                yield from names(v)
        elif isinstance(x, list):
            for v in x:
                yield from names(v)
    for p in new_posts() + clips.load_all():
        if p.get("style") == "bold":
            for n in names(p.get("beats") or p.get("slides")):
                assert (bold.GRID / f"{n}.png").exists(), (p["id"], n)


def test_clip_subject_waits_out_the_gap(tmp_path):
    c, led = cfg(), Ledger(False, base=tmp_path)
    cl = next(x for x in clips.load_all() if x["id"] == "y04-honor-store")
    day = dt.date(2027, 3, 1)  # no calendar post nearby
    assert variety.problem(c, led, cl, day) is None
    led.put("2027-02-20:V1", state="published", post_id=cl["id"])
    assert "too close" in variety.problem(c, led, cl, day)
    assert variety.problem(c, led, cl, day + dt.timedelta(days=14)) is None
    # a planned calendar post counts too, before it is queued
    tax = next(x for x in clips.load_all() if x["subject"] == "sales-tax")
    assert variety.problem(c, led, tax, dt.date(2027, 1, 8))


def test_two_clips_a_day_without_repeats(tmp_path):
    """The written clips cover Jan 2-10 with no repeated subject."""
    c, led, seen = cfg(), Ledger(False, base=tmp_path), []
    for i in range(9):
        d, used = SAT + dt.timedelta(days=i), set()
        for slot in clips.slots_for(c, d):
            p = clips.pick(c, led, d, slot, used)
            assert p is not None, (d, slot)
            assert p["subject"] not in seen, (d, p["subject"])
            used.add(p["id"])
            seen.append(p["subject"])
            led.put(f"{d}:{slot}", state="scheduled", post_id=p["id"])
    assert len(seen) == 18


def test_prune_removes_retired_and_switched_off(tmp_path):
    c, led, fb = cfg(), Ledger(False, base=tmp_path), FakeBuffer()
    now = dt.datetime(2027, 1, 1, 20, tzinfo=dt.timezone.utc)

    def queue(key, pid, due, tiktok=False):
        e = dict(state="scheduled", post_id=pid, due_at_utc=due,
                 buffer_id=fb.create("ig", pid, due, [], {})["id"])
        if tiktok:
            e["tiktok_id"] = fb.create("tt", pid, due, [], {})["id"]
        led.put(key, **e)
    due = "2027-01-03T21:00:00.000Z"
    queue("2027-01-03:V2", "x29-turkey-thaw-math", due, tiktok=True)   # clip retired
    queue("2027-01-03:G", "gr08-folate-vitamin-a", due, tiktok=True)   # slot off
    queue("2027-01-03:C", "c32-salads-dont-freeze", due)               # slot off
    queue("2027-01-03:V1", "y04-honor-store", due, tiktok=True)        # current clip stays
    queue("2027-01-03:A", "v29-countdown-cheapest-protein", due)       # calendar has a new A: revoice swaps it
    queue("2027-01-01:V2", "x25-eggs-down-2026", "2027-01-01T21:00:00.000Z")  # due within 90 minutes: left alone
    assert pipeline.prune(c, led, fb, now) == ["2027-01-03"]
    state = {k: e["state"] for k, e in led.entries.items()}
    assert state == {"2027-01-03:V2": "cancelled", "2027-01-03:G": "cancelled", "2027-01-03:C": "cancelled",
                     "2027-01-03:V1": "scheduled", "2027-01-03:A": "scheduled", "2027-01-01:V2": "scheduled"}
    assert len(fb.queue) == 4
    assert pipeline.prune(c, led, fb, now) == []


def test_prune_keeps_a_post_that_already_went_out(tmp_path):
    c, led, fb = cfg(), Ledger(False, base=tmp_path), FakeBuffer()
    due = "2027-01-03T21:00:00.000Z"
    ig = fb.create("ig", "x", due, [], {})["id"]
    fb.mark_sent(ig)
    led.put("2027-01-03:V2", state="scheduled", post_id="x29-turkey-thaw-math", due_at_utc=due, buffer_id=ig)
    assert pipeline.prune(c, led, fb, dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)) == []
    assert ig in fb.queue and led.get("2027-01-03:V2")["state"] == "scheduled"
