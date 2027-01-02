"""Daily pipeline: prepare (choose, verify, render) -> schedule (Buffer) -> confirm.

Slot keys are "<YYYY-MM-DD>:<slot>". Every step is safe to re-run.
"""
from __future__ import annotations

import datetime as dt
import os
import re
import json
import shutil
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from . import alerts, ask, basket, budget, clips, grids, hooks, posts, render, stories, tiktok_fallback, tts, variety, verify, weekend
from . import tags as autotag
from .config import DATA, OUT, ROOT
from .ledger import Ledger
from .publisher import PublishError, assets_for, ig_metadata, slide_alts, tiktok_caption, tiktok_text


def _rel(p: Path) -> str:
    try:
        return str(p.resolve().relative_to(ROOT))
    except ValueError:
        return str(p)


def load_manifest(ref: str) -> dict:
    p = Path(ref)
    return json.loads((p if p.is_absolute() else ROOT / p).read_text())


def save_manifest(ref: str, manifest: dict) -> None:
    p = Path(ref)
    (p if p.is_absolute() else ROOT / p).write_text(json.dumps(manifest, indent=1, default=str))


def slots_for(cfg, date: dt.date | None = None) -> list[str]:
    extra = cfg.get("third_post_enabled") or (cfg.get("tiktok_extra_slot") and cfg.get("buffer_tiktok_channel_id"))
    # W: the Friday "Open this weekend" carousel built from the market-day map (rg/weekend.py)
    wk = date is not None and date.weekday() == 4 and (cfg.get("weekend") or {}).get("enabled")
    # K: the weekly Austin grocery basket carousel (rg/basket.py), on basket.weekday (Tuesdays)
    b = cfg.get("basket") or {}
    bk = date is not None and b.get("enabled") and WEEKDAYS[date.weekday()] == b.get("weekday", "tue")
    # V1, V2, ...: short music-only clip Reels (rg/clips.py, John Dec 14 2026: 5-10 videos a day)
    vs = clips.slots_for(cfg, date) if date is not None else []
    # G: the daily 3x3 food photo grid carousel (rg/grids.py, John Dec 14 2026: one a day)
    g = date is not None and grids.runs_on(cfg, date)
    # Q: the Ask Austin question carousel, twice a week (rg/ask.py, John Jan 2 2027: "This should be posted often")
    q = [ask.SLOT] if date is not None and ask.runs_on(cfg, date) else []
    return ["A", "B"] + (["C"] if extra else []) + (["W"] if wk else []) + (["K"] if bk else []) + q + (["G"] if g else []) + vs


def tiktok_only(cfg, slot: str) -> bool:
    """Slot C posts to TikTok only, unless the third post is switched on for Instagram too.
    Clip slots (V1, V2, ...) post to TikTok only unless config clips.instagram_slots lists them."""
    if clips.is_clip_slot(slot):
        return not clips.on_instagram(cfg, slot) and bool(cfg.get("buffer_tiktok_channel_id"))
    return slot == "C" and not cfg.get("third_post_enabled") and bool(cfg.get("buffer_tiktok_channel_id"))


def sound_by_hand(cfg, network: str, manifest: dict) -> bool:
    """Carousels on these networks go out by Buffer notification so John adds a sound in the app
    (config music.sound_by_hand, John Dec 10 2026). Buffer can't attach music to photo posts."""
    nets = cfg.get("music", {}).get("sound_by_hand") or []
    return network in nets and manifest.get("format") == "carousel"


def _sched(cfg, network: str, manifest: dict) -> str:
    return "notification" if sound_by_hand(cfg, network, manifest) else "automatic"


def c_as_photos(cfg, slot: str, post: dict) -> bool:
    """TikTok-only slot C posts its Reel as a photo carousel (config tiktok_c_photos, Dec 9 2026)."""
    return (tiktok_only(cfg, slot) and bool(cfg.get("tiktok_c_photos")) and post.get("format") == "reel"
            and post.get("style") not in FORMAT_STYLES)


WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def tuned_times(live: bool = True) -> dict:
    p = (DATA if live else DATA / "dryrun") / "slot_times.json"
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return {}


def slot_time(cfg, date: dt.date, slot: str) -> str:
    """HH:MM for a slot on a date: tuned time > weekday schedule > fallback."""
    wd = WEEKDAYS[date.weekday()]
    if clips.is_clip_slot(slot):
        return clips.time_for(cfg, date, slot)
    if slot == grids.SLOT:
        return grids.time_for(cfg, date)
    t = cfg["slots"][slot]
    t = (cfg.get("slots_by_weekday") or {}).get(wd, {}).get(slot, t)
    return (cfg.get("_tuned_times") or {}).get(wd, {}).get(slot, t)


def due_at_utc(cfg, date: dt.date, slot: str) -> str:
    hh, mm = map(int, slot_time(cfg, date, slot).split(":"))
    local = dt.datetime(date.year, date.month, date.day, hh, mm, tzinfo=ZoneInfo(cfg["timezone"]))
    return local.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def tiktok_due_utc(cfg, date: dt.date, slot: str) -> str:
    """When the TikTok copy of an Instagram post goes out: TikTok's own best hour for that weekday."""
    t = (cfg.get("tiktok_times_by_weekday") or {}).get(WEEKDAYS[date.weekday()], {}).get(slot)
    if slot == grids.SLOT:
        t = grids.tiktok_time_for(cfg, date)
    if not t:
        return due_at_utc(cfg, date, slot)
    hh, mm = map(int, t.split(":"))
    local = dt.datetime(date.year, date.month, date.day, hh, mm, tzinfo=ZoneInfo(cfg["timezone"]))
    return local.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def day_number(cfg, date: dt.date) -> int | None:
    if not cfg.get("start_date"):
        return None
    return (date - dt.date.fromisoformat(str(cfg["start_date"]))).days + 1


def _slideshow_day(cfg, n, slot) -> bool:
    """Which carousel slots become music slideshow Reels: off | alternate | all."""
    mode = str(cfg.get("music", {}).get("slideshow", "alternate")).lower()
    if mode == "all":
        return True
    if mode == "alternate":
        return slot == "B" and bool(n) and n % 2 == 0
    return False


FORMAT_STYLES = ("just", "tags", "bold")  # Reel formats from John's favorite Reels (rg/formats.py, Dec 8 2026)


def _render_format(cfg, post, out_dir, vcfg, chosen, track) -> dict:
    """A "just" or "tags" Reel. ElevenLabs narrates it; without a paid voice it runs music-only,
    the way the original format works, and the next daily run tries the voice again."""
    from . import formats
    p = dict(post, end=keyword_end(cfg, post), voice=chosen in tts.PAID_ENGINES)
    from . import bold
    fn = {"just": formats.render_just, "tags": formats.render_tags, "bold": bold.render_bold}[post["style"]]
    db = float(cfg.get("music", {}).get("under_voice_db", -20)) if p["voice"] else -4.0
    music = track or render.pick_track(post["id"])
    media = fn(p, out_dir, music, db, voice_cfg=vcfg if p["voice"] else None)
    media.update(voice_engine=chosen if p["voice"] else "none",
                 voice_id=tts.current_voice_id(vcfg) if p["voice"] else None,
                 style=render.STYLE, format_style=post["style"], photo_search=True)
    return media


