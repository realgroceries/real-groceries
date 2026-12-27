# Growth agents

Three agents John approved on Dec 4, 2026. They run as Claude scheduled tasks (on John's Claude plan, so no API bill)
plus GitHub Actions for the parts that need secrets. Total added cost: $0.

| When (Central) | What | Where |
|---|---|---|
| Daily 7 AM | metrics snapshot (Instagram and TikTok) | Actions `metrics-and-review` |
| Sunday 7 AM | weekly review: `reports/what-works.md`, `data/review.json`, posting-time tuning | Actions `metrics-and-review` |
| Sunday 9:47 AM | **trend scout** writes `docs/trends/YYYY-MM-DD.md` and `docs/trends/latest.md` | Claude scheduled task |
| Sunday 10:41 AM | **performance review** moves posts, writes `reports/weekly-summary.md` | Claude scheduled task |
| Sunday, on push | summary goes to John by ntfy push, email and a GitHub issue | Actions `weekly-summary` |
| Sunday 12:54 PM | content run reads the trends file and the summary, writes 2 weeks of posts | Claude scheduled task (build thread) |
| Every 3 h | Instagram comments: fetch, auto-thank plain praise, refresh the drafts issue | Actions `comments` |
| Daily 9:23 AM, 7:23 PM | **comment drafts** for every open question | Claude scheduled task |
| When John ticks a box | the ticked reply posts on Instagram | Actions `comments` |

## What each platform allows (checked Dec 4, 2026)

- **Instagram:** our own professional account can read comments and post replies through the Instagram API with
  Instagram Login (`instagram_business_manage_comments`, standard access for an account you own). Free.
  [Meta docs](https://developers.facebook.com/docs/instagram-platform/comment-moderation)
- **Buffer API:** no comment read or reply calls (it has Community in the app, not in the API).
  [Buffer API reference](https://developers.buffer.com/reference.md)
- **TikTok:** no API reads or replies to comments on a personal account (the Research API is for academic
  researchers). Replies stay drafts John pastes in the app. Buffer's free Community inbox lists TikTok comments too.

## Link CTA and keyword DMs (Dec 7, 2026)

Since Dec 8 the FIRST line of every Instagram and TikTok caption is "Comment MAP to receive our free Austin market-day
map." (posts quoting prices offer GUIDE, "our free Austin grocery guide"). Instagram adds "It's also the link in our
bio."; TikTok doesn't until the TikTok account has a bio link. Other GUIDE/MAP/bio asks in the CTA are dropped.
Config `link_cta`. TikTok has no comment API, so TikTok keyword comments are answered by hand (Buffer's Community
inbox or the TikTok app). No AI-voice caption line on either app. Instagram Reels get Instagram's AI label; TikTok's AI label is off (config tiktok_ai_label, John, Dec 8). A comment of 6 words or fewer that contains MAP,
GUIDE or LINK gets an Instagram private reply (one DM with the map and guide links, allowed within 7 days of the
comment, needs only the comment permission) plus a short public reply. If Instagram refuses the DM, the public
reply carries the link and John gets an alert. Keywords and wording: config `comments.keywords`.

Instagram's API can't edit a published caption, so the comments run leaves one comment with the CTA on each
published post whose caption lacks it (`python -m rg comments cta`, recorded in data/inbox/cta_comments.json).
Pinning that comment is manual in the app.

## Auto-reply policy

Only comments that are plain praise or emoji (6 words or fewer, no question) get an automatic thank-you that asks a
question back. Those replies state no fact. At most 8 per run. Links and promo comments are ignored. Every other
comment gets a draft John approves by ticking a box. Nothing that states a price, place or claim posts without John.

## One-time setup for Instagram comments (about 10 minutes)

1. Go to developers.facebook.com, log in with the Facebook account that manages @realgroceries (or create one),
   and choose **Create app** > use case **Manage messaging and content on Instagram**. App type Business.
2. In the app, open **Instagram > API setup with Instagram login**. Under *Generate access tokens* click **Add
   account**, sign in as @realgroceries and allow comment permissions.
3. Click **Generate token** next to the account and copy the long token it shows (150+ characters, starts with `IG`). The App ID and Instagram app ID at the top of the page are short numbers and won't work. It lasts 60 days; the workflow alerts John when it
   expires and he repeats this step.
4. In GitHub: realgroceries/real-groceries > Settings > Secrets and variables > Actions > **New repository
   secret**, name `IG_ACCESS_TOKEN`, paste the token. Don't paste the token anywhere else.
5. Actions > comments > Run workflow, to test. A first run with no questions does nothing visible.

Without the secret the comments workflow does nothing.

## Prompts

The scheduled tasks hold these prompts. Edit here and in the task together.

### Trend scout (Sundays 9:47 AM CT)

Weekly trend scout for Real Groceries (faceless Instagram + TikTok brand about Austin groceries: what to buy,
cost, where). John approved this on Dec 4, 2026; the goal is to go viral fast at near $0.
1. Clone or pull realgroceries/real-groceries. Read docs/trends/latest.md (last week), reports/what-works.md,
   data/review.json, and the format list in docs/agents.md "Format bank".
2. Research with web search what food, grocery, budget-shopping and label-reading formats are trending on
   Instagram Reels and TikTok this week and why they spread (hook pattern, length, on-screen text, comment or
   share trigger, series mechanics). Prefer sources from the last 30 days: platform creator blogs and trend
   reports, social media trade press, and posts or articles that describe a format. Record each source URL and
   date. Note holiday or seasonal hooks for the next 2 weeks (Texas and Austin events, holidays, price news).
3. Pick 3 to 5 formats or hooks to try in the next 2 weeks. For each: name, why it works (cite), how we'd do it
   with stock photos + motion + our narration (John doesn't film), which existing slide type in rg/render.py fits
   or what new slide type it would need, a sample hook in our voice, and what to measure. Copy formats only,
   never another creator's video, audio, wording or images. No health verdicts or made-up scores. Any price or
   claim in a sample must be marked "to verify" unless you checked it on the source today.
4. Rank them against the Format bank and last week's results; mark any format our own data shows losing.
5. Write docs/trends/YYYY-MM-DD.md (today) and copy it to docs/trends/latest.md. Keep it under 900 words, plain
   direct writing, no em dashes. Update the Format bank in docs/agents.md if a new format earns a place.
6. Commit with the attribution trailer and push to main (pull --rebase first; retry on conflict).
Don't create or change scheduled tasks.

### Performance review (Sundays 10:41 AM CT)

Weekly performance review for Real Groceries. John approved this on Dec 4, 2026.
1. Clone or pull realgroceries/real-groceries. Read reports/what-works.md, data/review.json, data/metrics.csv
   (last 14 days), data/slot_times.json, data/publish_log.csv, data/inbox/comments.json, data/austin_requests.csv
   and docs/trends/latest.md.
2. Rank what worked this week on Instagram and TikTok separately: formats, series, hook styles and posting
   times, using data/review.json scores (1.0 = typical for that platform and format). A winner or loser needs
   2+ posts showing it; one post is a note, not a finding. Say plainly when there isn't enough data.
3. Queue changes in content/build_posts.py for posts not yet published or queued (never touch dates within the
   next 2 days, which the daily run already queued): move up to 3 posts of a winning series or format earlier,
   and push back or swap out up to 3 posts of a losing one (move them later, or set their day past the 14-day
   window so evergreen fills in). Keep every slot filled, keep post ids, and keep verify rules. Don't write new
   posts; the 12:54 PM content run does that and will read your summary. Posting times are tuned by
   rg/review.py (data/slot_times.json); report what it changed, and only override it if it moved a time on one
   post's evidence.
4. Run python content/build_posts.py and python tests/dry_run.py; both must pass, otherwise revert your queue
   changes and say so.
5. Write reports/weekly-summary.md: first line "# Real Groceries week of <Mon date>", then under 200 words:
   followers/reach/views totals if available, top 3 posts with one-line why, what you moved and why, posting time
   changes, the 2 trends to try next (from docs/trends/latest.md), comments and Austin asks count, anything John
   must do. Plain direct sentences, no em dashes.
6. Commit with the attribution trailer and push to main. The push sends the summary to John's phone and email.
Don't create or change scheduled tasks.

### Comment drafts (daily 9:23 AM and 7:23 PM CT)

Comment reply drafts for Real Groceries (Austin groceries: what to buy, cost, where). John approved this on
Dec 4, 2026. Replies post only when John ticks them in the "Reply drafts" GitHub issue.
1. Clone or pull realgroceries/real-groceries. Read data/inbox/comments.json and data/inbox/drafts.json. Find
   comments with state "needs_draft" that have no entry in drafts.json. Also read the comments on the open issue
   labelled reply-drafts (gh api) for TikTok comments John pasted that have no reply from you yet.
2. For each, read the post's manifest (data/manifests/*.json where post_id matches) and its content/posts YAML:
   caption, claims, sources and checked dates.
3. Draft one reply, under 150 characters, warm, plain, no em dashes, in the brand voice (helpful Austin friend,
   not salesy). Facts only from the post's sources or a source you fetched today; give the checked date with any
   price ("$3.12 at H-E-B SoCo on Dec 2"). If the answer needs something you can't verify, say we'll check and
   add note "needs John" instead of guessing. No health or medical advice. Hostile or troll comments: short calm
   reply or skip (state "skip" with a note). Never promise giveaways, DMs or links that don't exist.
4. When a comment asks where to buy something in Austin, append a row to data/austin_requests.csv
   (date,asker_id,item,post_id,note) using the comment's asker hash.
5. Write drafts.json entries: {comment_id: {"reply", "note", "drafted_at", "state": "draft"}}. For pasted
   TikTok comments, reply on the issue with a numbered list of drafts John can copy.
6. If there was nothing to draft, stop without committing. Otherwise commit with the attribution trailer and
   push to main; the push updates the issue and pings John's phone.
Don't create or change scheduled tasks.

## Format bank

Ranked Dec 4, 2026, re-ranked Dec 13, Dec 20 and Dec 27, 2026 by the trend scout (research doc https://claude.ai/artifact/Ay9inMZgQEyeDr12ceQHid). The trend scout re-ranks it.

1. Same cart at 3 Austin stores (receipt reveal; needs store prices checked within 7 days)
2. Price mover, one number (BLS average then vs now, one or two items; was "Then vs now receipt"; eggs versions lead both apps as of Dec 27, 2026)
3. One-item price surprise (one product, 3 to 4 Austin stores; "paying full price" text variant; added Dec 13, 2026)
4. Grocery spend ladder, "which one are you?" (USDA food plan costs by household; added Dec 27, 2026)
5. Countdown, best for last (5 items ranked by price per lb, serving or protein per $; never name #1 in the hook; added Dec 20, 2026)
6. Cost-per-serving tier list (protein)
7. "Skip this, buy that" list (4 to 5 swaps with unit prices at one store; added Dec 27, 2026)
8. Label comparison carousel (store brand vs name brand: price, unit price, ingredients)
9. Plate first, then the tags (added Dec 20, 2026; mixed: f05 held 8.7 s on IG, f07 held 1.5 s)
10. Five-second fridge chart (one dense chart, looped; added Dec 27, 2026)
11. Named weekly series "Austin $10 dinner" (fixed title card, week number; added Dec 20, 2026; untested, needs store prices)
12. Grocery Wrapped stat carousel or 2026 recap Reel (through Jan 2 only)
13. Decode the code (milk plant code, USDA EST number, egg plant number)
14. Myth vs fact carousel (myth hooks 0.93x median IG reach as of Dec 27, 2026; label-myth clips weak on TikTok)
15. "wtf is ..." grocery-confusion explainer (lagging: short watch time)
16. Guess the price (LOSING as of Dec 13, 2026: v05 and v20 both under 3 s watch; keep out of rotation)

Retired: Austin food gift list (December only; bring back next December).
