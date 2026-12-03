# Real Groceries pipeline

Faceless Instagram brand about Austin groceries: what to buy, what it costs, where to get it.
This repo plans, verifies, renders and queues two posts a day through Buffer, on a GitHub Actions schedule,
so nobody's computer needs to be on.

| Folder | What's in it |
|---|---|
| `content/build_posts.py` | the 14-day calendar and evergreen queue, with sources for every claim |
| `content/posts/`, `content/evergreen/` | generated post files (hooks, script, slides, caption, CTA, sources) |
| `rg/` | pipeline: verify, choose hook, render (Reel MP4 / carousel JPEG), publish, confirm, metrics, review |
| `brand/` | avatar, palette, fonts (Inter, SIL OFL) and templates |
| `site/` | signup page served by GitHub Pages |
| `data/` | live records: ledger, publish log, metrics, approvals, evidence |
| `reports/` | `what-works.md`, dry-run report |
| `.github/workflows/` | daily posts, confirmation, metrics and weekly review, manual controls |

## Switches (GitHub > Settings > Secrets and variables > Actions > Variables)
- `RG_LIVE_MODE` = `true` to publish. Anything else is a dry run.
- `RG_PAUSED` = `true` to stop queuing new posts. Posts already in Buffer stay until cancelled.
- `RG_THIRD_POST` = `true` to add an 8:30 PM evergreen carousel (experiment, off at launch).
- `RG_START_DATE` = first calendar day, `RG_BUFFER_CHANNEL_ID`, `RG_BUFFER_ORG_ID`, `RG_MEDIA_BASE_URL`.

Secrets: `BUFFER_API_KEY` (required), `RG_NTFY_TOPIC` (phone alerts), optional `RG_ALERT_SMTP` + `RG_ALERT_EMAIL_TO`.

## Commands
```
python -m rg verify                     # which posts are ready
python -m rg render --post d01a-egg-labels
python tests/dry_run.py                 # full dry run, nothing leaves the machine
python -m rg cancel --all-future        # remove every queued post from Buffer
```
See `docs/go-live.md` for account setup and the go-live order.
