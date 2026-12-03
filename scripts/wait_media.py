"""Wait (up to 10 min) until every prepared media URL answers 200, so Buffer can fetch it."""
import json, sys, time, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rg import config, pipeline
from rg.ledger import Ledger

cfg = config.load()
led = Ledger(True)
urls = []
for k, e in led.entries.items():
    if e.get("state") in ("prepared", "pending") and e.get("manifest"):
        urls += pipeline.media_urls(cfg, pipeline.load_manifest(e["manifest"]), True)
deadline = time.time() + 600
while urls and time.time() < deadline:
    urls = [u for u in urls if not pipeline.url_reachable(u)]
    if urls:
        time.sleep(20)
print("unreachable:", urls) if urls else print("all media reachable")
