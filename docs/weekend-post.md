# Friday "Open this weekend" post (slot W)

Every Friday the daily run adds slot **W**: an Instagram carousel at 9 AM CT, copied to TikTok as a photo
post at 10 AM CT (John wants it out Friday morning). It lists the farmers markets, farm stands and farm pickups open that Saturday and Sunday,
with hours, split into "In Austin" (within 12 miles of downtown) and "Worth the drive". The last slide and the
caption point to the free market-day map (Comment MAP, or the bio link).

- Code: `rg/weekend.py` (builds the post from `site/map/spots.js`), `render.slide_spots`, slot W in `rg/pipeline.py`.
- Settings: `weekend:` in `config.yaml` (on/off, freshness, minimum spots), times in `slots_by_weekday.fri.W`
  and `tiktok_times_by_weekday.fri.W`.
- Freshness: a spot is only listed if its `checked` date is within 14 days of the Sunday (7 days on weekends that
  touch Dec 24 to Jan 1). Fewer than 4 fresh spots: no post that Friday, and an alert 2 days out.
- If the map data changes after the post is queued (a closure, new hours), the next daily run rebuilds it and
  swaps it in Buffer (`pipeline._weekend_changed`, via `revoice`).
- Instagram handles: `content/weekend/handles.yaml`. Only handles linked from the market's or farm's own website.
  They appear as @mentions in the Instagram caption and as user tags on the slide that lists the spot. If Buffer or
  Instagram refuses the tags, the post goes out untagged (ledger event `user_tags_dropped`). TikTok gets names only.
- Tests: `python -m pytest tests/test_weekend.py`.
- Map re-check: a weekly scheduled task (Wednesdays) re-checks hours in `site/map/spots.js` and the handles file.
