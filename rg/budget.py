"""Monthly budget guard. Paid calls must ask permission() first; free engines
cost 0 and always pass. Spend is recorded in data/budget.json per month."""
from __future__ import annotations

import datetime as dt
import json

from .config import DATA

PATH = DATA / "budget.json"


class OverBudget(Exception):
    pass


def _load():
    return json.loads(PATH.read_text()) if PATH.exists() else {}


def month_key(today=None):
    return (today or dt.date.today()).strftime("%Y-%m")


def spent(cfg, today=None) -> float:
    m = _load().get(month_key(today), {})
    fixed = sum(cfg["budget"]["fixed_monthly_usd"].values())
    return round(fixed + sum(m.get("variable", {}).values()), 2)


def permission(cfg, item: str, live: bool, today=None) -> float:
    cost = float(cfg["budget"]["unit_costs_usd"].get(item, 0))
    cap = float(cfg["budget"]["monthly_cap_usd"])
    if spent(cfg, today) + cost > cap:
        raise OverBudget(f"{item} would push spend past the ${cap:.0f} cap")
    if live and cost:
        data = _load()
        m = data.setdefault(month_key(today), {}).setdefault("variable", {})
        m[item] = round(m.get(item, 0) + cost, 4)
        PATH.write_text(json.dumps(data, indent=1))
    return cost
