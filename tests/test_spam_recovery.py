"""Instagram "potential spam" errors on posts that went live anyway (Dec 8-9, 2026).
Run: python -m pytest tests/test_spam_recovery.py"""
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from rg import alerts, comments, ledger, pipeline  # noqa: E402
from rg.publisher import FakeBuffer, match_live_copy  # noqa: E402
from test_weekend import FRI, _sandbox  # noqa: E402

SPAM = "Instagram flagged this post as potential spam. Please edit the content and try again."
UTC = dt.timezone.utc


def _queued(tmp_path):
    cfg = _sandbox(tmp_path)
    fb = FakeBuffer()
    pipeline.prepare(cfg, FRI, False, "silent", today=dt.date(2026, 12, 8))
    pipeline.schedule(cfg, FRI, False, fb)
    key = f"{FRI}:W"
    e = ledger.Ledger(False).get(key)
    p = fb.queue[e["buffer_id"]]
    p.update(status="error", error={"message": SPAM})
    return cfg, fb, key, e, p


def _network_copy(fb, p, minutes=7, text=None):
    t = dt.datetime.fromisoformat(p["dueAt"].replace("Z", "+00:00")) + dt.timedelta(minutes=minutes)
    fb.queue["net1"] = {"id": "net1", "status": "sent", "dueAt": t.isoformat(), "sentAt": t.isoformat(),
                        "text": text if text is not None else p["text"] + "\n",
                        "externalLink": "https://www.instagram.com/p/DgtXBkuDLj_/"}


def test_error_with_live_copy_counts_as_published(tmp_path, monkeypatch):
    sent = []
    monkeypatch.setattr(alerts, "send", lambda *a, **k: sent.append(a))
    cfg, fb, key, e, p = _queued(tmp_path)
    _network_copy(fb, p)
    pipeline.confirm(cfg, False, fb, now=dt.datetime(2026, 12, 11, 16, 0, tzinfo=UTC))
    e = ledger.Ledger(False).get(key)
    assert e["state"] == "published" and e["permalink"].endswith("DgtXBkuDLj_/")
    assert e["first_comment_pending"] and e["buffer_error"] == SPAM
    assert not [a for a in sent if a[0] == "Post failed"]


def test_error_without_copy_still_alerts(tmp_path, monkeypatch):
    sent = []
    monkeypatch.setattr(alerts, "send", lambda *a, **k: sent.append(a))
    cfg, fb, key, e, p = _queued(tmp_path)
    _network_copy(fb, p, text="something else entirely")
    pipeline.confirm(cfg, False, fb, now=dt.datetime(2026, 12, 11, 16, 0, tzinfo=UTC))
    assert ledger.Ledger(False).get(key)["state"] == "failed"
    assert [a for a in sent if a[0] == "Post failed"]


def test_earlier_failure_heals_on_a_later_run(tmp_path, monkeypatch):
    monkeypatch.setattr(alerts, "send", lambda *a, **k: None)
    cfg, fb, key, e, p = _queued(tmp_path)
    pipeline.confirm(cfg, False, fb, now=dt.datetime(2026, 12, 11, 15, 41, tzinfo=UTC))
    assert ledger.Ledger(False).get(key)["state"] == "failed"
    _network_copy(fb, p, minutes=8)                    # Buffer imports the live post a bit later
    pipeline.confirm(cfg, False, fb, now=dt.datetime(2026, 12, 11, 16, 41, tzinfo=UTC))
    assert ledger.Ledger(False).get(key)["state"] == "published"


def test_match_window():
    due = dt.datetime(2026, 12, 9, 1, 0, tzinfo=UTC)
    nodes = [{"id": "a", "text": "Hi  there", "sentAt": "2026-12-09T01:06:45Z", "externalLink": "x"},
             {"id": "b", "text": "Hi there", "sentAt": "2026-12-10T01:06:45Z", "externalLink": "y"}]
    assert match_live_copy(nodes, "Hi there", due, due + dt.timedelta(hours=2))["id"] == "a"
    assert match_live_copy(nodes, "Hi there", due, due + dt.timedelta(hours=2), exclude="a") is None


def test_sources_comment_posted_once_for_recovered(tmp_path, monkeypatch):
    monkeypatch.setattr(alerts, "send", lambda *a, **k: None)
    cfg, fb, key, e, p = _queued(tmp_path)
    _network_copy(fb, p)
    pipeline.confirm(cfg, False, fb, now=dt.datetime(2026, 12, 11, 16, 0, tzinfo=UTC))
    store = {}
    monkeypatch.setattr(comments, "_load", lambda name: dict(store.get(name, {})))
    monkeypatch.setattr(comments, "_save", lambda name, data: store.__setitem__(name, data))

    class FakeIG:
        def __init__(self):
            self.calls = []

        def media(self, since):
            return [{"id": "m1", "permalink": "https://www.instagram.com/p/DgtXBkuDLj_/", "caption": "x"}]

        def comment(self, media_id, text):
            self.calls.append((media_id, text))
            return {"id": "c1"}

    ig = FakeIG()
    real_ledger = ledger.Ledger
    monkeypatch.setattr(ledger, "Ledger", lambda live: real_ledger(False))
    assert comments.first_comments_for_recovered(True, ig) == [key]
    assert ig.calls and ig.calls[0][0] == "m1" and ig.calls[0][1].startswith("Sources")
    assert comments.first_comments_for_recovered(True, ig) == []      # never twice


def test_cta_comment_skips_captions_that_already_ask(monkeypatch):
    store = {}
    monkeypatch.setattr(comments, "_load", lambda name: dict(store.get(name, {})))
    monkeypatch.setattr(comments, "_save", lambda name, data: store.__setitem__(name, data))

    class FakeIG:
        calls = []

        def media(self, since):
            return [{"id": "1", "caption": "Comment GUIDE to receive our free Austin grocery guide.", "permalink": "a"},
                    {"id": "2", "caption": "old post with no ask", "permalink": "b"}]

        def comment(self, media_id, text):
            self.calls.append(media_id)
            return {"id": "c"}

    assert comments.cta_old_posts(True, FakeIG(), text="Comment MAP ...") == ["2"]