def _render_narrated(cfg, post, out_dir, engine, track, live, today, key) -> dict:
    """Narrated Reel. A paid voice that fails falls back to the free voice, with an alert."""
    vcfg = dict(cfg["voice"])
    if tts.voice_pool(vcfg):  # rotate Eryn, Wyman, Easton, Jada (John, Dec 8 2026)
        vcfg["elevenlabs_voice_id"] = tts.pick_voice(vcfg, key)
    if post.get("music_only"):  # clip Reels: music and on-screen text only, never a paid voice
        return _render_format(cfg, post, out_dir, vcfg, "none", track)
    if post.get("style") in FORMAT_STYLES:
        chosen = tts.resolve_engine(vcfg, engine)
        if chosen in tts.PAID_ENGINES:
            try:
                budget.permission(cfg, "paid_tts_reel", live, today)
                return _render_format(cfg, post, out_dir, vcfg, chosen, track)
            except (tts.TTSError, budget.OverBudget) as err:
                alerts.send("Voice fell back to music-only", f"{key}: {chosen} failed ({err}). Rendered "
                            f"{post['id']} with music and on-screen text only.", live, "info")
        return _render_format(cfg, post, out_dir, vcfg, "none", track)
    chosen = tts.resolve_engine(vcfg, engine)
    db = float(cfg.get("music", {}).get("under_voice_db", -20))
    if chosen in tts.PAID_ENGINES:
        try:
            budget.permission(cfg, "paid_tts_reel", live, today)
            return render.render_reel(post, out_dir, vcfg, chosen, track, db)
        except (tts.TTSError, budget.OverBudget) as err:
            fallback = vcfg.get("fallback_engine", "kokoro")
            alerts.send("Voice fell back to free engine", f"{key}: {chosen} failed ({err}). Rendered with {fallback}.",
                        live, "info")
            chosen = fallback
    return render.render_reel(post, out_dir, vcfg, chosen, track, db)


POLL_CTA = {"carousel": "TRUE or FALSE? Comment your answer before you swipe.",
            "reel": "Did you think it was TRUE or FALSE? Comment before you scroll."}


def has_myth(post: dict) -> bool:
    """True when the post asks a myth-or-fact question (a myth_fact slide or Reel beat)."""
    slides = list(post.get("slides") or []) + [b.get("slide") or {} for b in post.get("beats") or []]
    return any(s.get("type") == "myth_fact" for s in slides)


def cta_text(post: dict) -> str:
    """The post's CTA; true/false posts open with a comment poll (Buffer can't add poll stickers)."""
    cta = (post.get("cta") or "").strip()
    if has_myth(post):
        poll = POLL_CTA["reel" if post.get("format") == "reel" else "carousel"]
        cta = f"{poll}\n{cta}" if cta else poll
    return cta


LINK_CTA_RE = re.compile(r"link in (?:our )?bio|comment (?:GUIDE|MAP|LINK|EGGS|MEAT|BASKET)\b", re.I)
DEFAULT_ASSETS = {"MAP": "our free Austin market-day map", "GUIDE": "our free Austin grocery guide",
                  "EGGS": "our free Austin local egg guide", "MEAT": "our free Austin local meat guide",
                  "BASKET": "our free Austin grocery basket tracker"}


def cta_keyword(cfg: dict | None, post: dict) -> str | None:
    """The comment keyword this post offers: post cta_keyword, else GUIDE when the post's own CTA or
    its prices point at the guide, else MAP. None when switched off."""
    lc = (cfg or {}).get("link_cta") or {}
    if not lc.get("enabled") or post.get("link_cta") is False:
        return None
    assets = lc.get("assets") or DEFAULT_ASSETS
    kw = (post.get("cta_keyword") or "").upper()
    if kw in assets:
        return kw
    if re.search(r"comment GUIDE\b", post.get("cta") or "", re.I) and "GUIDE" in assets:
        return "GUIDE"
    pat = lc.get("guide_when")
    if pat and "GUIDE" in assets and re.search(pat, post.get("caption") or "", re.I):
        return "GUIDE"
    return lc.get("default_keyword", "MAP")


def keyword_line(cfg: dict | None, post: dict, platform: str = "instagram") -> str:
    """First caption line on every post (John, Dec 8 2026): "Comment MAP to receive our free ..."."""
    kw = cta_keyword(cfg, post)
    if not kw:
        return ""
    lc = (cfg or {}).get("link_cta") or {}
    asset = (lc.get("assets") or DEFAULT_ASSETS)[kw]
    suffix = (lc.get("ig_suffix") if platform == "instagram" else lc.get("tiktok_suffix")) or ""
    return f"Comment {kw} to receive {asset}. {suffix}".strip()


def link_cta(cfg: dict | None, post: dict) -> str:
    """Instagram first line (kept under this name for callers from PR 17)."""
    return keyword_line(cfg, post, "instagram")


def keyword_end(cfg: dict | None, post: dict) -> dict | None:
    """Spoken + on-screen ending for every video (John, Dec 8 2026): "Comment GUIDE to receive ..."."""
    kw = cta_keyword(cfg, post)
    if not kw:
        return None
    asset = (((cfg or {}).get("link_cta") or {}).get("assets") or DEFAULT_ASSETS)[kw]
    return {"keyword": kw, "asset": asset, "say": f"Comment {kw} to receive {asset}."}


def with_keyword_end(cfg: dict | None, post: dict) -> dict:
    """Reels get a last beat that says and shows the keyword ask; slideshows get an end card."""
    end = keyword_end(cfg, post)
    if not end:
        return post
    if post.get("beats"):
        beat = {"visual": "cta", "screen": f"Comment {end['keyword']}", "sub": f"to receive {end['asset']}",
                "say": end["say"], "keyword_end": True}
        return dict(post, beats=[b for b in post["beats"] if not b.get("keyword_end")] + [beat])
    return dict(post, end_card=end)


def _drop_keyword_asks(text: str) -> str:
    """Remove CTA lines that ask for GUIDE/MAP/the bio link; the first line already does."""
    return "\n".join(l for l in (text or "").split("\n") if not LINK_CTA_RE.search(l)).strip()


