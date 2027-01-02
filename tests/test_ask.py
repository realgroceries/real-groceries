"""Ask Austin, slot Q (rg/ask.py). Run: python -m pytest tests/test_ask.py"""
import datetime as dt
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rg import ask, config, ledger, pipeline, render, variety, verify  # noqa: E402
from rg.publisher import FakeBuffer  # noqa: E402

CFG = config.load()
MON, THU = dt.date(2027, 1, 4), dt.date(2027, 1, 7)
DATA = yaml.safe_load(ask.ASK.read_text())


def test_twice_a_week_from_jan_4():
    days = [MON + dt.timedelta(days=i) for i in range(-3, 14)]
    on = [d for d in days if "Q" in pipeline.slots_for(CFG, d)]
    assert on == [MON, THU, MON + dt.timedelta(days=7), THU + dt.timedelta(days=7)]


def test_johns_question_weekly_and_nothing_looks_the_same_twice():
    thu = [ask.build(CFG, THU + dt.timedelta(days=7 * i)) for i in range(4)]
    assert {p["slides"][0]["title"] for p in thu} == {"What do you wish you could find locally in Austin?"}
    for part in (lambda p: p["caption"], lambda p: p["slides"][0]["bg"], lambda p: str(p["slides"][1])):
        assert len({part(p) for p in thu}) == 4
    mon = [ask.build(CFG, MON + dt.timedelta(days=7 * i)) for i in range(8)]
    assert len({p["slides"][0]["title"] for p in mon}) == 8
    run = [p for pair in zip(mon, thu * 2) for p in pair]
    assert all(a["slides"][0]["bg"] != b["slides"][0]["bg"] for a, b in zip(run, run[1:]))


def test_every_entry_passes_the_gates(tmp_path):
    for i in range(8):
        for d in (MON, THU):
            d += dt.timedelta(days=7 * i)
            p = ask.build(CFG, d)
            assert verify.check(p, CFG, d).ok and variety.problem(CFG, ledger.Ledger(False), p, d, idx=({}, [])) is None
            assert p["cta_keyword"] in pipeline.DEFAULT_ASSETS and p["slides"][0]["bg"] in render.ASK_COLORS


def test_queues_on_both_apps_and_requeues_on_edit(tmp_path, monkeypatch):
    from test_weekend import _sandbox
    cfg = _sandbox(tmp_path)
    monkeypatch.setattr(pipeline, "slots_for", lambda c, d=None: ["Q"] if d and ask.runs_on(c, d) else [])
    fb = FakeBuffer()
    pipeline.prepare(cfg, THU, False, "silent", today=THU)
    now = dt.datetime(2027, 1, 2, tzinfo=dt.timezone.utc)
    frozen = type("D", (dt.datetime,), {"now": classmethod(lambda c, tz=None: now if tz else now.replace(tzinfo=None))})
    mod = type(dt)("dt_frozen")
    mod.__dict__.update({k: getattr(dt, k) for k in dir(dt) if not k.startswith("_")}, datetime=frozen)
    monkeypatch.setattr(pipeline, "dt", mod)
    pipeline.schedule(cfg, THU, False, fb)
    e = ledger.Ledger(False).get(f"{THU}:Q")
    assert e["state"] == "scheduled" and e.get("tiktok_id")
    assert fb.queue[e["buffer_id"]]["dueAt"] == "2027-01-07T21:00:00.000Z"
    assert fb.queue[e["buffer_id"]]["text"].startswith("Comment MAP") and len(fb.queue[e["tiktok_id"]]["assets"]) == 3
    assert pipeline.revoice(cfg, False, fb, now=now) == []          # unchanged: stays put
    real = ask.build
    monkeypatch.setattr(ask, "build", lambda c, d, data=None: dict(real(c, d), caption="New words"))
    assert pipeline.revoice(cfg, False, fb, now=now) == [str(THU)]
