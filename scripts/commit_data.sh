#!/usr/bin/env bash
# Commit pipeline records (ledger, logs, metrics, reports) back to main.
set -euo pipefail
git config user.name "real-groceries-bot"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add data reports brand/music 2>/dev/null || git add data reports || true
if git diff --cached --quiet; then echo "no record changes"; exit 0; fi
git commit -m "records: ${1:-pipeline run}"
for i in 1 2 3 4; do git pull --rebase origin main && git push origin HEAD:main && exit 0; sleep $((i*5)); done
exit 1
