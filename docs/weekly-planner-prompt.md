# Weekly planner (runs as a scheduled Claude task, Sundays 9 AM Central)

Uses John's existing Claude plan, so there is no API bill. Created only after John enables live mode.

Prompt:

1. Read `reports/what-works.md`, `data/hook_scores.json`, `data/austin_requests.csv` and the last 14 days of `data/publish_log.csv`.
2. Draft next week's 14 posts in `content/posts/` (keys `date` and `slot`), using `content/build_posts.py` conventions:
   three hooks per post tagged with a style, beats or slides, caption, one CTA, and claims with url, checked date, kind and evidence.
3. Reuse hook styles and series with 2+ wins. Keep at least 2 slots for new experiments and label them `experiment: true`.
4. Re-check every price on the retailer, market organizer or farm page and record the check date. Never invent prices,
   stock, visits, quotes or footage. A product listing does not prove stock or market-day availability.
   Anything you cannot verify goes in `verification_gaps` so the pipeline swaps in an evergreen post.
5. Keep the evergreen queue at 4+ sourced posts.
6. If 3+ distinct Austin askers want the same item within 14 days, draft a *Shop Austin This Weekend* roundup and
   open an issue asking John to approve the pilot.
7. Never mark How It Was Raised footage as approved. Only John edits `data/approvals.yaml`.
8. Run `python -m rg verify` and `python tests/dry_run.py`, then commit to a branch and open a pull request for John.
   Ordinary posts merge automatically only if John has turned on auto-merge for planner PRs.
