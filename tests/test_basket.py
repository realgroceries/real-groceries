"""Weekly Austin grocery basket (rg/basket.py, slot K in rg/pipeline.py, site/basket/).
Run: python -m pytest tests/test_basket.py"""
import copy
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rg import basket, config, pipeline, posts  # noqa: E402

TUE = dt.date(2026, 12, 15)
CFG = {"basket": {"enabled": True, "weekday": "tue", "max_age_days": 4, "min_stores": 3, "min_items": 10}}


def real():
    return basket.load()


def fake_week(data, week, checked, bump=0.0, drop=()):
    """Every store prices every item; Costco in bulk sizes. Prices are test numbers, not real ones."""
    stores = {}
    for k, st in enumerate(data["stores"]):
        prices = {}
        for j, it in enumerate(data["items"]):
            if (st["id"], it["id"]) in drop:
                prices[it["id"]] = {"price": None, "missing": "not sold online"}
                continue
            mult = 3 if st["id"] == "costco" else 1
            prices[it["id"]] = {"price": round((1.0 + j * 0.5 + k * 0.1 + bump) * mult, 2), "size": it["qty"] * mult,
                                "unit": it["unit"], "product": f"{st['name']} {it['short']}",
                                "url": f"https://www.{st['site']}/p/{it['id']}"}
        stores[st["id"]] = {"checked": checked, "prices": prices}
    return {"week": week, "stores": stores}


def test_real_file_is_valid():
    data = real()
    assert len(data["items"]) == 15 and {s["id"] for s in data["stores"]} == {"heb", "walmart", "costco", "cm"}
    assert basket.validate(data) == []
    for w in data["weeks"]:
        for st in w["stores"].values():
            for p in st["prices"].values():
                assert p.get("price") is None or "reddit" not in p["url"]


def test_unit_scaling():
    it = {"id": "potatoes", "qty": 5, "unit": "lb"}
    assert basket.item_cost(it, {"price": 6.0, "size": 10, "unit": "lb"}) == 3.0     # Costco 10 lb bag
    assert basket.item_cost({"id": "milk", "qty": 1, "unit": "gal"}, {"price": 5.0, "size": 2, "unit": "gal"}) == 2.5
    assert basket.item_cost({"id": "b", "qty": 20, "unit": "oz"}, {"price": 2.0, "size": 1.25, "unit": "lb"}) == 2.0
    assert basket.item_cost(it, {"price": None, "missing": "x"}) is None


def test_totals_change_and_post():
    data = real()
    data["weeks"] = [fake_week(data, "2026-12-07", "2026-12-06"),
                     fake_week(data, "2026-12-14", "2026-12-13", bump=0.1, drop={("costco", "bread")})]
    assert basket.validate(data) == []
    cur, prev = basket.week_for(data, TUE, 4)
    assert cur["week"] == "2026-12-14" and prev["week"] == "2026-12-07"
    tot = basket.totals(data, cur)
    assert all(t["same_n"] == 14 for t in tot.values())   # bread missing at Costco: compare 14 items
    assert tot["heb"]["own_n"] == 15 and tot["costco"]["own_n"] == 14
    ch = basket.change(data, cur, prev)
    assert ch["heb"]["delta"] == 1.5 and ch["costco"]["n"] == 14
    p = basket.build(CFG, TUE, data)
    assert p and p["id"] == "basket-2026-12-14" and p["format"] == "carousel"
    assert 2 <= len(p["slides"]) <= 10 and p["slides"][-1]["type"] == "cta"
    assert p["slides"][1]["type"] == "basket" and p["slides"][1]["rows"][0]["best"]
    assert any(s["type"] == "cart" and s.get("totals") for s in p["slides"])
    assert len(p["hooks"]) == 3 and p["chosen_hook"] == 0 and "+$" in p["hooks"][0]["screen"]
    assert all(c["type"] == "price" and c["sources"][0]["checked"] for c in p["claims"])
    assert p["cta_keyword"] == "BASKET" and "n/a" in json.dumps(p["slides"])
    from rg import verify
    assert verify.check(p, config.load(), TUE).ok


def test_no_post_when_stale_wrong_day_or_thin():
    data = real()
    data["weeks"] = [fake_week(data, "2026-12-07", "2026-12-06")]
    assert basket.build(CFG, TUE, data) is None                          # 9 days old
    assert basket.build(CFG, TUE - dt.timedelta(days=1), data) is None   # Monday
    p = basket.build(CFG, dt.date(2026, 12, 8), data)
    assert p and p["chosen_hook"] == 0 and "Same 15" in p["hooks"][0]["screen"]   # first week: no change line
    assert not any(s["type"] == "list" for s in p["slides"])
    thin = copy.deepcopy(data)
    for sid in ("walmart", "costco"):
        del thin["weeks"][0]["stores"][sid]
    assert basket.build(CFG, dt.date(2026, 12, 8), thin) is None        # only 2 stores


def test_validate_and_warnings():
    data = real()
    w = fake_week(data, "2026-12-14", "2026-12-13")
    w["stores"]["heb"]["prices"]["eggs"]["url"] = "http://x"
    w["stores"]["walmart"]["prices"]["milk"] = {"price": None}
    w["stores"]["cm"]["checked"] = "2026-11-01"
    data["weeks"] = [w]
    errs = "\n".join(basket.validate(data))
    assert "heb eggs: url" in errs and "walmart milk: no price" in errs and "cm: checked" in errs
    data = real()
    a, b = fake_week(data, "2026-12-07", "2026-12-06"), fake_week(data, "2026-12-14", "2026-12-13")
    b["stores"]["heb"]["prices"]["eggs"]["price"] = 9.0
    b["stores"]["cm"]["prices"]["milk"]["product"] = "Other milk"
    data["weeks"] = [a, b]
    warn = "\n".join(basket.warnings(data))
    assert "heb eggs" in warn and "re-check" in warn and "cm milk: product changed" in warn


def test_pipeline_slot_and_render(tmp_path, monkeypatch):
    cfg = config.load()
    assert "K" in pipeline.slots_for(cfg, TUE) and "K" not in pipeline.slots_for(cfg, TUE + dt.timedelta(days=1))
    assert pipeline.slot_time(cfg, TUE, "K") == "11:00"
    data = real()
    data["weeks"] = [fake_week(data, "2026-12-07", "2026-12-06"),
                     fake_week(data, "2026-12-14", "2026-12-13", bump=-0.05)]
    p = basket.build(cfg, TUE, data)
    assert pipeline.keyword_line(cfg, p).startswith("Comment BASKET to receive our free Austin grocery basket tracker")
    from rg import render
    p = dict(p, chosen_hook=0)
    out = render.render_carousel(p, tmp_path)
    assert len(out["images"]) == len(p["slides"])
    assert posts.content_hash(p)


def test_page_reads_same_file():
    html = (ROOT / "site" / "basket" / "index.html").read_text()
    assert "basket.json" in html and "data-tap" in html
    assert (ROOT / "site" / "index.html").read_text().count("basket/") >= 1
