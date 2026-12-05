"""Daily Instagram Stories, made from that day's feed posts. Runs hands-free through Buffer.

Three frames a day (times in config.yaml, stories.times):
  S1  new Reel nudge: the noon Reel's cover with "New Reel".
  S2  quiz: "Guess the price" (from a labels slide) or "Myth or fact?" (from a myth_fact slide),
      or a "Tonight at 6" teaser of the carousel. Viewers answer by replying to the Story.
  S3  reveal: the quiz answer plus the new carousel's cover.

Every number and claim comes from the day's posts, which already passed verify.check.
Buffer's API can't add interactive stickers (polls, quizzes, sliders). With stories.poll: sticker
(the default), the TRUE/FALSE Story goes to Buffer as a reminder post: Buffer's app pings John at
stories.poll_time, he adds a Poll sticker in Instagram and shares it. confirm() also sends an ntfy
push about 20 minutes before. With stories.poll: reply, it posts automatically and asks for replies.
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw

from . import posts, render
from .brand import PALETTE, REEL_SIZE, fit_text, font, handle_tag, hexrgb, new_canvas, wordmark, wrap
from .ledger import Ledger
from .publisher import PublishError

W, H = REEL_SIZE
STORY_SLOTS = ("S1", "S2", "S3")


def enabled(cfg) -> bool:
    return bool((cfg.get("stories") or {}).get("enabled"))


def _shift(hhmm: str, minutes: int) -> str:
    h, m = map(int, hhmm.split(":"))
    t = min(h * 60 + m + minutes, 23 * 60 + 59)
    return f"{t // 60:02d}:{t % 60:02d}"


def times(cfg, date: dt.date) -> dict:
    """Reel nudge 20 min after slot A, quiz in the morning, answer 10 min after slot B."""
    from .pipeline import slot_time
    return {"S1": _shift(slot_time(cfg, date, "A"), 20),
            "S2": (cfg.get("stories") or {}).get("quiz_time", "07:30"),
            "S3": _shift(slot_time(cfg, date, "B"), 10)}


def _clock(hhmm: str) -> str:
    h, m = map(int, hhmm.split(":"))
    return f"{(h - 1) % 12 + 1}{':%02d' % m if m else ''} {'AM' if h < 12 else 'PM'}"


def _due(cfg, date: dt.date, hhmm: str) -> str:
    hh, mm = map(int, hhmm.split(":"))
    local = dt.datetime(date.year, date.month, date.day, hh, mm, tzinfo=ZoneInfo(cfg["timezone"]))
    return local.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def _manifest(ledger, date, slot):
    from .pipeline import load_manifest
    e = ledger.get(f"{date}:{slot}")
    if not e or not e.get("manifest") or e.get("state") in ("skipped", "cancelled", "failed"):
        return None
    try:
        return load_manifest(e["manifest"])
    except (OSError, ValueError):
        return None


def _post(post_id):
    try:
        return posts.find(post_id)
    except Exception:  # noqa: BLE001
        return None


def _unit(text: str) -> float | None:
    m = re.search(r"\$(\d+\.\d+)\s*/\s*oz", text or "")
    return float(m.group(1)) if m else None


# ------------------------------------------------------------------ frames
def _base(photo: Image.Image | None = None) -> Image.Image:
    if photo is None:
        return new_canvas(REEL_SIZE, "field")
    return render._shade(render._cover(photo.convert("RGB"), REEL_SIZE), 0.35, 0.6)


def _top(d, label, bg=None):
    render._pill(d, W // 2, 150, label, bg or PALETTE["butter"], PALETTE["ink"], size=40)


def _foot(d):
    handle_tag(d, 80, H - 300)


def _paste_card(img, card: Image.Image, y: int, width: int = 760):
    card = card.convert("RGB")
    h = round(card.height * width / card.width)
    card = card.resize((width, h), Image.LANCZOS)
    mask = Image.new("L", card.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, width, h), radius=36, fill=255)
    img.paste(card, ((W - width) // 2, y), mask)
    return y + h


def frame_reel(cover: Path) -> Image.Image:
    img = _base(Image.open(cover))
    d = ImageDraw.Draw(img)
    _top(d, "NEW REEL")
    render._centered(d, "Watch it on our page", font("black", 84), 84, W, H - 560, "#FFFFFF", stroke=5)
    _foot(d)
    return img


def frame_guess(products: list[dict], answer_at: str = "6 PM") -> Image.Image:
    img = new_canvas(REEL_SIZE, "field")
    d = ImageDraw.Draw(img)
    _top(d, "GUESS THE PRICE")
    y = render._centered(d, "Which costs less per ounce at H-E-B?", font("black", 92), 92, W, 330, PALETTE["cream"])
    y += 60
    for letter, p in zip("AB", products):
        d.rounded_rectangle((90, y, W - 90, y + 300), radius=36, fill=hexrgb(PALETTE["cream"]))
        d.ellipse((130, y + 90, 250, y + 210), fill=hexrgb(PALETTE["butter"]))
        lw = d.textlength(letter, font=font("black", 80))
        d.text((190 - lw / 2, y + 102), letter, font=font("black", 80), fill=PALETTE["ink"])
        fn = font("xbold", 50)
        yy = y + 60
        for ln in wrap(d, p["name"], fn, W - 420)[:3]:
            d.text((290, yy), ln, font=fn, fill=PALETTE["ink"])
            yy += 60
        d.text((290, yy + 6), p.get("size", ""), font=font("medium", 38), fill=PALETTE["ink"])
        y += 340
    render._centered(d, f"Reply A or B. Answer at {answer_at}.", font("bold", 56), 56, W, y + 40, PALETTE["butter"])
    _foot(d)
    return img


def frame_myth(statement: str, answer_at: str = "6 PM", poll: bool = True, answer_line: str = "") -> Image.Image:
    """TRUE or FALSE question. With poll=True the middle third stays empty for a Poll sticker."""
    img = new_canvas(REEL_SIZE, "field")
    d = ImageDraw.Draw(img)
    _top(d, "TRUE OR FALSE?")
    f, lines, size = fit_text(d, f"“{statement}”", "black", W - 180, 520 if poll else 700, start=120)
    y = 330 if poll else 520
    for ln in lines:
        lw = d.textlength(ln, font=f)
        d.text(((W - lw) / 2, y), ln, font=f, fill=PALETTE["cream"])
        y += int(size * 1.08)
    if poll:
        render._centered(d, answer_line or f"Vote below. Answer at {answer_at}.", font("bold", 56), 56, W, H - 520, PALETTE["butter"])
    else:
        render._centered(d, f"Reply T or F. Answer at {answer_at}.", font("bold", 56), 56, W, y + 80,
                         PALETTE["butter"])
    _foot(d)
    return img


def frame_teaser(hook: str, slide1: Path, at: str = "6 PM") -> Image.Image:
    img = new_canvas(REEL_SIZE, "field")
    d = ImageDraw.Draw(img)
    _top(d, f"TONIGHT AT {at}")
    y = render._centered(d, hook, font("black", 84), 84, W, 300, PALETTE["cream"])
    _paste_card(img, Image.open(slide1), y + 50, 720)
    _foot(d)
    return img


def frame_reveal(answer_kicker: str, answer: str, detail: str, slide1: Path) -> Image.Image:
    img = new_canvas(REEL_SIZE, "field")
    d = ImageDraw.Draw(img)
    _top(d, answer_kicker, PALETTE["tomato"] if answer_kicker in ("MYTH", "FALSE") else None)
    y = render._centered(d, answer, font("black", 76), 76, W, 270, "#FFFFFF")
    if detail:
        y = render._centered(d, detail, font("semi", 44), 44, W, y + 20, PALETTE["cream"])
    y = _paste_card(img, Image.open(slide1), y + 50, 600)
    render._centered(d, "New post is up. Send it to your H-E-B buddy.", font("bold", 48), 48, W, y + 40,
                     PALETTE["butter"])
    _foot(d)
    return img


def frame_new_post(slide1: Path) -> Image.Image:
    img = new_canvas(REEL_SIZE, "field")
    d = ImageDraw.Draw(img)
    _top(d, "NEW POST")
    y = _paste_card(img, Image.open(slide1), 300, 820)
    render._centered(d, "Send it to your H-E-B buddy.", font("bold", 56), 56, W, y + 60, PALETTE["butter"])
    _foot(d)
    return img


# ------------------------------------------------------------------ plan + prepare
def _mins(hhmm: str) -> int:
    h, m = map(int, hhmm.split(":"))
    return h * 60 + m


def _myth(manifest: dict) -> dict | None:
    """First myth_fact slide of a Reel's beats."""
    return next((b["slide"] for b in manifest.get("beats") or []
                 if (b.get("slide") or {}).get("type") == "myth_fact"), None)


