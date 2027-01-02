"""Ask Austin, slot Q: a question carousel twice a week (John, Jan 2 2027: "This should be posted often").

ask.main_day runs John's post (same question and free-guide message); ask.other_day runs a narrower question in the
same look. Each run takes the next entry of its list in content/ask.yaml, so a color, second card and caption come back
only after the whole list has run. These posts carry no `subject`, so the rg/variety.py repeat rule leaves them alone.
"""
from __future__ import annotations

import datetime as dt

import yaml

from .config import ROOT

ASK = ROOT / "content" / "ask.yaml"
SLOT = "Q"
EPOCH = dt.date(2027, 1, 4)  # a Monday: week 0 of both lists
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
SITE = "https://realgroceries.github.io/real-groceries/"


def runs_on(cfg, date: dt.date) -> bool:
    a = cfg.get("ask") or {}
    return bool(a.get("enabled")) and date >= EPOCH and WEEKDAYS[date.weekday()] in (a.get("main_day"), a.get("other_day"))


def build(cfg, date: dt.date, data: dict | None = None) -> dict | None:
    """The Ask Austin post for a date, or None when it isn't an Ask Austin day. Same date, same post."""
    if not runs_on(cfg, date):
        return None
    data = data or yaml.safe_load(ASK.read_text())
    pool = data["main"] if WEEKDAYS[date.weekday()] == cfg["ask"]["main_day"] else data["others"]
    a = pool[((date - EPOCH).days // 7) % len(pool)]
    q = a.get("question") or data["question"]
    bg = a["bg"]
    return {
        "id": f"ask-{a['name']}-{date}", "format": "carousel", "series": "ask_austin", "series_label": "ASK AUSTIN",
        "topic": "Austin local food", "slideshow": False,
        "hooks": [{"style": "question", "say": q, "screen": q}] * 3, "chosen_hook": 0,
        "slides": [
            {"type": "cover", "title": q, "sub": data["sub"], "bg": bg, **({"photo": a["photo"]} if a.get("photo") else {})},
            {"type": "list", "title": a["title"], "items": [{"text": t} for t in a["items"]]},
            {"type": "cta", "title": "Tell us in the comments", "bg": bg,
             "body": "Your answers shape our free guide to Austin farms, stands and markets."},
        ],
        "caption": a["caption"], "cta": "", "cta_keyword": a.get("keyword", "MAP"),
        "claims": [{"id": "guide", "type": "general", "text": "our Austin guide is free",
                    "sources": [{"url": SITE, "checked": "2027-01-02", "kind": "own_site",
                                 "evidence": "site/index.html: free, no signup"}]}],
        "verification_gaps": [], "requires_footage_approval": False,
        "hashtags": ["#austin", "#atx", "#austinfood", "#shoplocal"],
    }
