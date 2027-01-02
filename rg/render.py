"""Render Reels (MP4, 1080x1920, H.264 + AAC) and carousels (1080x1350 JPEGs).

Visuals are original graphics drawn here: text cards, animated price bars,
checklists and simple illustrations. No stock footage, no real-place imagery,
so nothing can be mistaken for footage of a real farm or store.
"""
from __future__ import annotations

import os
import hashlib
import json
import re
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import photos, tts
from .brand import (PALETTE, REEL_SAFE, REEL_SIZE, SLIDE_SIZE, draw_lines, egg, fit_text, font,
                    handle_tag, hexrgb, new_canvas, price_card, wordmark, wrap)

FPS = 30
STYLE = "m4"  # Dec 8: the "Comment X to receive Y" ending ships in new renders only (John chose no re-render). Bump when the Reel look changes; queued Reels in an older style get re-rendered
PAD = 0.28  # seconds of breath after each beat
MUSIC_DIR = Path(__file__).resolve().parent.parent / "brand" / "music"


def music_tracks() -> list[Path]:
    """Licensed instrumental beds in brand/music (see brand/music/LICENSE.md)."""
    return sorted(p for p in MUSIC_DIR.glob("*") if p.suffix.lower() in (".mp3", ".wav", ".m4a"))


def pick_track(seed: str) -> Path | None:
    tracks = music_tracks()
    if not tracks:
        return None
    return tracks[int(hashlib.sha1(seed.encode()).hexdigest(), 16) % len(tracks)]


def _audio_args(total: float, voice_wav: Path | None, music: Path | None, music_db: float) -> tuple[list, list]:
    """ffmpeg inputs and mapping for narration, music, or narration over ducked music."""
    if music is None:
        return ["-i", str(voice_wav)], ["-map", "0:v", "-map", "1:a"]
    gain = 10 ** (music_db / 20)
    fade = max(total - 1.5, 0)
    m = (f"[{2 if voice_wav else 1}:a]aresample=44100,atrim=0:{total:.2f},volume={gain:.3f},"
         f"afade=t=in:d=0.6,afade=t=out:st={fade:.2f}:d=1.5")
    if voice_wav is None:
        return (["-stream_loop", "-1", "-i", str(music)],
                ["-filter_complex", m + "[a]", "-map", "0:v", "-map", "[a]"])
    graph = (f"[1:a]aresample=44100,asplit=2[v1][v2];{m}[m];"
             "[m][v1]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=350[md];"
             "[v2][md]amix=inputs=2:duration=first:normalize=0[a]")
    return (["-i", str(voice_wav), "-stream_loop", "-1", "-i", str(music)],
            ["-filter_complex", graph, "-map", "0:v", "-map", "[a]"])


# ---------------------------------------------------------------- Reel frames
def _series_pill(d, x, y, text, size=40):
    fp = font("xbold", size)
    pw = d.textlength(text, font=fp) + 56
    d.rounded_rectangle((x, y, x + pw, y + size + 32), radius=36, fill=hexrgb(PALETTE["butter"]))
    d.text((x + 28, y + 14), text, font=fp, fill=PALETTE["ink"])


def frame_title(beat, post, t):
    img = new_canvas(REEL_SIZE, "field")
    d = ImageDraw.Draw(img)
    x0, y0, x1, _ = REEL_SAFE
    _series_pill(d, x0, y0 + 40, post["series_label"])
    f, lines, size = fit_text(d, beat["screen"], "black", x1 - x0, 640, start=150)
    y = draw_lines(d, (x0, 470), lines, f, PALETTE["cream"], size, spacing=1.02)
    d.rectangle((x0, y + 30, x0 + 160, y + 46), fill=hexrgb(PALETTE["tomato"]))
    if beat.get("sub"):
        ff = font("semi", 52)
        yy = y + 80
        for ln in wrap(d, beat["sub"], ff, x1 - x0):
            d.text((x0, yy), ln, font=ff, fill=PALETTE["cream"])
            yy += 64
    if beat.get("eggs"):
        for i, c in enumerate(beat["eggs"]):
            egg(d, x0 + 90 + i * 170, 1420, 62, fill=PALETTE[c])
    wordmark(d, x0, 1700, scale=0.9)
    return img


def _cover(img: Image.Image, size) -> Image.Image:
    """Scale and center-crop to fill size."""
    w, h = img.size
    k = max(size[0] / w, size[1] / h)
    img = img.resize((max(size[0], round(w * k)), max(size[1], round(h * k))), Image.LANCZOS)
    l, t = (img.width - size[0]) // 2, (img.height - size[1]) // 2
    return img.crop((l, t, l + size[0], t + size[1]))


ZOOM = 1.03  # gentle push-in across a whole beat; John found stronger zooms distracting