def caption_text(post: dict, plan: str = "free", link: str = "") -> str:
    """Instagram caption. With a keyword line it comes first and any other keyword ask is dropped.
    No "Narration: AI voice." line (John, Dec 8 2026): Instagram's AI label (isAiGenerated) discloses it."""
    cta = _drop_keyword_asks(cta_text(post)) if link else cta_text(post)
    parts = ([link, ""] if link else []) + [post["caption"].strip()]
    if post.get("auto_mentions"):
        parts += ["", autotag.mention_line(post["auto_mentions"])]
    if cta:
        parts += ["", cta]
    if post.get("first_comment"):
        # Buffer Free can't schedule a first comment, so sources go in the caption.
        parts += ["", post["first_comment"].strip() if plan == "free" else "Sources in the first comment."]
    if post.get("hashtags"):
        parts += ["", " ".join(post["hashtags"][:5])]
    return "\n".join(parts).strip()


def _pending_approvals_path(live):
    return (DATA if live else DATA / "dryrun") / "pending_approvals.yaml"


def _queue_for_approval(post, result, live):
    p = _pending_approvals_path(live)
    data = yaml.safe_load(p.read_text()) if p.exists() else {}
    data = data or {}
    data[post["id"]] = {"reason": result.needs_approval, "post_file": post.get("_path"),
                        "queued_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    p.write_text(yaml.safe_dump(data, sort_keys=True))


def _pick_evergreen(cfg, ledger, fmt_pref, today, exclude, date=None):
    pool = [p for p in posts.evergreen_posts() if p["id"] not in ledger.used_post_ids() | exclude]
    pool.sort(key=lambda p: (p["format"] != fmt_pref, p.get("priority", 5)))
    for p in pool:
        if verify.check(p, cfg, today).ok and not variety.problem(cfg, ledger, p, date or today):
            return p, len(pool) - 1
    return None, 0


def prepare(cfg, date: dt.date, live: bool, engine: str | None = None, today: dt.date | None = None) -> list[dict]:
    """Choose, verify and render the posts for one date. Returns manifests."""
    ledger = Ledger(live)
    today = today or date
    manifests = []
    if cfg.get("paused"):
        if not ledger.get(f"pause:{date}"):
            ledger.put(f"pause:{date}", state="paused")
            alerts.send("Paused", f"Pipeline is paused; nothing new prepared for {date}.", live, "info")
        ledger.log(date=str(date), event="paused")
        return manifests
    n = day_number(cfg, date)
    used_today: set[str] = set()
    for slot in slots_for(cfg, date):
        key = f"{date}:{slot}"
        existing = ledger.get(key)
        if existing and existing.get("state") in ("prepared", "pending", "scheduled", "published"):
            ledger.log(date=str(date), slot=slot, post_id=existing.get("post_id"), event="skip_already_handled",
                       detail=existing["state"])
            manifests.append(existing)
            continue
        is_clip = clips.is_clip_slot(slot)
        post = posts.for_slot(n, slot) if n and slot not in ("W", "K", ask.SLOT, grids.SLOT) and not is_clip else None
        if slot == grids.SLOT:
            post = grids.pick(cfg, ledger, date, used_today)
            if post is None:  # no evergreen fallback: an empty grid slot simply doesn't post
                ledger.log(date=str(date), slot=slot, event="no_post", detail="no verified grid post free")
                alerts.send("Grid slot empty", f"No verified grid post left for {key}. Add posts in content/grids/.",
                            live, "info")
                continue
        if is_clip:
            post = clips.pick(cfg, ledger, date, slot, used_today)
            if post is None:  # no evergreen fallback: an empty clip slot simply doesn't post
                ledger.log(date=str(date), slot=slot, event="no_post", detail="no verified clip free")
                alerts.send("Clip slot empty", f"No verified clip left for {key}. Add clips in content/clips/.",
                            live, "info")
                continue
        if slot == "W":
            post = _weekend_post(cfg, date, live, key)
            if post is None:
                continue
        if slot == "K":
            post = _basket_post(cfg, date, live, key)
            if post is None:
                continue
        if slot == ask.SLOT:
            post = ask.build(cfg, date)
        if slot == "C" and post is None and tiktok_only(cfg, slot):
            # Keep evergreen posts as the safety net for A and B; the TikTok-only slot
            # only runs when the calendar has a post written for it.
            ledger.log(date=str(date), slot=slot, event="no_post", detail="no calendar post for TikTok slot C")
            continue
        if slot == "C" and post is None:
            post, _ = _pick_evergreen(cfg, ledger, "carousel", today, used_today)
        if post is not None and c_as_photos(cfg, slot, post):
            post = posts.reel_as_carousel(post)
        swapped_from, swap_reason = None, None
        if post is not None and not is_clip:
            res = verify.check(post, cfg, today)
            if res.status == "needs_approval":
                _queue_for_approval(post, res, live)
                alerts.send("Needs your decision",
                            f"{post['id']} is held: {'; '.join(res.needs_approval)}. "
                            f"An evergreen post will fill {key}. Approve in data/approvals.yaml.", live)
                swapped_from, swap_reason = post["id"], "held for footage approval"
                post = None
            elif not res.ok:
                swapped_from, swap_reason = post["id"], "; ".join(res.errors)
                alerts.send("Swapped to evergreen", f"{post['id']} failed verification for {key}: {swap_reason}",
                            live, "info")
                post = None
            elif why := variety.problem(cfg, ledger, post, date, key):
                swapped_from, swap_reason = post["id"], why
                alerts.send("Swapped to evergreen", f"{post['id']} breaks the variety rule for {key}: {why}", live, "info")
                post = None
        if post is None:
            fmt = "reel" if slot == "A" else "carousel"
            post, left = _pick_evergreen(cfg, ledger, fmt, today, used_today, date)
            if post is None:
                alerts.send("Slot skipped", f"No verified post or evergreen left for {key}. Feed will skip this slot.",
                            live, "error")
                ledger.put(key, state="skipped", post_id=None)
                ledger.log(date=str(date), slot=slot, event="skipped", detail="no verified content")
                continue
            if left < cfg["min_evergreen_queue"]:
                alerts.send("Evergreen queue low", f"Only {left} verified evergreen posts remain (min "
                            f"{cfg['min_evergreen_queue']}). Add more in content/evergreen/.", live)
        used_today.add(post["id"])
        idx, why = hooks.choose(post)
        post = dict(post, chosen_hook=idx)
        out_dir = OUT / ("live" if live else "dryrun") / str(date) / slot
        if out_dir.exists():
            shutil.rmtree(out_dir)
        mcfg = cfg.get("music", {})
        track = render.pick_track(f"{date}:{slot}") if mcfg.get("enabled", True) else None
        kind = post["format"]
        if kind == "carousel" and slot not in ("W", "K", ask.SLOT, grids.SLOT) and track and post.get("style") != "tiers" and render.slideshow_ok(post) and _slideshow_day(cfg, n, slot):
            kind = "slideshow"
        if kind == "reel":
            media = _render_narrated(cfg, post if post.get("style") in FORMAT_STYLES else with_keyword_end(cfg, post), out_dir, engine, track if mcfg.get("under_voice", True) else None,
                                     live, today, key)
            files = [media["video"]]
        elif kind == "slideshow":
            media = render.render_slideshow(with_keyword_end(cfg, post), out_dir, track,
                                            float(mcfg.get("slideshow_db", -6)))
            files = [media["video"]]
        else:
            media = render.render_carousel(post, out_dir)
            files = media["images"]
        publish_format = "carousel" if kind == "carousel" else "reel"
        ai_voice = kind == "reel" and not post.get("music_only")
        mentions = autotag.find(post)
        manifest = {
            "key": key, "date": str(date), "slot": slot, "post_id": post["id"], "format": publish_format,
            "series": post.get("series"), "topic": post.get("topic"), "hook_index": idx, "hook_reason": why,
            "hook": post["hooks"][idx], "hook_options": post["hooks"], "caption": caption_text(dict(post, format=publish_format, ai_voice=ai_voice, auto_mentions=mentions), cfg.get("buffer_plan", "free"),
                                                                           link_cta(cfg, post)),
            "kind": kind, "ai_voice": ai_voice,
            "first_comment": post.get("first_comment") if cfg.get("buffer_plan") == "essentials" else None, "cta": cta_text(dict(post, format=publish_format)),
            "beats": post.get("beats"), "slides": post.get("slides"), "sources": post.get("claims"),
            "keyword_line": link_cta(cfg, post), "keyword_line_tiktok": keyword_line(cfg, post, "tiktok"),
            "files": files, "due_at_utc": due_at_utc(cfg, date, slot), "content_hash": posts.content_hash(post),
            "swapped_from": swapped_from, "swap_reason": swap_reason, "media": media,
        }
        if post.get("tiktok_text"):
            manifest["tiktok_text"] = post["tiktok_text"]
        if slot == "W" and kind == "carousel":
            manifest["user_tags"] = weekend.user_tags(post)
        elif mentions:
            manifest["mentions"] = mentions
            if kind == "carousel":
                manifest["user_tags"] = autotag.slide_tags(dict(post, auto_mentions=mentions))
        (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=1, default=str))
        mdir = (DATA if live else DATA / "dryrun") / "manifests"
        mdir.mkdir(parents=True, exist_ok=True)
        mpath = mdir / f"{date}-{slot}.json"
        mpath.write_text(json.dumps(manifest, indent=1, default=str))
        ledger.put(key, state="prepared", post_id=post["id"], manifest=_rel(mpath),
                   content_hash=manifest["content_hash"], due_at_utc=manifest["due_at_utc"])
        ledger.log(date=str(date), slot=slot, post_id=post["id"], format=kind, series=post.get("series"),
                   event="prepared", due_at_utc=manifest["due_at_utc"], hook=manifest["hook"]["screen"],
                   content_hash=manifest["content_hash"], detail=f"swapped_from={swapped_from}" if swapped_from else "")
        manifests.append(manifest)
    stories.prepare(cfg, date, live, OUT / ("live" if live else "dryrun"))
    return manifests