def _reel_time(manifest: dict) -> str:
    from .config import load
    due = dt.datetime.fromisoformat(manifest["due_at_utc"].replace("Z", "+00:00"))
    return due.astimezone(ZoneInfo(load()["timezone"])).strftime("%H:%M")


def poll_mode(cfg) -> str:
    return (cfg.get("stories") or {}).get("poll", "sticker")


def build(ledger, date, answer_at: str = "6 PM", post_at: str = "6 PM",
          poll: bool = True, poll_at: str = "09:00") -> list[tuple[str, str, Image.Image, str]]:
    """[(slot, story_id, image, alt_text)] for the date, from its prepared A and B posts."""
    out = []
    ma, mb = _manifest(ledger, date, "A"), _manifest(ledger, date, "B")
    if ma and ma.get("media", {}).get("cover") and Path(ma["media"]["cover"]).exists():
        out.append(("S1", f"story-reel:{ma['post_id']}", frame_reel(Path(ma["media"]["cover"])),
                    f"New Reel: {ma['hook']['screen']}"))
    if not mb or mb.get("format") != "carousel" or not mb.get("files"):
        return out
    slide1 = Path(mb["files"][0])
    if not slide1.exists():
        return out
    slides = mb.get("slides") or []
    labels = next((s for s in slides if s.get("type") == "labels"), None)
    myth = next((s for s in slides if s.get("type") == "myth_fact"), None)
    hook = mb["hook"]["screen"]
    if labels and all(_unit(p.get("unit")) for p in labels["products"][:2]):
        prods = labels["products"][:2]
        win = min(prods, key=lambda p: _unit(p["unit"]))
        letter = "AB"[prods.index(win)]
        detail = " vs ".join(f"{p['price']} ({p['unit'].split('·')[0].strip()})" for p in prods)
        out.append(("S2", f"story-guess:{mb['post_id']}", frame_guess(prods, answer_at), "Guess the price: " +
                    " or ".join(p["name"] for p in prods)))
        out.append(("S3", f"story-reveal:{mb['post_id']}",
                    frame_reveal("ANSWER", f"{letter}: {win['name']}", detail, slide1),
                    f"Answer: {win['name']} costs less per ounce. {detail}"))
    elif myth:
        out.append(("S2", f"story-myth:{mb['post_id']}", frame_myth(myth["myth"], answer_at, poll),
                    f"True or false: {myth['myth']}"))
        out.append(("S3", f"story-reveal:{mb['post_id']}", frame_reveal("FALSE", myth["fact"], "", slide1),
                    f"False. {myth['fact']}"))
    elif ma and _myth(ma) and poll and _mins(_reel_time(ma)) - _mins(poll_at) >= 120:
        # The poll needs a couple of hours before the Reel answers it.
        m = _myth(ma)
        reel_at = _clock(_reel_time(ma))
        out.append(("S2", f"story-myth:{ma['post_id']}",
                    frame_myth(m["myth"], answer_at, poll, f"Vote below. Answer at {reel_at}."),
                    f"True or false: {m['myth']}"))
        out.append(("S3", f"story-new:{mb['post_id']}", frame_new_post(slide1), f"New post: {hook}"))
    else:
        out.append(("S2", f"story-teaser:{mb['post_id']}", frame_teaser(hook, slide1, post_at), f"Tonight at {post_at}: {hook}"))
        out.append(("S3", f"story-new:{mb['post_id']}", frame_new_post(slide1), f"New post: {hook}"))
    return out


