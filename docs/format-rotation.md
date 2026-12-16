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

## Generated food photos (Dec 10, 2026)

John: "make it look like real food." Carousels show AI food photos instead of drawn circles or
generic stock. John chose a reusable library: one image per food in `content/gen/library/<food>.jpg`,
reused by any post. Generate only when no library file shows the food (ElevenLabs connector,
`creative_generate_image`, model gpt-image-2.5-sunburst, generations_count 1, ~190 credits each;
budget about 8 new images a week). Prompt rules in `content/gen/library/README.md`: only the foods
on the slide, no packaging, logos, text, people or hands. The cloud environment allows
elevenlabsusercontent.com for the download.

Slide `gen_photo` (rg/formats.py): photo band on top, labelled "AI image"; below it either the
headline (cover, no `items`) or a labelled spread: `title`, red `total`, `items` rows of `name` and
`cost` with optional `kicker` (IF YOU BUY / TRY), `detail` and `hl` (bold the better unit price),
then `source`. Use it for covers and for plate, swap and single-food slides. Prices and claims keep
the usual verification rules; the photo is an illustration, never evidence.

Changing the slides of a queued carousel re-queues it on the next daily run (pipeline
`_slides_changed`), as long as it posts more than 90 minutes later.

### Ingredient photos in bowls and "inside" slides (Dec 14, 2026)

John: "make the ingredients look realistic in the ingredient comparisons." A `bowls` or `inside`
slide with `photos: true` shows each ingredient as an AI photo of it in a white ramekin (top-down)
from `content/gen/library/ingredients/<name>.jpg`. `rg/render.py` `ING_PHOTOS` maps label words to
files (e.g. citric acid, phosphates, starch, casein, carrageenan -> white-powder; dextrose -> sugar;
vinegar -> water; natural flavor, rosin -> amber-flavor). If any ingredient on the slide has no photo,
the whole slide stays drawn, so photo and drawn bowls never mix. Missing a food? Generate one ramekin
(or a 4x2 grid of ramekins in one image, then crop) with the same look, add the file and a map entry.
Set `photos: true` on every new bowls/inside slide (build_posts.py and the post yaml) and say "Bowl
photos are AI images" in the caption. Slides carry an "AI images" tag.

## Sounds on carousels (Dec 10, 2026)

John: "You need to put music on these slideshows", then chose to add sounds himself. Buffer can't attach
music to Instagram or TikTok photo posts, so with `music.sound_by_hand: [instagram, tiktok]` every
carousel (slots B, W, K and photo-mode C) is queued with Buffer's notification publishing: at post time
Buffer's phone app pings John, he opens the post in Instagram or TikTok, picks a sound and posts. Reels
stay automatic. Confirm treats these like reminder Stories: no late alarm, "missed" after 18 hours.
Already-queued carousels are re-queued as notifications on the next daily run. Set `[]` to go back.

Dec 15, 2026: switched to `[]`. Every reminder failed in Buffer with "Whoops! We are having trouble sending
notifications to your mobile device" because no phone had the Buffer app signed in. The daily run now
re-queues carousels in both directions, so flipping the setting fixes the whole queue. To turn sounds back
on, sign in to the Buffer phone app (realgroceriesatx account, notifications allowed) first.

## Clip Reels: extra videos every day (John, Dec 14 2026: "post like 5-10 videos a day")

Short music-only Reels (9-12 s plus the keyword end card) in the `just` look, one fact per beat over a food
photo. No voice, so no ElevenLabs credits, and Reels post automatically (no sound to add by hand).

- Files: `content/clips/<id>.yaml` (ids `x01`...). Code: `rg/clips.py`. Slots `V1`-`V4`, times per weekday in
  `config.yaml clips.times_by_weekday`. `V1` and `V2` post to Instagram and mirror to TikTok at the same time
  (`clips.instagram_slots`); `V3` and `V4` are TikTok only. Result: Instagram 3 Reels + 1 carousel a day,
  TikTok 5 videos + the B and C photo posts. More or fewer clips = add or remove a `V` time; `clips.enabled: false`
  turns them all off.