def with_user_tags(assets: list[dict], tags: list[list[dict]] | None) -> list[dict]:
    """Add Instagram user tags (handle, x, y) to each image asset; Buffer passes them to Instagram."""
    if not tags or not any(tags):
        return assets
    out = []
    for i, a in enumerate(assets):
        t = tags[i] if i < len(tags) else []
        if t and "image" in a:
            img = dict(a["image"])
            img["metadata"] = dict(img.get("metadata") or {}, altText=(img.get("metadata") or {}).get("altText", ""),
                                   userTags=t)
            a = {"image": img}
        out.append(a)
    return out


def _weekend_post(cfg, date: dt.date, live: bool, key: str) -> dict | None:
    """Build the Friday 'Open this weekend' post, or log + alert why there is none this week."""
    ledger = Ledger(live)
    try:
        post = weekend.build(cfg, date)
    except Exception as err:  # bad map data must not stop the other slots
        alerts.send("Weekend post failed", f"{key}: could not build the 'Open this weekend' post: {err}", live)
        ledger.log(date=str(date), slot="W", event="no_post", detail=f"weekend build error: {err}")
        return None
    sat = date + dt.timedelta(days=1)
    stale = [s["id"] for s in weekend.pick(cfg, date)["stale"]]
    # The daily run looks 7 days ahead and the map gets re-checked midweek, so only alert when the
    # Friday is close; earlier runs just log and try again the next day (no ledger entry is written).
    close = (date - dt.date.today()).days <= 2
    if post is None:
        if close:
            alerts.send("No weekend post this Friday",
                        f"{key}: fewer than {(cfg.get('weekend') or {}).get('min_spots', 4)} market-map spots open "
                        f"{sat} were checked within {weekend.max_age(cfg, sat)} days. Re-check site/map/spots.js"
                        + (f" (stale: {', '.join(stale)})" if stale else "") + ".", live)
        ledger.log(date=str(date), slot="W", event="no_post", detail="not enough fresh market-map spots")
        return None
    if stale and close:
        alerts.send("Weekend post left out stale spots",
                    f"{key}: {', '.join(stale)} are open {sat} weekend but were last checked more than "
                    f"{weekend.max_age(cfg, sat)} days before it, so the post skips them. Re-check them in "
                    "site/map/spots.js.", live, "info")
    return post


def _basket_post(cfg, date: dt.date, live: bool, key: str) -> dict | None:
    """Build the weekly basket post, or log + alert why there is none this week."""
    ledger = Ledger(live)
    try:
        post = basket.build(cfg, date)
    except Exception as err:  # bad basket data must not stop the other slots
        alerts.send("Basket post failed", f"{key}: could not build the weekly basket post: {err}", live)
        ledger.log(date=str(date), slot="K", event="no_post", detail=f"basket build error: {err}")
        return None
    if post is None:
        # The daily run looks 7 days ahead and the prices are checked on Sundays, so only alert
        # on the last run before the post (no ledger entry is written; the next run tries again).
        if (date - dt.date.today()).days <= 1:
            b = cfg.get("basket") or {}
            alerts.send("No basket post this week",
                        f"{key}: no basket prices checked within {b.get('max_age_days', 4)} days at "
                        f"{b.get('min_stores', 3)}+ stores. Run the weekly price check (docs/basket.md).", live)
        ledger.log(date=str(date), slot="K", event="no_post", detail="no fresh basket prices")
    return post


def media_urls(cfg, manifest, live) -> list[str]:
    if not live:
        return [Path(f).resolve().as_uri() for f in manifest["files"]]
    base = cfg["media_base_url"]
    if not base:
        raise PublishError("media_base_url is not set")
    return [f"{base}/media/{manifest['date']}/{manifest['slot']}/{Path(f).name}" for f in manifest["files"]]


def url_reachable(url: str) -> bool:
    if url.startswith("file://"):
        return Path(url[7:]).exists()
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status == 200
    except Exception:
        return False


