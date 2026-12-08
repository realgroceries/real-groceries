"""Checks the local egg guide data (site/eggs/eggs.js) and the EGGS comment keyword."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
EGGS = ROOT / "site" / "eggs" / "eggs.js"
BANNED_SOURCES = ("localcutguide", "reddit")  # leads only, never data


def load():
    if not shutil.which("node"):
        pytest.skip("node not installed")
    js = ("const window={};" + EGGS.read_text() +
          "process.stdout.write(JSON.stringify({c:window.RG_EGGS_CHECKED,b:window.RG_EGGS_BASELINE,e:window.RG_EGGS}))")
    return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)


def test_every_seller_is_sourced_and_dated():
    data = load()
    assert data["c"] and data["e"]
    ids = set()
    for e in data["e"]:
        assert e["id"] not in ids, e["id"]
        ids.add(e["id"])
        assert e["name"] and e["buy"] and e["how"], e["id"]
        assert set(e["how"]) <= {"walk", "market", "preorder", "delivery"}, e["id"]
        assert e["src"].startswith("https://") and not any(b in e["src"] for b in BANNED_SOURCES), e["id"]
        assert re.fullmatch(r"2026-\d{2}-\d{2}", e["checked"]), e["id"]
        assert e["status"] in {"verified", "reported", "ask"}, e["id"]
        if e["status"] == "verified":
            assert e["price"] and e["price"] > 0, e["id"]
        else:
            assert e["price"] is None, e["id"]
        if e["status"] == "reported":
            assert e.get("reported"), e["id"]
    assert all(i["price"] > 0 and i["count"] for i in data["b"]["items"])


def test_eggs_keyword_dms_the_page():
    from rg.comments import keyword_of, keywords
    from rg.config import load as load_cfg
    from rg.pipeline import keyword_line

    cfg = load_cfg()
    kws = keywords(cfg.get("comments") or {})
    assert "/eggs/" in kws["EGGS"]["dm"]
    assert keyword_of("eggs please!", kws) == "EGGS"
    assert keyword_line(cfg, {"cta_keyword": "EGGS"}).startswith("Comment EGGS to receive our free Austin local egg guide.")


def test_pages_link_to_eggs():
    assert 'href="eggs/"' in (ROOT / "site" / "index.html").read_text()
    assert 'href="../eggs/"' in (ROOT / "site" / "map" / "index.html").read_text()
