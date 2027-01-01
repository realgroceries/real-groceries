"""Daily food grid carousels (rg/grids.py, slot G). Run: python -m pytest tests/test_grids.py"""
import copy
import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rg import config, grids, pipeline, render, verify  # noqa: E402
from rg.formats import grid_photo_path  # noqa: E402
from rg.ledger import Ledger  # noqa: E402

TUE = dt.date(2026, 12, 15)
# Grids are off since Jan 1 2027 and the old ones sit in content/grids_retired; the code stays tested.
grids.GRIDS_DIR = ROOT / "content" / "grids_retired"


def cfg():
    c = copy.deepcopy(config.load())
    c["_tuned_times"] = {}
    c["grids"] = dict(c["grids"], enabled=True, repeat_floor_days=7)
    c["buffer_tiktok_channel_id"] = c.get("buffer_tiktok_channel_id") or "tt"
    return c


def test_every_grid_loads_verifies_and_has_photos():
    c = cfg()
    pool = grids.load_all()
    assert len(pool) >= 6
    ids = [p["id"] for p in pool]
    assert len(ids) == len(set(ids))
    for p in pool:
        assert p["format"] == "carousel" and p["style"] == "grid" and len(p["hooks"]) == 3, p["id"]
        assert 2 <= len(p["slides"]) <= 6, p["id"]  # TikTok photo posts take up to 6 here
        for s in p["slides"]:
            assert s["type"] == "food_grid" and 1 <= len(s["items"]) <= 9, p["id"]
            for it in s["items"]:
                assert grid_photo_path(p, it["photo"]), (p["id"], it["photo"])
        day = dt.date.fromisoformat(str(p["post_from"])) if p.get("post_from") else TUE
        assert verify.check(p, c, day).ok, (p["id"], verify.check(p, c, day).errors)


def test_slot_g_daily_on_both_networks():
    c = cfg()
    for i in range(7):
        d = TUE + dt.timedelta(days=i)
        assert "G" in pipeline.slots_for(c, d)
        assert not pipeline.tiktok_only(c, "G")
        assert pipeline.slot_time(c, d, "G") == grids.time_for(c, d)
    assert pipeline.tiktok_due_utc(c, TUE, "G") != pipeline.due_at_utc(c, TUE, "G")
    c["grids"]["enabled"] = False
    assert "G" not in pipeline.slots_for(c, TUE)


def test_pick_rotates_window_and_repeat(tmp_path):
    c = cfg()
    led = Ledger(False, base=tmp_path)
    seen = []
    for i in range(4):
        d = TUE + dt.timedelta(days=i)
        p = grids.pick(c, led, d)
        assert p is not None and p["id"] not in seen
        seen.append(p["id"])
        led.put(f"{d}:G", state="scheduled", post_id=p["id"])
    # seasonal December post never picked in January
    jan = dt.date(2027, 1, 5)
    led2 = Ledger(False, base=tmp_path / "jan")
    for _ in range(10):
        p = grids.pick(c, led2, jan)
        if p is None:
            break
        assert p["id"] != "gr06-texas-december"
        led2.put(f"{jan}:G", state="scheduled", post_id=p["id"])
        jan += dt.timedelta(days=1)


def test_food_grid_renders(tmp_path):
    p = grids.find("gr04-safe-temps")
    out = render.render_carousel(p, tmp_path)
    assert len(out["images"]) == 2
    from PIL import Image
    assert Image.open(out["images"][0]).size == (1080, 1350)
