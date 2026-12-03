# Real Groceries: setup and go-live

Status on Dec 2, 2026: workflow built, dry run passes 20 of 20 checks, nothing published, no accounts created.

## Do these in order to get the first two posts live

Each step names the screen and the action. Never paste a password or key into chat.

1. **Make a brand email** (2 min). Create a new Gmail address for the brand so the Instagram, Buffer and GitHub
   accounts aren't tied to your personal inbox.
2. **Create the Instagram account** (Instagram app on your phone).
   Profile > your username > *Add account* > *Create new account*. Try username `realgroceries`. If the app says it
   isn't available, try in this order: `realgroceriesatx`, `realgroceries.austin`, `atxrealgroceries`.
   (Public lookups on Dec 2 found no profile for any of the four. Only the signup screen can confirm one is claimable.)
   Set name `Real Groceries | Austin`, bio `Austin grocery prices, local farm finds, and what's worth buying.`,
   and upload `brand/avatar.png` as the profile photo.
3. **Switch to a professional account.** Profile > ☰ menu > *Settings and activity* > *Account type and tools* >
   *Switch to professional account* > pick category *Blogger* (or *Digital creator*) > choose **Creator** > skip the
   Facebook Page step. Buffer needs Creator or Business to publish automatically.
4. **Create a free Buffer account** at buffer.com with the brand email. In Buffer: *Channels* > *Connect a channel* >
   *Instagram* > sign in to Instagram in the window that opens > *Allow*. Then go to developers.buffer.com >
   *Get API Key* > create a personal key and keep the page open for step 6.
5. **Create a GitHub account** with the brand email, then connect it to Claude at https://claude.ai/connect-github.
   Tell me in the thread when that's done. I'll ask you once before I create the repository and push the code.
   The repo should be **public**: free accounts only get free Pages hosting and unlimited Actions minutes on public
   repos, and nothing in it is secret (keys live in encrypted secrets).
6. **Add the secrets and switches** in GitHub: repo > *Settings* > *Secrets and variables* > *Actions*.
   - *Secrets* tab > *New repository secret*: `BUFFER_API_KEY` (paste the key from step 4 here, not in chat).
   - Install the free **ntfy** app on your phone, subscribe to a hard-to-guess topic name (for example
     `rg-` plus 12 random letters), and save that name as secret `RG_NTFY_TOPIC`. That's your text-style alert.
     Email alerts come from GitHub automatically when the pipeline opens an alert issue.
   - Then run *Actions* > *controls* > *Run workflow* > action `buffer-ids`. Copy the two ids it prints into
     *Variables*: `RG_BUFFER_ORG_ID`, `RG_BUFFER_CHANNEL_ID`.
   - *Settings* > *Pages* > Source: **GitHub Actions**. Add variable `RG_MEDIA_BASE_URL` =
     `https://<your-github-name>.github.io/<repo-name>`.
7. **Signup form** (5 min, optional for the first two posts). Google Forms > *Blank form*: a required *Email* field
   and an optional paragraph field *What do you want to find locally?* Send me the form's share link and I'll wire it
   into the page. Then put the Pages URL in your Instagram bio link.
8. **Approve the samples** in the thread (Reel `d01a-egg-labels`, carousel `d01b-carton-size-math`).
9. **Go live.** Variables: `RG_START_DATE` = tomorrow's date (YYYY-MM-DD) and `RG_LIVE_MODE` = `true`.
   Then *Actions* > *daily-posts* > *Run workflow*. It renders tomorrow's two posts, hosts the media and queues them
   in Buffer for 12:00 PM and 6:00 PM Central. Check Buffer's *Queue*: you should see one Reel and one carousel.
   If the start date is more than 7 days after Dec 2, the carousel's H-E-B prices are stale and the pipeline will
   swap in a sourced evergreen post; ask me to re-check the prices first if you want to keep it.
10. **After noon:** the *confirm-published* job logs the Instagram link in `data/publish_log.csv`. Any failure or
    skipped post sends an ntfy alert and opens a GitHub issue.

## Pause, cancel, resume
- **Pause:** set variable `RG_PAUSED` = `true`. Nothing new gets queued. You get one alert per paused day.
- **Cancel what's already queued:** *Actions* > *controls* > *Run workflow* > `cancel-all-queued` (or `cancel-date`
  with a date). You can also delete a post in Buffer's *Queue*.
- **Resume:** set `RG_PAUSED` = `false`. The next daily run queues the next two days.
- **Stop everything:** set `RG_LIVE_MODE` = `false` (back to dry runs).

