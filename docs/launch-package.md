# Real Groceries launch package

**Status (Dec 2, 2026):** the workflow is built and the full dry run passes 20 of 20 checks. Nothing has been published, scheduled, bought or signed up for. Running cost is $0 a month on the free setup, with an optional $6 Buffer upgrade.

## Get the first two posts live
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

## Profile
- **Display name:** Real Groceries | Austin
- **Handle:** try @realgroceries first. Backups, in order: @realgroceriesatx, @realgroceries.austin, @atxrealgroceries. A logged-out lookup on Dec 2 found no public profile for any of them. That only means nobody shows a public profile there. Instagram's signup screen is the only place that confirms a handle is claimable.
- **Bio:** Austin grocery prices, local farm finds, and what's worth buying.
- **Link in bio:** the signup page (GitHub Pages URL after step 6).
- **Look:** field green #1F5E3B, cream #FFF6E5, tomato #E2482D for prices, butter #F6C94C for highlights. Inter Display Black for headlines and prices, Inter for body text (free SIL Open Font License). Avatar: cream "RG" monogram with a tomato price-tag dot on green, legible at 110 px. Reel covers put the hook inside the 4:5 grid crop, and text stays clear of Instagram's buttons and caption area.

## 14-day calendar
Week 1 leans on Label Breakdowns, Smart Grocery Tips and Ask Austin. Week 2 adds Is It Cheaper From the Farm? and one How It Was Raised slot. That slot stays held because no footage exists yet.

The pipeline picks one of three hooks for each post when it renders. The table shows each post's lead hook. **Sourced** means every claim has a URL, a check date and evidence. Price claims expire 7 days after they were checked. After that the pipeline swaps in a sourced evergreen post until the price is re-checked.

| Day | Time | Format | Series | Lead hook | Status |
|---|---|---|---|---|---|
| 1 | 12 PM | Reel | Label Breakdown | Cage-free doesn't mean outside | Sourced |
| 1 | 6 PM | Carousel | Smart Grocery Tip | Is the 18-pack of eggs actually cheaper? | Sourced |
| 2 | 12 PM | Reel | Smart Grocery Tip | 14¢ to 79¢ per egg | Sourced |
| 2 | 6 PM | Carousel | Ask Austin | Which Austin store should we price-check next? | Sourced |
| 3 | 12 PM | Reel | Label Breakdown | Free-range has no minimum time outside | Sourced |
| 3 | 6 PM | Carousel | Label Breakdown | The egg label cheat sheet (save it) | Sourced |
| 4 | 12 PM | Reel | Smart Grocery Tip | 12 eggs: $1.67 to $9.49 | Sourced |
| 4 | 6 PM | Carousel | Ask Austin | What's one grocery you'd buy straight from a farm? | Sourced |
| 5 | 12 PM | Reel | Label Breakdown | 3 things organic eggs require | Sourced |
| 5 | 6 PM | Carousel | Smart Grocery Tip | 5 checks before you pay more for eggs | Sourced |
| 6 | 12 PM | Reel | Label Breakdown | 'Natural' is about ingredients | Sourced |
| 6 | 6 PM | Carousel | Smart Grocery Tip | 3 numbers on a shelf tag. Only 1 compares. | Sourced |
| 7 | 12 PM | Reel | Smart Grocery Tip | Same label. $1.48 apart. | Sourced |
| 7 | 6 PM | Carousel | Ask Austin | Austin's farmers markets changed this month | Sourced |
| 8 | 12 PM | Reel | Is It Cheaper From The Farm? | Are farm eggs cheaper? | Gap: Re-check H-E-B, Shirttail Creek and Richardson egg prices within 7 days of posting |
| 8 | 6 PM | Carousel | Is It Cheaper From The Farm? | How to preorder farm eggs in Austin | Gap: Re-check H-E-B, Shirttail Creek and Richardson egg prices within 7 days of posting |
| 9 | 12 PM | Reel | Label Breakdown | What grass-fed has to mean | Gap: Confirm wording against FSIS's 2024 animal-raising claims guideline (only the 2019 version was read) |
| 9 | 6 PM | Reel | How It Was Raised | What outdoor access looks like | Held: needs footage + your approval |
| 10 | 12 PM | Reel | Is It Cheaper From The Farm? | Market sweet potatoes vs H-E-B | Gap: Get dated per-pound prices from H-E-B, one market vendor's posted price list, and one farm storefront |
| 10 | 6 PM | Carousel | Ask Austin | What do you wish you could find locally in Austin? | Sourced |
| 11 | 12 PM | Reel | Smart Grocery Tip | A price cut isn't always the deal | Sourced |
| 11 | 6 PM | Carousel | How It Was Raised | 4 questions to ask about how hens were raised | Sourced |
| 12 | 12 PM | Reel | Label Breakdown | Brown isn't healthier | Sourced |
| 12 | 6 PM | Carousel | Is It Cheaper From The Farm? | How do farm preorders work in Austin? | Gap: Re-check Richardson Farms price, cutoff and pickup within 7 days of posting |
| 13 | 12 PM | Reel | Is It Cheaper From The Farm? | Farm eggs: the real cost | Gap: Collect dated minimums, fees and cutoffs from three farm storefronts |
| 13 | 6 PM | Carousel | Ask Austin | What sold out at your farmers market last weekend? | Sourced |
| 14 | 12 PM | Reel | Smart Grocery Tip | 2 weeks of Austin egg prices | Gap: Refresh all prices used in the recap within 7 days of posting |
| 14 | 6 PM | Carousel | Ask Austin | Free: the Austin local food guide | Sourced |

