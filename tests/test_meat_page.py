"""Checks the local meat guide data (site/meat/meat.js) and the MEAT comment keyword."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MEAT = ROOT / "site" / "meat" / "meat.js"
BANNED_SOURCES = ("localcutguide", "reddit")  # leads only, never data


def load():
    if not shutil.which("node"):
        pytest.skip("node not installed")
    js = ("const window={};" + MEAT.read_text() +
          "process.stdout.write(JSON.stringify({c:window.RG_MEAT_CHECKED,k:window.RG_MEAT_CUTS,"
          "b:window.RG_MEAT_BASELINE,m:window.RG_MEAT}))")
    return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)


def ok_src(u):
    return u.startswith("https://") and not any(b in u for b in BANNED_SOURCES)


def test_every_seller_is_sourced_and_dated():
    data = load()
    assert data["c"] and data["m"]
    cuts = set(data["k"])
    ids = set()
    for s in data["m"]:
        assert s["id"] not in ids, s["id"]
        ids.add(s["id"])
        assert s["name"] and s["buy"] and s["how"] and s["raised"], s["id"]
        assert set(s["how"]) <= {"walk", "market", "preorder", "delivery"}, s["id"]
        assert ok_src(s["src"]), s["id"]
        assert re.fullmatch(r"2026-\d{2}-\d{2}", s["checked"]), s["id"]
        assert s["status"] in {"verified", "ask"}, s["id"]
        if s["status"] == "ask":
            assert s["items"] == [], s["id"]
            continue
        assert s["items"], s["id"]
        for i in s["items"]:
            assert i["cut"] in cuts and i["label"] and i["price"] > 0, (s["id"], i)
            assert ok_src(i.get("src", s["src"])), (s["id"], i)
            if "lb" in i:
                assert i["lb"] > 0 and "lbLo" not in i, (s["id"], i)
            else:
                assert 0 < i["lbLo"] < i["lbHi"], (s["id"], i)
            per = i["price"] / (i.get("lb") or (i["lbLo"] + i["lbHi"]) / 2)
            assert 3 < per < 80, (s["id"], i, per)  # catches a pack price typed as per lb, or a slipped digit


def test_baseline_is_heb_and_covers_the_main_cuts():
    b = load()["b"]
    assert "heb" in b["store"].lower().replace("-", "")
    assert re.fullmatch(r"2026-\d{2}-\d{2}", b["checked"])
    for i in b["items"]:
        assert i["perLb"] > 0 and i["src"].startswith(("https://www.heb.com/", "https://heb.com/")), i
    assert {"beef_ground", "chicken_whole", "chicken_breast", "pork_chop", "pork_ground"} <= {i["cut"] for i in b["items"]}


def test_meat_keyword_dms_the_page():
    from rg.comments import keyword_of, keywords
    from rg.config import load as load_cfg
    from rg.pipeline import keyword_line

    cfg = load_cfg()
    kws = keywords(cfg.get("comments") or {})
    assert "/meat/" in kws["MEAT"]["dm"]
    assert keyword_of("meat please!", kws) == "MEAT"
    assert keyword_line(cfg, {"cta_keyword": "MEAT"}).startswith("Comment MEAT to receive our free Austin local meat guide.")


def test_pages_link_to_meat():
    assert 'href="meat/"' in (ROOT / "site" / "index.html").read_text()
    for page in ("map", "eggs"):
        assert 'href="../meat/"' in (ROOT / "site" / page / "index.html").read_text()
