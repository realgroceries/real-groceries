# Weekly format rotation (John, Dec 8 2026)

Three formats copied from John's favorite Reels and posts (format only, our own wording, photos and prices),
rendered by `rg/formats.py`. Template posts: the NEW FORMATS section of `content/build_posts.py` (f01-f04).

| Day | Slot | Format | Style | Keyword |
|---|---|---|---|---|
| Tuesday | A (Reel) | Price-tag breakfast/meal: 4 items, a tag on each, plate total | `style="tags"` | GUIDE (prices) |
| Thursday | A (Reel) | Label Reel: '"No hormones added" chicken? That's just CHICKEN' | `style="just"`, `cta_keyword="GUIDE"` | GUIDE |
| Saturday | B (carousel) | Budget / middle / splurge, 3 columns per slide, unit prices | `style="tiers"` | GUIDE |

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
