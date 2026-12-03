"""Pick one of three hooks per post.

Each post file carries three hook options tagged with a style (number, myth,
question, local, warning). The chooser prefers styles that have beaten the
account median on at least two posts of the same format (from
data/hook_scores.json, written by the weekly review). With no history it
rotates styles so early data covers all of them. The choice and its reason are
saved with the post's record.
"""
from __future__ import annotations

import json

from .config import DATA

SCORES = DATA / "hook_scores.json"


def _scores() -> dict:
    if SCORES.exists():
        return json.loads(SCORES.read_text())
    return {}


def choose(post: dict, recent_styles: list[str] | None = None) -> tuple[int, str]:
    hooks = post.get("hooks") or []
    if len(hooks) != 3:
        raise ValueError(f"{post['id']}: needs exactly three hook options, found {len(hooks)}")
    if isinstance(post.get("chosen_hook"), int):
        return post["chosen_hook"], "fixed in post file"
    fmt = post.get("format", "reel")
    scores = _scores().get(fmt, {})
    proven = {s: v for s, v in scores.items() if v.get("wins", 0) >= 2}
    if proven:
        best = max(range(3), key=lambda i: proven.get(hooks[i].get("style"), {}).get("median_ratio", 0))
        style = hooks[best].get("style")
        if style in proven:
            return best, f"style '{style}' beat the {fmt} median {proven[style]['wins']} times"
    recent = recent_styles or []
    for i, h in enumerate(hooks):
        if h.get("style") not in recent[-2:]:
            return i, "rotating styles until there is enough data"
    return 0, "default first option"
