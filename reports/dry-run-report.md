# Dry-run report (2026-12-04)

30 of 30 checks passed. Narration engine: silent. Buffer was simulated; nothing was published or scheduled.

| Check | Result | Detail |
|---|---|---|
| Day 1 prepares and queues 2 posts | PASS | {'2026-12-08:A': 'scheduled', '2026-12-08:B': 'scheduled'} |
| Manifest saves hook (1 of 3), format, topic, script, caption, CTA, sources, time | PASS | hook='Cage-free doesn't mean outside', due 2026-12-08T18:00:00.000Z |
| Noon Central = 18:00 UTC in December | PASS | 2026-12-08T18:00:00.000Z |
| Reel goes out as Reel with AI label; carousel without | PASS |  |
| Re-run of the same day creates no duplicate | PASS | create calls 2, queue 2 |
| Interrupted run is reconciled, not duplicated | PASS | slot A scheduled, new create calls 1 |
| Transient upload failure retries once and schedules one copy | PASS |  |
| Persistent upload failure marks failed and alerts | PASS |  |
| Missing source swaps to evergreen and alerts | PASS | d05a-organic-eggs -> e05-pack-date-reel: org: no source |
| Footage post held for approval; evergreen fills the slot | PASS | B -> e01-pack-date |
| Approval entry clears the footage hold (claims still need sources) | PASS | practice: no source |
| Price older than 7 days blocks the post | PASS | prices: price evidence is 16 days old (max 7) |
| Pause prepares and queues nothing, alerts once | PASS |  |
| Cancel removes every queued post | PASS | cancelled 11 |
| Publication verified and permalink logged | PASS |  |
| Budget cap blocks paid calls | PASS | paid_tts_reel would push spend past the $5 cap |
| Third post stays off unless enabled | PASS |  |
| Weekly review compares within format at 48 h and needs 2+ wins | PASS |  |
| 3 distinct Austin askers trigger a weekend roundup suggestion | PASS |  |
| ElevenLabs failure falls back to free voice and alerts | PASS | fell back to silent |
| Slideshow Reel renders 1080x1920 with music and no AI-voice label | PASS | 39.2s |
| Narrated Reel mixes a music bed under the voice | PASS | 36.4s |
| Carousels that say 'swipe' stay carousels | PASS |  |
| Voice switch re-renders queued Reels and swaps them in Buffer | PASS | 2026-12-21:A: dry_4a89e654a2 -> dry_beb8c8881a |
| One-take narration uses timestamps and falls back to a supported model | PASS | starts [0.0, 1.13, 2.0], models eleven_v4 then eleven_multilingual_v2 |
| Reels get labelled stock photos; How It Was Raised never does; no key = graphics | PASS | 5 photo beats |
| TikTok mirrors every post (carousels as photos), 5 hashtags max, slot C skips without a written post, cancel removes both | PASS | 2 mirrored, 1 as photos |
| Calendar reshuffle swaps an already-queued post for the new one | PASS | e01-pack-date -> d17b-label-myths |
| Weekday times apply and Stories queue about a day ahead as Instagram stories | PASS | 3 stories, A due 2026-12-30T18:00:00.000Z |
| Dry run left live data untouched | PASS |  |

## Alerts raised during the dry run

- **Swapped to evergreen**: d04a-egg-price-range failed verification for 2026-12-11:A: range: price evidence is 9 days old (max 7)
- **Upload failed**: 2026-12-11:A (e05-pack-date-reel) failed after 3 attempts: simulated upload failure: media URL returned 502
- **Swapped to evergreen**: d05a-organic-eggs failed verification for 2026-12-12:A: org: no source
- **Swapped to evergreen**: d09a-grass-fed failed verification for 2026-12-16:A: open verification gap: Confirm wording against FSIS's 2024 animal-raising claims guideline (only the 2019 version was read)
- **Needs your decision**: d09b-how-raised-outdoor-access is held: footage approval: no approval entry in data/approvals.yaml. An evergreen post will fill 2026-12-16:B. Approve in data/approvals.yaml.
- **Evergreen queue low**: Only 3 verified evergreen posts remain (min 4). Add more in content/evergreen/.
- **Paused**: Pipeline is paused; nothing new prepared for 2026-12-17.