def prepare(cfg, date: dt.date, live: bool, out_root: Path) -> list[str]:
    if not enabled(cfg):
        return []
    from .pipeline import slot_time
    ledger = Ledger(live)
    tm = times(cfg, date)
    sticker = poll_mode(cfg) == "sticker"
    made = []
    poll_at = (cfg.get("stories") or {}).get("poll_time", "09:00")
    for slot, sid, img, alt in build(ledger, date, _clock(tm["S3"]), _clock(slot_time(cfg, date, "B")), sticker, poll_at):
        key = f"{date}:{slot}"
        e = ledger.get(key) or {}
        poll = sticker and sid.startswith("story-myth:")
        hhmm = poll_at if poll else tm[slot]
        if e.get("post_id") == sid and e.get("state") in ("prepared", "scheduled", "published") \
                and (bool(e.get("poll")) == poll or e.get("state") == "published"):
            continue
        if e.get("state") == "published":
            continue
        out_dir = out_root / str(date) / slot
        out_dir.mkdir(parents=True, exist_ok=True)
        for old in out_dir.glob("*.jpg"):
            old.unlink()
        path = out_dir / f"{sid.replace(':', '-')}.jpg"
        img.save(path, quality=92)
        replaces = e.get("buffer_id") if e.get("state") == "scheduled" else e.get("replaces")
        ledger.put(key, state="prepared", kind="story", post_id=sid, story_file=str(path), alt=alt,
                   due_at_utc=_due(cfg, date, hhmm), buffer_id=None, replaces=replaces, poll=poll,
                   poll_pinged=False)
        ledger.log(date=str(date), slot=slot, post_id=sid, format="story", event="prepared",
                   due_at_utc=_due(cfg, date, hhmm), detail=("poll; " if poll else "") +
                   (f"replaces={replaces}" if replaces else ""))
        made.append(key)
    return made


