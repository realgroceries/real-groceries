"""TikTok photo posts failing ("TikTok is currently experiencing issues with publishing photo posts", Dec 18-19
2026): failed carousels go out again as a video of their slides. Run: python -m pytest tests/test_tiktok_fallback.py"""
import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from rg import alerts, ledger, pipeline, tiktok_fallback  # noqa: E402
from rg.publisher import FakeBuffer  # noqa: E402
from test_weekend import FRI, _sandbox  # noqa: E402

OUTAGE = ("TikTok is currently experiencing issues with publishing photo posts, please see status.buffer.com "
          "for updates as we observe this issue")
UTC = dt.timezone.utc


def _queued(tmp_path, monkeypatch):
    sent = []
    monkeypatch.setattr(alerts, "send", lambda *a, **k: sent.append(a))
    cfg = _sandbox(tmp_path)
    fb = FakeBuffer()
    pipeline.prepare(cfg, FRI, False, "silent", today=dt.date(2026, 12, 8))
    pipeline.schedule(cfg, FRI, False, fb)
    key = f"{FRI}:W"
    e = ledger.Ledger(False).get(key)
    assert e["tiktok_id"] and pipeline.load_manifest(e["manifest"])["format"] == "carousel"
    fb.mark_sent(e["buffer_id"])
    fb.queue[e["tiktok_id"]].update(status="error", error={"message": OUTAGE})
    return cfg, fb, key, sent


def _now(e, hours=1):
    return dt.datetime.fromisoformat(e["tiktok_due_utc"].replace("Z", "+00:00")) + dt.timedelta(hours=hours)


def test_photo_outage_resends_as_video(tmp_path, monkeypatch):
    cfg, fb, key, sent = _queued(tmp_path, monkeypatch)
    e = ledger.Ledger(False).get(key)
    old_tt = e["tiktok_id"]
    now = _now(e)
    # no video yet: one alert saying it goes out after the daily run, then wait quietly
    pipeline.confirm(cfg, False, fb, now=now)
    e = ledger.Ledger(False).get(key)
    assert e["tiktok_permalink"] == "failed" and e["tiktok_retry_pending"]
    assert [a for a in sent if a[0] == "TikTok post failed" and "next daily run" in a[1]]
    tt = lambda: [a for a in sent if a[0].startswith("TikTok")]  # noqa: E731
    n_alerts = len(tt())
    pipeline.confirm(cfg, False, fb, now=now + dt.timedelta(hours=1))
    assert len(tt()) == n_alerts
    # daily run renders the video; next confirm sends it
    assert key in tiktok_fallback.ensure_videos(cfg, False, now)
    m = pipeline.load_manifest(e["manifest"])
    assert m["tiktok_video"] == tiktok_fallback.VIDEO
    assert Path(tiktok_fallback.video_url(cfg, m, False)[7:]).stat().st_size > 10_000
    assert tiktok_fallback.ensure_videos(cfg, False, now) == []  # once
    pipeline.confirm(cfg, False, fb, now=now + dt.timedelta(hours=2))
    e = ledger.Ledger(False).get(key)
    assert e["tiktok_id"] != old_tt and not e.get("tiktok_permalink") and e["tiktok_as_video"]
    new = fb.queue[e["tiktok_id"]]
    assert "video" in new["assets"][0] and new["metadata"]["tiktok"]["isAiGenerated"] is False
    assert [a for a in sent if a[0] == "TikTok post re-sent"]
    # it goes live: permalink recorded
    fb.mark_sent(e["tiktok_id"])
    pipeline.confirm(cfg, False, fb, now=now + dt.timedelta(hours=3))
    assert ledger.Ledger(False).get(key)["tiktok_permalink"].startswith("https://")


def test_gives_up_after_max_retries(tmp_path, monkeypatch):
    cfg, fb, key, sent = _queued(tmp_path, monkeypatch)
    e = ledger.Ledger(False).get(key)
    now = _now(e)
    tiktok_fallback.ensure_videos(cfg, False, now)
    for i in range(tiktok_fallback.MAX_RETRIES):
        pipeline.confirm(cfg, False, fb, now=now + dt.timedelta(hours=i))
        e = ledger.Ledger(False).get(key)
        assert e["tiktok_retries"] == i + 1
        fb.queue[e["tiktok_id"]].update(status="error", error={"message": "An unknown error has occurred."})
    pipeline.confirm(cfg, False, fb, now=now + dt.timedelta(hours=5))
    e = ledger.Ledger(False).get(key)
    assert e["tiktok_permalink"] == "failed" and not e["tiktok_retry_pending"]
    assert [a for a in sent if a[0] == "TikTok post failed" and "next daily run" not in a[1]]
    pipeline.confirm(cfg, False, fb, now=now + dt.timedelta(hours=6))  # stays given up
    assert ledger.Ledger(False).get(key)["tiktok_retries"] == tiktok_fallback.MAX_RETRIES


def test_old_failures_picked_up_and_outage_mode(tmp_path, monkeypatch):
    """Posts that failed before this fix (tiktok_permalink 'failed', no error stored) are re-sent as video;
    during an outage, new TikTok copies of carousels use the video from the start."""
    cfg, fb, key, sent = _queued(tmp_path, monkeypatch)
    e = ledger.Ledger(False).get(key)
    now = _now(e)
    led = ledger.Ledger(False)
    led.put(key, tiktok_permalink="failed")
    tiktok_fallback.ensure_videos(cfg, False, now)
    pipeline.confirm(cfg, False, fb, now=now)
    e = ledger.Ledger(False).get(key)
    assert e["tiktok_as_video"] and "video" in fb.queue[e["tiktok_id"]]["assets"][0]
    led = ledger.Ledger(False)
    assert not tiktok_fallback.photo_outage(led, now)
    led.put(key, tiktok_error=OUTAGE, tiktok_error_at=now.strftime("%Y-%m-%dT%H:%M:%SZ"))
    monkeypatch.setattr(tiktok_fallback, "photo_outage", lambda *a, **k: True)
    m = pipeline.load_manifest(e["manifest"])
    _, assets, _, as_video = tiktok_fallback.tiktok_payload(cfg, led, m, pipeline.media_urls(cfg, m, False), False)
    assert as_video and "video" in assets[0]


def test_retry_error_never_stops_confirm(tmp_path, monkeypatch):
    """Dec 21 2026: confirm crashed when media_base_url was missing in the confirm workflow."""
    cfg, fb, key, sent = _queued(tmp_path, monkeypatch)
    e = ledger.Ledger(False).get(key)

    def boom(*a, **k):
        raise pipeline.PublishError("media_base_url is not set")
    monkeypatch.setattr(pipeline, "media_urls", boom)
    monkeypatch.setattr(tiktok_fallback, "video_payload", lambda *a, **k: None)
    pipeline.confirm(cfg, False, fb, now=_now(e))  # must not raise
    assert ledger.Ledger(False).get(key)["tiktok_retry_pending"]
