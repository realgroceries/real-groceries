"""Weekly Austin grocery basket: the same 15 groceries priced every week at 4 Austin stores.

Data: site/basket/basket.json (the /basket/ page reads the same file). A weekly price check
(scheduled task, Sundays) adds one entry to "weeks". Tuesdays the pipeline adds slot K: an
Instagram carousel (copied to TikTok as a photo post) with each store's basket total, the change
since last week, the full price table and the biggest movers.

Rules:
- Prices only from each store's own website with that Austin store selected (docs/price-sources.md).
  Every price keeps its product name, URL and the date it was read.
- Each item has a fixed basket size (1 dozen eggs, 1 gal milk, 1 lb chicken...). A store's price is
  scaled by unit price to that size, so Costco's 5 lb bag counts as 1 lb at the same per-lb price.
- Totals that compare stores only use items priced at every store that week ("same N items").
  Week-over-week change per store only uses items priced at that store in both weeks.
- No post unless the newest week was checked within basket.max_age_days of the post date and
  at least basket.min_stores stores have a total.
"""
from __future__ import annotations

import datetime as dt
import json
import math
from pathlib import Path

from .config import ROOT

DATA = ROOT / "site" / "basket" / "basket.json"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")

# Base units: count, ounces (weight) and fluid ounces (volume).
UNITS = {"ct": ("ct", 1.0), "each": ("ct", 1.0), "oz": ("oz", 1.0), "lb": ("oz", 16.0),
         "floz": ("floz", 1.0), "fl oz": ("floz", 1.0), "gal": ("floz", 128.0), "qt": ("floz", 32.0),
         "half gal": ("floz", 64.0)}
SUSPICIOUS_CHANGE = 0.4   # a per-unit price that moves 40%+ in a week gets flagged for a second look


class BasketError(ValueError):
    pass


def load(path: Path = DATA) -> dict:
    return json.loads(path.read_text())


def base(qty: float, unit: str) -> tuple[str, float]:
    if unit not in UNITS:
        raise BasketError(f"unknown unit {unit!r}")
    kind, mult = UNITS[unit]
    return kind, float(qty) * mult


def item_cost(item: dict, p: dict | None) -> float | None:
    """What this store charges for the basket amount of this item, from its unit price."""
    if not p or p.get("price") is None:
        return None
    k1, want = base(item["qty"], item["unit"])
    k2, have = base(p["size"], p["unit"])
    if k1 != k2:
        raise BasketError(f"{item['id']}: {p['unit']} can't be compared with {item['unit']}")
    return math.floor(float(p["price"]) / have * want * 100 + 0.5 + 1e-9) / 100  # half up, as the page does


def money(x: float) -> str:
    return f"${x:,.2f}"


def signed(x: float) -> str:
    if abs(x) < 0.005:
        return "$0.00"
    return ("+" if x > 0 else "-") + money(abs(x))


def short_date(d: dt.date) -> str:
    return f"{MONTHS[d.month - 1]} {d.day}"


def checked_dates(week: dict) -> list[dt.date]:
    return sorted(dt.date.fromisoformat(s["checked"]) for s in week["stores"].values() if s.get("checked"))


def costs(data: dict, week: dict) -> dict:
    """{store: {item: cost or None}} for one week."""
    out = {}
    for st in data["stores"]:
        prices = (week["stores"].get(st["id"]) or {}).get("prices") or {}
        out[st["id"]] = {it["id"]: item_cost(it, prices.get(it["id"])) for it in data["items"]}
    return out


def common_items(data: dict, week: dict, stores: list[str] | None = None) -> list[str]:
    c = costs(data, week)
    stores = stores or [s for s in c if any(v is not None for v in c[s].values())]
    return [it["id"] for it in data["items"] if stores and all(c[s][it["id"]] is not None for s in stores)]


def totals(data: dict, week: dict) -> dict:
    """Per store: total of the items priced everywhere (same basket), plus its own full total."""
    c = costs(data, week)
    active = [s for s in c if any(v is not None for v in c[s].values())]
    common = common_items(data, week, active)
    out = {}
    for s in active:
        mine = [v for v in c[s].values() if v is not None]
        out[s] = {"same": round(sum(c[s][i] for i in common), 2), "same_n": len(common),
                  "own": round(sum(mine), 2), "own_n": len(mine)}
    return out


