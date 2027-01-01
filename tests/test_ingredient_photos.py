"""Queued ingredient comparisons with photos: every ingredient must have a library photo."""
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rg import render  # noqa: E402

CONTENT = Path(__file__).resolve().parent.parent / "content"  # retired posts count too: the slide type stays supported


def _photo_slides():
    for f in sorted([*CONTENT.glob("posts/*.yaml"), *CONTENT.glob("retired/*.yaml")]):
        post = yaml.safe_load(f.read_text())
        for i, sp in enumerate(post.get("slides") or [], 1):
            if sp.get("type") in ("bowls", "inside") and sp.get("photos"):
                yield post, i, sp


def test_every_photo_slide_has_all_photos():
    found = 0
    for post, i, sp in _photo_slides():
        labels = sp["items"] if sp["type"] == "inside" else [x for sd in sp["sides"] for x in sd["items"]]
        missing = [x for x in labels if not render.ing_photo(x)]
        assert not missing, f"{post['id']} slide {i}: no photo for {missing}"
        found += 1
    assert found >= 3


def test_photo_slides_render():
    for post, i, sp in _photo_slides():
        img = render.slide(sp, i, len(post["slides"]), post)
        assert img.size == render.SLIDE_SIZE


def test_cream_is_not_milk():
    assert render.ing_photo("Grade A cream").name == "cream.jpg"
    assert render.ing_photo("Grade A milk").name == "milk.jpg"
    assert render.ing_photo("Micellar casein (milk derivative)").name == "white-powder.jpg"