def photo_layers(beat, post, photo) -> tuple[Image.Image, Image.Image]:
    """Base photo (oversized for a slow zoom) and the text overlay for one beat."""
    W, H = REEL_SIZE
    base = _cover(photo["image"], (round(W * ZOOM), round(H * ZOOM)))
    ov = Image.new("RGBA", REEL_SIZE, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    ink = hexrgb(PALETTE["ink"])
    title = beat["visual"] == "title"
    # Darken toward the text so it stays readable on any photo.
    start = 380 if title else 620
    for y in range(H):
        a = 70 if y < start else min(235, 70 + int(165 * (y - start) / (H - start) * 1.6))
        d.line([(0, y), (W, y)], fill=(*ink, a))
    x0, y0, x1, y1 = REEL_SAFE
    if title:
        _series_pill(d, x0, y0 + 40, post["series_label"])
    f, lines, size = fit_text(d, beat["screen"], "black", x1 - x0, 560 if title else 420,
                              start=140 if title else 112)
    kick = 80 if beat.get("kicker") and not title else 0
    bottom = 1500 if title else 1260
    y = bottom - kick - len(lines) * size * 1.06
    if kick:
        d.text((x0, y), beat["kicker"].upper(), font=font("xbold", 48), fill=hexrgb(PALETTE["butter"]))
        y += kick
    draw_lines(d, (x0, y), lines, f, hexrgb(PALETTE["cream"]), size, spacing=1.04 if title else 1.06)
    if title:
        wordmark(d, x0, 1700, scale=0.9)
    if photo["source"] == "stock":
        fl = font("semi", 28)
        label = "Stock photo"
        lw = d.textlength(label, font=fl)
        d.rounded_rectangle((x1 - lw - 30, 150, x1 + 10, 196), radius=20, fill=(27, 27, 27, 150))
        d.text((x1 - lw - 10, 157), label, font=fl, fill=(255, 255, 255, 220))
    return base, ov


def frame_photo_at(base, ov, p: float, drift: int) -> Image.Image:
    """Slow, steady push-in across the beat (p from 0 to 1). No sideways drift."""
    W, H = REEL_SIZE
    z = 1 + (ZOOM - 1) * min(max(p, 0), 1)
    cw, ch = round(base.width / z), round(base.height / z)
    cx = (base.width - cw) / 2
    cy = (base.height - ch) / 2
    img = base.crop((round(cx), round(cy), round(cx) + cw, round(cy) + ch)).resize((W, H), Image.BILINEAR)
    img.paste(ov, (0, 0), ov)
    return img


def frame_fact(beat, post, t):
    """Kicker + big statement + supporting line, centered in the safe area."""
    img = new_canvas(REEL_SIZE, beat.get("bg", "cream"))
    d = ImageDraw.Draw(img)
    on_green = beat.get("bg") == "field"
    fg = PALETTE["cream"] if on_green else PALETTE["field"]
    x0, y0, x1, y1 = REEL_SAFE
    f, lines, size = fit_text(d, beat["screen"], "black", x1 - x0, 560, start=128)
    fs = font("medium", 52)
    sub_lines = wrap(d, beat["sub"], fs, x1 - x0) if beat.get("sub") else []
    block = (80 if beat.get("kicker") else 0) + len(lines) * size * 1.08 + (40 + 66 * len(sub_lines) if sub_lines else 0)
    y = y0 + max(40, (y1 - 200 - y0 - block) / 2)
    if beat.get("kicker"):
        d.text((x0, y), beat["kicker"].upper(), font=font("xbold", 48), fill=PALETTE["tomato"])
        y += 80
    y = draw_lines(d, (x0, y), lines, f, fg, size)
    if sub_lines:
        y += 40
        d.rectangle((x0, y - 18, x0 + 120, y - 8), fill=hexrgb(PALETTE["butter"]))
        for ln in sub_lines:
            d.text((x0, y), ln, font=fs, fill=PALETTE["cream"] if on_green else PALETTE["ink"])
            y += 66
    return img


def _count(display: str, k: float) -> str:
    """Tick the number inside a price label up from zero (k from 0 to 1)."""
    m = re.search(r"\d+(?:\.\d+)?", display)
    if not m or k >= 1:
        return display
    num = m.group()
    dec = len(num.split(".")[1]) if "." in num else 0
    val = float(num) * k
    return display[:m.start()] + (f"{val:.{dec}f}") + display[m.end():]


BAR_STAGGER, BAR_GROW = 0.32, 0.55


def bar_landings(beat) -> list[float]:
    """Seconds into the beat when each bar finishes growing (for sound hits)."""
    return [i * BAR_STAGGER + BAR_GROW for i in range(len(beat.get("data", [])))]


def frame_bars(beat, post, t):
    """Price bars that grow one after another while their numbers tick up."""
    img = new_canvas(REEL_SIZE, "cream")
    d = ImageDraw.Draw(img)
    x0, y0, x1, _ = REEL_SAFE
    f, lines, size = fit_text(d, beat["screen"], "black", x1 - x0, 300, start=90)
    y = draw_lines(d, (x0, y0 + 40), lines, f, PALETTE["field"], size) + 40
    rows = beat["data"]
    vmax = max(r["value"] for r in rows)
    bar_h, gap = 64, 64
    for i, r in enumerate(rows):
        k = min(1.0, max(0.0, (t - i * BAR_STAGGER) / BAR_GROW))
        grow = 1 - (1 - k) ** 3
        yy = y + i * (bar_h + gap + 44)
        d.text((x0, yy), r["label"], font=font("semi", 38), fill=PALETTE["ink"])
        if k <= 0:
            continue
        w = int((x1 - x0 - 220) * r["value"] / vmax * grow)
        col = PALETTE["tomato"] if r.get("hi") else PALETTE["field"]
        d.rounded_rectangle((x0, yy + 50, x0 + max(w, 8), yy + 50 + bar_h), radius=14, fill=hexrgb(col))
        txt = r.get("display") or f"${r['value']:.2f}"
        d.text((x0 + w + 18, yy + 52), _count(txt, grow), font=font("black", 56), fill=col)
    if beat.get("source"):
        sf = font("regular", 28)
        yy = 1500
        for ln in wrap(d, beat["source"], sf, x1 - x0):
            d.text((x0, yy), ln, font=sf, fill=PALETTE["ink"])
            yy += 36
    return img


def frame_list(beat, post, t):
    img = new_canvas(REEL_SIZE, beat.get("bg", "cream"))
    d = ImageDraw.Draw(img)
    on_green = beat.get("bg") == "field"
    fg = PALETTE["cream"] if on_green else PALETTE["field"]
    x0, y0, x1, _ = REEL_SAFE
    f, lines, size = fit_text(d, beat["screen"], "black", x1 - x0, 330, start=96)
    y = draw_lines(d, (x0, y0 + 40), lines, f, fg, size) + 40
    items = beat["items"]
    shown = len(items) if t > 0.25 * len(items) else int(t / 0.25) + 1
    fi = font("bold", 50)
    for it in items[:shown]:
        mark = it.get("mark", "check")
        col = {"check": PALETTE["field"], "x": PALETTE["tomato"], "q": PALETTE["butter"]}[mark]
        d.ellipse((x0, y + 6, x0 + 52, y + 58), fill=hexrgb(col))
        sym = {"check": "✓", "x": "×", "q": "?"}[mark]
        d.text((x0 + 13, y + 2), sym, font=font("black", 44) if mark != "check" else font("bold", 44),
               fill=PALETTE["cream"] if mark != "q" else PALETTE["ink"])
        lines = wrap(d, it["text"], fi, x1 - x0 - 80)
        for ln in lines:
            d.text((x0 + 80, y), ln, font=fi, fill=PALETTE["cream"] if on_green else PALETTE["ink"])
            y += 62
        y += 34
    return img


def frame_cta(beat, post, t):
    img = new_canvas(REEL_SIZE, "field")
    d = ImageDraw.Draw(img)
    x0, y0, x1, _ = REEL_SAFE
    f, lines, size = fit_text(d, beat["screen"], "black", x1 - x0, 620, start=120)
    y = draw_lines(d, (x0, 520), lines, f, PALETTE["cream"], size)
    if beat.get("sub"):
        ff = font("semi", 48)
        y += 40
        for ln in wrap(d, beat["sub"], ff, x1 - x0):
            d.text((x0, y), ln, font=ff, fill=PALETTE["butter"])
            y += 60
    wordmark(d, x0, 1700, scale=0.9)
    return img


def keyword_card(end: dict) -> Image.Image:
    """Music-only ending: "Comment GUIDE / to receive our free Austin grocery guide"."""
    return frame_cta({"screen": f"Comment {end['keyword']}", "sub": f"to receive {end['asset']}"}, {}, 0)


_SLIDE_CACHE: dict = {}
SLIDE_K, SLIDE_Y = 0.84, 190  # slide scale and top inside the Reel frame; keeps it clear of the Reels UI


def frame_slide(beat, post, t):
    """A carousel-style slide (labels, myth/fact, photo title, headline, grid) as a Reel shot.
    The slide sits near the top over a blurred, darkened copy of itself; captions run below it."""
    spec = dict(beat["slide"])
    if not spec.get("title") and beat.get("screen"):
        spec["title"] = beat["screen"]
    key = (post["id"], json.dumps(spec, sort_keys=True, default=str))
    if key not in _SLIDE_CACHE:
        from PIL import ImageFilter, ImageEnhance
        sl = slide(dict(spec, _reel=True), 1, 1, post, swipe=False)
        bg = _cover(sl, REEL_SIZE).filter(ImageFilter.GaussianBlur(36))
        bg = ImageEnhance.Brightness(bg).enhance(0.45)
        small = sl.resize((round(sl.width * SLIDE_K), round(sl.height * SLIDE_K)), Image.LANCZOS)
        bg.paste(small, ((REEL_SIZE[0] - small.width) // 2, SLIDE_Y))
        _SLIDE_CACHE[key] = bg
    return _SLIDE_CACHE[key].copy()


FRAMES = {"title": frame_title, "fact": frame_fact, "bars": frame_bars, "list": frame_list, "cta": frame_cta,
          "slide": frame_slide}


# Captions: two or three words at a time, synced to the voice, current word highlighted.
CAP_Y = {"bars": 1250, "slide": 1450}
CAP_Y_DEFAULT = 1440
NO_CAPTION = ("title", "cta")


def caption_groups(words: list[tuple], timeline: list[tuple]) -> list[dict]:
    """Group timed words into short on-screen phrases that never cross a beat boundary."""
    groups = []
    for bi, (start, dur, b) in enumerate(timeline):
        if b["visual"] in NO_CAPTION:
            continue
        mine = [w for w in words if start - 0.05 <= w[0] < start + dur - 0.05]
        cur: list[tuple] = []
        for w in mine:
            cur.append(w)
            text = " ".join(x[2] for x in cur)
            if len(cur) == 3 or len(text) > 16 or w[2][-1] in ".,!?;:":
                groups.append({"beat": bi, "words": cur})
                cur = []
        if cur:
            groups.append({"beat": bi, "words": cur})
    for g in groups:
        g["start"] = g["words"][0][0]
    for i, g in enumerate(groups):
        nxt = groups[i + 1]["start"] if i + 1 < len(groups) and groups[i + 1]["beat"] == g["beat"] else None
        s, d, _ = timeline[g["beat"]]
        g["end"] = nxt if nxt is not None else s + d
    return groups


def even_words(timeline: list[tuple], pad: float) -> list[tuple]:
    """Approximate word timings (by length) when the voice engine gives none."""
    out = []
    for start, dur, b in timeline:
        ws = b["say"].split()
        span = max(dur - pad, 0.3)
        n = sum(len(w) + 1 for w in ws) or 1
        t = start
        for w in ws:
            d = span * (len(w) + 1) / n
            out.append((t, t + d, w))
            t += d
    return out


def _caption(img: Image.Image, g: dict, t: float, y: int) -> Image.Image:
    f = font("black", 84)
    d = ImageDraw.Draw(img)
    x0, _, x1, _ = REEL_SAFE
    words = [w[2] for w in g["words"]]
    active = max([i for i, w in enumerate(g["words"]) if w[0] <= t] or [0])
    space = d.textlength(" ", font=f)
    widths = [d.textlength(w, font=f) for w in words]
    lines, cur, cw = [], [], 0.0
    for i, w in enumerate(widths):
        if cur and cw + space + w > x1 - x0:
            lines.append(cur)
            cur, cw = [], 0.0
        cw += (space if cur else 0) + w
        cur.append(i)
    lines.append(cur)
    # Pop in: the phrase starts a little larger and settles over 0.12 s.
    k = min(1.0, max(0.0, (t - g["start"]) / 0.12))
    scale = 1.05 - 0.05 * (1 - (1 - k) ** 2)
    W = x1 - x0 + 80
    H = len(lines) * 100 + 40
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    yy = 20
    for ln in lines:
        lw = sum(widths[i] for i in ln) + space * (len(ln) - 1)
        xx = (W - lw) / 2
        for i in ln:
            col = hexrgb(PALETTE["butter"]) if i == active else (255, 255, 255)
            ld.text((xx, yy), words[i], font=f, fill=col, stroke_width=9, stroke_fill=hexrgb(PALETTE["ink"]))
            xx += widths[i] + space
        yy += 100
    if scale != 1.0:
        layer = layer.resize((round(W * scale), round(H * scale)), Image.BILINEAR)
    cx = (x0 + x1) // 2
    img.paste(layer, (cx - layer.width // 2, y - layer.height // 2), layer)
    return img


ENTRY = 0.22   # seconds for the zoom-settle at each cut
PUNCH = 2.1    # seconds between punch-in cuts inside a long beat


def _motion(img: Image.Image, local: float, dur: float, bi: int) -> Image.Image:
    """Clean cuts between beats. The old zoom-settle and the in/out punch every 2 s were
    removed in style m3 (John: videos kept zooming in and out). Kept as a hook for later."""
    z = 1.0
    if z <= 1.0005:
        return img
    W, H = img.size
    cw, ch = round(W / z), round(H / z)
    l, top = (W - cw) // 2, (H - ch) // 2 - (40 if bi % 2 else 0) * (z - 1)
    top = int(max(0, min(H - ch, top)))
    return img.crop((l, top, l + cw, top + ch)).resize((W, H), Image.BILINEAR)


def _sfx_whoosh(n: int) -> np.ndarray:
    rng = np.random.default_rng(7)
    noise = rng.standard_normal(n).astype(np.float32)
    out = np.empty_like(noise)
    acc = 0.0
    for i in range(n):  # one-pole low-pass that opens up, then closes
        a = 0.04 + 0.5 * np.sin(np.pi * i / n) ** 2
        acc += a * (noise[i] - acc)
        out[i] = acc
    env = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return (out * env / (np.abs(out).max() + 1e-6)).astype(np.float32)


def _sfx_pop(n: int) -> np.ndarray:
    tt = np.arange(n) / tts.SR
    freq = 900 - 500 * np.linspace(0, 1, n)
    return (np.sin(2 * np.pi * np.cumsum(freq) / tts.SR) * np.exp(-tt * 38)).astype(np.float32)


def add_sfx(audio: np.ndarray, timeline: list[tuple], whoosh_gain=0.10, pop_gain=0.16) -> np.ndarray:
    """Soft whoosh on every cut and a pop as each price bar lands."""
    out = audio.copy()
    wh = _sfx_whoosh(int(0.32 * tts.SR)) * whoosh_gain
    pop = _sfx_pop(int(0.09 * tts.SR)) * pop_gain

    def mix(clip, at):
        i = int(max(at, 0) * tts.SR)
        j = min(len(out), i + len(clip))
        if i < j:
            out[i:j] += clip[:j - i]

    for bi, (start, dur, b) in enumerate(timeline):
        if bi:
            mix(wh, start - 0.16)
        if b["visual"] == "bars":
            for land in bar_landings(b):
                mix(pop, start + land - 0.03)
    return np.clip(out, -1, 1)


def _write_wav(path: Path, audio: np.ndarray):
    pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(tts.SR)
        w.writeframes(pcm.tobytes())


def render_reel(post: dict, out_dir: Path, voice_cfg: dict, engine: str | None = None,
                music: Path | None = None, music_db: float = -20.0, use_photos: bool = True) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    beats = post["beats"]
    hook = post["hooks"][post["chosen_hook"]]
    beats = [dict(beats[0], say=hook["say"], screen=hook["screen"])] + beats[1:]
    audio_parts, timeline = [], []
    tcur = 0.0
    says = [b["say"] for b in beats]
    voice_model = None
    if tts.resolve_engine(voice_cfg, engine) in tts.PAID_ENGINES:
        # One continuous take sounds far more natural than stitching lines together.
        audio, starts, voice_model, words = tts.speak_script_words(says, voice_cfg)
        audio = np.concatenate([audio, np.zeros(int(PAD * 2 * tts.SR), dtype=np.float32)])
        ends = starts[1:] + [len(audio) / tts.SR]
        timeline = [(st, max(en - st, 0.3), b) for st, en, b in zip(starts, ends, beats)]
    else:
        for i, b in enumerate(beats):
            a = tts.speak(b["say"], voice_cfg, engine,
                          prev=" ".join(says[:i])[-500:] or None, nxt=" ".join(says[i + 1:])[:500] or None)
            dur = len(a) / tts.SR + PAD
            audio_parts.append(np.concatenate([a, np.zeros(int(PAD * tts.SR), dtype=np.float32)]))
            timeline.append((tcur, dur, b))
            tcur += dur
        audio = np.concatenate(audio_parts)
        words = even_words(timeline, PAD)
    audio = add_sfx(audio, timeline)
    groups = caption_groups(words, timeline)
    total = len(audio) / tts.SR
    wav = out_dir / "narration.wav"
    _write_wav(wav, audio)
    engine_used = tts.resolve_engine(voice_cfg, engine)
    voice_id = tts.current_voice_id(voice_cfg) if engine_used in tts.PAID_ENGINES else None
    # A new voice gets a new file name, so Buffer never fetches a cached old render.
    suffix = (f"-{engine_used[:2]}{voice_id[:6]}" if voice_id else "") + f"-{STYLE}"
    mp4 = out_dir / f"{post['id']}{suffix}.mp4"
    ins, maps = _audio_args(total, wav, music, music_db)
    proc = _ffmpeg(mp4, ins, maps)
    n_frames = int(total * FPS)
    cache_key, cache_bytes = None, None
    captions = []
    pics = photos.for_post(post, beats) if use_photos else {}
    layers = {id(beats[i]): photo_layers(beats[i], post, ph) for i, ph in pics.items()}
    gi = 0
    for i in range(n_frames):
        t = i / FPS
        for bi, (start, dur, b) in enumerate(timeline):
            if start <= t < start + dur:
                break
        local = t - start
        while gi + 1 < len(groups) and groups[gi + 1]["start"] <= t:
            gi += 1
        g = groups[gi] if groups and groups[gi]["start"] <= t < groups[gi]["end"] else None
        active = sum(1 for w in g["words"] if w[0] <= t) if g else 0
        lay = layers.get(id(b))
        moving = (lay is not None or local < ENTRY + 0.05 or (b["visual"] == "bars" and local < 2.5)
                  or (b["visual"] == "list" and local < 1.6) or (g is not None and t - g["start"] < 0.15))
        punch = 0
        key = (id(b), gi if g else None, active, punch, round(local, 3) if moving else None)
        if key != cache_key:
            if lay:
                img = frame_photo_at(*lay, local / dur, 1 if bi % 2 else -1)
            else:
                img = FRAMES[b["visual"]](b, post, local)
            if i == 0:
                img.save(out_dir / "cover.jpg", quality=92)
            img = _motion(img, local, dur, bi) if i else img
            if g:
                img = _caption(img, g, t, CAP_Y.get(b["visual"], CAP_Y_DEFAULT))
            cache_key, cache_bytes = key, img.tobytes()
        proc.stdin.write(cache_bytes)
    for start, dur, b in timeline:
        captions.append({"start": round(start, 2), "end": round(start + dur, 2), "text": b["say"]})
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    (out_dir / "captions.json").write_text(json.dumps(captions, indent=1))
    lo, hi = 20, 40
    return {"video": str(mp4), "cover": str(out_dir / "cover.jpg"), "seconds": round(total, 1),
            "thumbnail_offset_ms": 500, "length_ok": lo <= total <= hi + 5,
            "voice_engine": engine_used, "voice_id": voice_id, "voice_model": voice_model,
            "photos": {str(i): ph["credit"] for i, ph in pics.items()},
            "photo_search": bool(use_photos and os.environ.get("PIXABAY_API_KEY")), "music": music.name if music else None,
            "style": STYLE}


def _ffmpeg(mp4: Path, audio_inputs: list, maps: list) -> subprocess.Popen:
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{REEL_SIZE[0]}x{REEL_SIZE[1]}", "-r", str(FPS), "-i", "-", *audio_inputs, *maps,
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-shortest", "-movflags", "+faststart", str(mp4)]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


# ------------------------------------------------------------ Slideshow Reels
def slideshow_ok(post: dict) -> bool:
    """Carousels that read well as a music slideshow (no 'swipe' wording, 3+ slides)."""
    if post.get("format") != "carousel" or post.get("slideshow") is False:
        return False
    text = json.dumps(post.get("slides", [])).lower()
    return "swipe" not in text and len(post.get("slides", [])) >= 3


def _slide_secs(spec: dict) -> float:
    words = len(" ".join(str(v) for v in spec.values() if isinstance(v, str)).split())
    return min(6.0, max(2.6, 1.6 + words / 4.0))


def render_slideshow(post: dict, out_dir: Path, music: Path, music_db: float = -6.0) -> dict:
    """Carousel slides as a vertical Reel over a music bed. No narration."""
    out_dir.mkdir(parents=True, exist_ok=True)
    hook = post["hooks"][post["chosen_hook"]]
    specs = [dict(post["slides"][0], title=hook["screen"])] + post["slides"][1:]
    frames = []
    for i, s in enumerate(specs, start=1):
        canvas = new_canvas(REEL_SIZE, "field")
        canvas.paste(slide(s, i, len(specs), post, swipe=False), (0, (REEL_SIZE[1] - SLIDE_SIZE[1]) // 2))
        d = ImageDraw.Draw(canvas)
        wordmark(d, 80, 120, scale=0.8)
        if s.get("type", "text") not in ("cover", "cta", "photo_title", "headline"):  # those slides carry their own handle
            handle_tag(d, 80, REEL_SIZE[1] - 190)
        frames.append((canvas, _slide_secs(s)))
    if post.get("end_card"):
        frames.append((keyword_card(post["end_card"]), 3.0))
    xf = 0.35
    total = sum(sec for _, sec in frames)
    mp4 = out_dir / f"{post['id']}.mp4"
    ins, maps = _audio_args(total, None, music, music_db)
    proc = _ffmpeg(mp4, ins, maps)
    frames[0][0].save(out_dir / "cover.jpg", quality=92)
    for k, (img, sec) in enumerate(frames):
        n = int(round(sec * FPS))
        nxt = frames[k + 1][0] if k + 1 < len(frames) else None
        still = img.tobytes()
        for f in range(n):
            remain = (n - f) / FPS
            if nxt is not None and remain <= xf:
                proc.stdin.write(Image.blend(img, nxt, 1 - remain / xf).tobytes())
            else:
                proc.stdin.write(still)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    return {"video": str(mp4), "cover": str(out_dir / "cover.jpg"), "seconds": round(total, 1),
            "thumbnail_offset_ms": 500, "length_ok": 7 <= total <= 90, "music": music.name, "style": STYLE}


# ------------------------------------------------------------- Carousel slides
def _slide_photo(q: str | None, size, seed: str, strict: bool = False, pid=None) -> Image.Image | None:
    """One relevant Pixabay photo cropped to size, or None (no key, no hit, network down).
    pid: a hand-picked Pixabay photo id, tried first.
    strict: every word of the query (4+ letters) must appear in the photo's tags."""
    if pid:
        hit = photos.by_id(pid)
        path = photos._download(hit) if hit else None
        if path:
            try:
                return _cover(Image.open(path).convert("RGB"), size)
            except Exception as e:  # noqa: BLE001
                print(f"could not open stock photo {path}: {e}")
    if not q:
        return None
    hits = [h for h in photos._search(q) if photos._relevant(h, q)]
    if strict:
        need = {w.rstrip("s") for w in q.lower().split() if len(w) > 3}
        hits = [h for h in hits if need <= {w.rstrip("s") for t in h.get("tags", "").lower().split(",") for w in t.split()}]
    if not hits:
        return None
    start = int(hashlib.sha1(seed.encode()).hexdigest(), 16) % min(len(hits), 5)
    for h in hits[start:] + hits[:start]:
        path = photos._download(h)
        if path:
            try:
                return _cover(Image.open(path).convert("RGB"), size)
            except Exception as e:  # noqa: BLE001
                print(f"could not open stock photo {path}: {e}")
    return None


def _shade(img: Image.Image, top=0.25, bottom=0.65) -> Image.Image:
    """Vertical dark gradient so white text reads on any photo."""
    w, h = img.size
    ramp = np.linspace(top, bottom, h, dtype=np.float32)[:, None, None]
    arr = np.asarray(img, dtype=np.float32) * (1 - ramp)
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


def _stock_tag(d, x, y, right=False):
    f = font("semi", 24)
    t = "Stock photo"
    if right:
        x -= d.textlength(t, font=f)
    d.text((x, y), t, font=f, fill=PALETTE["cream"], stroke_width=2, stroke_fill=PALETTE["ink"])


def slide_photo_title(spec, idx, n, post, swipe=True):
    """Big outlined headline centered over an overhead food photo."""
    W, H = SLIDE_SIZE
    ph = None if post.get("series") in photos.NO_STOCK_SERIES else \
        _slide_photo(spec.get("photo_query"), SLIDE_SIZE, f"{post['id']}-{idx}", pid=spec.get("photo_id"))
    img = _shade(ph) if ph else new_canvas(SLIDE_SIZE, "field")
    d = ImageDraw.Draw(img)
    if idx == 1:
        _series_pill(d, 80, 80, post["series_label"], size=32)
    else:
        if not spec.get("_reel"): d.text((80, 80), f"{idx} / {n}", font=font("semi", 32), fill=PALETTE["cream"])
    wtf = spec.get("style") == "wtf"
    text = spec["title"].lower() if wtf else spec["title"].upper()
    f, lines, size = fit_text(d, text, "serif" if wtf else "black", W - 160, 620, start=130 if wtf else 150,
                              spacing=1.0)
    while size > 40 and max(d.textlength(ln, font=f) for ln in lines) > W - 160:  # one long word can't wrap
        f, lines, size = fit_text(d, text, "serif" if wtf else "black", W - 160, 620, start=size - 6, spacing=1.0)
    sub_lines = wrap(d, spec.get("sub", ""), font("bold", 48), W - 200) if spec.get("sub") else []
    block = len(lines) * size * 1.0 + (40 + len(sub_lines) * 60 if sub_lines else 0)
    y = int((H - block) / 2) - 20
    for ln in lines:
        lw = d.textlength(ln, font=f)
        d.text(((W - lw) / 2, y), ln, font=f, fill="#FFFFFF" if wtf else PALETTE["cream"],
               stroke_width=max(4, size // (22 if wtf else 14)), stroke_fill=PALETTE["ink"])
        y += size
    y += 40
    fs = font("bold", 48)
    for ln in sub_lines:
        lw = d.textlength(ln, font=fs)
        d.text(((W - lw) / 2, y), ln, font=fs, fill=PALETTE["butter"], stroke_width=4, stroke_fill=PALETTE["ink"])
        y += 60
    if spec.get("source"):
        _centered(d, spec["source"], font("medium", 26), 26, W, H - 170, PALETTE["cream"], stroke=2, max_w=W - 200)
    handle_tag(d, 80, H - 100)
    if swipe and idx < n:
        d.text((W - 250, H - 100), "Swipe  →", font=font("semi", 34), fill=PALETTE["butter"])
    if ph:
        _stock_tag(d, W - 80, 92, right=True)
    return img


def _centered(d, text, fnt, size, W, y, fill, stroke=0, strike=False, max_w=None):
    lines = wrap(d, text, fnt, max_w or W - 160)
    for ln in lines:
        lw = d.textlength(ln, font=fnt)
        x = (W - lw) / 2
        d.text((x, y), ln, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=PALETTE["ink"])
        if strike:
            ym = y + size * 0.58
            d.line((x - 8, ym, x + lw + 8, ym), fill=fill, width=max(5, size // 9))
        y += int(size * 1.12)
    return y


def _pill(d, cx, y, text, bg, fg, size=30):
    f = font("xbold", size)
    w = d.textlength(text, font=f) + 44
    d.rounded_rectangle((cx - w / 2, y, cx + w / 2, y + size + 22), radius=(size + 22) // 2, fill=hexrgb(bg))
    d.text((cx - w / 2 + 22, y + 9), text, font=f, fill=fg)


def slide_myth_fact(spec, idx, n, post):
    """Myth crossed out over the top photo, the correction over the bottom photo."""
    W, H = SLIDE_SIZE
    half = H // 2
    img = Image.new("RGB", SLIDE_SIZE, hexrgb(PALETTE["ink"]))
    stock = False
    for k, (q, fallback) in enumerate(((spec.get("myth_query"), "#4A4A4A"), (spec.get("fact_query"), PALETTE["field"]))):
        ph = None if post.get("series") in photos.NO_STOCK_SERIES else \
            _slide_photo(q, (W, half), f"{post['id']}-{idx}-{k}")
        stock = stock or ph is not None
        img.paste(_shade(ph, 0.35, 0.55) if ph else Image.new("RGB", (W, half), hexrgb(fallback)), (0, k * half))
    d = ImageDraw.Draw(img)
    d.line((0, half, W, half), fill=hexrgb(PALETTE["cream"]), width=4)
    if not spec.get("_reel"): d.text((80, 60), f"{idx} / {n}", font=font("semi", 30), fill=PALETTE["cream"])
    fm = font("bold", 64)
    myth_lines = wrap(d, spec["myth"], fm, W - 200)
    y = int((half - (len(myth_lines) * 72 + 70)) / 2) + 30
    _pill(d, W // 2, y, "MYTH", "#FFFFFF", PALETTE["ink"])
    _centered(d, spec["myth"], fm, 64, W, y + 74, "#FFFFFF", stroke=3, strike=True, max_w=W - 200)
    ff = font("xbold", 56)
    fact_lines = wrap(d, spec["fact"], ff, W - 180)
    y = half + int((half - (len(fact_lines) * 63 + 70)) / 2) - 10
    _pill(d, W // 2, y, "FACT", PALETTE["butter"], PALETTE["ink"])
    _centered(d, spec["fact"], ff, 56, W, y + 74, "#FFFFFF", stroke=3, max_w=W - 180)
    if spec.get("source"):
        sf = font("medium", 24)
        _centered(d, spec["source"], sf, 24, W, H - 56, PALETTE["cream"], stroke=2)
    if stock:
        _stock_tag(d, W - 80, 66, right=True)
    return img


def slide_headline(spec, idx, n, post):
    """News card: photo on top, bold all-caps headline on a black band, round place badge."""
    W, H = SLIDE_SIZE
    ph = None if post.get("series") in photos.NO_STOCK_SERIES else \
        _slide_photo(spec.get("photo_query"), SLIDE_SIZE, f"{post['id']}-{idx}")
    img = _shade(ph, 0.1, 0.3) if ph else new_canvas(SLIDE_SIZE, "field")
    d = ImageDraw.Draw(img)
    f, lines, size = fit_text(d, spec["title"].upper(), "black", W - 120, 520, start=92, spacing=1.04)
    band_h = int(len(lines) * size * 1.04) + 150 + (80 if spec.get("sub") else 0)
    top = H - band_h
    d.rectangle((0, top, W, H), fill=(0, 0, 0))
    label = spec.get("kicker", "AUSTIN GROCERY NEWS")
    fk = font("xbold", 34)
    kw = d.textlength(label, font=fk)
    d.line((60, top + 42, (W - kw) / 2 - 24, top + 42), fill="#FFFFFF", width=4)
    d.line(((W + kw) / 2 + 24, top + 42, W - 60, top + 42), fill="#FFFFFF", width=4)
    d.text(((W - kw) / 2, top + 22), label, font=fk, fill=PALETTE["butter"])
    y = top + 90
    for ln in lines:
        lw = d.textlength(ln, font=f)
        d.text(((W - lw) / 2, y), ln, font=f, fill="#FFFFFF")
        y += int(size * 1.04)
    if spec.get("sub"):
        _centered(d, spec["sub"], font("semi", 32), 32, W, y + 14, PALETTE["cream"])
    if spec.get("badge"):
        r = 150
        cx, cy = W - 80 - r, 90 + r
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=hexrgb(PALETTE["butter"]), outline="#FFFFFF", width=8)
        fb, bl, bs = fit_text(d, spec["badge"].upper(), "black", 2 * r - 60, 2 * r - 90, start=64)
        by = cy - len(bl) * bs * 1.08 / 2
        for ln in bl:
            lw = d.textlength(ln, font=fb)
            d.text((cx - lw / 2, by), ln, font=fb, fill=PALETTE["ink"])
            by += bs * 1.08
    if idx == 1:
        _series_pill(d, 60, 60, post["series_label"], size=30)
    else:
        d.text((60, 60), f"{idx} / {n}", font=font("semi", 30), fill=PALETTE["cream"])
    if ph:
        _stock_tag(d, 60, top - 44)
    return img


def _ingredient_lines(d, items, f, w):
    out = []
    for it in items:
        sub = it.startswith("  ")
        text = it.strip()
        for k, ln in enumerate(wrap(d, text, f, w - (58 if sub else 30))):
            out.append((ln, sub, k == 0))
    return out


def slide_labels(spec, idx, n, post):
    """Two products side by side: name, size, price, unit price, ingredient count and list (label order)."""
    W, H = SLIDE_SIZE
    img = new_canvas(SLIDE_SIZE, "cream")
    d = ImageDraw.Draw(img)
    if not spec.get("_reel"): d.text((80, 70), f"{idx} / {n}", font=font("semi", 30), fill=PALETTE["field"])
    f, lines, size = fit_text(d, spec["title"], "black", W - 160, 190, start=84)
    y = int(draw_lines(d, (80, 120), lines, f, PALETTE["field"], size)) + 30
    cols = spec["products"][:2]
    gap = 36
    cw = (W - 160 - gap) // 2
    top = y
    bottom = 1250 if spec.get("source") else 1290
    # ingredient font: largest size that fits both columns
    for isz in (34, 32, 30, 28, 26, 24, 22):
        fi = font("medium", isz)
        heights = [len(_ingredient_lines(d, c["ingredients"], fi, cw - 48)) * (isz + 8) for c in cols]
        if top + 400 + max(heights) <= bottom:
            break
    for i, c in enumerate(cols):
        x = 80 + i * (cw + gap)
        hi = c.get("hi", False)
        d.rounded_rectangle((x, top, x + cw, bottom), radius=28, fill=hexrgb(PALETTE["butter" if hi else "sage"]))
        yy = top + 26
        fn = font("xbold", 36)
        for ln in wrap(d, c["name"], fn, cw - 48)[:3]:
            d.text((x + 24, yy), ln, font=fn, fill=PALETTE["ink"])
            yy += 44
        d.text((x + 24, yy + 4), c.get("size", ""), font=font("medium", 28), fill=PALETTE["ink"])
        yy = top + 200
        d.text((x + 24, yy), c["price"], font=font("black", 84), fill=PALETTE["tomato"])
        d.text((x + 24, yy + 92), c.get("unit", ""), font=font("semi", 30), fill=PALETTE["ink"])
        yy += 146
        cnt = f"{c['count']} ingredients" if c.get("count") is not None else "Ingredients"
        fp = font("xbold", 30)
        pw = d.textlength(cnt, font=fp) + 40
        d.rounded_rectangle((x + 24, yy, x + 24 + pw, yy + 48), radius=24, fill=hexrgb(PALETTE["field"]))
        d.text((x + 44, yy + 8), cnt, font=fp, fill=PALETTE["cream"])
        yy += 70
        for ln, sub, first in _ingredient_lines(d, c["ingredients"], fi, cw - 48):
            xi = x + 24 + (28 if sub else 0)
            if first:
                d.ellipse((xi, yy + isz * 0.42, xi + 10, yy + isz * 0.42 + 10), fill=hexrgb(PALETTE["field"]))
            d.text((xi + 22, yy), ln, font=fi, fill=PALETTE["ink"])
            yy += isz + 8
    if spec.get("source"):
        sf = font("regular", 24)
        yy = H - 36 - 28 * len(wrap(d, spec["source"], sf, W - 160))
        for ln in wrap(d, spec["source"], sf, W - 160):
            d.text((80, yy), ln, font=sf, fill=PALETTE["ink"])
            yy += 28
    return img


def slide_grid(spec, idx, n, post):
    """Big title over a 2 x 2 grid of labelled food tiles."""
    W, H = SLIDE_SIZE
    img = new_canvas(SLIDE_SIZE, "field")
    d = ImageDraw.Draw(img)
    if not spec.get("_reel"): d.text((80, 70), f"{idx} / {n}", font=font("semi", 30), fill=PALETTE["cream"])
    f, lines, size = fit_text(d, spec["title"], "black", W - 160, 200, start=88)
    y = int(draw_lines(d, (80, 120), lines, f, PALETTE["cream"], size, align="center", box_w=W - 160)) + 30
    tiles = spec["tiles"][:4]
    gap = 24
    tw = (W - 160 - gap) // 2
    bottom = 1180 if spec.get("body") else 1260
    th = (bottom - y - gap) // 2
    any_stock = False
    for k, t in enumerate(tiles):
        x0 = 80 + (k % 2) * (tw + gap)
        y0 = y + (k // 2) * (th + gap)
        ph = None if post.get("series") in photos.NO_STOCK_SERIES else \
            _slide_photo(t.get("photo_query"), (tw, th), f"{post['id']}-{idx}-{k}")
        tile = ph or Image.new("RGB", (tw, th), hexrgb(PALETTE["sage"] if k % 3 else PALETTE["butter"]))
        any_stock = any_stock or ph is not None
        mask = Image.new("L", (tw, th), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, tw, th), radius=26, fill=255)
        img.paste(tile, (x0, y0), mask)
        fl = font("xbold", 38)
        lw = d.textlength(t["label"], font=fl) + 36
        d.rounded_rectangle((x0 + 16, y0 + th - 70, x0 + 16 + lw, y0 + th - 16), radius=27,
                            fill=hexrgb(PALETTE["cream"]))
        d.text((x0 + 34, y0 + th - 64), t["label"], font=fl, fill=PALETTE["ink"])
    if spec.get("body"):
        fb = font("bold", 42)
        lines_b = wrap(d, spec["body"], fb, W - 160)
        draw_lines(d, (80, 1200), lines_b, fb, PALETTE["butter"], 42, align="center", box_w=W - 160)
    if any_stock:
        _stock_tag(d, W - 80, 76, right=True)
    return img


def slide_tier(spec, idx, n, post):
    """Tier list: S to D rows, each with item chips (name + value). Rows can be revealed one at a time."""
    W, H = SLIDE_SIZE
    img = new_canvas(SLIDE_SIZE, "cream")
    d = ImageDraw.Draw(img)
    if not spec.get("_reel"): d.text((80, 70), f"{idx} / {n}", font=font("semi", 30), fill=PALETTE["field"])
    f, lines, size = fit_text(d, spec["title"], "black", W - 160, 170, start=80)
    y = int(draw_lines(d, (80, 110), lines, f, PALETTE["field"], size)) + 10
    if spec.get("sub"):
        d.text((80, y), spec["sub"], font=font("semi", 30), fill=PALETTE["ink"])
        y += 50
    colors = {"S": "#E2482D", "A": "#F08A2E", "B": "#F6C94C", "C": "#9CC27E", "D": "#7FA7C9"}
    rows = spec["rows"]
    bottom = 1250 if spec.get("source") else 1290
    rh = min(190, (bottom - y) // max(1, len(rows)))
    show = spec.get("show", len(rows))
    fn, fv = font("xbold", 30), font("black", 36)
    for i, r in enumerate(rows):
        top = y + i * rh
        d.rounded_rectangle((80, top + 6, 200, top + rh - 6), radius=18, fill=hexrgb(colors.get(r["tier"], PALETTE["sage"])))
        tw = d.textlength(r["tier"], font=font("black", 72))
        d.text((140 - tw / 2, top + rh / 2 - 44), r["tier"], font=font("black", 72), fill=PALETTE["ink"])
        d.rounded_rectangle((216, top + 6, W - 80, top + rh - 6), radius=18, fill=hexrgb(PALETTE["sage"]))
        if i >= show:
            continue
        x = 236
        for it in r["items"]:
            w = max(d.textlength(it["name"], font=fn), d.textlength(it["value"], font=fv)) + 36
            if x + w > W - 96:
                break
            d.rounded_rectangle((x, top + 20, x + w, top + rh - 20), radius=16, fill=hexrgb("#FFFFFF"))
            d.text((x + 18, top + 30), it["name"], font=fn, fill=PALETTE["ink"])
            d.text((x + 18, top + 70), it["value"], font=fv, fill=PALETTE["tomato"])
            x += w + 14
    if spec.get("source"):
        sf = font("regular", 24)
        yy = H - 36 - 28 * len(wrap(d, spec["source"], sf, W - 160))
        for ln in wrap(d, spec["source"], sf, W - 160):
            d.text((80, yy), ln, font=sf, fill=PALETTE["ink"])
            yy += 28
    return img


def _price_num(v: str) -> float | None:
    try:
        return float(v.replace("$", "").replace(",", "").split()[0].split("/")[0])
    except (ValueError, IndexError):
        return None


def slide_cart(spec, idx, n, post):
    """Same cart, several stores: one row per item, one column per store, cheapest per row marked, totals.
    A price that isn't a number ("n/a") is shown greyed out and never marked cheapest."""
    W, H = SLIDE_SIZE
    img = new_canvas(SLIDE_SIZE, "cream")
    d = ImageDraw.Draw(img)
    if not spec.get("_reel"): d.text((80, 70), f"{idx} / {n}", font=font("semi", 30), fill=PALETTE["field"])
    f, lines, size = fit_text(d, spec["title"], "black", W - 160, 170, start=80)
    y = int(draw_lines(d, (80, 110), lines, f, PALETTE["field"], size)) + 20
    stores = spec["stores"]
    wide = len(stores) >= 4
    namew = 330 if wide else 360
    cw = (W - 160 - namew) // len(stores)
    fh = font("xbold", 24 if wide else 26)
    for j, st in enumerate(stores):
        x = 80 + namew + j * cw
        for k, ln in enumerate(wrap(d, st, fh, cw - 8)[:3]):
            lw = d.textlength(ln, font=fh)
            d.text((x + (cw - lw) / 2, y + k * 30), ln, font=fh, fill=PALETTE["field"])
    y += 104
    rows = spec["rows"]
    show = spec.get("show", len(rows))
    bottom = 1080
    rh = min(130, (bottom - y) // max(1, len(rows)))
    fi, fp = font("bold", 28 if wide else 30), font("black", 33 if wide else 40)
    for i, r in enumerate(rows):
        top = y + i * rh
        d.rounded_rectangle((80, top + 4, W - 80, top + rh - 4), radius=16, fill=hexrgb(PALETTE["sage"] if i % 2 == 0 else "#FFFFFF"))
        wl = wrap(d, r["item"], fi, namew - 30)[:2]
        for k, ln in enumerate(wl):
            d.text((100, top + rh / 2 - (32 if len(wl) > 1 else 17) + k * 32), ln, font=fi, fill=PALETTE["ink"])
        if i >= show:
            continue
        vals = r["prices"]
        nums = [_price_num(v) for v in vals]
        real = [x for x in nums if x is not None]
        lo = min(real) if real else None
        for j, v in enumerate(vals):
            x = 80 + namew + j * cw
            best = nums[j] is not None and nums[j] == lo and real.count(lo) < len(real)
            if best:
                d.rounded_rectangle((x + 6, top + 12, x + cw - 6, top + rh - 12), radius=14, fill=hexrgb(PALETTE["butter"]))
            ff = fp if nums[j] is not None else font("semi", 26)
            lw = d.textlength(v, font=ff)
            col = PALETTE["tomato"] if best else (PALETTE["ink"] if nums[j] is not None else "#8A8A80")
            d.text((x + (cw - lw) / 2, top + rh / 2 - (ff.size * 0.6)), v, font=ff, fill=col)
    if spec.get("totals") and spec.get("show_totals", True):
        top = y + len(rows) * rh + 16
        d.rounded_rectangle((80, top, W - 80, top + 110), radius=18, fill=hexrgb(PALETTE["field"]))
        d.text((100, top + 32), spec.get("totals_label", "Total"), font=font("black", 40 if wide else 44), fill=PALETTE["cream"])
        nums = [_price_num(v) for v in spec["totals"]]
        real = [x for x in nums if x is not None]
        ft = font("black", 36 if wide else 46)
        for j, v in enumerate(spec["totals"]):
            x = 80 + namew + j * cw
            col = PALETTE["butter"] if real and nums[j] == min(real) else PALETTE["cream"]
            lw = d.textlength(v, font=ft)
            d.text((x + (cw - lw) / 2, top + 55 - ft.size * 0.6), v, font=ft, fill=col)
    if spec.get("source"):
        sf = font("regular", 24)
        yy = H - 36 - 28 * len(wrap(d, spec["source"], sf, W - 160))
        for ln in wrap(d, spec["source"], sf, W - 160):
            d.text((80, yy), ln, font=sf, fill=PALETTE["ink"])
            yy += 28
    return img


def slide_basket(spec, idx, n, post):
    """Weekly basket: one row per store, cheapest first, with its total and the change since last week."""
    W, H = SLIDE_SIZE
    img = new_canvas(SLIDE_SIZE, "cream")
    d = ImageDraw.Draw(img)
    d.text((80, 70), f"{idx} / {n}", font=font("semi", 30), fill=PALETTE["field"])
    f, lines, size = fit_text(d, spec["title"], "black", W - 160, 200, start=96)
    y = int(draw_lines(d, (80, 120), lines, f, PALETTE["field"], size)) + 14
    if spec.get("sub"):
        for ln in wrap(d, spec["sub"], font("semi", 34), W - 160):
            d.text((80, y), ln, font=font("semi", 34), fill="#44504A")
            y += 44
    y += 30
    rows = spec["rows"]
    rh = min(190, (1130 - y) // max(1, len(rows)))
    for i, r in enumerate(rows):
        top = y + i * rh
        fill = PALETTE["field"] if r.get("best") else PALETTE["sage"]
        d.rounded_rectangle((60, top, W - 60, top + rh - 20), radius=26, fill=hexrgb(fill))
        fg = PALETTE["cream"] if r.get("best") else PALETTE["ink"]
        mid = top + (rh - 20) / 2
        d.text((96, mid - 52), r["store"], font=font("black", 52), fill=fg)
        sub = r.get("where", "") + ("  ·  cheapest" if r.get("best") else "")
        d.text((96, mid + 10), sub, font=font("medium", 30), fill=PALETTE["butter"] if r.get("best") else "#44504A")
        ft = font("black", 64)
        tw = d.textlength(r["total"], font=ft)
        # change pill on the right, total to its left
        ch = r.get("change", "")
        fc = font("black", 34)
        delta = r.get("delta")
        pill = hexrgb(PALETTE["tomato"]) if delta and delta > 0 else hexrgb(PALETTE["butter"]) if delta is not None else hexrgb("#FFFFFF")
        pc = PALETTE["cream"] if delta and delta > 0 else PALETTE["ink"]
        cwid = d.textlength(ch, font=fc) + 36
        px1 = W - 90
        d.rounded_rectangle((px1 - cwid, mid - 28, px1, mid + 28), radius=28, fill=pill)
        d.text((px1 - cwid + 18, mid - 21), ch, font=fc, fill=pc)
        d.text((px1 - cwid - 28 - tw, mid - 40), r["total"], font=ft, fill=fg)
    if spec.get("source"):
        sf = font("regular", 24)
        ls = wrap(d, spec["source"], sf, W - 160)
        yy = H - 36 - 28 * len(ls)
        for ln in ls:
            d.text((80, yy), ln, font=sf, fill=PALETTE["ink"])
            yy += 28
    return img


BOWL_TINTS = [("red 40", "#C8102E"), ("rosin", "#D9A441"), ("starch", "#F3EEE2"), ("citrate", "#FAF8F2"),
              ("phosphate", "#F7F5EE"), ("caramel", "#6B3A1A"), ("cherry", "#8E1B2E"), ("honey", "#E0A030"), ("celery", "#B8C98A"),
              ("beef", "#8B2E2A"), ("pepper", "#3A3A3A"), ("garlic", "#F3EEDF"), ("vinegar", "#F4F1E6"),
              ("cheese culture", "#F7F2E2"), ("cheddar", "#F2B33D"), ("whey", "#F5F0DC"), ("flour", "#FFFFFF"),
              ("yeast", "#D9C39A"), ("gluten", "#E9DDBF"), ("dextrose", "#FFFFFF"), ("annatto", "#E8742C"),
              ("enzyme", "#EFE9DA"), ("water", "#D8ECF5"), ("cream", "#FFF8EC"), ("milk", "#FFF8EC"), ("salt", "#FFFFFF"),
              ("sugar", "#FFFFFF"), ("molasses", "#5A2E12"), ("peanut", "#C99A5B"), ("oil", "#E8B64C"),
              ("palm", "#E39B3A"), ("lecithin", "#D9A441"), ("flavor", "#F1E3B8"), ("acid", "#F4F1E6"),
              ("vitamin", "#F6D77A"), ("carotene", "#F08A2E"), ("glyceride", "#F3E9C9")]


# Real-looking ingredient photos (Dec 14 2026, John: "make the ingredients look realistic").
# AI images of each ingredient in a white ramekin, top-down, in content/gen/library/ingredients/.
# First matching key wins; None = no photo (the slide then stays drawn so photo and drawn bowls never mix).
ING_PHOTOS = [("hydrogenated", None), ("milkfat", None), ("protein concentrate", "white-powder"),
              ("red 40", "red-dye"), ("caramel", "caramel-color"), ("rosin", "amber-flavor"), ("flavor", "amber-flavor"),
              ("oil", "oil"), ("vinegar", "water"), ("water", "water"), ("celery", "celery-juice"),
              ("cherry", "cherry-powder"), ("honey", "honey"), ("beef", "roast-beef"), ("garlic", "garlic"),
              ("pepper", "black-pepper"), ("half & half", "half-and-half"), ("cream", "cream"), ("casein", "white-powder"), ("milk", "milk"),
              ("corn syrup solids", "white-powder"), ("dextrose", "sugar"), ("sugar", "sugar"), ("salt", "salt"),
              ("acid", "white-powder"), ("citrate", "white-powder"), ("phosphate", "white-powder"),
              ("starch", "white-powder"), ("glyceride", "white-powder"), ("carrageenan", "white-powder")]


def ing_photo(label):
    """Path of the ramekin photo for an ingredient label, or None."""
    from .formats import GEN_DIR
    low = label.lower()
    name = next((v for k, v in ING_PHOTOS if k in low), None)
    if not name:
        return None
    path = GEN_DIR / "library" / "ingredients" / f"{name}.jpg"
    return path if path.exists() else None


def ing_photos_ok(spec, labels):
    """Use photos only when the slide asks for them and every ingredient on it has one."""
    return bool(spec.get("photos")) and all(ing_photo(x) for x in labels)


def _ai_tag(d, x_right, y, text="AI images"):
    fs = font("semi", 22)
    tw = d.textlength(text, font=fs)
    d.rounded_rectangle((x_right - tw - 24, y, x_right, y + 36), radius=18, fill=(255, 255, 255))
    d.text((x_right - tw - 12, y + 5), text, font=fs, fill=PALETTE["ink"])


def _paste_ramekin(img, cx, cy, r, label):
    ph = Image.open(ing_photo(label)).convert("RGB").resize((2 * r, 2 * r), Image.LANCZOS)
    m = Image.new("L", (8 * r, 8 * r), 0)
    k = int(8 * r * 0.03)  # crop keeps a thin ring of tablecloth: trim it
    ImageDraw.Draw(m).ellipse((k, k, 8 * r - 1 - k, 8 * r - 1 - k), fill=255)
    m = m.resize((2 * r, 2 * r), Image.LANCZOS)
    pad = 30  # room for the blur, so the shadow never shows a square edge
    sh = Image.new("L", (2 * r + 2 * pad, 2 * r + 2 * pad), 0)
    ImageDraw.Draw(sh).ellipse((pad - 2, pad + 4, pad + 2 * r + 2, pad + 2 * r + 8), fill=55)
    from PIL import ImageFilter
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    img.paste((0, 0, 0), (cx - r - pad, cy - r - pad), sh)
    img.paste(ph, (cx - r, cy - r), m)


def _texture(label, w, h):
    """The ingredient itself (inside of its ramekin photo), cropped to fill a w x h layer."""
    ph = Image.open(ing_photo(label)).convert("RGB")
    S = ph.size[0]
    inner = ph.crop((int(S * 0.3), int(S * 0.3), int(S * 0.7), int(S * 0.7)))
    iw = inner.size[0]
    scale = max(w / iw, h / iw)
    inner = inner.resize((max(w, int(iw * scale) + 1), max(h, int(iw * scale) + 1)), Image.LANCZOS)
    ox, oy = (inner.size[0] - w) // 2, (inner.size[1] - h) // 2
    return inner.crop((ox, oy, ox + w, oy + h))


def _bowl(d, cx, cy, r, label, f, maxw=None, img=None):
    if img is not None:
        _paste_ramekin(img, int(cx), int(cy), int(r), label)
    else:
        tint = next((c for k, c in BOWL_TINTS if k in label.lower()), "#EFE6D2")
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=hexrgb("#E9E4DA"), outline=hexrgb("#BDB6A8"), width=4)
        ri = int(r * 0.74)
        d.ellipse((cx - ri, cy - ri, cx + ri, cy + ri), fill=hexrgb(tint), outline=hexrgb("#CFC8BA"), width=2)
        d.ellipse((cx - r * 0.55, cy - r * 0.62, cx - r * 0.2, cy - r * 0.45), fill=(255, 255, 255))  # glass glint
    if len(label) > 28:
        f = font("semi", f.size - 4)
    lines = wrap(d, label, f, maxw or r * 2 + 40)[:5]
    yy = cy + r + 8
    for ln in lines:
        lw = d.textlength(ln, font=f)
        d.text((cx - lw / 2, yy), ln, font=f, fill=PALETTE["ink"])
        yy += f.size + 4


GRAINY = ("sugar", "salt", "dextrose", "acid", "citrate", "phosphate", "starch")


def _layer(img, box, label, seed, photo=False):
    """One ingredient layer in the clear bottle: its tint, plus speckles for crystals and powders.
    With photo, the layer is the ingredient's own photo texture instead."""
    import random
    d = ImageDraw.Draw(img)
    if photo:
        x0, y0, x1, y1 = box
        img.paste(_texture(label, x1 - x0, y1 - y0), (x0, y0))
        d.line((x0, y1, x1, y1), fill=hexrgb("#FFFFFF"), width=2)
        return
    tint = next((c for k, c in BOWL_TINTS if k in label.lower()), "#EFE6D2")
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=hexrgb(tint))
    low = label.lower()
    if any(k in low for k in GRAINY):
        rnd = random.Random(seed)
        shade = tuple(max(0, c - 28) for c in hexrgb(tint))
        for _ in range(int((x1 - x0) * (y1 - y0) / 90)):
            px, py = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            rr = rnd.uniform(1.2, 3.2)
            d.ellipse((px - rr, py - rr, px + rr, py + rr), fill=shade)
    elif "water" not in low:
        hi = tuple(min(255, c + 40) for c in hexrgb(tint))
        d.rectangle((x0, y0, x1, y0 + 6), fill=hi)  # liquid surface line
    d.line((x0, y1, x1, y1), fill=hexrgb("#BDB6A8"), width=2)


def _bottle_outline(x, y, w, h, neck):
    """Points of a simple drink bottle: cap neck on top, shoulders, straight body."""
    cx = x + w / 2
    nw = w * 0.36
    return [(cx - nw / 2, y), (cx + nw / 2, y), (cx + nw / 2, y + neck), (x + w, y + neck + w * 0.32),
            (x + w, y + h - 30), (x + w - 30, y + h), (x + 30, y + h), (x, y + h - 30), (x, y + neck + w * 0.32),
            (cx - nw / 2, y + neck)]


def slide_inside(spec, idx, n, post):
    """'What's actually inside': the product drawn on the left, a clear bottle on the right with every
    ingredient as its own layer (label order, top = first), and a labelled pill per layer."""
    if ing_photos_ok(spec, spec["items"]) and _inside_photo_ok(spec):
        return slide_inside_photo(spec, idx, n, post)
    W, H = SLIDE_SIZE
    img = new_canvas(SLIDE_SIZE, "sage")
    d = ImageDraw.Draw(img)
    if not spec.get("_reel") and idx > 1:
        d.text((60, 30), f"{idx} / {n}", font=font("semi", 28), fill=PALETTE["field"])
    title = spec.get("heading", "what's actually inside:")
    ft = font("black", 68)
    tw = d.textlength(title, font=ft)
    d.rectangle(((W - tw) / 2 - 24, 70, (W + tw) / 2 + 24, 170), fill=(255, 255, 255))
    d.text(((W - tw) / 2, 80), title, font=ft, fill=PALETTE["ink"])
    prod = spec["product"]
    items = spec["items"]
    top, bw, bh, neck = 260, 270, 900, 120
    # left: the product, drawn (no logo), its name on a plain label
    lx = 50
    pts = _bottle_outline(lx, top, bw, bh, neck)
    d.polygon(pts, fill=hexrgb(prod.get("liquid", "#C8102E")), outline=hexrgb(PALETTE["ink"]))
    cap = prod.get("cap", "#F47920")
    cx = lx + bw / 2
    d.rounded_rectangle((cx - bw * 0.21, top - 70, cx + bw * 0.21, top + 6), radius=10, fill=hexrgb(cap))
    ly0, ly1 = top + 380, top + 700
    d.rectangle((lx, ly0, lx + bw, ly1), fill=hexrgb("#F4F1EA"))
    fn = font("black", 38)
    yy = ly0 + 30
    for ln in wrap(d, prod["name"], fn, bw - 30)[:4]:
        lw = d.textlength(ln, font=fn)
        d.text((cx - lw / 2, yy), ln, font=fn, fill=PALETTE["ink"])
        yy += 44
    fs = font("semi", 28)
    lw = d.textlength(prod.get("size", ""), font=fs)
    d.text((cx - lw / 2, ly1 - 50), prod.get("size", ""), font=fs, fill=PALETTE["ink"])
    # right: the clear bottle, one equal layer per ingredient
    rx = 360
    rpts = _bottle_outline(rx, top, bw, bh, neck)
    layer_top = top + neck + int(bw * 0.32) + 10
    layer_bot = top + bh - 8
    mask = Image.new("L", SLIDE_SIZE, 0)
    ImageDraw.Draw(mask).polygon(rpts, fill=255)
    fill = Image.new("RGB", SLIDE_SIZE, hexrgb("#F7FBFD"))
    lh = (layer_bot - layer_top) / len(items)
    photo = ing_photos_ok(spec, items)
    for k, it in enumerate(items):
        _layer(fill, (rx, int(layer_top + k * lh), rx + bw, int(layer_top + (k + 1) * lh)), it, f"{post['id']}-{k}",
               photo)
    img.paste(fill, (0, 0), mask)
    d = ImageDraw.Draw(img)
    d.polygon(rpts, outline=hexrgb("#8FA3AD"), width=5)
    d.rounded_rectangle((rx + bw / 2 - bw * 0.21, top - 70, rx + bw / 2 + bw * 0.21, top + 6), radius=10,
                        fill=hexrgb(cap))
    d.line((rx + 30, layer_top + 20, rx + 30, layer_bot - 60), fill=hexrgb("#FFFFFF"), width=5)  # glass glint
    if photo:
        _ai_tag(d, W - 30, 190)
    # pills, one per layer, joined by a short line
    px = rx + bw + 34
    rr = int(min(31, lh / 2 - 2))
    if photo:
        px += 2 * rr + 14
    fp = font("xbold", 29 if len(items) <= 12 else 25)
    for k, it in enumerate(items):
        cy = int(layer_top + (k + 0.5) * lh)
        if photo:
            _paste_ramekin(img, rx + bw + 26 + rr, cy, rr, it)
            d = ImageDraw.Draw(img)
        fpi = font("xbold", fp.size - 3) if len(it) > 20 else fp
        lines = wrap(d, it.lower(), fpi, W - px - 24)[:2]
        ph = len(lines) * (fpi.size + 2) + 14
        pw = max(d.textlength(ln, font=fpi) for ln in lines) + 28
        d.line((rx + bw - 4, cy, rx + bw + 26 if photo else px, cy), fill=hexrgb(PALETTE["ink"]), width=2)
        d.rounded_rectangle((px, cy - ph / 2, px + pw, cy + ph / 2), radius=14, fill=(255, 255, 255))
        yy = cy - ph / 2 + 6
        for ln in lines:
            d.text((px + 14, yy), ln, font=fpi, fill=PALETTE["ink"])
            yy += fpi.size + 2
    note = spec.get("source", "")
    sf = font("regular", 24)
    yy = H - 30 - 28 * len(wrap(d, note, sf, W - 120))
    for ln in wrap(d, note, sf, W - 120):
        d.text((60, yy), ln, font=sf, fill=PALETTE["ink"])
        yy += 28
    return img


# Photo look for 'what's inside' (Dec 17): AI product photos in content/gen/library/inside/, the clear glass
# bottle filled with the ingredients' own photo textures, on a soft studio backdrop.
GLASS_BODY = (0.22, 0.93)  # fill band of glass-bottle.png, as a share of its height (shoulder to inner base)


def _inside_dir():
    from .formats import GEN_DIR
    return GEN_DIR / "library" / "inside"


def _inside_photo_ok(spec):
    INSIDE_DIR = _inside_dir()
    prod = spec["product"].get("photo")
    return (INSIDE_DIR / "glass-bottle.png").exists() and bool(prod) and (INSIDE_DIR / f"{prod}.png").exists()


def _studio_bg(W, H, floor_y, base):
    """Soft studio sweep in the slide colour: lighter top, gentle vignette, a slightly darker floor."""
    import numpy as np
    b = np.array(hexrgb(PALETTE[base]), dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 1.06 - 0.10 * (yy / H)
    v -= 0.07 * (((xx - W / 2) / (W / 2)) ** 2)
    v -= 0.07 * np.clip((yy - floor_y + 40) / 140, 0, 1)  # floor: a soft darker sweep, no hard horizon
    out = np.clip(b[None, None, :] * v[:, :, None], 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGB")


def _contact_shadow(img, cx, y, w):
    from PIL import ImageFilter
    pad = 60
    sh = Image.new("L", (int(w) + 2 * pad, 80 + 2 * pad), 0)
    ImageDraw.Draw(sh).ellipse((pad, pad + 20, pad + w, pad + 60), fill=120)
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    img.paste((40, 45, 35), (int(cx - w / 2 - pad), int(y - 40 - pad)), sh)


def _wavy(x0, x1, y, amp, seed, n=40):
    import math
    import random
    rnd = random.Random(seed)
    ph1, ph2 = rnd.uniform(0, 6.3), rnd.uniform(0, 6.3)
    f1, f2 = rnd.uniform(1.0, 1.8), rnd.uniform(2.5, 4.0)
    return [(x0 + (x1 - x0) * i / n,
             y + amp * (0.7 * math.sin(f1 * 6.283 * i / n + ph1) + 0.3 * math.sin(f2 * 6.283 * i / n + ph2)))
            for i in range(n + 1)]


def _glass_fill(items, w, h, top, bot, seed):
    """The bottle's contents as one w x h RGB image: a photo-textured band per ingredient (label order, top =
    first), sand-art wavy edges for powders, flat edges for liquids, cylinder shading and a seam shadow."""
    import numpy as np
    from PIL import ImageFilter
    fill = Image.new("RGB", (w, h), (236, 242, 240))
    lh = (bot - top) / len(items)
    edges = []
    for k in range(len(items) + 1):
        y = top + k * lh
        if k in (0, len(items)):
            edges.append([(0, y), (w, y)])
            continue
        grainy = any(g in items[k - 1].lower() for g in GRAINY) or any(g in items[k].lower() for g in GRAINY)
        edges.append(_wavy(-4, w + 4, y, min(9, lh * 0.18) if grainy else 1.5, f"{seed}-{k}"))
    seam = Image.new("L", (w, h), 0)
    sd = ImageDraw.Draw(seam)
    for k, it in enumerate(items):
        tex = _texture(it, w, int(lh * 2) + 30)
        poly = edges[k] + list(reversed(edges[k + 1]))
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).polygon(poly, fill=255)
        y0 = max(0, int(top + k * lh - lh * 0.5) - 10)
        fill.paste(tex, (0, y0), m.crop((0, y0, w, y0 + tex.size[1])))
        if 0 < k:
            sd.line(edges[k], fill=110, width=3)
    sd.line([(0, top + 1), (w, top + 1)], fill=0, width=1)
    seam = seam.filter(ImageFilter.GaussianBlur(3))
    ImageDraw.Draw(fill).line([(0, top + 2), (w, top + 2)], fill=(250, 252, 252), width=3)  # surface glint
    arr = np.array(fill).astype(np.float32)
    arr *= (1 - 0.35 * np.array(seam, dtype=np.float32)[:, :, None] / 255)
    xs = (np.arange(w, dtype=np.float32) - w / 2) / (w / 2)
    shade = 1.0 - 0.38 * np.abs(xs) ** 2.2 + 0.05 * np.exp(-((xs + 0.35) / 0.12) ** 2)
    arr *= shade[None, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def slide_inside_photo(spec, idx, n, post):
    import numpy as np
    INSIDE_DIR = _inside_dir()
    from PIL import ImageFilter
    W, H = SLIDE_SIZE
    floor_y = 1150
    img = _studio_bg(W, H, floor_y, "sage")
    d = ImageDraw.Draw(img)
    if not spec.get("_reel") and idx > 1:
        d.text((60, 30), f"{idx} / {n}", font=font("semi", 28), fill=PALETTE["field"])
    title = spec.get("heading", "what's actually inside:")
    ft = font("black", 68)
    tw = d.textlength(title, font=ft)
    d.rectangle(((W - tw) / 2 - 24, 70, (W + tw) / 2 + 24, 170), fill=(255, 255, 255))
    d.text(((W - tw) / 2, 80), title, font=ft, fill=PALETTE["ink"])
    prod, items = spec["product"], spec["items"]
    bh = 900
    top = floor_y - bh
    # left: the product photo, its name printed on the blank wrap label
    pim = Image.open(INSIDE_DIR / f"{prod['photo']}.png").convert("RGBA")
    pw = int(pim.size[0] * bh / pim.size[1])
    pim = pim.resize((pw, bh), Image.LANCZOS)
    px0 = 24
    _contact_shadow(img, px0 + pw / 2, floor_y, pw * 0.9)
    pa = np.array(pim)
    lum = pa[:, :, :3].mean(2)
    col = pa[:, pw // 2]
    rows = np.where((lum[:, pw // 2] > 170) & (col[:, 3] > 200) & (np.abs(col[:, 0].astype(int) - col[:, 2]) < 25))[0]
    img.paste(pim, (px0, top), pim)
    d = ImageDraw.Draw(img)
    runs = np.split(rows, np.where(np.diff(rows) > 3)[0] + 1) if len(rows) else []
    run = max(runs, key=len) if len(runs) else []
    if len(run) > 40:  # the longest light run down the middle is the blank wrap label
        ly0, ly1 = top + run[0], top + run[-1]
        cx = px0 + pw / 2
        fn = font("black", 36)
        lines = wrap(d, prod["name"], fn, pw * 0.72)[:4]
        fs = font("semi", 26)
        block = len(lines) * 40 + 36
        yy = (ly0 + ly1) / 2 - block / 2
        for ln in lines:
            lw = d.textlength(ln, font=fn)
            d.text((cx - lw / 2, yy), ln, font=fn, fill=PALETTE["ink"])
            yy += 40
        lw = d.textlength(prod.get("size", ""), font=fs)
        d.text((cx - lw / 2, yy + 6), prod.get("size", ""), font=fs, fill=PALETTE["ink"])
    # right: the clear glass bottle, filled with every ingredient, then the glass laid back over it
    gim = Image.open(INSIDE_DIR / "glass-bottle.png").convert("RGBA")
    gw = int(gim.size[0] * bh / gim.size[1])
    gim = gim.resize((gw, bh), Image.LANCZOS)
    gx0 = 330
    _contact_shadow(img, gx0 + gw / 2, floor_y, gw * 0.9)
    ga = np.array(gim)
    sil = Image.fromarray(((ga[:, :, 3] > 30) * 255).astype(np.uint8), "L")
    inner = sil.filter(ImageFilter.MinFilter(19)).filter(ImageFilter.GaussianBlur(1.5))
    ftop, fbot = int(bh * GLASS_BODY[0]), int(bh * GLASS_BODY[1])
    band = Image.new("L", (gw, bh), 0)
    ImageDraw.Draw(band).rectangle((0, ftop, gw, fbot), fill=255)
    m = Image.fromarray(np.minimum(np.array(inner), np.array(band)), "L")
    fill = _glass_fill(items, gw, bh, ftop, fbot, post["id"])
    img.paste(fill, (gx0, top), m)
    inside = np.array(m, dtype=np.float32) / 255
    ga[:, :, 3] = (ga[:, :, 3] * (1 - 0.75 * inside)).astype(np.uint8)  # thin the frost over the contents
    glass = Image.fromarray(ga, "RGBA")
    img.paste(glass, (gx0, top), glass)
    d = ImageDraw.Draw(img)
    _ai_tag(d, W - 30, 190)
    # pills, evenly spaced, each led by a line to the middle of its layer
    lh = (fbot - ftop) / len(items)
    p_top, p_bot = 245, floor_y - 10
    ps = (p_bot - p_top) / len(items)
    rr = int(min(28, ps / 2 - 3))
    gx1 = gx0 + gw
    rx = gx1 + 40
    pxl = rx + 2 * rr + 12
    fp = font("xbold", 29 if len(items) <= 12 else 25)
    for k, it in enumerate(items):
        ly = int(top + ftop + (k + 0.5) * lh)
        cy = int(p_top + (k + 0.5) * ps)
        row = np.where(np.array(m)[ly - top] > 128)[0]
        lx = gx0 + (row.max() if len(row) else gw - 20) - 14
        d.ellipse((lx - 6, ly - 6, lx + 6, ly + 6), fill=(255, 255, 255), outline=hexrgb(PALETTE["ink"]), width=2)
        d.line((lx + 6, ly, gx1 + 10, ly, rx, cy), fill=hexrgb(PALETTE["ink"]), width=2)
        _paste_ramekin(img, rx + rr, cy, rr, it)
        d = ImageDraw.Draw(img)
        fpi = font("xbold", fp.size - 3) if len(it) > 20 else fp
        lines = wrap(d, it.lower(), fpi, W - pxl - 24)[:2]
        ph = len(lines) * (fpi.size + 2) + 14
        pw2 = max(d.textlength(ln, font=fpi) for ln in lines) + 28
        d.rounded_rectangle((pxl, cy - ph / 2, pxl + pw2, cy + ph / 2), radius=14, fill=(255, 255, 255))
        yy = cy - ph / 2 + 6
        for ln in lines:
            d.text((pxl + 14, yy), ln, font=fpi, fill=PALETTE["ink"])
            yy += fpi.size + 2
    note = spec.get("source", "")
    sf = font("regular", 24)
    yy = H - 30 - 28 * len(wrap(d, note, sf, W - 120))
    for ln in wrap(d, note, sf, W - 120):
        d.text((60, yy), ln, font=sf, fill=PALETTE["ink"])
        yy += 28
    return img


def slide_swap(spec, idx, n, post):
    """'If you buy X, try Y': usual product on top, a thin rule, the swap below; prices and unit prices."""
    W, H = SLIDE_SIZE
    img = new_canvas(SLIDE_SIZE, "cream")
    d = ImageDraw.Draw(img)
    if not spec.get("_reel"):
        d.text((60, 30), f"{idx} / {n}", font=font("semi", 28), fill=PALETTE["field"])
    half = (H - 120) // 2
    for k, (tag, p, bg) in enumerate((("IF YOU BUY", spec["buy"], "#FFFFFF"), ("TRY", spec["try"], PALETTE["sage"]))):
        y0 = 90 + k * (half + 10)
        d.rounded_rectangle((50, y0, W - 50, y0 + half - 10), radius=30, fill=hexrgb(bg))
        _pill(d, W // 2, y0 + 30, tag, PALETTE["tomato"] if k == 0 else PALETTE["field"], PALETTE["cream"], size=30)
        fn = font("black", 60)
        yy = y0 + 110
        for ln in wrap(d, p["name"], fn, W - 200)[:2]:
            lw = d.textlength(ln, font=fn)
            d.text(((W - lw) / 2, yy), ln, font=fn, fill=PALETTE["ink"])
            yy += 68
        fs = font("semi", 34)
        lw = d.textlength(p["size"], font=fs)
        d.text(((W - lw) / 2, yy + 4), p["size"], font=fs, fill=PALETTE["ink"])
        fp = font("black", 92)
        line = p["price"]
        lw = d.textlength(line, font=fp)
        d.text(((W - lw) / 2, yy + 60), line, font=fp, fill=PALETTE["tomato"] if k == 0 else PALETTE["field"])
        fu = font("xbold", 40)
        lw = d.textlength(p["unit"], font=fu)
        d.text(((W - lw) / 2, yy + 170), p["unit"], font=fu, fill=PALETTE["ink"])
    if spec.get("note"):
        _centered(d, spec["note"], font("bold", 30), 30, W, H - 120, PALETTE["field"], max_w=W - 120)
    if spec.get("source"):
        sf = font("regular", 22)
        _centered(d, spec["source"], sf, 22, W, H - 44, PALETTE["ink"], max_w=W - 120)
    return img


PLATE_TINTS = [("blueberr", "#4B5C9E"), ("yogurt", "#F7F4EC"), ("egg", "#F6D77A"), ("tortilla", "#E9D3A6"),
               ("carrot", "#F08A2E"), ("bread", "#E3C28F"), ("peanut", "#C99A5B"), ("cheddar", "#F2B33D")]


def slide_plate(spec, idx, n, post):
    """One plate: a drawn plate with its 3 ingredients, a cost line per ingredient, the plate total."""
    W, H = SLIDE_SIZE
    img = new_canvas(SLIDE_SIZE, "cream")
    d = ImageDraw.Draw(img)
    if not spec.get("_reel"):
        d.text((60, 30), f"{idx} / {n}", font=font("semi", 28), fill=PALETTE["field"])
    f, lines, size = fit_text(d, spec["title"], "black", W - 160, 160, start=80)
    y = int(draw_lines(d, (80, 90), lines, f, PALETTE["field"], size)) + 10
    cx, cy, r = W // 2, y + 300, 285
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255), outline=hexrgb("#D8D2C4"), width=6)
    d.ellipse((cx - r + 40, cy - r + 40, cx + r - 40, cy + r - 40), outline=hexrgb("#ECE6D8"), width=4)
    items = spec["items"][:3]
    tints = [next((c for k2, c in PLATE_TINTS + BOWL_TINTS if k2 in it["short"].lower()), "#E9C46A") for it in items]
    for k, it in enumerate(items):
        a = -1.5708 + k * 2.0944
        px, py = cx + int(135 * np.cos(a)), cy + int(135 * np.sin(a))
        d.ellipse((px - 112, py - 112, px + 112, py + 112), fill=hexrgb(tints[k]), outline=hexrgb("#BDB6A8"), width=3)
        lab = it["short"]
        fl = font("xbold", 30)
        lw = d.textlength(lab, font=fl)
        d.rounded_rectangle((px - lw / 2 - 12, py - 22, px + lw / 2 + 12, py + 22), radius=20, fill=(255, 255, 255))
        d.text((px - lw / 2, py - 18), lab, font=fl, fill=PALETTE["ink"])
    y = cy + r + 50
    fr, fc = font("semi", 34), font("xbold", 36)
    for it in items:
        d.text((80, y), it["name"], font=fr, fill=PALETTE["ink"])
        lw = d.textlength(it["cost"], font=fc)
        d.text((W - 80 - lw, y), it["cost"], font=fc, fill=PALETTE["ink"])
        y += 52
    d.line((80, y + 6, W - 80, y + 6), fill=hexrgb(PALETTE["ink"]), width=3)
    ft = font("black", 64)
    tot = spec["total"]
    d.text((80, y + 24), "Per plate", font=font("black", 48), fill=PALETTE["field"])
    lw = d.textlength(tot, font=ft)
    d.text((W - 80 - lw, y + 14), tot, font=ft, fill=PALETTE["tomato"])
    if spec.get("source"):
        _centered(d, spec["source"], font("regular", 22), 22, W, H - 70, PALETTE["ink"], max_w=W - 120)
    return img


def slide_store(spec, idx, n, post):
    """'Store it right': one food, fridge and freezer times side by side, one tip, the source."""
    W, H = SLIDE_SIZE
    img = new_canvas(SLIDE_SIZE, "cream")
    d = ImageDraw.Draw(img)
    if not spec.get("_reel"):
        d.text((60, 30), f"{idx} / {n}", font=font("semi", 28), fill=PALETTE["field"])
    f, lines, size = fit_text(d, spec["title"], "black", W - 160, 260, start=100)
    y = int(draw_lines(d, (80, 110), lines, f, PALETTE["field"], size)) + 40
    cw = (W - 160 - 30) // 2
    for k, (lab, val, bg) in enumerate((("FRIDGE · 40°F", spec["fridge"], "#D8ECF5"), ("FREEZER · 0°F", spec["freezer"], "#E6E2F3"))):
        x = 80 + k * (cw + 30)
        d.rounded_rectangle((x, y, x + cw, y + 560), radius=30, fill=hexrgb(bg))
        _pill(d, x + cw // 2, y + 30, lab, PALETTE["field"], PALETTE["cream"], size=26)
        fv, vl, vs = fit_text(d, val, "black", cw - 50, 380, start=84)
        yy = y + 120 + max(0, (380 - len(vl) * vs * 1.08) / 2)
        for ln in vl:
            lw = d.textlength(ln, font=fv)
            d.text((x + (cw - lw) / 2, yy), ln, font=fv, fill=PALETTE["ink"])
            yy += int(vs * 1.08)
    y += 610
    if spec.get("tip"):
        _centered(d, spec["tip"], font("bold", 40), 40, W, y, PALETTE["ink"], max_w=W - 160)
    if spec.get("source"):
        _centered(d, spec["source"], font("regular", 24), 24, W, H - 80, PALETTE["ink"], max_w=W - 120)
    return img


def slide_spots(spec, idx, n, post):
    """'Open this weekend' list: day pill, area title, one row per market with its hours on the right.
    Row positions come from weekend.row_y so Instagram user tags land on their rows."""
    from .weekend import ROW_H, row_y
    W, H = SLIDE_SIZE
    img = new_canvas(SLIDE_SIZE, "cream")
    d = ImageDraw.Draw(img)
    d.text((60, 30), f"{idx} / {n}", font=font("semi", 28), fill=PALETTE["field"])
    pill = f"{spec['day']} · {spec['date'].upper()}"
    fp = font("black", 40)
    pw = d.textlength(pill, font=fp) + 56
    d.rounded_rectangle((80, 100, 80 + pw, 166), radius=33, fill=hexrgb(PALETTE["field"]))
    d.text((108, 110), pill, font=fp, fill=PALETTE["butter"])
    d.text((80, 190), spec["title"], font=font("black", 84), fill=PALETTE["field"])
    right = W - 80
    for i, r in enumerate(spec["rows"]):
        y = row_y(i, len(spec["rows"]))
        d.rounded_rectangle((60, y, W - 60, y + ROW_H - 18), radius=24, fill=hexrgb(PALETTE["sage"]))
        fh = font("black", 44)
        hw = d.textlength(r["hours"], font=fh)
        d.text((right - 20 - hw, y + 38), r["hours"], font=fh, fill=PALETTE["tomato"])
        name_w = right - 20 - hw - 40 - 90
        size = 46
        while size > 32 and d.textlength(r["name"], font=font("xbold", size)) > name_w:
            size -= 2
        d.text((90, y + 22), r["name"], font=font("xbold", size), fill=PALETTE["ink"])
        sub = " · ".join(x for x in (r.get("tag"), r.get("where")) if x)
        fs = font("medium", 30)
        while sub and d.textlength(sub, font=fs) > name_w:
            sub = sub[: sub.rfind(" ")].rstrip(" ·,") + "…" if " " in sub else ""
        d.text((90, y + 22 + size + 14), sub, font=fs, fill="#44504A")
    if spec.get("source"):
        _centered(d, spec["source"], font("regular", 24), 24, W, H - 70, PALETTE["ink"], max_w=W - 120)
    return img


def badge(img: Image.Image, cover: bool = False) -> Image.Image:
    """Small round RG badge top right on every carousel slide; '<<< SWIPE' beside it on the cover."""
    W, _ = img.size
    d = ImageDraw.Draw(img)
    r = 30
    cx, cy = W - 36 - r, 18 + r
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=hexrgb(PALETTE["field"]), outline=hexrgb(PALETTE["cream"]), width=3)
    fb = font("black", 26)
    lw = d.textlength("RG", font=fb)
    d.text((cx - lw / 2, cy - 16), "RG", font=fb, fill=PALETTE["cream"])
    if cover:
        fs = font("black", 28)
        t = "<<< SWIPE"
        tw = d.textlength(t, font=fs)
        x1 = cx - r - 14
        d.rounded_rectangle((x1 - tw - 32, cy - 24, x1, cy + 24), radius=24, fill=hexrgb(PALETTE["butter"]))
        d.text((x1 - tw - 16, cy - 17), t, font=fs, fill=PALETTE["ink"])
    return img


def slide_bowls(spec, idx, n, post):
    """Then-vs-now style: two products, every ingredient in its own bowl, in label order."""
    W, H = SLIDE_SIZE
    img = new_canvas(SLIDE_SIZE, "cream")
    d = ImageDraw.Draw(img)
    if not spec.get("_reel"): d.text((80, 60), f"{idx} / {n}", font=font("semi", 30), fill=PALETTE["field"])
    f, lines, size = fit_text(d, spec["title"], "black", W - 160, 150, start=72)
    y = int(draw_lines(d, (80, 100), lines, f, PALETTE["field"], size)) + 14
    sides = spec["sides"][:2]
    photo = ing_photos_ok(spec, [it for sd in sides for it in sd["items"]])
    if photo:
        _ai_tag(d, W - 60, 52)
    gap = 30
    ncols = [3 if len(sd["items"]) > 8 else 2 for sd in sides]
    widths = [int((W - 120 - gap) * c / sum(ncols)) for c in ncols]
    bottom = 1250 if spec.get("source") else 1300
    for i, sd in enumerate(sides):
        cw = widths[i]
        x = 60 + sum(widths[:i]) + i * gap
        d.rounded_rectangle((x, y, x + cw, bottom), radius=26, fill=hexrgb("#FFFFFF" if i else PALETTE["sage"]))
        _pill(d, x + cw // 2, y + 20, sd["tag"], PALETTE["field"] if i else PALETTE["tomato"], PALETTE["cream"], size=26)
        fn = font("xbold", 34)
        yy = y + 74
        for ln in wrap(d, sd["name"], fn, cw - 40)[:2]:
            lw = d.textlength(ln, font=fn)
            d.text((x + (cw - lw) / 2, yy), ln, font=fn, fill=PALETTE["ink"])
            yy += 40
        cnt = f"{len(sd['items'])} ingredient" + ("s" if len(sd["items"]) != 1 else "")
        fc = font("black", 40)
        lw = d.textlength(cnt, font=fc)
        d.text((x + (cw - lw) / 2, yy + 4), cnt, font=fc, fill=PALETTE["tomato"])
        top = yy + 70
        items = sd["items"]
        cols = 3 if len(items) > 8 else 2 if len(items) > 1 else 1
        rows = max(1, -(-len(items) // cols))
        cell_h = min(300, (bottom - top - 10) // rows)
        r = int(min(cw / cols / 2 - 40, cell_h * 0.32))
        fl = font("semi", 20 if r < 45 else 22 if r < 60 else 26)
        for k, it in enumerate(items):
            row, col = divmod(k, cols)
            cx = x + int(cw / cols * (col + 0.5))
            cy = top + row * cell_h + r + 6
            _bowl(d, cx, cy, r, it, fl, int(cw / cols) - 14, img if photo else None)
    if spec.get("source"):
        sf = font("regular", 24)
        yy = H - 36 - 28 * len(wrap(d, spec["source"], sf, W - 160))
        for ln in wrap(d, spec["source"], sf, W - 160):
            d.text((80, yy), ln, font=sf, fill=PALETTE["ink"])
            yy += 28
    return img


def slide_expose(spec, idx, n, post, swipe=True):
    """Dense all-caps text centered over a darkened photo, kicker on top, 'Swipe' at the bottom."""
    W, H = SLIDE_SIZE
    ph = _slide_photo(spec.get("photo_query"), SLIDE_SIZE, f"{post['id']}-{idx}")
    img = _shade(ph, 0.55, 0.75) if ph else new_canvas(SLIDE_SIZE, "field")
    if ph:
        img = Image.blend(img, Image.new("RGB", SLIDE_SIZE, (0, 0, 0)), 0.25)
    d = ImageDraw.Draw(img)
    if idx == 1:
        _series_pill(d, 80, 70, post["series_label"], size=30)
    elif not spec.get("_reel"):
        d.text((80, 70), f"{idx} / {n}", font=font("semi", 30), fill=PALETTE["cream"])
    big = idx == 1 or spec.get("big")
    text = spec["text"].upper()
    f, lines, size = fit_text(d, text, "black" if big else "xbold", W - 180, 760 if big else 820,
                              start=104 if big else 56, spacing=1.08)
    kick = spec.get("kicker", "").upper()
    fk = font("black", 44)
    block = len(lines) * size * 1.08 + (80 if kick else 0)
    y = int((H - block) / 2)
    if kick:
        lw = d.textlength(kick, font=fk)
        d.text(((W - lw) / 2, y), kick, font=fk, fill=PALETTE["butter"], stroke_width=3, stroke_fill=PALETTE["ink"])
        y += 80
    for ln in lines:
        lw = d.textlength(ln, font=f)
        d.text(((W - lw) / 2, y), ln, font=f, fill="#FFFFFF", stroke_width=max(3, size // 18), stroke_fill=PALETTE["ink"])
        y += int(size * 1.08)
    if spec.get("source"):
        sf = font("medium", 24)
        _centered(d, spec["source"], sf, 24, W, H - 120, PALETTE["cream"], stroke=2, max_w=W - 160)
    if swipe and idx < n and not spec.get("_reel"):
        lw = d.textlength("Swipe", font=font("semi", 32))
        d.text(((W - lw) / 2, H - 70), "Swipe", font=font("semi", 32), fill=PALETTE["cream"])
    if ph:
        _stock_tag(d, W - 80, 82, right=True)
    return img


def slide_cuts(spec, idx, n, post):
    """'Complete ___ cuts guide': white board, big title with a red banner, photo tiles with a price chip each."""
    W, H = SLIDE_SIZE
    img = Image.new("RGB", SLIDE_SIZE, (255, 255, 255))
    d = ImageDraw.Draw(img)
    if idx == 1:
        _series_pill(d, 60, 40, post["series_label"], size=26)
    elif not spec.get("_reel"):
        d.text((60, 44), f"{idx} / {n}", font=font("semi", 28), fill=PALETTE["field"])
    ft = font("black", 84)
    _centered(d, spec.get("heading") or spec["title"], ft, 84, W, 92, PALETTE["ink"])
    fb = font("black", 78)
    band = spec.get("band", "Cuts Guide")
    bw = d.textlength(band, font=fb) + 70
    d.rounded_rectangle(((W - bw) / 2, 190, (W + bw) / 2, 290), radius=18, fill=hexrgb(PALETTE["tomato"]))
    d.text(((W - bw) / 2 + 35, 196), band, font=fb, fill="#FFFFFF")
    y = 306
    if spec.get("sub"):
        y = _centered(d, spec["sub"], font("semi", 28), 28, W, y + 4, PALETTE["ink"], max_w=W - 120) + 6
    tiles = spec["tiles"][:8]
    cols, gap = 2, 18
    rows = -(-len(tiles) // cols)
    tw = (W - 120 - gap) // cols
    bottom = H - (96 if spec.get("source") else 50)
    th = (bottom - y - gap * (rows - 1)) // rows
    # Stock search can't tell chicken cuts apart, so tiles are price cards: big price, cut name, cheapest in butter.
    vals = [float(t["price"].strip("$¢")) / (100 if t["price"].endswith("¢") else 1) for t in tiles]
    lo = min(vals)
    for k, t in enumerate(tiles):
        x0 = 60 + (k % cols) * (tw + gap)
        y0 = y + (k // cols) * (th + gap)
        best = vals[k] == lo
        d.rounded_rectangle((x0, y0, x0 + tw, y0 + th), radius=22,
                            fill=hexrgb(PALETTE["butter"] if best else PALETTE["sage"]))
        fp = font("black", min(96, int(th * 0.5)))
        pw = d.textlength(t["price"], font=fp)
        d.text((x0 + (tw - pw) / 2, y0 + th * 0.12), t["price"], font=fp, fill=PALETTE["tomato"])
        fl = font("xbold", 36)
        lw = d.textlength(t["label"], font=fl)
        d.text((x0 + (tw - lw) / 2, y0 + th * 0.12 + fp.size + 14), t["label"], font=fl, fill=PALETTE["ink"])
        fu = font("semi", 24)
        u = "cheapest / lb" if best else "per lb"
        uw = d.textlength(u, font=fu)
        d.text((x0 + (tw - uw) / 2, y0 + th * 0.12 + fp.size + 58), u, font=fu, fill=PALETTE["field"])
    if spec.get("source"):
        sf = font("regular", 23)
        lines = wrap(d, spec["source"], sf, W - 120)
        yy = H - 18 - 27 * len(lines)
        for ln in lines:
            d.text((60, yy), ln, font=sf, fill=PALETTE["ink"])
            yy += 27
    return img


ASK_COLORS = {"field": PALETTE["field"], "navy": "#1F3F7A", "plum": "#6B2D5C", "teal": "#0F5C63", "brick": "#7A2E1D"}


def slide(spec: dict, idx: int, n: int, post: dict, swipe: bool = True) -> Image.Image:
    kind = spec.get("type", "text")
    if kind.startswith("bold_"):  # grocery-flyer look (rg/bold.py, Jan 1 2027)
        from .bold import slide as bold_slide
        return bold_slide(spec, idx, n, post)
    if kind == "gen_photo":  # generated food photo + labelled spread (rg/formats.py, Dec 10 2026)
        from .formats import slide_gen_photo
        return slide_gen_photo(spec, idx, n, post)
    if kind == "food_grid":  # 3x3 labelled food cutouts on pastel (rg/formats.py, Dec 14 2026)
        from .formats import slide_food_grid
        return slide_food_grid(spec, idx, n, post)
    if kind == "photo_title":
        return slide_photo_title(spec, idx, n, post, swipe)
    if kind == "labels":
        return slide_labels(spec, idx, n, post)
    if kind == "grid":
        return slide_grid(spec, idx, n, post)
    if kind == "myth_fact":
        return slide_myth_fact(spec, idx, n, post)
    if kind == "headline":
        return slide_headline(spec, idx, n, post)
    if kind == "tier":
        return slide_tier(spec, idx, n, post)
    if kind in ("clean_photo", "where"):  # clean photo carousel (rg/formats.py, Dec 9 2026)
        from .formats import slide_clean_photo, slide_where
        return (slide_clean_photo if kind == "clean_photo" else slide_where)(spec, idx, n, post)
    if kind == "tiers":  # budget / middle / splurge columns (rg/formats.py)
        from .formats import slide_tiers
        return slide_tiers(spec, idx, n, post)
    if kind == "cuts":
        return slide_cuts(spec, idx, n, post)
    if kind == "bowls":
        return slide_bowls(spec, idx, n, post)
    if kind == "inside":
        return slide_inside(spec, idx, n, post)
    if kind == "swap":
        return slide_swap(spec, idx, n, post)
    if kind == "plate":
        return slide_plate(spec, idx, n, post)
    if kind == "store":
        return slide_store(spec, idx, n, post)
    if kind == "expose":
        return slide_expose(spec, idx, n, post, swipe)
    if kind == "cart":
        return slide_cart(spec, idx, n, post)
    if kind == "spots":
        return slide_spots(spec, idx, n, post)
    if kind == "basket":
        return slide_basket(spec, idx, n, post)
    bg = "field" if kind in ("cover", "cta") else "cream"
    img = new_canvas(SLIDE_SIZE, bg)
    if spec.get("bg") in ASK_COLORS:  # Ask Austin posts (rg/ask.py) rotate the cover color
        img = Image.new("RGB", SLIDE_SIZE, hexrgb(ASK_COLORS[spec["bg"]]))
    d = ImageDraw.Draw(img)
    fg = PALETTE["cream"] if bg == "field" else PALETTE["field"]
    W = SLIDE_SIZE[0] - 160
    if kind == "cover":
        _series_pill(d, 80, 90, post["series_label"], size=36)
        f, lines, size = fit_text(d, spec["title"], "black", W, 640, start=132)
        y = draw_lines(d, (80, 230), lines, f, fg, size)
        if spec.get("sub"):
            ff = font("semi", 46)
            y += 30
            for ln in wrap(d, spec["sub"], ff, W):
                d.text((80, y), ln, font=ff, fill=PALETTE["butter"])
                y += 58
        if spec.get("photo"):
            from .bold import cutout, label, paste
            paste(img, cutout(spec["photo"], 560, int(1215 - y - 30)), 740, (y + 30 + 1215) / 2)
            label(img, "AI image", 1000, 1268, fg=PALETTE["cream"], anchor="rm")
            d = ImageDraw.Draw(img)
        handle_tag(d, 80, 1250)
        if swipe:
            d.text((830, 1250), "Swipe  →", font=font("semi", 34), fill=PALETTE["butter"])
        return img
    if not spec.get("_reel"): d.text((80, 80), f"{idx} / {n}", font=font("semi", 32), fill=fg)
    big = kind in ("text", "cta")
    f, lines, size = fit_text(d, spec["title"], "black", W, 420 if big else 330, start=112 if big else 96)
    y0 = 150
    if big:
        nb = len(wrap(d, spec.get("body") or "", font("medium", 48), W)) if spec.get("body") else 0
        block = len(lines) * size * 1.08 + 40 + nb * 62
        y0 = max(150, int((1180 - block) / 2))
    y = draw_lines(d, (80, y0), lines, f, fg, size) + 40
    if kind == "compare":
        cards = spec["cards"]
        cw = (W - 40 * (len(cards) - 1)) // len(cards)
        for i, c in enumerate(cards):
            price_card(img, 80 + i * (cw + 40), y, cw, 430, c["label"], c["price"], c.get("unit", "per dozen"),
                       sub=c.get("sub", ""), hi=c.get("hi", False))
        y += 470
    if kind == "list":
        fi = font("bold", 50)
        for it in spec["items"]:
            mark = it.get("mark", "check")
            col = {"check": PALETTE["field"], "x": PALETTE["tomato"], "q": PALETTE["butter"]}[mark]
            d.ellipse((80, y + 6, 126, y + 52), fill=hexrgb(col))
            for ln in wrap(d, it["text"], fi, W - 70):
                d.text((150, y), ln, font=fi, fill=PALETTE["ink"])
                y += 62
            y += 30
    body = spec.get("body")
    if body:
        fb = font("medium", 48)
        for ln in wrap(d, body, fb, W):
            d.text((80, y), ln, font=fb, fill=PALETTE["cream"] if bg == "field" else PALETTE["ink"])
            y += 62
    if spec.get("source"):
        sf = font("regular", 26)
        lines = wrap(d, spec["source"], sf, W)
        yy = 1290 - 32 * len(lines)
        for ln in lines:
            d.text((80, yy), ln, font=sf, fill=PALETTE["cream"] if bg == "field" else PALETTE["ink"])
            yy += 32
    if kind == "cta":
        wordmark(d, 80, 1130, scale=0.9)
    return img


def render_carousel(post: dict, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    hook = post["hooks"][post["chosen_hook"]]
    slides = [dict(post["slides"][0], title=hook["screen"])] + post["slides"][1:]
    paths = []
    for i, s in enumerate(slides, start=1):
        img = slide(s, i, len(slides), post, swipe=i > 1)
        if post.get("style") not in ("clean", "grid", "bold"):  # clean and grid looks stay free of badges
            img = badge(img, cover=i == 1)
        p = out_dir / f"{post['id']}-{i:02d}.jpg"
        img.save(p, quality=93)
        paths.append(str(p))
    if not 2 <= len(paths) <= 10:
        raise ValueError("Buffer image carousels take 2 to 10 slides")
    return {"images": paths}