- Claims come from an already-verified post: `claims_from: [<post id>]` and `claim_ids` (a list, or a map per
  source post). Write only what that evidence says. `avoid_near: [<post ids>]` keeps a clip 3+ days away from a
  calendar post on the same topic (its `claims_from` posts count automatically).
- Each clip: 2 beats (`small` setup line, `big` 1-3 words, `after` one short line, `source`, `secs` ~3-3.6).
  Lead with the surprise. Pin `photo_id` from the vetted list (raw chicken 7168569, pork 6961797, turkey 4734514,
  eggs 379406, toast 6774157, bacon 1110577, ground beef 783564 / 6018373, grocery shelves 949913, strawberries
  3431119, avocado 6999388, apples 8212695) or use `gen: <file>` for a library image from `content/gen/library/`
  (labelled "AI image"). A plain `bg: field` beat works for numbers with no good photo.
- Picking: a clip must pass verification on the post date; non-price clips can run again after
  `clips.repeat_after_days` (21), price clips run once; at most 2 of one series a day. An empty slot just skips
  (no evergreen fallback) and alerts once.
- Supply: 4 clips a day = 28 a week. `python -m rg clips` lists free clips per day for the next 14 days.
  The Sunday content run writes about 20 new clips a week so every day 14 days out has 4 free clips.
- Preview: dispatch `controls` with `action=format-samples` and `date=<clip ids>`.

## Food grid carousels: one a day, slot G (John, Dec 14 2026: "content like this does well ... generate one per day")

Modeled on a @cookingimprovement carousel John liked (format only): a big two-line title on white pills, a small
subtitle, then up to nine labelled studio food photos floating on a soft pastel background, a value under each label.
Slide type `food_grid` (rg/formats.py), post `style: grid`. Posts live in `content/grids/<id>.yaml` (ids `gr01`...)
and `rg/grids.py` picks one per day for slot `G` (Instagram at `grids.times_by_weekday`, TikTok photo copy at
`grids.tiktok_times_by_weekday`). Like every carousel it goes out as a Buffer notification so John adds a sound.

- Each post: 2-3 `food_grid` slides on one theme (TikTok photo posts: max 6). The first slide's title is the hook
  screen. Item: `{photo, label, value, note}`; `value` prints bold red under the label (926 mg, 145°F, 3-5 days),
  `note` small after it (1 cup, opened). `bg`: peach, lavender, mint, butter, sky, blush. 4 items lay out 2x2,
  5 or 8 center the short row.
- Topics need a number per item from one checkable source: USDA/NIH tables (DietaryGuidelines.gov food-source lists,
  NIH ODS fact sheets), FoodSafety.gov charts, university extension guides, Texas A&M produce chart, or Austin store
  prices (claim `type: price`, which runs once and only while the prices are fresh). Grocery or Austin angle first:
  prices per serving, what's grown in Texas this month, what keeps longest. No health promises ("lowers blood
  pressure", "fights migraines"): nutrient amounts and food-safety facts only.
- `post_from` / `post_until` limit seasonal posts. Non-price posts repeat after `grids.repeat_after_days` (60).
- Photos: `content/gen/library/grid/<food>.png`, RGBA cutouts. Reuse first. For new foods generate one 4x3 "contact
  sheet" of 12 foods (ElevenLabs `creative_add_flow_node` + `creative_run_flow_nodes`, gpt-image-2.5-sunburst,
  `aspect_ratio 4:3`, `resolution 2K`, `background transparent`, ~211 credits with the MCP discount), download it,
  then `python scripts/cut_grid.py sheet.png name1,...,name12`. Prompt: "Realistic studio food product photography
  sheet: 12 separate food items arranged in a neat grid of 4 columns and 3 rows, with wide empty space between every
  item ... same camera angle (slight three-quarter view, 30 degrees above), soft diffused studio light ... Transparent
  background ... small clear glass bowls / small white plates ... No text, labels, logos, packaging, utensils, hands,
  people." Slides carry "AI images"; captions say "Food photos are AI images".
- Supply: the Sunday content run should keep 14+ free grid posts ahead (`grids.supply`).
