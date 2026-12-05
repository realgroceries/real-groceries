#!/usr/bin/env bash
# Build pages/ (signup site + media for posts not yet published) and store media on the
# media-store branch so the next run can redeploy it. Old media (3+ days) is dropped.
set -euo pipefail
rm -rf pages && mkdir pages
if git ls-remote --exit-code origin media-store >/dev/null 2>&1; then
  git fetch origin media-store --depth 1 && git worktree add pages-old origin/media-store
  [ -d pages-old/media ] && cp -r pages-old/media pages/media
  git worktree remove --force pages-old
fi
mkdir -p pages/media
cutoff=$(date -u -d '3 days ago' +%F)
for d in pages/media/*/; do [ -d "$d" ] && [[ "$(basename "$d")" < "$cutoff" ]] && rm -rf "$d"; done
if [ -d out/live ]; then
  for day in out/live/*/; do
    for slot in "$day"*/; do
      dest="pages/media/$(basename "$day")/$(basename "$slot")"; mkdir -p "$dest"
      cp "$slot"*.mp4 "$slot"*.jpg "$dest"/ 2>/dev/null || true
    done
  done
fi
cp -r site/. pages/
# Latest published posts for the home page (from our own records: topic, hook and permalink only).
python3 - <<'PY'
import json
l = json.load(open("data/ledger.json"))
rows = []
for k, e in l.items():
    if isinstance(e, dict) and e.get("state") == "published" and (e.get("permalink") or "").startswith("https://"):
        try:
            m = json.load(open(e["manifest"]))
        except Exception:
            continue
        rows.append({"at": e.get("sent_at") or e.get("due_at_utc"), "title": m["hook"]["screen"],
                     "kind": "Reel" if m.get("format") == "reel" else "Carousel", "url": e["permalink"]})
rows.sort(key=lambda r: r["at"] or "", reverse=True)
json.dump(rows[:6], open("pages/latest.json", "w"))
PY
touch pages/.nojekyll
cd pages && git init -q -b media-store && git add -A
git -c user.name=real-groceries-bot -c user.email=41898282+github-actions[bot]@users.noreply.github.com commit -qm "pages $(date -u +%FT%TZ)"
git push -f "https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" media-store
