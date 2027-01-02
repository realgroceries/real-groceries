"""TikTok photo-post fallback (Dec 20 2026).

From Dec 18 2026 Buffer failed every TikTok photo post ("TikTok is currently experiencing issues with
publishing photo posts") while TikTok videos went out fine. So:

- the daily run renders, for each carousel that still has to go to TikTok, a music video of its slides
  (tiktok-video.mp4 next to the slide JPGs, hosted with the other media);
- confirm re-sends a failed TikTok post: as that video when TikTok refuses photo posts (or the photos
  failed twice), otherwise the same photo post again; up to MAX_RETRIES times within RETRY_WINDOW;
- while a photo outage is on (a photo-outage error in the last OUTAGE_HOURS), new TikTok copies of
  carousels go out as the video from the start.
"""
from __future__ import annotations

import datetime as dt
import tempfile
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image

from . import alerts, render
from .brand import REEL_SIZE, new_canvas
from .config import DATA, OUT
from .publisher import BufferAuthError, PublishError, tiktok_text

VIDEO = "tiktok-video.mp4"
PHOTO_OUTAGE = "experiencing issues with publishing photo"
MAX_RETRIES = 2
RETRY_WINDOW = dt.timedelta(hours=48)
OUTAGE_HOURS = 24
SLIDE_SECS = 3.2


def _parse(ts: str) -> dt.datetime:
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))


