# Weekly Austin grocery basket

The same 15 groceries priced every week at four Austin stores (Costco was dropped Dec 8, 2026: costco.com doesn't list fresh staples; John chose Whole Foods instead), charted at
https://realgroceries.github.io/real-groceries/basket/ and posted every Tuesday.

| Store | Site | Store selected on the site |
|---|---|---|
| H-E-B | heb.com | South Congress (SoCo) |
| Walmart | walmart.com | Austin E Ben White Supercenter |
| Whole Foods | wholefoodsmarket.com | East Austin, 901 E 5th St (pickup price). Prime-only deals don't count. |
| Central Market | centralmarket.com | Austin North Lamar |

## The basket

Eggs (12), whole milk (1 gal), butter (1 lb), white bread (20 oz), bananas (1 lb), chicken breast (1 lb),
80/20 ground beef (1 lb), white rice (2 lb), dry pinto beans (1 lb), russet potatoes (5 lb), yellow onions (1 lb),
shredded cheddar (8 oz), peanut butter (16 oz), flour tortillas (10 ct), ground coffee (12 oz).
Specs per item: `items[].spec` in `site/basket/basket.json`.

## Rules

- Cheapest **store brand** (or plain commodity) that matches the spec. Keep the **same product every week**.
  Switch only when it's gone, and the check flags the switch.
- Each price records `price`, `size`, `unit` (ct, oz, lb, floz, gal), `product` (name as the site shows it),
  `url` (the product page) and, per store, `checked` (the date read). Use the regular price shown to everyone;
  a sale price shown to everyone counts (add `note: "sale"`); member-only or coupon prices don't.
- Bigger packs (when a store doesn't sell the basket size): record the real pack size. The code scales it to the basket amount by unit price.
- Can't find it or the site won't show a price: `{"price": null, "missing": "why"}`. Never guess a price.
- heb.com shows a "security check" CAPTCHA after many page loads: stop there, never solve it. Finish H-E-B later
  or the next day, or leave the rest `missing`.
- Totals compare stores on the items every store had that week ("same N items"). Week-over-week change per store
  uses items priced at that store in both weeks.

## The weekly run

A scheduled task runs **Sundays 10:23 AM CT** in a fresh thread (needs John's Mac with the Claude desktop app open,
for its built-in browser). It:

1. Adds a week to `site/basket/basket.json` (H-E-B, Walmart, Whole Foods, Central Market): `{"week": "<Monday of this week>", "stores": {...}}`.
   Start from last week's product URLs; read each page with the store picked.
2. Runs `python -m rg basket check` (structure + warnings: 40%+ moves, product switches, missing items) and
   `python -m pytest tests/test_basket.py`. Re-checks any flagged price on the page before pushing.
3. Pushes to main. The Monday 4 AM daily run builds Tuesday's post (slot K: Instagram 11 AM, TikTok noon) and
   deploys the page.

If no store was checked within `basket.max_age_days` (4) of the Tuesday, or fewer than 3 stores have prices,
there's no post that week and the daily run alerts the day before. A correction pushed before Tuesday rebuilds
the queued post.

## Code

- `rg/basket.py`: unit scaling, totals, changes, movers, `validate`, `warnings`, `build` (the post).
- `rg/render.py`: `slide_basket` (store totals + change) and `slide_cart` (4 stores, n/a cells).
- Slot K in `rg/pipeline.py`; settings under `basket:` in `config.yaml`; BASKET comment keyword DMs the page.
- Page: `site/basket/index.html` reads `basket.json` directly.
- Tests: `python -m pytest tests/test_basket.py`.
