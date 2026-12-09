"""Auto-tagging of farms and markets a post names (rg/tags.py)."""
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rg import pipeline, posts, tags, weekend  # noqa: E402

H = tags.load()


def test_every_handle_has_own_site_source():
    raw = yaml.safe_load(tags.HANDLES.read_text())
    assert set(raw) == set(H), "an entry is missing ig, names, source or checked"
    for k, v in H.items():
        assert v["source"].startswith("https://"), k
        assert "instagram.com" not in v["source"] and "google." not in v["source"], k
        assert "@" not in v["ig"], k


def test_market_handles_match_weekend_file():
    weekend_igs = {v["ig"] for v in weekend.load_handles().values()}
    ours = {v["ig"] for v in H.values()}
    assert weekend_igs <= ours, f"weekend handles missing here: {weekend_igs - ours}"
    spot_ids = {s["id"] for s in weekend.load_spots()[1]}
    assert set(weekend.load_handles()) <= spot_ids, "weekend handles.yaml has an id that isn't on the map"


def test_names_match_whole_words_case_sensitive():
    assert tags.handles_in("Shirttail Creek Farm eggs at the Mueller market", H) == ["shirttailcreekfarm", "texasfarmersmarket"]
    assert tags.handles_in("sources: richardsonfarms.com", H) == ["richardson_farms"]
    assert tags.handles_in("#austinfarmersmarket and every austin farmers market", H) == []
    assert tags.handles_in("a coyote creek nearby", H) == []
    assert tags.handles_in("@shirttailcreekfarm already", H) == []


def test_find_dedupes_skips_weekend_and_caps():
    post = {"caption": "Richardson Farms vs Shirttail", "slides": [{"title": "Richardson Farms"}],
            "claims": [{"text": "x", "sources": [{"url": "https://coyotecreekfarm.com", "evidence": "Coyote Creek $7.50"}]}]}
    assert tags.find(post, H) == ["richardson_farms", "shirttailcreekfarm", "feedmillatcoyotecreek"]
    assert tags.find(dict(post, series="weekend"), H) == []
    many = {"caption": " ".join(n for v in H.values() for n in v["names"][:1])}
    assert len(tags.find(many, H)) == tags.MAX_MENTIONS


def test_caption_line_and_slide_tags():
    post = {"caption": "Farm eggs near Austin.", "format": "carousel", "auto_mentions": ["richardson_farms"],
            "slides": [{"title": "Cover"}, {"title": "Richardson Farms", "body": "$8 a dozen"}]}
    cap = pipeline.caption_text(post)
    assert "Featuring @richardson_farms" in cap
    assert cap.index("Farm eggs") < cap.index("Featuring")
    st = tags.slide_tags(post, H)
    assert st[0] == [] and [t["handle"] for t in st[1]] == ["richardson_farms"]
    assert all(0 < t["x"] < 1 and 0 < t["y"] < 1 for t in st[1])


def test_real_farm_posts_get_tagged():
    p = posts.find("d08a-farm-eggs-cheaper")
    got = tags.find(p, H)
    assert "richardson_farms" in got and "shirttailcreekfarm" in got
