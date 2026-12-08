"""Checks the market-day map data (site/map/spots.js): every spot has hours, a source and a valid day rule."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

SPOTS = Path(__file__).resolve().parent.parent / "site" / "map" / "spots.js"


def load():
    if not shutil.which("node"):
        pytest.skip("node not installed")
    js = "const window={};" + SPOTS.read_text() + "process.stdout.write(JSON.stringify({c:window.RG_CHECKED,s:window.RG_SPOTS}))"
    return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)


def test_spots_are_complete():
    data = load()
    assert data["c"]
    ids = set()
    for s in data["s"]:
        assert s["id"] not in ids, s["id"]
        ids.add(s["id"])
        assert s["type"] in {"market", "stand", "pickup"}, s["id"]
        assert s["name"] and s["addr"] and s["src"].startswith("https://"), s["id"]
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", s["checked"]), s["id"]
        assert re.fullmatch(r"\d\d:\d\d", s["open"]) and re.fullmatch(r"\d\d:\d\d", s["close"]), s["id"]
        assert s["open"] < s["close"], s["id"]
        assert ("days" in s) != ("nth" in s), s["id"]
        if "days" in s:
            assert s["days"] and all(0 <= d <= 6 for d in s["days"]), s["id"]
        else:
            assert 0 <= s["nth"]["day"] <= 6 and 1 <= s["nth"]["n"] <= 5, s["id"]
        assert 29.5 < s["lat"] < 31.5 and -98.8 < s["lng"] < -96.8, s["id"]


def test_weekend_post_parses_spots():
    """rg/weekend.py reads spots.js with its own JS-to-JSON converter for the Friday post: it must agree with node."""
    from rg.weekend import load_spots

    checked, spots = load_spots(SPOTS)
    data = load()
    assert checked == data["c"]
    assert spots == data["s"]
