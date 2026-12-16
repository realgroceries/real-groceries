"""Carousels follow music.sound_by_hand both ways (Dec 15 2026: reminders failed, no phone linked)."""
from rg import pipeline

CAR = {"format": "carousel"}


def test_automatic_by_default():
    cfg = {"music": {"sound_by_hand": []}}
    assert pipeline._sched(cfg, "instagram", CAR) == "automatic"
    assert pipeline._sched(cfg, "tiktok", CAR) == "automatic"


def test_queued_reminders_requeue_as_automatic():
    cfg = {"music": {"sound_by_hand": []}}
    assert pipeline._needs_by_hand(cfg, {"channel": "instagram", "by_hand": True}, CAR) == "publish automatically"
    assert pipeline._needs_by_hand(cfg, {"channel": "instagram", "by_hand": False, "tiktok_id": "x",
                                         "tiktok_by_hand": True}, CAR) == "publish automatically"
    assert pipeline._needs_by_hand(cfg, {"channel": "instagram", "tiktok_id": "x"}, CAR) is None


def test_switching_sounds_on_still_requeues():
    cfg = {"music": {"sound_by_hand": ["instagram", "tiktok"]}}
    assert pipeline._sched(cfg, "tiktok", CAR) == "notification"
    assert pipeline._needs_by_hand(cfg, {"channel": "instagram"}, CAR) == "add a sound by hand"
    assert pipeline._needs_by_hand(cfg, {"channel": "instagram", "by_hand": True}, CAR) is None
    assert pipeline._sched(cfg, "instagram", {"format": "reel"}) == "automatic"