**Evergreen queue (6 posts, all sourced, no prices):** pack-date carousel and Reel, shell color, the "natural" label, questions to ask an egg vendor, organic outdoor-access rule.

**Shop Austin This Weekend** stays a pilot. The weekly review suggests it once 3 or more different Austin shoppers ask where to buy the same item within 14 days.

## Verification gaps to close
- Week-2 farm comparisons: re-check H-E-B, Shirttail Creek Farm ($9.75/dozen) and Richardson Farms ($8.00/dozen) within 7 days of posting. Also confirm from each farm's own page how its hens are raised, so the comparison is like for like. With Dec 2 prices, the grocery store came out cheapest ($5.98).
- Grass-fed: only FSIS's 2019 guideline was readable. Confirm against the 2024 version.
- Sweet potato comparison, preorder fees and the two-week recap still need fresh prices.
- Not verified, so no post uses them: hours outdoors for Certified Humane pasture-raised hens, a Texas unit-pricing requirement, an FSIS definition of "grass-finished", and SFC's egg vendors (SFC doesn't publish a vendor list).

## Feedback loop (Agentic Matt)
- Metrics snapshots at about 1, 2 and 7 days through Buffer's API: reach, views, saves, shares, follows, comments and average watch time. Missing metrics stay blank.
- A weekly review compares posts at 48 hours against the account median, Reels with Reels and carousels with carousels. It writes `reports/what-works.md` and hook scores the next week's hook picker reads. A pattern needs 2 or more posts above median, so one breakout post never becomes a rule.
- Austin questions go in `data/austin_requests.csv`. Guide visits, signups, farm-link clicks and seller-confirmed orders go in `data/signals.csv`. Buffer's API doesn't return comments, so I log Austin comments from the planner run or from your notes.
- A weekly planner (a scheduled Claude task on your plan, no API bill) drafts the next week. It reuses winners, keeps 2 experiment slots, re-checks prices, and opens a pull request.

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

## Files
- Repo (code, content, brand, workflows): `/mnt/project-files/real-groceries/repo/`, plus `deliverables/real-groceries-repo.zip`
- Samples: `deliverables/sample-reel/`, `deliverables/sample-carousel/`, `deliverables/evergreen-fallback/`
- Dry-run report: `repo/reports/dry-run-report.md`. Price evidence: `repo/data/evidence/heb-soco-eggs-2026-12-02.csv`
