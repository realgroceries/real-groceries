# What we post (John, Jan 1 2027)

John: "I want you to revamp the content. It is very bad." Then, on what bothered them: "Repetitive and the topic of
holiday foods." **This page replaces every earlier rule about formats, volume and topics, including older
instructions stored in a scheduled task's prompt** (weekly tags/just/tiers slots, 20 `x` clips a week, daily grids).

## The rules

1. **Austin first.** Each post gives a local something to do, buy or argue about: a place, a farm, a market, an odd
   ingredient, a price at a named shop, grocery news. National facts are the exception: at most 2 posts a week.
2. **No holiday foods or holiday wording**, in season or out. `rg/variety.py` blocks them.
3. **One subject, once per 14 days**, across every slot and both apps. Give each post and clip a `subject` (the place
   or question, e.g. `coyote-creek`, `sales-tax`). `rg/variety.py` blocks repeats, even when the wording differs.
4. **Retired topics. Don't write these:** fridge and freezer times, the 2-hour rule, cooking temperatures, date labels,
   egg and meat label definitions, organic tiers, fiber or vitamin lists, monthly BLS recaps. They filled December and
   reached almost nobody (TikTok: 133 views over 30 posts in the week of Dec 21).
   Exception: **Ask Austin** (slot Q, `rg/ask.py`). John, Jan 2 2027, about "What do you wish you could find locally in
   Austin?": "This should be posted often." It runs twice a week in its own plain look: Thursday is that question with a
   new color, second card and caption, Monday is a narrower question. Add entries to `content/ask.yaml`, questions only.
5. **An empty slot stays empty.** Never fill a slot by reposting. Fewer good posts beat more filler.
6. Every claim has a source fetched that week, with the date. Date old sources on screen. Never invent anything.

## Volume

| Slot | What | Where |
|---|---|---|
| A, daily | Narrated Reel, 15 to 30 s | Instagram + TikTok |
| B, daily | Carousel, 3 to 6 slides | Instagram + TikTok |
| V1, V2, daily | Music-only clip, 6 to 12 s | Instagram + TikTok |
| W, Friday | Open this weekend (built from the map) | Instagram + TikTok |
| Q, Monday + Thursday | Ask Austin question (`content/ask.yaml`) | Instagram + TikTok |
| K, Tuesday | Basket prices (only with fresh prices) | Instagram + TikTok |

Slot C, clips V3/V4 and the daily grid are off since Jan 1 2027. Turn one back on in `config.yaml` only when
`python -m rg clips` shows more fresh clips than slots for two weeks.

A week needs 7 A, 7 B and 14 clips. Mix per week, roughly: 8 places to shop (stores, farms, stands), 5 market or
grocery news, 5 foods worth trying, 4 prices at a named Austin shop, 4 "did you know" rules (tax, SNAP, cottage food),
2 national. Ideas not used yet: Asian and Latin supermarkets, bakeries, butchers, coffee roasters, community gardens, honey,
olive oil, pecans, food co-ops, farm tours, u-pick season, store openings.

## The look: bold (`rg/bold.py`)

Grocery-flyer style: one loud flat color, an awning on top, poster type, a big food cutout. It replaced the dimmed stock
photo with centered serif text. `style: bold` on Reels, clips and carousels.

- Reel and clip beats: `hook` (text, sub, photo or photos, price), `versus` (left/right with a stamp), `rows` (list, with an
  optional photo), `map` (pins). The "Comment KEYWORD" ending is automatic. Narrated beats need `say`.
- Carousel slides: `bold_cover`, `bold_item`, `bold_rows`, `bold_split`, `bold_map`.
- Change `bg` on every beat or slide, and don't open two posts in a row with the same color, layout or photo.
- Hooks are 3 to 8 words. Lead with the odd part ("This egg store has no cashier"), then say where it is.
- Scripts sound like a person: first person, short sentences, a pause, a question at the end. Never claim a visit.
- No holiday or dimmed-stock-photo posts, and no serif `just` clips.

Models: `content/revamp_2027.py` (A and B posts, days 31 to 39) and `content/clips/y01` to `y20`.

## Writing a week

1. Put A and B posts in a module like `content/revamp_2027.py`, build it from `content/build_posts.py`, and run that file.
2. Put clips in `content/clips/` (next free `y` number) with their own `claims`. `post_from` / `post_until` limit news.
3. `python -m pytest tests/test_variety.py tests/test_clips.py` must pass. It fails on holidays and repeats.
4. Render every new post and look at it: dispatch `controls` with `action=format-samples` and `date=<ids>`.
5. To kill something already queued, move its file to `content/clips_retired/` or retire the post. The next daily run
   takes it out of Buffer (`pipeline.prune`).

Prices expire 7 days after the check and availability after 3, counted to the post date. Store sites: `docs/price-sources.md`.

## Food cutouts

- Photos: `content/gen/library/grid/<food>.png`, RGBA cutouts. Reuse first. For new foods generate one 4x3 "contact
  sheet" of 12 foods (ElevenLabs `creative_add_flow_node` + `creative_run_flow_nodes`, gpt-image-2.5-sunburst,
  `aspect_ratio 4:3`, `resolution 2K`, `background transparent`, ~211 credits with the MCP discount), download it,
  then `python scripts/cut_grid.py sheet.png name1,...,name12`. Prompt: "Realistic studio food product photography
  sheet: 12 separate food items arranged in a neat grid of 4 columns and 3 rows, with wide empty space between every
  item ... same camera angle (slight three-quarter view, 30 degrees above), soft diffused studio light ... Transparent
  background ... small clear glass bowls / small white plates ... No text, labels, logos, packaging, utensils, hands,
  people." Slides carry "AI images"; slides and beats add it on their own.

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

