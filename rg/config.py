"""Load config.yaml and apply environment overrides (GitHub repository variables)."""
from __future__ import annotations

import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "out"

_BOOL = {"1": True, "true": True, "yes": True, "on": True,
         "0": False, "false": False, "no": False, "off": False, "": False}

ENV_SWITCHES = {
    "RG_LIVE_MODE": "live_mode",
    "RG_PAUSED": "paused",
    "RG_THIRD_POST": "third_post_enabled",
}


def load(path: Path | None = None) -> dict:
    cfg = yaml.safe_load((path or ROOT / "config.yaml").read_text())
    for env, key in ENV_SWITCHES.items():
        val = os.environ.get(env)
        if val is not None and val.strip().lower() in _BOOL:
            cfg[key] = _BOOL[val.strip().lower()]
    try:  # posting times the weekly review moved, based on our own reach data
        import json
        cfg["_tuned_times"] = json.loads((DATA / "slot_times.json").read_text())
    except (OSError, ValueError):
        cfg["_tuned_times"] = {}
    if os.environ.get("RG_START_DATE"):
        cfg["start_date"] = os.environ["RG_START_DATE"]
    if os.environ.get("RG_BUFFER_CHANNEL_ID"):
        cfg["buffer_channel_id"] = os.environ["RG_BUFFER_CHANNEL_ID"]
    if os.environ.get("RG_BUFFER_TIKTOK_CHANNEL_ID"):
        cfg["buffer_tiktok_channel_id"] = os.environ["RG_BUFFER_TIKTOK_CHANNEL_ID"]
    if os.environ.get("RG_MEDIA_BASE_URL"):
        cfg["media_base_url"] = os.environ["RG_MEDIA_BASE_URL"].rstrip("/")
    if os.environ.get("RG_MONTHLY_CAP_USD"):
        cfg["budget"]["monthly_cap_usd"] = float(os.environ["RG_MONTHLY_CAP_USD"])
    engine = os.environ.get("RG_VOICE_ENGINE") or cfg["voice"].get("engine")
    if engine == "elevenlabs":  # count the subscription against the monthly cap
        fixed = cfg["budget"]["fixed_monthly_usd"]
        fixed["elevenlabs"] = max(float(fixed.get("elevenlabs") or 0), 6.0)
    return cfg