def change(data: dict, cur: dict, prev: dict) -> dict:
    """Per store: change in what the same items cost, using items priced there in both weeks."""
    a, b = costs(data, cur), costs(data, prev)
    out = {}
    for s in a:
        both = [i for i in a[s] if a[s][i] is not None and (b.get(s) or {}).get(i) is not None]
        if not both:
            continue
        now, then = sum(a[s][i] for i in both), sum(b[s][i] for i in both)
        out[s] = {"delta": round(now - then, 2), "pct": round((now - then) / then * 100, 1) if then else 0.0,
                  "n": len(both)}
    return out


def movers(data: dict, cur: dict, prev: dict, n: int = 4) -> list[dict]:
    """Biggest item price changes (basket amount) across stores, largest first."""
    a, b = costs(data, cur), costs(data, prev)
    names = {s["id"]: s["name"] for s in data["stores"]}
    items = {i["id"]: i for i in data["items"]}
    rows = []
    for s in a:
        for i, v in a[s].items():
            w = (b.get(s) or {}).get(i)
            if v is not None and w is not None and abs(v - w) >= 0.20:
                rows.append({"store": s, "store_name": names[s], "item": i, "label": items[i]["label"],
                             "short": items[i]["short"], "was": w, "now": v, "delta": round(v - w, 2)})
    rows.sort(key=lambda r: -abs(r["delta"]))
    return rows[:n]


def week_for(data: dict, post_date: dt.date, max_age: int) -> tuple[dict | None, dict | None]:
    """The newest week checked within max_age days before post_date, and the week before it."""
    weeks = sorted(data.get("weeks") or [], key=lambda w: w["week"])
    for i in range(len(weeks) - 1, -1, -1):
        ds = checked_dates(weeks[i])
        if not ds:
            continue
        if ds[-1] <= post_date and (post_date - ds[0]).days <= max_age:
            return weeks[i], (weeks[i - 1] if i > 0 else None)
        if ds[-1] <= post_date:
            break
    return None, None


# ---- checks for the weekly price run ------------------------------------------

def validate(data: dict) -> list[str]:
    """Problems that must be fixed before the data is pushed (structure, units, sources)."""
    errs = []
    store_ids = {s["id"] for s in data["stores"]}
    items = {i["id"]: i for i in data["items"]}
    seen = set()
    for w in data.get("weeks") or []:
        try:
            wk = dt.date.fromisoformat(w["week"])
        except (KeyError, ValueError):
            errs.append(f"week {w.get('week')!r}: not a date")
            continue
        if wk.weekday() != 0:
            errs.append(f"week {w['week']}: use the Monday of the week")
        if w["week"] in seen:
            errs.append(f"week {w['week']}: listed twice")
        seen.add(w["week"])
        for sid, st in (w.get("stores") or {}).items():
            where = f"{w['week']} {sid}"
            if sid not in store_ids:
                errs.append(f"{where}: unknown store")
                continue
            try:
                ck = dt.date.fromisoformat(st.get("checked", ""))
                if not wk - dt.timedelta(days=1) <= ck <= wk + dt.timedelta(days=6):
                    errs.append(f"{where}: checked {ck} is outside that week")
            except ValueError:
                errs.append(f"{where}: missing checked date")
            for iid, p in (st.get("prices") or {}).items():
                if iid not in items:
                    errs.append(f"{where} {iid}: unknown item")
                    continue
                if p.get("price") is None:
                    if not p.get("missing"):
                        errs.append(f"{where} {iid}: no price and no `missing` reason")
                    continue
                for k in ("size", "unit", "product", "url"):
                    if not p.get(k):
                        errs.append(f"{where} {iid}: missing {k}")
                if not str(p.get("url", "")).startswith("https://"):
                    errs.append(f"{where} {iid}: url must be the store's https product page")
                try:
                    item_cost(items[iid], p)
                except BasketError as e:
                    errs.append(f"{where}: {e}")
                if not 0 < float(p["price"]) < 200:
                    errs.append(f"{where} {iid}: price {p['price']} looks wrong")
    return errs


def warnings(data: dict) -> list[str]:
    """Things a person should double-check: big moves, product swaps, missing items."""
    weeks = sorted(data.get("weeks") or [], key=lambda w: w["week"])
    if not weeks:
        return []
    out = []
    cur = weeks[-1]
    prev = weeks[-2] if len(weeks) > 1 else None
    items = {i["id"]: i for i in data["items"]}
    for sid, st in cur["stores"].items():
        for iid, p in (st.get("prices") or {}).items():
            if p.get("price") is None:
                out.append(f"{sid} {iid}: missing ({p.get('missing')})")
                continue
            old = (((prev or {}).get("stores") or {}).get(sid) or {}).get("prices", {}).get(iid) if prev else None
            if old and old.get("price") is not None:
                if old.get("product") != p.get("product"):
                    out.append(f"{sid} {iid}: product changed from {old.get('product')!r} to {p.get('product')!r}")
                a, b = item_cost(items[iid], p), item_cost(items[iid], old)
                if b and abs(a - b) / b >= SUSPICIOUS_CHANGE:
                    out.append(f"{sid} {iid}: {money(b)} -> {money(a)}, re-check the page before posting")
        for iid in items:
            if iid not in (st.get("prices") or {}):
                out.append(f"{sid} {iid}: not priced this week")
    return out


