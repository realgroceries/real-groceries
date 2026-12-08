"""Checks the farm finder data (site/farms/sellers.js) against the map and egg data it reuses."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
BANNED_SOURCES = ("localcutguide", "reddit")  # leads only, never data
ITEMS = {"eggs", "beef", "pork", "chicken", "lamb", "veg", "fruit", "mushrooms", "dairy", "honey", "baked"}
HOW = {"walk", "market", "preorder", "delivery"}


def load():
    if not shutil.which("node"):
        pytest.skip("node not installed")
    js = ("const window={};" + "".join((SITE / p).read_text() for p in ("map/spots.js", "eggs/eggs.js", "farms/sellers.js")) +
          "process.stdout.write(JSON.stringify({f:window.RG_FARMS,c:window.RG_FARMS_CHECKED,m:window.RG_MARKET_ITEMS,"
          "s:window.RG_SPOTS,e:window.RG_EGGS}))")
    return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)


def test_every_seller_is_sourced_dated_and_placed():
    d = load()
    spots = {s["id"]: s for s in d["s"]}
    eggs = {e["id"] for e in d["e"]}
    assert d["c"] and len(d["f"]) >= 30
    ids = set()
    for f in d["f"]:
        assert f["id"] not in ids, f["id"]
        ids.add(f["id"])
        assert f["name"] and f["kind"] and f["sells"] and f["order"], f["id"]
        assert f["items"] and set(f["items"]) <= ITEMS, f["id"]
        assert f["how"] and set(f["how"]) <= HOW, f["id"]
        assert f["src"].startswith("https://") and not any(b in f["src"] for b in BANNED_SOURCES), f["id"]
        assert re.fullmatch(r"2026-\d{2}-\d{2}", f["checked"]), f["id"]
        # Somewhere to go, or a way to get it delivered.
        assert f["at"] or f.get("deliveryDays"), f["id"]
        for a in f["at"]:
            if isinstance(a, str):
                assert a in spots, (f["id"], a)
            else:
                assert a["place"] and a["addr"] and re.fullmatch(r"\d\d:\d\d", a["open"]) and re.fullmatch(r"\d\d:\d\d", a["close"]), f["id"]
                assert a.get("days") or a.get("nth"), f["id"]
                assert all(0 <= x <= 6 for x in a.get("days", [])), f["id"]
        if f.get("eggs"):
            assert f["eggs"] in eggs and "eggs" in f["items"], f["id"]


def test_every_egg_seller_is_in_the_finder():
    d = load()
    linked = {f.get("eggs") for f in d["f"]}
    missing = {e["id"] for e in d["e"]} - linked
    assert not missing, missing


def test_market_items_point_at_real_markets():
    d = load()
    spots = {s["id"]: s for s in d["s"]}
    for mid, m in d["m"].items():
        assert spots[mid]["type"] == "market", mid
        assert set(m["items"]) <= ITEMS and m["src"].startswith("https://"), mid


def test_page_loads_shared_data_and_is_linked():
    html = (SITE / "farms" / "index.html").read_text()
    for src in ("../map/spots.js", "../eggs/eggs.js", "sellers.js", "../tap.js"):
        assert f'src="{src}"' in html
    assert 'href="farms/"' in (SITE / "index.html").read_text()
    assert 'href="../farms/"' in (SITE / "map" / "index.html").read_text()
