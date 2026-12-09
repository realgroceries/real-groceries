# Weekly format rotation (John, Dec 8 2026)

Three formats copied from John's favorite Reels and posts (format only, our own wording, photos and prices),
rendered by `rg/formats.py`. Template posts: the NEW FORMATS section of `content/build_posts.py` (f01-f04).

| Day | Slot | Format | Style | Keyword |
|---|---|---|---|---|
| Tuesday | A (Reel) | Price-tag breakfast/meal: 4 items, a tag on each, plate total | `style="tags"` | GUIDE (prices) |
| Thursday | A (Reel) | Label Reel: '"No hormones added" chicken? That's just CHICKEN' | `style="just"`, `cta_keyword="GUIDE"` | GUIDE |
| Saturday | B (carousel) | Budget / middle / splurge, 3 columns per slide, unit prices | `style="tiers"` | GUIDE |
| Other A days | A (Reel) | Price-surprise bars Reel: one item, 4 Austin stores (r01-r04) | narrated, `visual: bars` | GUIDE |

## What wins (Dec 8 2026 numbers; read this before writing any post)

Ranked by what to make more of. A slot's format above still applies; this decides the topic and hook.

1. **Price surprise.** A real Austin price comparison whose result goes against what people expect: H-E-B beating
   Walmart, the same H-E-B gallon cheaper at Central Market, butter cheaper than spread, protein per dollar.
   Put the surprise in the first line, on screen and in the voice ("Walmart's the cheap one, right? Not on tortillas.").
   Top posts so far: butter vs spread (TikTok 269 views), protein tiers (218, the only shares), shelf-tag unit price
   Reel (IG 84 views, 29 s average watch), same cart at 3 stores (longest TikTok watch). Templates: r01-r04 in
   `content/build_posts.py` (bars Reel, 4 stores, one item). The weekly basket (`site/basket/basket.json`, checked
   Sundays) is the quickest source: look for the item where the usual cheap store lost.
2. **TikTok photo carousels.** On TikTok our photo posts beat our videos. Every slot B carousel now goes to TikTok as
   photos (`music.slideshow: "off"`), and slot C (TikTok only) goes out as a photo carousel built from its Reel
   (`tiktok_c_photos: true`, `posts.reel_as_carousel`). Write C posts as 3-5 short beats with a `kicker` and a
   `screen` line each; those become the cards. No voice credits are spent on slot C.
3. **Save-able reference carousels** (egg labels, plates under $2, swaps) with prices on them.

Demoted or cut:
- **Guess-the-price Reels: cut.** They lose people in 2-3 s (2.6 s average watch). Give the answer first instead.
  v20 is retired; don't write new ones.
- **Plain definition Reels ("wtf is X", "what 'natural' means"): demoted.** 2.2 s average watch. A definition goes in
  a carousel, or in the Thursday "just" Reel where the twist carries it. v03, v04 and d12a moved to the end of the
  calendar (Dec 30 to Jan 1); replace them with price posts when the Sunday run has fresh prices.
- Holiday food-safety facts stay on TikTok slot C, now as photo carousels.

## Carousel look: clean photo (John, Dec 9 2026: default for most carousels)

Modeled on John's favorite food carousels (format only): full-bleed food photo, a few lowercase words in white serif,
one small tag saying where to get it and the price, and a last card "where to get it in austin" listing farms,
markets or stores with checked prices. `style: clean`, slide types `clean_photo` and `where` (rg/formats.py).
Templates: g01 (farm haul) and g02 (taco math) in `content/build_posts.py`, samples in `content/samples/s05-s06`.

- Most slot B carousels use this look. Tiers (Saturday), the Tuesday basket and the Friday weekend post keep theirs.
- Every `where` row needs a price or detail from our guides or a store/farm site checked within 7 days.
- Pick the cut-off keyword that matches the last card: EGGS, MEAT, BASKET, MAP or GUIDE (`cta_keyword`).
- Words stay short and plain. No health promises ("fixes everything", "wtf is brain fog"); food, place and price only.
- Pin photos with `photo_id` when you can browse Pixabay; otherwise preview with `format-samples` and swap bad picks.

Rules
- Store mix: about half H-E-B, the rest Walmart, Costco or Central Market, plus farms and markets. Rotate stores
  week to week and put the store and check date on screen. Sources: `docs/price-sources.md`.
- Prices must be checked within 7 days of the prepare date (the daily run prepares 7 days ahead).
- Pin Pixabay photos with `photo_id`; auto-search picks wrong foods. Fall back to a very specific `photo_query`.
- Do not add a CTA beat: every video ends with "Comment KEYWORD to receive ..." automatically, and the voice
  rotates through the 4-voice pool (`config.yaml voice.elevenlabs_voice_pool`). Without ElevenLabs the Reel
  goes out music-only and the next daily run retries the voice.
- Tiers carousels never become slideshow Reels.
- Preview without voice credits: dispatch `controls` with `action=format-samples` and `date=<post ids>`;
  output lands on the `format-samples` branch.