def _tiktok_payload(manifest, urls, cfg: dict | None = None) -> tuple[str, list, dict]:
    """Caption, assets and settings for TikTok: videos as videos, carousels as photo posts (max 10).
    TikTok's AI label follows config tiktok_ai_label (off since Dec 8 2026, John: no "AI-generated" on TikTok)."""
    video = manifest["format"] == "reel"
    ai = bool((cfg or {}).get("tiktok_ai_label", False) and manifest.get("ai_voice", video))
    text = tiktok_text(manifest)
    title = manifest["hook"]["screen"][:90]
    if video:
        assets = assets_for({"format": "reel"}, urls, manifest["media"].get("thumbnail_offset_ms", 500))
        return text, assets, {"tiktok": {"isAiGenerated": ai, "title": title}}
    return text, assets_for({"format": "carousel"}, urls[:10], alts=slide_alts(manifest)[:10]), {"tiktok": {"title": title}}


def queue_room(cfg, ledger, network: str, now: dt.datetime | None = None) -> int:
    """Free spots left in Buffer's queue for one channel. Buffer Free holds 10 scheduled posts per channel,
    and every Story counts, so the pipeline counts its own queued posts from the ledger before adding one."""
    cap = int(cfg.get("buffer_queue_cap") or (10 if cfg.get("buffer_plan", "free") == "free" else 2000))
    now_s = (now or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    n = 0
    for e in ledger.entries.values():
        if not isinstance(e, dict):
            continue
        tt_post = e.get("channel") == "tiktok"
        if e.get("state") == "scheduled" and (e.get("due_at_utc") or "") > now_s and tt_post == (network == "tiktok"):
            n += 1
        if network == "tiktok" and e.get("tiktok_id") and not e.get("tiktok_permalink") \
                and (e.get("tiktok_due_utc") or e.get("due_at_utc") or "") > now_s:
            n += 1
    return cap - n


def defer_full(cfg, ledger, key, e, network, live) -> None:
    """Leave a post prepared for the next run when the Buffer queue is full; alert only if it's close."""
    date, slot = key[:10], key[11:]
    ledger.log(date=date, slot=slot, post_id=e.get("post_id"), event="deferred_queue_full", detail=network)
    due = dt.datetime.fromisoformat(e["due_at_utc"].replace("Z", "+00:00"))
    if due - dt.datetime.now(dt.timezone.utc) < dt.timedelta(hours=13):
        alerts.send("Buffer queue full", f"{key} ({e.get('post_id')}) is due within 13 hours but the {network} queue "
                    "in Buffer is full. Free a spot in Buffer or it will miss its time.", live, "error")


def _tiktok(cfg, ledger, client, key, e, manifest, urls, live) -> None:
    """Mirror a post to TikTok in the same slot. A TikTok failure alerts but never blocks Instagram."""
    channel = cfg.get("buffer_tiktok_channel_id")
    if not channel or e.get("tiktok_id") or e.get("channel") == "tiktok":
        return
    date, slot = key[:10], key[11:]
    if queue_room(cfg, ledger, "tiktok") <= 0:
        ledger.log(date=date, slot=slot, post_id=e.get("post_id"), event="deferred_queue_full",
                   detail="tiktok copy; next run adds it")
        return
    text, assets, meta, as_video = tiktok_fallback.tiktok_payload(cfg, ledger, manifest, urls, live)
    tt_due = tiktok_due_utc(cfg, dt.date.fromisoformat(date), slot)
    if tt_due <= dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"):
        tt_due = manifest["due_at_utc"]  # TikTok's hour already passed today: go out with Instagram
    try:
        res = client.create(channel, text, tt_due, assets, meta, _sched(cfg, "tiktok", manifest))
    except PublishError as err:
        alerts.send("TikTok upload failed", f"{key} ({e.get('post_id')}): {err}. Instagram is unaffected.", live)
        ledger.log(date=date, slot=slot, post_id=e.get("post_id"), event="tiktok_failed", detail=str(err))
        return
    ledger.put(key, tiktok_id=res["id"], tiktok_due_utc=tt_due, tiktok_by_hand=sound_by_hand(cfg, "tiktok", manifest),
               tiktok_as_video=as_video)
    ledger.log(date=date, slot=slot, post_id=e.get("post_id"), event="tiktok_scheduled", buffer_id=res["id"],
               due_at_utc=tt_due, detail="video (TikTok photo outage)" if as_video else "")


def schedule(cfg, date: dt.date, live: bool, client, org_id: str | None = None, retries: int = 2) -> None:
    """Hand prepared posts to Buffer. Never creates the same slot twice."""
    ledger = Ledger(live)
    if cfg.get("paused"):
        ledger.log(date=str(date), event="paused", detail="schedule skipped")
        return
    for slot in slots_for(cfg, date):
        key = f"{date}:{slot}"
        e = ledger.get(key)
        if not e or e.get("state") in (None, "skipped", "cancelled"):
            continue
        if e["state"] in ("scheduled", "published"):
            ledger.log(date=str(date), slot=slot, post_id=e["post_id"], event="skip_duplicate",
                       buffer_id=e.get("buffer_id"), detail="already in Buffer")
            if e["state"] == "scheduled" and cfg.get("buffer_tiktok_channel_id") and not e.get("tiktok_id"):
                m = load_manifest(e["manifest"])  # TikTok switched on after this post was queued
                u = media_urls(cfg, m, live)
                if all(url_reachable(x) for x in u):
                    _tiktok(cfg, ledger, client, key, e, m, u, live)
            continue
        manifest = load_manifest(e["manifest"])
        tt_only = tiktok_only(cfg, slot)
        channel = cfg["buffer_tiktok_channel_id"] if tt_only else (cfg.get("buffer_channel_id") or "dry-channel")
        text = tiktok_text(manifest) if tt_only else manifest["caption"]
        if e["state"] == "pending":
            found = client.find_existing(org_id, channel, manifest["due_at_utc"], text)
            if found:
                ledger.put(key, state="scheduled", buffer_id=found["id"])
                ledger.log(date=str(date), slot=slot, post_id=e["post_id"], event="reconciled",
                           buffer_id=found["id"], detail="found existing Buffer post after interrupted run")
                continue
        urls = media_urls(cfg, manifest, live)
        bad = [u for u in urls if not url_reachable(u)]
        if bad:
            alerts.send("Media not reachable", f"{key}: {bad[0]} is not reachable; post not scheduled.", live, "error")
            ledger.log(date=str(date), slot=slot, post_id=e["post_id"], event="failed", detail="media unreachable")
            continue
        if not e.get("replaces") and queue_room(cfg, ledger, "tiktok" if tt_only else "instagram") <= 0:
            defer_full(cfg, ledger, key, e, "tiktok" if tt_only else "instagram", live)
            continue
        if e.get("replaces"):
            if not _retire_old_post(ledger, client, key, e, date, slot):
                continue
        post = {"format": manifest["format"], "first_comment": manifest.get("first_comment"),
                "ai_voice": manifest.get("ai_voice", manifest["format"] == "reel")}
        ledger.put(key, state="pending")
        last_err = None
        for attempt in range(retries + 1):
            try:
                if attempt:
                    found = client.find_existing(org_id, channel, manifest["due_at_utc"], text)
                    if found:
                        res = found
                        break
                if tt_only:
                    _, tt_assets, tt_meta, _ = tiktok_fallback.tiktok_payload(cfg, ledger, manifest, urls, live)
                    res = client.create(channel, text, manifest["due_at_utc"], tt_assets, tt_meta,
                                        _sched(cfg, "tiktok", manifest))
                else:
                    assets = assets_for(post, urls, manifest["media"].get("thumbnail_offset_ms", 500),
                                        alts=slide_alts(manifest))
                    tags = manifest.get("user_tags") if attempt == 0 else None
                    try:
                        res = client.create(channel, manifest["caption"], manifest["due_at_utc"],
                                            with_user_tags(assets, tags), ig_metadata(post, cfg.get("ai_disclosure", True)),
                                            _sched(cfg, "instagram", manifest))
                    except PublishError as err:
                        if not any(tags or []):
                            raise
                        # A tag Instagram or Buffer refuses must not cost the post: queue it untagged.
                        ledger.log(date=str(date), slot=slot, post_id=e["post_id"], event="user_tags_dropped",
                                   detail=str(err)[:300])
                        res = client.create(channel, manifest["caption"], manifest["due_at_utc"], assets,
                                            ig_metadata(post, cfg.get("ai_disclosure", True)),
                                            _sched(cfg, "instagram", manifest))
                break
            except PublishError as err:
                last_err = err
                ledger.log(date=str(date), slot=slot, post_id=e["post_id"], event="attempt_failed",
                           detail=f"attempt {attempt + 1}: {err}")
        else:
            ledger.put(key, state="failed", error=str(last_err))
            alerts.send("Upload failed", f"{key} ({e['post_id']}) failed after {retries + 1} attempts: {last_err}",
                        live, "error")
            ledger.log(date=str(date), slot=slot, post_id=e["post_id"], event="failed", detail=str(last_err))
            continue
        ledger.put(key, state="scheduled", buffer_id=res["id"], channel="tiktok" if tt_only else "instagram",
                   by_hand=sound_by_hand(cfg, "tiktok" if tt_only else "instagram", manifest))
        ledger.log(date=str(date), slot=slot, post_id=e["post_id"], format=manifest["format"],
                   series=manifest.get("series"), event="scheduled", buffer_id=res["id"],
                   due_at_utc=manifest["due_at_utc"], hook=manifest["hook"]["screen"],
                   content_hash=manifest["content_hash"])
        _tiktok(cfg, ledger, client, key, ledger.get(key), manifest, urls, live)
    stories.schedule(cfg, date, live, client)


def _live_copy(cfg, client, org_id, e) -> dict | None:
    """The Instagram post that went live although Buffer shows this one as failed, if any."""
    if e.get("channel", "instagram") != "instagram" or not hasattr(client, "find_live_copy"):
        return None
    try:
        text = load_manifest(e["manifest"])["caption"]
        return client.find_live_copy(org_id, cfg.get("buffer_channel_id") or "dry-channel", text,
                                     e["due_at_utc"], exclude=e.get("buffer_id"))
    except (PublishError, KeyError, OSError, ValueError):
        return None


def _mark_recovered(ledger, key, e, copy, error) -> None:
    ledger.put(key, state="published", permalink=copy["externalLink"], sent_at=copy.get("sentAt"),
               live_buffer_id=copy["id"], buffer_error=error, first_comment_pending=True)
    ledger.log(date=key[:10], slot=key[11:], post_id=e["post_id"], event="published",
               buffer_id=copy["id"], permalink=copy["externalLink"],
               detail=f"Buffer showed an error ({error}) but Instagram published it")


def confirm(cfg, live: bool, client, now: dt.datetime | None = None, grace_min: int = 30,
            org_id: str | None = None) -> None:
    """After posting time: verify publication, record the permalink, alert on problems."""
    ledger = Ledger(live)
    now = now or dt.datetime.now(dt.timezone.utc)
    from . import stories
    stories.poll_reminders(cfg, live, now)
    ledger = Ledger(live)
    tiktok_fallback.retry_pending(cfg, ledger, client, live, now)
    for key, e in list(ledger.entries.items()):
        # A post marked failed in the last 3 days may still have gone live (see _live_copy).
        if e.get("state") == "failed" and e.get("due_at_utc") and e.get("buffer_id") and e.get("manifest"):
            due = dt.datetime.fromisoformat(e["due_at_utc"].replace("Z", "+00:00"))
            if now - due < dt.timedelta(days=3):
                copy = _live_copy(cfg, client, org_id, e)
                if copy:
                    _mark_recovered(ledger, key, e, copy, e.get("error"))
                    continue
        if e.get("tiktok_id") and not e.get("tiktok_permalink") and e.get("due_at_utc"):
            if now >= dt.datetime.fromisoformat((e.get("tiktok_due_utc") or e["due_at_utc"]).replace("Z", "+00:00")):
                try:
                    tp = client.get(e["tiktok_id"])
                except PublishError:
                    tp = {}
                if tp.get("status") == "sent" and tp.get("externalLink"):
                    ledger.put(key, tiktok_permalink=tp["externalLink"])
                    ledger.log(date=key[:10], slot=key[11:], post_id=e.get("post_id"), event="tiktok_published",
                               buffer_id=e["tiktok_id"], permalink=tp["externalLink"])
                elif tp.get("status") == "error":
                    # re-sent as a video when TikTok refuses photo posts (tiktok_fallback); alerts if it can't be
                    tiktok_fallback.handle_failure(cfg, ledger, client, key, e,
                                                   (tp.get("error") or {}).get("message") or "", live, now)
        if e.get("state") != "scheduled":
            continue
        due = dt.datetime.fromisoformat(e["due_at_utc"].replace("Z", "+00:00"))
        if now < due:
            continue
        p = client.get(e["buffer_id"])
        if p.get("status") == "scheduled" and p.get("dueAt"):
            # The post was moved in Buffer (by hand or by Buffer): follow Buffer's time, no false alarm.
            b_due = dt.datetime.fromisoformat(p["dueAt"].replace("Z", "+00:00"))
            if b_due > due:
                ledger.put(key, due_at_utc=p["dueAt"])
                ledger.log(date=key[:10], slot=key[11:], post_id=e["post_id"], event="due_moved",
                           buffer_id=e["buffer_id"], detail=p["dueAt"])
                continue
        if p["status"] == "sent" and (p.get("externalLink") or e.get("kind") == "story" or e.get("by_hand")):
            ledger.put(key, state="published", permalink=p.get("externalLink"), sent_at=p.get("sentAt"))
            ledger.log(date=key[:10], slot=key[11:], post_id=e["post_id"], event="published",
                       buffer_id=e["buffer_id"], permalink=p.get("externalLink"))
        elif p["status"] == "error" and (copy := _live_copy(cfg, client, org_id, e)):
            _mark_recovered(ledger, key, e, copy, (p.get("error") or {}).get("message"))
        elif p["status"] == "error" and e.get("channel") == "tiktok":
            ledger.log(date=key[:10], slot=key[11:], post_id=e["post_id"], event="failed", buffer_id=e["buffer_id"])
            tiktok_fallback.handle_failure(cfg, ledger, client, key, e, (p.get("error") or {}).get("message") or "",
                                           live, now)
        elif p["status"] == "error":
            ledger.put(key, state="failed", error=(p.get("error") or {}).get("message"))
            alerts.send("Post failed", f"{key} ({e['post_id']}) failed in Buffer: {(p.get('error') or {}).get('message')}",
                        live, "error")
            ledger.log(date=key[:10], slot=key[11:], post_id=e["post_id"], event="failed", buffer_id=e["buffer_id"])
        elif e.get("poll") or e.get("by_hand"):
            # Reminder-mode Story or carousel (John adds a sound in the app): posted by hand. No late alarm.
            if now - due > dt.timedelta(hours=18):
                ledger.put(key, state="missed")
                ledger.log(date=key[:10], slot=key[11:], post_id=e["post_id"], event="missed",
                           buffer_id=e["buffer_id"], detail="poll Story not posted by hand")
        elif now - due > dt.timedelta(minutes=grace_min):
            alerts.send("Post late", f"{key} ({e['post_id']}) is still '{p['status']}' {grace_min}+ min after due.", live)


def _voice_tag(cfg) -> tuple[str, str | None]:
    engine = tts.resolve_engine(cfg["voice"])
    return engine, (tts.current_voice_id(cfg["voice"]) if engine in tts.PAID_ENGINES else None)


def revoice(cfg, live: bool, client, now: dt.datetime | None = None, lead_min: int = 90) -> list[str]:
    """Mark queued narrated Reels whose voice differs from the current voice for re-rendering.

    The old Buffer post stays queued until the new render is hosted and ready; schedule()
    then deletes it and queues the new one in the same slot. Returns the dates to re-prepare.
    """
    if cfg.get("paused"):
        return []
    engine, vid = _voice_tag(cfg)
    now = now or dt.datetime.now(dt.timezone.utc)
    ledger = Ledger(live)
    dates = set(prune(cfg, ledger, client, now, lead_min))
    for key, e in list(ledger.entries.items()):
        if e.get("state") not in ("scheduled", "prepared") or not e.get("manifest") or not e.get("buffer_id"):
            continue
        if e["state"] == "prepared" and not e.get("replaces"):
            continue
        if clips.is_clip_slot(key[11:]):
            continue  # clips are music-only on purpose: nothing to re-voice
        manifest = load_manifest(e["manifest"])
        moved = (_weekend_changed(cfg, key, manifest) if key.endswith(":W")
                 else _basket_changed(cfg, key, manifest) if key.endswith(":K")
                 else _ask_changed(cfg, key, manifest) if key.endswith(":" + ask.SLOT)
                 else _calendar_moved(cfg, key, e, manifest) or _slides_changed(key, e, manifest))
        if not moved:
            moved = _format_switched(cfg, key, manifest)
        if not moved and (why := _needs_by_hand(cfg, e, manifest)):
            moved = f"{e.get('post_id')} ({why})"
        if not moved:
            if manifest.get("format") != "reel":
                continue
            media = manifest.get("media", {})
            if manifest.get("kind", "reel") == "slideshow":
                if media.get("style", render.STYLE) == render.STYLE:
                    continue  # slideshows have no voice; only a new look (e.g. the keyword end card) re-renders them
            elif manifest.get("kind", "reel") != "reel":
                continue
            ok_ids = set(tts.voice_pool(cfg["voice"])) | {vid}
            same_voice = media.get("voice_engine", "kokoro") == engine and media.get("voice_id") in ok_ids
            wants_photos = bool(os.environ.get("PIXABAY_API_KEY")) and not media.get("photo_search")
            old_style = media.get("style") != render.STYLE
            if same_voice and not wants_photos and not old_style:
                continue
        due = dt.datetime.fromisoformat(manifest["due_at_utc"].replace("Z", "+00:00"))
        if due - now < dt.timedelta(minutes=lead_min):
            continue  # too close to posting time; leave it alone
        try:
            status = client.get(e["buffer_id"]).get("status")
        except PublishError:
            status = None
        if status != "scheduled":
            continue
        ledger.put(key, state="revoice", replaces=e.get("replaces") or e["buffer_id"])
        ledger.log(date=key[:10], slot=key[11:], post_id=e.get("post_id"), event="revoice_marked",
                   buffer_id=e["buffer_id"],
                   detail=(f"calendar now has {moved}" if moved else "new look" if same_voice and old_style
                           else "add photos" if same_voice else f"old voice {media.get('voice_engine', 'kokoro')} -> {engine}"))
        dates.add(key[:10])
    return sorted(dates)


def _gone(cfg, key: str, e: dict) -> str | None:
    """Why a queued post should leave Buffer with nothing planned in its place, or None."""
    date, slot, pid = dt.date.fromisoformat(key[:10]), key[11:], e.get("post_id")
    if slot not in slots_for(cfg, date):
        return f"slot {slot} is switched off"
    if clips.is_clip_slot(slot):
        return None if any(c["id"] == pid for c in clips.load_all()) else "clip retired"
    if slot == grids.SLOT:
        return None if any(g["id"] == pid for g in grids.load_all()) else "grid retired"
    if slot in ("A", "B", "C") and (n := day_number(cfg, date)):
        if posts.for_slot(n, slot) is None and all(p["id"] != pid for p in posts.calendar_posts() + posts.evergreen_posts()):
            return "post retired"
    return None


def prune(cfg, ledger, client, now: dt.datetime, lead_min: int = 90) -> list[str]:
    """Take queued posts out of Buffer when their clip, grid or post was retired or their slot was switched off
    (Jan 1 2027: until then only calendar changes reached posts that were already queued). Slots that are still on
    fill again in this run's prepare step. Returns the dates touched."""
    dates = set()
    soon = (now + dt.timedelta(minutes=lead_min)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    for key, e in list(ledger.entries.items()):
        if not isinstance(e, dict) or not re.match(r"\d{4}-\d\d-\d\d:", key) or e.get("kind") == "story":
            continue
        if e.get("state") not in ("scheduled", "prepared") or (e.get("due_at_utc") or "") <= soon:
            continue
        why = _gone(cfg, key, e)
        if not why:
            continue
        kept, failed = False, False
        for pid in {e.get("buffer_id"), e.get("replaces"), e.get("tiktok_id")} - {None}:
            try:
                status = client.get(pid).get("status")
            except PublishError:
                continue  # already gone from Buffer
            if status in ("sent", "sending"):
                kept = kept or pid == e.get("buffer_id")
                continue
            try:
                client.delete(pid)
            except PublishError:
                failed = True
        if kept or failed:
            continue  # the next run tries again
        ledger.put(key, state="cancelled", buffer_id=None, tiktok_id=None, replaces=None)
        ledger.log(date=key[:10], slot=key[11:], post_id=e.get("post_id"), event="pruned", buffer_id=e.get("buffer_id"),
                   detail=why)
        dates.add(key[:10])
    return sorted(dates)


def _format_switched(cfg, key, manifest) -> str | None:
    """A queued post whose format the config now changes: a slot C Reel that should go out as TikTok photos,
    or a music slideshow Reel when slideshows are off (carousels then go out as photo posts)."""
    slot = key[11:]
    if manifest.get("kind") == "reel" and tiktok_only(cfg, slot) and cfg.get("tiktok_c_photos"):
        try:
            post = posts.find(manifest["post_id"])
        except KeyError:
            return None
        if c_as_photos(cfg, slot, post):
            return manifest["post_id"] + " (TikTok photo carousel)"
    if manifest.get("kind") == "slideshow" and str(cfg.get("music", {}).get("slideshow", "alternate")).lower() == "off":
        return manifest["post_id"] + " (photo carousel, slideshows off)"
    return None


def _needs_by_hand(cfg, e, manifest) -> str | None:
    """A queued carousel whose Buffer publishing mode no longer matches music.sound_by_hand.

    Covers both directions: queued automatic before sound_by_hand was switched on, and queued as a
    notification (reminder) after it was switched off (Dec 15 2026: reminders failed with no phone
    linked to Buffer). Returns the reason, or None when the mode already matches.
    """
    net = e.get("channel") or "instagram"
    if sound_by_hand(cfg, net, manifest) != bool(e.get("by_hand")):
        return "add a sound by hand" if sound_by_hand(cfg, net, manifest) else "publish automatically"
    if e.get("tiktok_id") and sound_by_hand(cfg, "tiktok", manifest) != bool(e.get("tiktok_by_hand")):
        return "add a sound by hand" if sound_by_hand(cfg, "tiktok", manifest) else "publish automatically"
    return None


def _weekend_changed(cfg, key, manifest) -> str | None:
    """A queued weekend post whose map data changed since (a closure, new hours) gets rebuilt."""
    try:
        post = weekend.build(cfg, dt.date.fromisoformat(key[:10]))
    except Exception:
        return None
    if post is None or posts.content_hash(post) == manifest.get("content_hash"):
        return None
    return post["id"] + " (map data changed)"


def _basket_changed(cfg, key, manifest) -> str | None:
    """A queued basket post whose prices were corrected since gets rebuilt."""
    try:
        post = basket.build(cfg, dt.date.fromisoformat(key[:10]))
    except Exception:
        return None
    if post is None or posts.content_hash(post) == manifest.get("content_hash"):
        return None
    return post["id"] + " (basket prices changed)"


def _ask_changed(cfg, key, manifest) -> str | None:
    """A queued Ask Austin post whose text in content/ask.yaml changed since gets rebuilt."""
    try:
        post = ask.build(cfg, dt.date.fromisoformat(key[:10]))
    except Exception:  # noqa: BLE001
        return None
    if post is None or posts.content_hash(post) == manifest.get("content_hash"):
        return None
    return post["id"] + " (question changed)"


def _slides_changed(key, e, manifest) -> str | None:
    """A queued carousel whose slides were rewritten since (e.g. new generated food photos) gets rebuilt."""
    if manifest.get("format") != "carousel" or manifest.get("kind") != "carousel" or key[11:] in ("W", "K", ask.SLOT):
        return None
    try:
        post = grids.find(e.get("post_id")) if key[11:] == grids.SLOT else posts.find(e.get("post_id"))
    except Exception:  # noqa: BLE001
        return None
    if not post or not manifest.get("slides") or post.get("slides") == manifest.get("slides"):
        return None
    return post["id"] + " (slides changed)"


def _calendar_moved(cfg, key, e, manifest) -> str | None:
    """Post id the calendar now puts in this queued slot, if it differs from what is queued.

    Lets a reshuffled calendar replace already-queued posts. Slots that fell back to an
    evergreen post because the calendar post failed checks are left alone.
    """
    try:
        n = day_number(cfg, dt.date.fromisoformat(key[:10]))
    except (ValueError, KeyError):
        return None
    if not n:
        return None
    cal = posts.for_slot(n, key[11:])
    if cal is None or cal["id"] == e.get("post_id"):
        return None
    if manifest.get("swapped_from") == cal["id"]:
        # The calendar post failed checks earlier. Swap it back in once its evidence is fixed.
        day = dt.date.fromisoformat(key[:10])
        if not verify.check(cal, cfg, day).ok:
            return None
    return cal["id"]


def _retire_old_post(ledger, client, key, e, date, slot) -> bool:
    """Delete the old-voice Buffer post before queuing its replacement. False = keep the old one."""
    old = e["replaces"]
    try:
        status = client.get(old).get("status")
    except PublishError:
        status = "missing"
    if status in ("sent", "sending"):
        ledger.put(key, state="scheduled", buffer_id=old, replaces=None)
        ledger.log(date=str(date), slot=slot, post_id=e.get("post_id"), event="revoice_skipped",
                   buffer_id=old, detail=f"old post already {status}")
        return False
    if status != "missing":
        client.delete(old)
    if e.get("tiktok_id"):
        try:
            if client.get(e["tiktok_id"]).get("status") not in ("sent", "sending"):
                client.delete(e["tiktok_id"])
        except PublishError:
            pass
    ledger.put(key, replaces=None, buffer_id=None, tiktok_id=None)
    ledger.log(date=str(date), slot=slot, post_id=e.get("post_id"), event="revoice_replaced", buffer_id=old,
               detail="old-voice post removed; new render queued next")
    return True


def cancel(cfg, live: bool, client, date: str | None = None, all_future: bool = False) -> list[str]:
    """Remove queued posts from Buffer and mark them cancelled."""
    ledger = Ledger(live)
    done = []
    for key, e in list(ledger.entries.items()):
        if e.get("state") not in ("scheduled", "pending", "prepared"):
            continue
        if date and not key.startswith(date):
            continue
        if not date and not all_future:
            continue
        for pid in (e.get("buffer_id"), e.get("tiktok_id")):
            if pid:
                client.delete(pid)
        ledger.put(key, state="cancelled")
        ledger.log(date=key[:10], slot=key[11:], post_id=e["post_id"], event="cancelled", buffer_id=e.get("buffer_id"))
        done.append(key)
    return done