def _fmt(t: dt.datetime) -> str:
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def render_photo_video(images: list[Path], mp4: Path, music: Path | None, music_db: float = -6.0,
                       secs: float = SLIDE_SECS) -> Path:
    """Carousel slides (already rendered JPGs) as a vertical music video with soft crossfades."""
    frames = []
    for p in images[:10]:
        img = Image.open(p).convert("RGB")
        w = REEL_SIZE[0]
        img = img.resize((w, round(img.height * w / img.width)), Image.LANCZOS)
        if img.height > REEL_SIZE[1]:
            img = img.crop((0, (img.height - REEL_SIZE[1]) // 2, w, (img.height + REEL_SIZE[1]) // 2))
        canvas = new_canvas(REEL_SIZE, "field").convert("RGB")
        canvas.paste(img, (0, (REEL_SIZE[1] - img.height) // 2))
        frames.append(canvas)
    if not frames:
        raise ValueError("no slides")
    total = secs * len(frames)
    if music is not None:
        ins, maps = render._audio_args(total, None, music, music_db)
    else:
        ins, maps = ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"], ["-map", "0:v", "-map", "1:a"]
    mp4.parent.mkdir(parents=True, exist_ok=True)
    proc = render._ffmpeg(mp4, ins, maps)
    xf, fps = 0.35, render.FPS
    n = int(round(secs * fps))
    for k, img in enumerate(frames):
        nxt = frames[k + 1] if k + 1 < len(frames) else None
        still = img.tobytes()
        for f in range(n):
            remain = (n - f) / fps
            if nxt is not None and remain <= xf:
                proc.stdin.write(Image.blend(img, nxt, 1 - remain / xf).tobytes())
            else:
                proc.stdin.write(still)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    return mp4


def _goes_to_tiktok(cfg, e: dict) -> bool:
    if not cfg.get("buffer_tiktok_channel_id"):
        return False
    if e.get("channel") == "tiktok":
        return e.get("state") in ("prepared", "pending", "scheduled", "failed")
    if e.get("state") in ("prepared", "pending", "scheduled"):
        return True
    # Instagram already out: the TikTok copy may still be queued or have failed
    return e.get("state") == "published" and (not e.get("tiktok_permalink") or e.get("tiktok_permalink") == "failed")


def ensure_videos(cfg, live: bool, now: dt.datetime | None = None) -> list[str]:
    """Render tiktok-video.mp4 for every carousel that still has to reach TikTok (daily run, before
    the media is published). Returns the keys it rendered."""
    from . import pipeline
    from .ledger import Ledger
    now = now or dt.datetime.now(dt.timezone.utc)
    oldest = (now - RETRY_WINDOW).date()
    ledger = Ledger(live)
    done = []
    for key, e in list(ledger.entries.items()):
        if not isinstance(e, dict) or not e.get("manifest") or not _goes_to_tiktok(cfg, e):
            continue
        try:
            if dt.date.fromisoformat(key[:10]) < oldest:
                continue
            m = pipeline.load_manifest(e["manifest"])
        except (ValueError, OSError):
            continue
        if m.get("format") != "carousel":
            continue
        out_dir = OUT / ("live" if live else "dryrun") / m["date"] / m["slot"]
        mp4 = out_dir / VIDEO
        if mp4.exists() and m.get("tiktok_video"):
            continue
        if m.get("tiktok_video") and live and cfg.get("media_base_url") \
                and pipeline.url_reachable(video_url(cfg, m, live)):
            continue  # rendered on an earlier run and still hosted
        try:
            with tempfile.TemporaryDirectory() as tmp:
                imgs = []
                for i, (f, u) in enumerate(zip(m["files"], pipeline.media_urls(cfg, m, live))):
                    p = Path(f)
                    if not p.exists():
                        p = Path(tmp) / f"{i:02d}.jpg"
                        urllib.request.urlretrieve(u, p)
                    imgs.append(p)
                track = render.pick_track(f"{key}:tiktok")
                render_photo_video(imgs, mp4, track, float(cfg.get("music", {}).get("slideshow_db", -6)))
        except Exception as err:  # a missing slide must not stop the daily run
            ledger.log(date=key[:10], slot=key[11:], post_id=e.get("post_id"), event="tiktok_video_failed",
                       detail=str(err)[:300])
            continue
        m["tiktok_video"] = VIDEO
        pipeline.save_manifest(e["manifest"], m)
        ledger.log(date=key[:10], slot=key[11:], post_id=e.get("post_id"), event="tiktok_video_ready")
        done.append(key)
    return done


def video_url(cfg, manifest: dict, live: bool) -> str:
    if not live:
        return (OUT / "dryrun" / manifest["date"] / manifest["slot"] / VIDEO).resolve().as_uri()
    return f"{cfg['media_base_url']}/media/{manifest['date']}/{manifest['slot']}/{VIDEO}"


def photo_outage(ledger, now: dt.datetime | None = None) -> bool:
    """True while TikTok refused a photo post for an outage in the last OUTAGE_HOURS."""
    now = now or dt.datetime.now(dt.timezone.utc)
    for e in ledger.entries.values():
        if isinstance(e, dict) and PHOTO_OUTAGE in (e.get("tiktok_error") or "") and e.get("tiktok_error_at"):
            if now - _parse(e["tiktok_error_at"]) < dt.timedelta(hours=OUTAGE_HOURS):
                return True
    return False


def video_payload(cfg, manifest: dict, live: bool) -> tuple[list, dict] | None:
    """TikTok assets + metadata for the carousel's fallback video, or None if it isn't hosted yet."""
    from . import pipeline
    if manifest.get("format") != "carousel" or not manifest.get("tiktok_video"):
        return None
    url = video_url(cfg, manifest, live)
    if not pipeline.url_reachable(url):
        return None
    as_reel = dict(manifest, format="reel", ai_voice=False, media={"thumbnail_offset_ms": 500})
    _, assets, meta = pipeline._tiktok_payload(as_reel, [url], cfg)
    return assets, meta


def tiktok_payload(cfg, ledger, manifest: dict, urls: list[str], live: bool) -> tuple[str, list, dict, bool]:
    """What a new TikTok post sends: the photo post, or the fallback video during a photo outage.
    Returns (text, assets, metadata, as_video)."""
    from . import pipeline
    text, assets, meta = pipeline._tiktok_payload(manifest, urls, cfg)
    if manifest.get("format") == "carousel" and photo_outage(ledger):
        vp = video_payload(cfg, manifest, live)
        if vp:
            return text, vp[0], vp[1], True
    return text, assets, meta, False


def retry(cfg, ledger, client, key: str, e: dict, msg: str, live: bool,
          now: dt.datetime | None = None) -> str:
    """Re-send a TikTok post Buffer marked as failed. Returns 'resent', 'waiting' (no video yet; the next
    daily run makes one) or 'gave_up'."""
    from . import pipeline
    now = now or dt.datetime.now(dt.timezone.utc)
    tries = int(e.get("tiktok_retries") or 0)
    first_due = e.get("tiktok_first_due_utc") or e.get("tiktok_due_utc") or e.get("due_at_utc")
    if tries >= MAX_RETRIES or not e.get("manifest") or not first_due or now - _parse(first_due) > RETRY_WINDOW:
        return "gave_up"
    try:
        manifest = pipeline.load_manifest(e["manifest"])
    except (OSError, ValueError):
        return "gave_up"
    date, slot = key[:10], key[11:]
    photo = manifest.get("format") == "carousel"
    vp = video_payload(cfg, manifest, live) if photo else None
    if vp and (PHOTO_OUTAGE in msg or tries >= 1 or not msg):
        assets, meta, as_video = vp[0], vp[1], True
    elif photo and PHOTO_OUTAGE in msg:
        return "waiting"
    else:
        urls = pipeline.media_urls(cfg, manifest, live)
        if not all(pipeline.url_reachable(u) for u in urls):
            return "waiting" if vp is None and photo else "gave_up"
        _, assets, meta = pipeline._tiktok_payload(manifest, urls, cfg)
        as_video = False
    due = _fmt(now + dt.timedelta(minutes=10))
    try:
        res = client.create(cfg["buffer_tiktok_channel_id"], tiktok_text(manifest), due, assets, meta, "automatic")
    except PublishError as err:
        ledger.log(date=date, slot=slot, post_id=e.get("post_id"), event="tiktok_retry_failed", detail=str(err)[:300])
        return "waiting"
    common = dict(tiktok_retries=tries + 1, tiktok_first_due_utc=first_due, tiktok_as_video=as_video)
    if e.get("channel") == "tiktok":
        ledger.put(key, state="scheduled", buffer_id=res["id"], due_at_utc=due, error=None, **common)
    else:
        ledger.put(key, tiktok_id=res["id"], tiktok_due_utc=due, tiktok_permalink=None, **common)
    ledger.log(date=date, slot=slot, post_id=e.get("post_id"), event="tiktok_resent", buffer_id=res["id"],
               due_at_utc=due, detail="video" if as_video else "photos")
    local = (now + dt.timedelta(minutes=10)).astimezone(ZoneInfo(cfg.get("timezone", "America/Chicago")))
    alerts.send("TikTok post re-sent", f"{key} ({e.get('post_id')}) failed on TikTok ({msg}). Re-sent "
                f"{'as a video of its slides' if as_video else 'as the same photo post'} for "
                f"{local.strftime('%-I:%M %p')}.", live, "info")
    return "resent"


def _safe_retry(cfg, ledger, client, key, e, msg, live, now) -> str:
    """retry() that never stops confirm: an unexpected error (bad config, network) counts as 'waiting'."""
    try:
        return retry(cfg, ledger, client, key, e, msg, live, now)
    except BufferAuthError:
        raise  # no Buffer call can work: stop and alert
    except Exception as err:  # noqa: BLE001 - confirm must keep recording the other posts
        ledger.log(date=key[:10], slot=key[11:], post_id=e.get("post_id"), event="tiktok_retry_error",
                   detail=str(err)[:300])
        return "waiting"


def handle_failure(cfg, ledger, client, key: str, e: dict, msg: str, live: bool,
                   now: dt.datetime | None = None) -> None:
    """Called by confirm when a TikTok post (copy or TikTok-only slot) shows Buffer status error."""
    now = now or dt.datetime.now(dt.timezone.utc)
    ledger.put(key, tiktok_error=msg, tiktok_error_at=_fmt(now))
    e = ledger.get(key)
    outcome = _safe_retry(cfg, ledger, client, key, e, msg, live, now)
    if outcome == "resent":
        return
    if e.get("channel") == "tiktok":
        ledger.put(key, state="failed", error=msg)
    else:
        ledger.put(key, tiktok_permalink="failed")
    if outcome == "waiting":
        ledger.put(key, tiktok_retry_pending=True)
        if not e.get("tiktok_wait_alerted"):
            ledger.put(key, tiktok_wait_alerted=True)
            alerts.send("TikTok post failed", f"{key} ({e.get('post_id')}) failed on TikTok: {msg}. It goes out "
                        "again as a video after the next daily run (4 AM).", live)
        return
    ledger.put(key, tiktok_retry_pending=False)
    alerts.send("TikTok post failed", f"{key} ({e.get('post_id')}) failed on TikTok: {msg}", live)


def _failed_before(e: dict) -> bool:
    """A TikTok post that failed before this fallback existed (or one waiting for its video)."""
    if e.get("tiktok_retry_pending"):
        return True
    if e.get("tiktok_retry_pending") is not None or e.get("tiktok_retries"):
        return False
    return e.get("tiktok_permalink") == "failed" or (e.get("channel") == "tiktok" and e.get("state") == "failed")


def retry_pending(cfg, ledger, client, live: bool, now: dt.datetime | None = None) -> None:
    """Each confirm run: try again for failed TikTok posts that were waiting for their video.
    No alert while waiting: handle_failure already sent one."""
    for key, e in list(ledger.entries.items()):
        if not isinstance(e, dict) or not _failed_before(e):
            continue
        outcome = _safe_retry(cfg, ledger, client, key, e, e.get("tiktok_error") or e.get("error") or "", live, now)
        ledger.put(key, tiktok_retry_pending=outcome == "waiting")
