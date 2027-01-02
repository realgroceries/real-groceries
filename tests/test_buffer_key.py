"""Buffer refuses an expired API key (Jan 1, 2027): stop, alert once, never guess about queued posts.
Run: python -m pytest tests/test_buffer_key.py"""
import datetime as dt
import io
import sys
import urllib.error
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from rg import __main__ as cli, alerts, ledger, pipeline  # noqa: E402
from rg.publisher import BufferAuthError, BufferClient, FakeBuffer, PublishError  # noqa: E402
from test_weekend import FRI, _sandbox  # noqa: E402

BODY = b'{"errors":[{"message":"Access token is not valid","extensions":{"code":"UNAUTHENTICATED"}}]}'


def _answer(monkeypatch, code, body=BODY):
    def urlopen(req, timeout=0):
        if code == 200:
            return io.BytesIO(body)
        raise urllib.error.HTTPError(req.full_url, code, "x", {}, io.BytesIO(body))
    monkeypatch.setattr("urllib.request.urlopen", urlopen)


@pytest.mark.parametrize("code,error", [(401, BufferAuthError), (200, BufferAuthError), (500, PublishError)])
def test_refused_key_is_its_own_error(monkeypatch, code, error):
    _answer(monkeypatch, code)
    with pytest.raises(error):
        BufferClient("old").get("x")


@pytest.mark.parametrize("cmd,code", [("confirm", 0), ("metrics", 1)])
def test_one_alert_a_day(tmp_path, monkeypatch, cmd, code):
    monkeypatch.setattr(alerts, "DATA", tmp_path)
    monkeypatch.setattr(cli, "load", lambda: {"live_mode": False})

    def refuse(argv):
        raise BufferAuthError("401")
    monkeypatch.setattr(cli, "_main", refuse)
    assert [cli.main([cmd]) for _ in range(3)] == [code] * 3
    assert len((tmp_path / "dryrun" / "alerts.log").read_text().splitlines()) == 1


def test_replacement_waits_while_key_is_refused(tmp_path):
    """The old queued post must stay on record, or it goes out next to its replacement."""
    cfg = _sandbox(tmp_path)
    fb = FakeBuffer()
    pipeline.prepare(cfg, FRI, False, "silent", today=dt.date(2026, 12, 8))
    pipeline.schedule(cfg, FRI, False, fb)
    key = f"{FRI}:W"
    led = ledger.Ledger(False)
    old = led.get(key)["buffer_id"]
    led.put(key, state="prepared", replaces=old)

    def refuse(_):
        raise BufferAuthError("401")
    fb.get = refuse
    with pytest.raises(BufferAuthError):
        pipeline.schedule(cfg, FRI, False, fb)
    e = ledger.Ledger(False).get(key)
    assert e["replaces"] == old and e["buffer_id"] == old