## What runs on its own once live
| Job | When (Central) | Does |
|---|---|---|
| daily-posts | 4 AM (CST) | choose post, verify sources, pick 1 of 3 hooks, render, host media, queue next 2 days in Buffer |
| confirm-published | every hour at :40 | confirm posts went live, log permalink, alert on failure or delay |
| metrics-and-review | 7 AM daily; review Mondays | metrics at ~1, 2 and 7 days; weekly `what-works.md` |
| weekly planner | Sundays 9 AM | Claude drafts next week from `what-works.md`, re-checks prices, opens a PR (set up after go-live) |

Ordinary posts need no daily approval. How It Was Raised posts with footage publish only after you add an approval
entry to `data/approvals.yaml`; until then an evergreen post takes the slot and you get an alert.

## Monthly cost
| Item | 2 posts/day | Third post | Status |
|---|---|---|---|
| Instagram | $0 | $0 | free |
| Buffer Free (3 channels, 10 queued posts per channel, 1,000 API requests/channel/month) | $0 | $0 | verified at buffer.com/pricing, Dec 2 |
| GitHub public repo: Actions minutes + Pages hosting | $0 | $0 | GitHub free plan terms (not re-checked today) |
| Narration: Kokoro open model (Apache-2.0), runs in Actions | $0 | $0 | tested here |
| Alerts: GitHub issue email + ntfy push | $0 | $0 | free tiers |
| Weekly planning: scheduled Claude task on your existing plan | $0 | $0 | counts toward your plan's usage limits |
| **Total, free setup** | **$0** | **$0** | |
| Recommended upgrade: Buffer Essentials, 1 channel | $6 | $0 | verified |
| Optional: domain for the signup page | ~$1 | $0 | estimate (~$12/yr) |
| Optional: paid AI voice | ~$5 to $11 | +~50% | estimate, unverified; test Kokoro first |
| Optional: Claude API inside the pipeline | ~$2 to $5 | +~$1 to $2 | estimate |
| Optional: real SMS alerts (Twilio) | ~$2 | $0 | estimate, unverified |

Budget guard: `budget.monthly_cap_usd` = 25. Paid engines are off; turning one on requires your approval and the
guard refuses calls that would pass the cap. API usage stays near 360 Buffer requests a month at two posts a day
(about 540 with a third), under the Free plan's 1,000.

## Platform facts this relies on (checked Dec 2, 2026)
- Buffer's API publishes Instagram Reels and image carousels automatically for Creator/Business accounts and sets
  Instagram's AI-disclosure flag (`isAiGenerated`). No custom Reel cover via API, so the cover is the first frame.
- Instagram music, product tags and topics force manual "notification" posts, so Reels use their own narration audio.
- Instagram's AI-generated profile label is for profiles featuring AI-generated people; we have none. Reels with AI
  narration are flagged as AI-generated and say "Narration: AI voice" in the caption.
- Details and sources: `docs/platform-verification.md`, `docs/fact-check-2026-12-02.md`.

## Upgrade: human-sounding voice and background music (added Dec 3)
Off until you turn it on. Everything below is reversible.
1. **ElevenLabs Starter** ($6/mo, first month $1 per elevenlabs.io/pricing on Dec 3) at elevenlabs.io with the brand
   email. Then *Profile* > *API keys* > create a key. In GitHub: *Settings* > *Secrets and variables* >
   *Actions* > *Secrets* > `ELEVENLABS_API_KEY`. Never paste it in chat.
2. **Make the music:** *Actions* > *controls* > action `make-music`. It composes 4 instrumental beds into
   `brand/music/` (about 4 minutes of music from your plan's allowance).
3. **Hear the voices:** run `controls` > `voice-samples`. Open the run's *Summary* page and download
   **voice-samples**: the egg-labels Reel in 4 voices, with music. Pick one. The folder name ends in its voice id.
4. **Switch on:** *Variables*: `RG_ELEVENLABS_VOICE_ID` = the id you picked, `RG_VOICE_ENGINE` = `elevenlabs`.
   Then run *Actions* > *daily-posts* once. It re-renders every Reel already queued in Buffer with the new
   voice and swaps it into the same time slot (the old post stays queued until the new one is ready). Reels due
   within 90 minutes, or already posted, are left alone. The daily run does this check every morning too.
- **Slideshow Reels:** once music exists, even-numbered days turn the 6 PM carousel into a music slideshow
  Reel (no narration, no AI label). Change with `music.slideshow` in config.yaml: `off`, `alternate` or `all`.
  The weekly report compares slideshow Reels, narrated Reels and carousels separately.
- **Turn off:** set `RG_VOICE_ENGINE` = `kokoro`. If ElevenLabs fails or runs out, a post falls back to the free
  voice automatically and you get an alert.
- Budget: the guard counts $6/mo for ElevenLabs once the variable is set. A Reel uses about 600 characters.