def schedule(cfg, date: dt.date, live: bool, client, now: dt.datetime | None = None) -> list[str]:
    """Queue prepared Stories that are due within stories.lead_hours (default 36)."""
    if not enabled(cfg):
        return []
    from .pipeline import url_reachable
    ledger = Ledger(live)
    now = now or dt.datetime.now(dt.timezone.utc)
    lead = dt.timedelta(hours=float((cfg.get("stories") or {}).get("lead_hours", 36)))
    channel = cfg.get("buffer_channel_id") or "dry-channel"
    done = []
    for slot in STORY_SLOTS:
        key = f"{date}:{slot}"
        e = ledger.get(key)
        if not e or e.get("state") != "prepared" or e.get("kind") != "story":
            continue
        due = dt.datetime.fromisoformat(e["due_at_utc"].replace("Z", "+00:00"))
        if due <= now or due - now > lead:
            continue
        from .pipeline import queue_room, defer_full
        if not e.get("replaces") and queue_room(cfg, ledger, "instagram", now) <= 0:
            defer_full(cfg, ledger, key, e, "instagram", live)
            continue
        path = Path(e["story_file"])
        url = (f"{cfg['media_base_url']}/media/{date}/{slot}/{path.name}" if live else path.resolve().as_uri())
        if not url_reachable(url):
            ledger.log(date=str(date), slot=slot, post_id=e["post_id"], event="failed", detail="story media unreachable")
            continue
        if e.get("replaces"):
            try:
                if client.get(e["replaces"]).get("status") not in ("sent", "sending"):
                    client.delete(e["replaces"])
            except PublishError:
                pass
        try:
            res = client.create(channel, "", e["due_at_utc"], [{"image": {"url": url, "metadata": {"altText": e["alt"]}}}],
                                {"instagram": {"type": "story", "shouldShareToFeed": False}},
                                "notification" if e.get("poll") else "automatic")
        except PublishError as err:
            ledger.log(date=str(date), slot=slot, post_id=e["post_id"], event="failed", detail=str(err)[:200])
            continue
        ledger.put(key, state="scheduled", buffer_id=res["id"], replaces=None, story_url=url)
        ledger.log(date=str(date), slot=slot, post_id=e["post_id"], event="scheduled", buffer_id=res["id"],
                   format="story")
        done.append(key)
    return done


def poll_reminders(cfg, live: bool, now: dt.datetime | None = None, lead_min: int = 60) -> list[str]:
    """ntfy push shortly before each TRUE/FALSE Story, telling John to add the Poll sticker."""
    from . import alerts
    ledger = Ledger(live)
    now = now or dt.datetime.now(dt.timezone.utc)
    sent = []
    for key, e in list(ledger.entries.items()):
        if not e.get("poll") or e.get("poll_pinged") or e.get("state") != "scheduled":
            continue
        due = dt.datetime.fromisoformat(e["due_at_utc"].replace("Z", "+00:00"))
        if not dt.timedelta(0) <= due - now <= dt.timedelta(minutes=lead_min):
            continue
        local = due.astimezone(ZoneInfo(cfg["timezone"]))
        statement = e.get("alt", "").removeprefix("True or false: ")
        alerts.push("Poll Story at " + _clock(local.strftime("%H:%M")),
                    f"Buffer will ping you at {_clock(local.strftime('%H:%M'))} to post today's TRUE/FALSE Story: "
                    f"\"{statement}\". In Instagram tap the sticker icon, pick Poll, set the options to "
                    "TRUE and FALSE, drop it in the empty middle, then share. Tap this alert to see the image.",
                    live, e.get("story_url"))
        ledger.put(key, poll_pinged=True)
        sent.append(key)
    return sent