# ---- the post ----------------------------------------------------------------

def _store(data, sid):
    return next(s for s in data["stores"] if s["id"] == sid)


def build(cfg: dict, date: dt.date, data: dict | None = None) -> dict | None:
    """The K-slot basket post for this date, or None when it isn't the basket day or data is too old."""
    b = cfg.get("basket") or {}
    if not b.get("enabled") or WEEKDAYS[date.weekday()] != b.get("weekday", "tue"):
        return None
    data = load() if data is None else data
    cur, prev = week_for(data, date, int(b.get("max_age_days", 4)))
    if cur is None:
        return None
    tot = totals(data, cur)
    if len(tot) < int(b.get("min_stores", 3)):
        return None
    order = [s["id"] for s in data["stores"] if s["id"] in tot]
    n_same = next(iter(tot.values()))["same_n"]
    if n_same < int(b.get("min_items", 10)):
        return None
    ds = checked_dates(cur)
    when = short_date(ds[-1]) if ds[0] == ds[-1] else f"{short_date(ds[0])}-{short_date(ds[-1])}"
    chg = change(data, cur, prev) if prev else {}
    mv = movers(data, cur, prev) if prev else []
    cheapest = min(order, key=lambda s: tot[s]["same"])
    priciest = max(order, key=lambda s: tot[s]["same"])
    gap = tot[priciest]["same"] - tot[cheapest]["same"]
    name = {s: _store(data, s)["name"] for s in order}
    label = {s: _store(data, s).get("short") or _store(data, s)["name"] for s in order}
    n_items = len(data["items"])
    same_txt = f"same {n_same} items" if n_same < n_items else f"all {n_items} items"

    # Average change across stores, like for like (only stores priced both weeks).
    avg = round(sum(c["delta"] for c in chg.values()) / len(chg), 2) if chg else None
    first = not chg

    # Slides
    cover_sub = f"{n_items} groceries, {len(order)} Austin stores. Online prices checked {when}."
    slides = [{"type": "cover", "title": "", "sub": cover_sub}]
    rows = []
    for s in sorted(order, key=lambda s: tot[s]["same"]):
        c = chg.get(s)
        rows.append({"store": label[s], "where": _store(data, s)["where"], "total": money(tot[s]["same"]),
                     "change": signed(c["delta"]) if c else "new", "delta": c["delta"] if c else None,
                     "best": s == cheapest})
    src = (f"Online prices with each Austin store selected on its own site, {when}. "
           + ("Bulk packs scaled to the same amount by unit price. " if "costco" in order else "") + "Prices change.")
    slides.append({"type": "basket", "title": "This week's basket" if not first else "Week 1: the basket",
                   "sub": f"{same_txt.capitalize()}, cheapest first" + ("" if first else ". Change vs last week"),
                   "rows": rows, "source": src})
    c = costs(data, cur)
    items = data["items"]
    half = (len(items) + 1) // 2
    for part, (lo, hi) in enumerate(((0, half), (half, len(items)))):
        crow = []
        for it in items[lo:hi]:
            crow.append({"item": it["label"],
                         "prices": [money(c[s][it["id"]]) if c[s][it["id"]] is not None else "n/a" for s in order]})
        spec = {"type": "cart", "title": f"Item by item ({part + 1}/2)", "stores": [label[s] for s in order],
                "rows": crow, "source": src, "show_totals": part == 1}
        if part == 1:
            spec["totals"] = [money(tot[s]["same"]) for s in order]
            spec["totals_label"] = "Total" if n_same == n_items else f"{n_same} items"
        slides.append(spec)
    if mv:
        slides.append({"type": "list", "title": "Biggest moves this week",
                       "items": [{"mark": "x" if m["delta"] > 0 else "check",
                                  "text": f"{m['short']} at {m['store_name']}: {money(m['was'])} to {money(m['now'])}"}
                                 for m in mv],
                       "source": f"Same product and size both weeks. Checked {when}."})
    slides.append({"type": "cta", "title": "Every week, on one chart",
                   "body": f"Our free basket tracker shows all {len(order)} stores week by week. Comment BASKET and "
                           "we'll DM it, or tap the link in our bio."})

    # Hooks
    if first:
        hooks = [
            {"style": "number", "say": f"I priced the same {n_items} groceries at {len(order)} Austin stores",
             "screen": f"Same {n_items} groceries, {len(order)} Austin stores"},
            {"style": "local", "say": f"Cheapest Austin basket this week: {name[cheapest]}",
             "screen": f"Cheapest Austin basket: {name[cheapest]}"},
            {"style": "question", "say": "Which Austin store has the cheapest groceries?",
             "screen": "Which Austin store is cheapest this week?"},
        ]
    else:
        dirn = "more" if avg > 0 else "less"
        hooks = [
            {"style": "number", "say": f"The same Austin groceries cost {money(abs(avg))} {dirn} this week",
             "screen": (f"Austin grocery basket: {signed(avg)} this week" if abs(avg) >= 0.01
                        else "Austin grocery basket: no change this week")},
            {"style": "local", "say": f"Cheapest Austin basket this week: {name[cheapest]}",
             "screen": f"Cheapest Austin basket this week: {name[cheapest]}"},
            {"style": "question", "say": "Did your grocery bill go up this week?",
             "screen": "Did Austin groceries go up this week?"},
        ]

    # Caption
    lines = [f"Austin grocery basket, week of {short_date(dt.date.fromisoformat(cur['week']))}: "
             f"the same {n_items} groceries at {len(order)} stores, online prices checked {when}.", ""]
    for s in sorted(order, key=lambda s: tot[s]["same"]):
        ch = chg.get(s)
        extra = f" ({signed(ch['delta'])} vs last week)" if ch else ""
        lines.append(f"• {name[s]} {_store(data, s)['where']}: {money(tot[s]['same'])}{extra}")
    lines += ["", f"{name[cheapest]} was {money(gap)} cheaper than {name[priciest]} for the {same_txt}."]
    if mv:
        lines += ["", "Biggest moves: " + "; ".join(
            f"{m['short']} at {m['store_name']} {money(m['was'])} to {money(m['now'])}" for m in mv[:3]) + "."]
    lines += ["", "The basket: " + "; ".join(i["label"] for i in items) + ". "
              "Cheapest store brand of each, same product every week. Online prices with each Austin store "
              "selected; sale prices count when everyone gets them. Prices change."]
    caption = "\n".join(lines)
    tt = [f"Austin grocery basket this week: same {n_items} groceries, {len(order)} stores (online prices, {when})."]
    tt += [f"• {name[s]}: {money(tot[s]['same'])}" + (f" ({signed(chg[s]['delta'])})" if s in chg else "")
           for s in sorted(order, key=lambda s: tot[s]["same"])]
    tt += ["", "#austin #atx #groceryprices #austintx #budget"]

    # Claims: one per store, with every product read that week.
    claims = []
    for s in order:
        st = cur["stores"][s]
        prices = st.get("prices") or {}
        urls = [p["url"] for p in prices.values() if p.get("url")]
        ev = "; ".join(f"{p['product']} {money(p['price'])} ({p['size']} {p['unit']})"
                       for p in prices.values() if p.get("price") is not None)
        claims.append({"id": f"basket-{s}", "text": f"{name[s]} basket total {money(tot[s]['same'])}", "type": "price",
                       "sources": [{"url": urls[0] if urls else "https://" + _store(data, s)["site"],
                                    "checked": st["checked"], "kind": "retailer_listing",
                                    "evidence": f"{_store(data, s)['site']}, {_store(data, s)['where']}: {ev}"}]})
    sites = ", ".join(f"{_store(data, s)['site']} ({_store(data, s)['where']})" for s in order)
    return {
        "id": f"basket-{cur['week']}",
        "format": "carousel",
        "series": "basket",
        "series_label": "AUSTIN BASKET",
        "topic": f"Weekly Austin grocery basket, {len(order)} stores",
        "hooks": hooks,
        "chosen_hook": 0 if first or abs(avg) >= 0.25 else 1,  # a real move leads; a flat week leads with the cheapest store
        "slides": slides,
        "caption": caption,
        "cta": "Which item should we add to the basket? Comment BASKET for the week-by-week chart. "
               "It's the link in our bio too.",
        "cta_keyword": "BASKET",
        "first_comment": f"Sources: {sites}, checked {when}. Every product, size and link: "
                         "realgroceries.github.io/real-groceries/basket/",
        "tiktok_text": "\n".join(tt)[:2200],
        "hashtags": ["#austin", "#atx", "#groceryprices", "#austintx", "#heb"],
        "claims": claims,
        "verification_gaps": [],
        "requires_footage_approval": False,
    }
