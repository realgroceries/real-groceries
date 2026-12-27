"""Short music-only formats modeled on John's favorite Reels and carousels (Dec 7, 2026).

Formats only: layouts, pacing and text structure. Our own wording, stock photos and music.

Reels (no narration, 10-16 s, loop-friendly):
  just    one label per beat: small serif setup line + one big serif word over a full-bleed photo
  tags    ingredient tiles with price tags popping in one by one, then the plate with its total

Carousel slide:
  tiers   one product, three price columns (budget / middle / splurge) with unit prices
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import render
from .brand import FONTS, PALETTE, REEL_SIZE, SLIDE_SIZE, font, hexrgb, new_canvas, wrap, wordmark

FPS = render.FPS
W, H = REEL_SIZE
XF = 0.3  # crossfade between beats


def serif(size: int, weight: int = 400, italic: bool = False) -> ImageFont.FreeTypeFont:
    name = "PlayfairDisplay-Italic[wght].ttf" if italic else "PlayfairDisplay[wght].ttf"
    f = ImageFont.truetype(str(FONTS / name), size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:  # noqa: BLE001  static font build: keep its weight
        pass
    return f


def _photo(q: str | None, size, seed: str, pid=None) -> Image.Image | None:
    if pid:
        from . import photos
        hit = photos.by_id(pid)
        path = photos._download(hit) if hit else None
        if path:
            return render._cover(Image.open(path).convert("RGB"), size)
    if not q:
        return None
    return render._slide_photo(q, size, seed, strict=True) or render._slide_photo(q, size, seed)


def _ease(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def _alpha_text(img: Image.Image, xy, text, fnt, fill, a: float, stroke=0, stroke_fill=None, anchor="mm"):
    if a <= 0:
        return
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rgb = hexrgb(fill) if isinstance(fill, str) else fill
    sf = hexrgb(stroke_fill) if isinstance(stroke_fill, str) else stroke_fill
    d.text(xy, text, font=fnt, fill=(*rgb, int(255 * a)), anchor=anchor,
           stroke_width=stroke, stroke_fill=(*sf, int(255 * a)) if sf else None)
    img.paste(layer, (0, 0), layer)


def _stock(img: Image.Image, label: str = "Stock photo"):
    d = ImageDraw.Draw(img, "RGBA")
    fl = font("semi", 26)
    lw = d.textlength(label, font=fl)
    d.rounded_rectangle((W - 150 - lw - 30, 150, W - 140, 194), radius=20, fill=(27, 27, 27, 140))
    d.text((W - 150 - lw - 10, 156), label, font=fl, fill=(255, 255, 255, 220))


def _dim(img: Image.Image, k: float) -> Image.Image:
    arr = np.asarray(img, dtype=np.float32)
    ys = np.linspace(-1, 1, img.height, dtype=np.float32)[:, None, None]
    shade = k + 0.12 * ys ** 2  # a little darker at top and bottom
    return Image.fromarray((arr * (1 - shade)).clip(0, 255).astype(np.uint8))


# ------------------------------------------------------------------ voice
def _voice(says: list[str], voice_cfg: dict | None):
    """One continuous ElevenLabs take. Returns (audio, starts, words). Without a key: silence with estimated
    timings, so layouts can be checked locally."""
    from . import tts
    if voice_cfg and os.environ.get("ELEVENLABS_API_KEY"):
        audio, starts, _model, words = tts.speak_script_words(says, voice_cfg)
        return audio, list(starts), words
    starts, words, t = [], [], 0.0
    for s in says:
        starts.append(t)
        for w in s.split():
            words.append((t, t + 0.33, w))
            t += 0.36
        t += 0.4
    return np.zeros(int(t * tts.SR), dtype=np.float32), starts, words


def _word_at(words, start, end, target: str) -> float | None:
    key = re.sub(r"[^a-z0-9]", "", target.lower())
    for ws, _we, w in words:
        if start - 0.05 <= ws < end and re.sub(r"[^a-z0-9]", "", w.lower()).startswith(key[:5]):
            return ws
    return None


# ------------------------------------------------------------------ "just" Reel
def _just_base(beat, post, i) -> tuple[Image.Image, bool | str]:
    if beat.get("gen"):  # a food photo from our generated library (content/gen/library/<name>.jpg)
        gp = gen_photo_path(post, beat["gen"])
        if gp:
            ph = render._cover(Image.open(gp).convert("RGB"), (round(W * 1.04), round(H * 1.04)))
            return _dim(ph, 0.42), "ai"
    ph = _photo(beat.get("photo_query"), (round(W * 1.04), round(H * 1.04)), f"{post['id']}-{i}", beat.get("photo_id"))
    if ph is None:
        return new_canvas((round(W * 1.04), round(H * 1.04)), beat.get("bg", "field")), False
    return _dim(ph, 0.42), True


def _just_frame(beat, base, stock, local, dur) -> Image.Image:
    z = 1 + 0.04 * min(local / max(dur, 0.1), 1)
    cw, ch = round(base.width / z), round(base.height / z)
    l, t = (base.width - cw) // 2, (base.height - ch) // 2
    img = base.crop((l, t, l + cw, t + ch)).resize((W, H), Image.BILINEAR)
    d = ImageDraw.Draw(img)
    cy = beat.get("y", 900)
    small = beat.get("small", "")
    fs = serif(56, 420)
    lines = wrap(d, small, fs, 820) if small else []
    a1 = _ease((local - 0.05) / 0.35)
    y = cy - 70 - (len(lines) - 1) * 70
    for ln in lines:
        _alpha_text(img, (W / 2, y), ln, fs, "#FFFFFF", a1)
        y += 70
    big = beat.get("big", "")
    if big:
        size = 210
        while size > 90 and ImageDraw.Draw(img).textlength(big, font=serif(size, 560)) > 860:
            size -= 8
        a2 = _ease((local - beat.get("big_at", 0.7)) / 0.3)
        _alpha_text(img, (W / 2, cy + 40 + size * 0.38), big, serif(size, 560), "#FFFFFF", a2)
    if beat.get("after"):
        a3 = _ease((local - beat.get("after_at", 1.4)) / 0.35)
        _alpha_text(img, (W / 2, cy + 340), beat["after"], serif(52, 420, italic=True), "#FFFFFF", a3)
    if beat.get("source"):
        _alpha_text(img, (W / 2, 1470), beat["source"], font("medium", 28), "#FFFFFF", 0.85 * a1)
    if beat.get("wordmark"):
        wordmark(ImageDraw.Draw(img), 80, 1640, scale=0.75)
    if stock:
        _stock(img, "AI image" if stock == "ai" else "Stock photo")
    return img


def render_just(post: dict, out_dir: Path, music: Path | None, music_db: float = -4.0,
                voice_cfg: dict | None = None) -> dict:
    beats = [dict(b) for b in post["beats"]]
    if post.get("end"):  # "Comment MAP to receive ..." closes every video (John, Dec 8 2026)
        e = post["end"]
        beats = [dict(b, wordmark=False) for b in beats] + [
            {"bg": "field", "small": "Comment", "big": e["keyword"], "big_at": 0.3, "after": f"to receive {e['asset']}",
             "after_at": 0.9, "say": e["say"], "secs": 3.0, "wordmark": True}]
    bases = [_just_base(b, post, i) for i, b in enumerate(beats)]
    durs = [float(b.get("secs", 3.0)) for b in beats]
    audio = None
    if post.get("voice"):
        audio, starts, words = _voice([b["say"] for b in beats], voice_cfg)
        from . import tts
        end = len(audio) / tts.SR + 0.7
        bounds = starts + [end]
        durs = [bounds[i + 1] - bounds[i] for i in range(len(beats))]
        for i, b in enumerate(beats):
            at = _word_at(words, bounds[i], bounds[i + 1], b.get("big", "").split()[0]) if b.get("big") else None
            if at is not None:
                b["big_at"] = max(0.15, at - bounds[i] - 0.05)
            b["after_at"] = max(b.get("big_at", 0.7) + 0.6, (bounds[i + 1] - bounds[i]) * 0.55)

    def frame(t):
        acc = 0.0
        for i, d in enumerate(durs):
            if t < acc + d or i == len(durs) - 1:
                local = t - acc
                img = _just_frame(beats[i], *bases[i], local, d)
                if i + 1 < len(durs) and d - local < XF:
                    nxt = _just_frame(beats[i + 1], *bases[i + 1], 0, durs[i + 1])
                    img = Image.blend(img, nxt, 1 - (d - local) / XF)
                return img
            acc += d
    return _encode(post, out_dir, frame, sum(durs), music, music_db,
                   photos=[s for _, s in bases], audio=audio)


# ------------------------------------------------------------------ "tags" Reel
def _rounded(img: Image.Image, r: int) -> Image.Image:
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, *img.size), radius=r, fill=255)
    out = Image.new("RGBA", img.size)
    out.paste(img, (0, 0), m)
    return out


def _tag(d: ImageDraw.ImageDraw, cx, cy, price, label, k: float):
    """Price tag that pops in (k from 0 to 1, slight overshoot)."""
    if k <= 0:
        return
    s = 1.12 - 0.12 * k if k < 1 else 1.0
    s *= min(k * 1.6, 1.0) ** 0.5
    fp = font("black", int(78 * s))
    fl = font("semi", int(32 * s))
    pw = max(d.textlength(price, font=fp), d.textlength(label, font=fl)) + 56 * s
    ph = 150 * s
    d.rounded_rectangle((cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2), radius=int(26 * s),
                        fill=hexrgb(PALETTE["cream"]), outline=hexrgb(PALETTE["ink"]), width=max(2, int(4 * s)))
    d.text((cx, cy - 18 * s), price, font=fp, fill=hexrgb(PALETTE["tomato"]), anchor="mm")
    d.text((cx, cy + 44 * s), label, font=fl, fill=hexrgb(PALETTE["ink"]), anchor="mm")


def render_tags(post: dict, out_dir: Path, music: Path | None, music_db: float = -4.0,
                voice_cfg: dict | None = None) -> dict:
    items = post["items"]
    tile_w, tile_h, gap = 440, 520, 40
    x0 = (W - 2 * tile_w - gap) // 2
    y0 = 470
    tiles, stock_used, ai_used = [], False, False
    for i, it in enumerate(items[:4]):
        gp = gen_photo_path(post, it["gen"]) if it.get("gen") else None
        if gp:  # an AI food photo from content/gen/library/<name>.jpg (labelled "AI image")
            ph = render._cover(Image.open(gp).convert("RGB"), (tile_w, tile_h))
            ai_used = True
        else:
            ph = _photo(it.get("photo_query"), (tile_w, tile_h), f"{post['id']}-tile-{i}", it.get("photo_id"))
            stock_used |= ph is not None
        if ph is None:
            ph = new_canvas((tile_w, tile_h), "sage")
        tiles.append(_rounded(ph, 36))
    field = new_canvas(REEL_SIZE, "field")
    base = field.copy()
    for i, tile in enumerate(tiles):
        x = x0 + (i % 2) * (tile_w + gap)
        y = y0 + (i // 2) * (tile_h + gap)
        base.paste(tile, (x, y), tile)
    bd = ImageDraw.Draw(base)
    bd.text((W / 2, 300), post["header"], font=serif(84, 600), fill=hexrgb(PALETTE["cream"]), anchor="mm")
    if post.get("subheader"):
        bd.text((W / 2, 385), post["subheader"], font=font("semi", 36), fill=hexrgb(PALETTE["butter"]), anchor="mm")
    bd.text((W / 2, 1640), post["source"], font=font("medium", 26), fill=hexrgb(PALETTE["cream"]), anchor="mm")
    if stock_used or ai_used:
        _stock(base, "Stock + AI images" if stock_used and ai_used else ("AI image" if ai_used else "Stock photo"))
    plate = _photo(post.get("plate_query"), (round(W * 1.04), round(H * 1.04)), f"{post['id']}-plate")
    plate_stock = plate is not None
    plate = _dim(plate, 0.35) if plate is not None else new_canvas((round(W * 1.04), round(H * 1.04)), "field")
    pops = [0.8 + 1.1 * i for i in range(len(tiles))]
    t_plate = pops[-1] + 2.1
    total_secs = t_plate + 4.2
    audio = None
    if post.get("voice"):
        from . import tts
        says = [post["say_intro"]] + [it["say"] for it in items[:4]] + [post["say_plate"]]
        if post.get("end"):
            says.append(post["end"]["say"])
        audio, starts, words = _voice(says, voice_cfg)
        if post.get("end"):
            t_end = starts[-1] - 0.1
            starts = starts[:-1]
        pops = [starts[1 + i] for i in range(len(tiles))]
        for i, it in enumerate(items[:4]):  # pop the tag when the price is said, if we can find it
            nxt = starts[2 + i]
            digits = [w for w in words if pops[i] <= w[0] < nxt and re.search(r"\d|cent|dollar|twenty|fifty|sixteen", w[2], re.I)]
            if digits:
                pops[i] = digits[0][0] - 0.05
        t_plate = starts[-1] - 0.1
        total_secs = max(len(audio) / tts.SR + 0.8, t_plate + 3.2)
        if not post.get("end"):
            t_end = total_secs
    elif post.get("end"):
        t_end = total_secs
        total_secs += 3.0
    if not post.get("end"):
        t_end = total_secs
    end_beat = None
    if post.get("end"):
        e = post["end"]
        end_beat = {"small": "Comment", "big": e["keyword"], "big_at": 0.3, "after": f"to receive {e['asset']}",
                    "after_at": 0.9, "wordmark": True}
        end_base = new_canvas((round(W * 1.04), round(H * 1.04)), "field")

    def frame(t):
        if end_beat and t >= t_end:
            return _just_frame(end_beat, end_base, False, t - t_end, total_secs - t_end)
        if end_beat and t_end - t < XF:
            img = plate_frame(t - t_plate)
            nxt = _just_frame(end_beat, end_base, False, 0, 3.0)
            return Image.blend(img, nxt, 1 - (t_end - t) / XF)
        if t < t_plate:
            img = base.copy()
            d = ImageDraw.Draw(img)
            for i, it in enumerate(items[:4]):
                k = (t - pops[i]) / 0.25
                cx = x0 + (i % 2) * (tile_w + gap) + tile_w / 2
                cy = y0 + (i // 2) * (tile_h + gap) + tile_h - 70
                _tag(d, cx, cy, it["cost"], it["short"], min(k, 1.0) if k > 0 else 0)
            if t_plate - t < XF:
                img = Image.blend(img, plate_frame(0), 1 - (t_plate - t) / XF)
            return img
        return plate_frame(t - t_plate)

    def plate_frame(local):
        z = 1 + 0.04 * min(local / 4.2, 1)
        cw, ch = round(plate.width / z), round(plate.height / z)
        l, tp = (plate.width - cw) // 2, (plate.height - ch) // 2
        img = plate.crop((l, tp, l + cw, tp + ch)).resize((W, H), Image.BILINEAR)
        a = _ease(local / 0.4)
        _alpha_text(img, (W / 2, 640), post["plate_line"], serif(72, 500, italic=True), "#FFFFFF", a)
        k = (local - 0.5) / 0.3
        if k > 0:
            s = min(k, 1.0)
            _alpha_text(img, (W / 2, 860), post["total"], font("black", int(260 * (1.15 - 0.15 * s))),
                        PALETTE["butter"], s, stroke=6, stroke_fill=PALETTE["ink"])
        _alpha_text(img, (W / 2, 1060), post["total_sub"], font("semi", 44), "#FFFFFF", _ease((local - 1.0) / 0.4))
        if post.get("question"):
            _alpha_text(img, (W / 2, 1300), post["question"], serif(58, 500), "#FFFFFF", _ease((local - 1.8) / 0.4))
        wordmark(ImageDraw.Draw(img), 80, 1640, scale=0.75)
        if plate_stock:
            _stock(img)
        return img

    return _encode(post, out_dir, frame, total_secs, music, music_db, photos=[stock_used, plate_stock], audio=audio)


def _encode(post, out_dir: Path, frame, total: float, music, music_db, photos, audio=None) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    mp4 = out_dir / f"{post['id']}.mp4"
    if audio is not None:
        from . import tts
        pad = max(0, int(total * tts.SR) + 1 - len(audio))
        wav = out_dir / "narration.wav"
        render._write_wav(wav, np.concatenate([audio, np.zeros(pad, dtype=np.float32)]))
        ins, maps = render._audio_args(total, wav, music, music_db)
    elif music is None:
        sil = out_dir / "silence.wav"
        render._write_wav(sil, np.zeros(int(total * 24000) + 1, dtype=np.float32))
        ins, maps = render._audio_args(total, sil, None, music_db)
    else:
        ins, maps = render._audio_args(total, None, music, music_db)
    proc = render._ffmpeg(mp4, ins, maps)
    n = int(total * FPS)
    for i in range(n):
        img = frame(i / FPS)
        if i == int(1.2 * FPS):
            img.save(out_dir / "cover.jpg", quality=92)
        proc.stdin.write(img.convert("RGB").tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    return {"video": str(mp4), "cover": str(out_dir / "cover.jpg"), "seconds": round(total, 1),
            "music": music.name if music else None, "stock_photos": any(photos)}


# ------------------------------------------------------------ "tiers" carousel
def slide_tiers(spec, idx, n, post) -> Image.Image:
    SW, SH = SLIDE_SIZE
    img = new_canvas(SLIDE_SIZE, "cream")
    d = ImageDraw.Draw(img)
    ink, field, tomato = (hexrgb(PALETTE[k]) for k in ("ink", "field", "tomato"))
    title = spec["title"].upper()
    size = 150
    while size > 70 and d.textlength(title, font=font("black", size)) > SW - 100:
        size -= 6
    d.text((SW / 2, 95), title, font=font("black", size), fill=field, anchor="mm")
    col_w, gap = 312, 22
    x0 = (SW - 3 * col_w - 2 * gap) // 2
    heads = spec.get("heads", ["BUDGET", "MIDDLE", "SPLURGE"])
    ai_cols = 0
    for i, col in enumerate(spec["columns"][:3]):
        x = x0 + i * (col_w + gap)
        d.text((x + col_w / 2, 205), heads[i], font=font("black", 50), fill=tomato if i == 0 else ink, anchor="mm")
        gp = gen_photo_path(post, col["gen"]) if col.get("gen") else None
        if gp:  # an AI food photo from content/gen/library/<name>.jpg; the slide is then labelled "AI images"
            ph = render._cover(Image.open(gp).convert("RGB"), (col_w, 520))
            ai_cols += 1
        else:
            ph = _photo(col.get("photo_query") or spec.get("photo_query"), (col_w, 520), f"{post['id']}-{idx}-{i}",
                        col.get("photo_id"))
        tile = _rounded(ph if ph is not None else new_canvas((col_w, 520), "sage"), 28)
        img.paste(tile, (x, 250), tile)
        d = ImageDraw.Draw(img)
        d.text((x + col_w / 2, 870), col["price"], font=font("black", 92), fill=ink, anchor="mm")
        d.text((x + col_w / 2, 935), col["unit"], font=font("semi", 32), fill=field, anchor="mm")
        yy = 990
        for ln in wrap(d, col["name"], font("medium", 29), col_w - 10)[:4]:
            d.text((x + col_w / 2, yy), ln, font=font("medium", 29), fill=ink, anchor="mm")
            yy += 36
        if col.get("note"):
            d.text((x + col_w / 2, yy + 14), col["note"], font=font("semi", 26), fill=tomato, anchor="mm")
    if i:
        for k in (1, 2):
            lx = x0 + k * (col_w + gap) - gap / 2
            d.line([(lx, 190), (lx, 1180)], fill=hexrgb(PALETTE["sage"]), width=3)
    if spec.get("takeaway"):
        d.rounded_rectangle((60, 1195, SW - 60, 1262), radius=30, fill=field)
        d.text((SW / 2, 1229), spec["takeaway"], font=font("bold", 34), fill=hexrgb(PALETTE["cream"]), anchor="mm")
    d.text((60, 1300), post.get("source", ""), font=font("medium", 24), fill=ink)
    pg = f"{idx} / {n}"
    if ai_cols:  # label AI photos next to the page number, clear of the headings
        pg = ("AI images" if ai_cols == len(spec["columns"][:3]) else "Stock + AI images") + "   " + pg
    d.text((SW - 60 - d.textlength(pg, font=font("semi", 26)), 1298), pg, font=font("semi", 26), fill=ink)
    return img


def render_tiers_carousel(post: dict, out_dir: Path) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    specs = post["slides"]
    paths = []
    for i, s in enumerate(specs, start=1):
        if s.get("type") == "tiers":
            img = slide_tiers(s, i, len(specs), post)
        else:
            img = render.slide(s, i, len(specs), post)
        p = out_dir / f"{post['id']}-{i:02d}.jpg"
        img.convert("RGB").save(p, quality=92)
        paths.append(str(p))
    return paths


# ------------------------------------------------- Clean photo carousel (John's aesthetic examples, Dec 9 2026)
# Full-bleed food photo, a few lowercase words in white serif, nothing else on the photo but one small
# "where to get it" tag. The last slide lists where to buy it in Austin, with checked prices.
# Copied format only: our own photos (Pixabay), wording and Austin prices.

def _soft_text(d, xy, text, fnt, fill="#FFFFFF", stroke=3, anchor="mm"):
    d.text(xy, text, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=(20, 20, 20), anchor=anchor)


def slide_clean_photo(spec: dict, idx: int, n: int, post: dict) -> Image.Image:
    SW, SH = SLIDE_SIZE
    ph = _photo(spec.get("photo_query"), SLIDE_SIZE, f"{post.get('photo_seed') or post['id']}-clean-{idx}",
                spec.get("photo_id"))
    img = ph.copy() if ph is not None else new_canvas(SLIDE_SIZE, "sage")
    d = ImageDraw.Draw(img)
    title = (spec.get("title") or "").lower()
    size = int(spec.get("size", 108 if idx == 1 else 94))
    while size > 44:
        f = serif(size, 600)
        lines = wrap(d, title, f, SW - 140)
        if len(lines) <= 3 and all(d.textlength(ln, font=f) <= SW - 140 for ln in lines):
            break
        size -= 4
    f = serif(size, 600)
    lines = wrap(d, title, f, SW - 140)
    y = SH / 2 - (len(lines) - 1) * size * 0.55
    for ln in lines:
        _soft_text(d, (SW / 2, y), ln, f, stroke=max(3, size // 26))
        y += size * 1.1
    if spec.get("tag"):  # where to get it, one line
        ft = font("semi", 34)
        t = spec["tag"]
        tw = d.textlength(t, font=ft)
        box = Image.new("RGBA", (int(tw + 56), 64), (0, 0, 0, 0))
        ImageDraw.Draw(box).rounded_rectangle((0, 0, box.width - 1, 63), radius=32, fill=(20, 20, 20, 150))
        img.paste(box, (int((SW - tw - 56) / 2), SH - 170), box)
        d.text((SW / 2, SH - 138), t, font=ft, fill="#FFFFFF", anchor="mm")
    fs = font("medium", 24)
    d.text((48, SH - 52), "@realgroceries", font=fs, fill="#FFFFFF", stroke_width=2, stroke_fill=(20, 20, 20))
    if ph is not None:
        d.text((SW - 48, SH - 52), "stock photo", font=fs, fill="#FFFFFF", stroke_width=2, stroke_fill=(20, 20, 20),
               anchor="ra")
    return img


def slide_where(spec: dict, idx: int, n: int, post: dict) -> Image.Image:
    """Where to get it in Austin: one row per seller, price on the right."""
    SW, SH = SLIDE_SIZE
    img = new_canvas(SLIDE_SIZE, "cream")
    d = ImageDraw.Draw(img)
    d.text((SW / 2, 150), (spec.get("title") or "where to get it in austin").lower(), font=serif(70, 600),
           fill=PALETTE["field"], anchor="mm")
    rows = spec["rows"][:6]
    top, bottom = 250, SH - 170
    step = (bottom - top) / max(len(rows), 1)
    fn, fd, fp = font("bold", 40), font("medium", 30), serif(52, 700)
    for i, r in enumerate(rows):
        y = top + i * step + 18
        d.text((80, y), r["name"], font=fn, fill=PALETTE["ink"])
        dy = y + 54
        for ln in wrap(d, r.get("detail", ""), fd, SW - 420)[:2]:
            d.text((80, dy), ln, font=fd, fill="#5A5A5A")
            dy += 38
        if r.get("price"):
            d.text((SW - 80, y + 4), r["price"], font=fp, fill=PALETTE["tomato"], anchor="ra")
            if r.get("unit"):
                d.text((SW - 80, y + 66), r["unit"], font=fd, fill="#5A5A5A", anchor="ra")
        if i < len(rows) - 1:
            d.line((80, top + (i + 1) * step - 6, SW - 80, top + (i + 1) * step - 6), fill=hexrgb(PALETTE["sage"]), width=3)
    if spec.get("source"):
        sf = font("regular", 24)
        yy = SH - 130
        for ln in wrap(d, spec["source"], sf, SW - 160)[:3]:
            d.text((80, yy), ln, font=sf, fill="#5A5A5A")
            yy += 30
    d.text((SW / 2, SH - 40), "@realgroceries", font=font("semi", 26), fill=PALETTE["field"], anchor="mm")
    return img


GEN_DIR = Path(__file__).resolve().parent.parent / "content" / "gen"


def gen_photo_path(post: dict, name: str) -> Path | None:
    """A generated food image: content/gen/<post id or photo_seed>/<name>.jpg, else the shared
    library content/gen/library/<name>.jpg (one image per food, reused across posts)."""
    for key in (post.get("id"), post.get("photo_seed"), "library"):
        if key:
            p = GEN_DIR / key / f"{name}.jpg"
            if p.exists():
                return p
    return None


def slide_gen_photo(spec: dict, idx: int, n: int, post: dict) -> Image.Image:
    """Real-looking food photo on top, clean labelled spread below (Dec 10 2026).

    The photo is an AI image (ElevenLabs), labelled "AI image" on the slide. With `items` the lower
    panel lists each ingredient and its cost with a total; without, it carries the headline (cover).
    """
    SW, SH = SLIDE_SIZE
    img = new_canvas(SLIDE_SIZE, "cream")
    d = ImageDraw.Draw(img)
    items = spec.get("items") or []
    ph_h = int(spec.get("photo_h", 760 if items else 700))
    path = gen_photo_path(post, spec["photo"]) if spec.get("photo") else None
    if path:
        img.paste(render._cover(Image.open(path).convert("RGB"), (SW, ph_h)), (0, 0))
        fs = font("medium", 22)
        d.text((SW - 36, ph_h - 40), "AI image", font=fs, fill="#FFFFFF", stroke_width=2,
               stroke_fill=(20, 20, 20), anchor="ra")
    ink, field = PALETTE["ink"], PALETTE["field"]
    if not items:  # cover: headline under the photo
        title = spec.get("title") or ""
        size = 104
        while size > 48:
            f = serif(size, 700)
            lines = wrap(d, title, f, SW - 140)
            if len(lines) <= 2 or (size <= 76 and len(lines) <= 3):
                break
            size -= 4
        y = ph_h + 60 + (2 - len(lines)) * size * 0.4 + size / 2
        for ln in lines:
            d.text((SW / 2, y), ln, font=f, fill=field, anchor="mm")
            y += size * 1.12
        if spec.get("sub"):
            d.text((SW / 2, y + 20), spec["sub"], font=serif(42, 400, italic=True), fill="#5A5A5A",
                   anchor="mm")
        d.text((SW / 2, SH - 44), "@realgroceries", font=font("semi", 26), fill=field, anchor="mm")
        return img
    y = ph_h + 44
    d.text((80, y), spec.get("title") or "", font=serif(70, 700), fill=field)
    if spec.get("total"):
        d.text((SW - 80, y - 4), spec["total"], font=serif(76, 700), fill=PALETTE["tomato"], anchor="ra")
    y += 130
    fn, fp, fk, fd = font("medium", 36), font("semi", 36), font("bold", 24), font("regular", 28)
    for it in items[:4]:
        if it.get("kicker"):  # e.g. IF YOU BUY / TRY
            d.text((80, y), it["kicker"], font=fk, fill=PALETTE["tomato"] if it.get("hl") is False else field)
            y += 34
        d.text((80, y), it["name"], font=fn, fill=ink)
        d.text((SW - 80, y), it["cost"], font=fp, fill=ink, anchor="ra")
        y += 48
        if it.get("detail"):  # hl: true marks the better deal's unit price
            d.text((80, y), it["detail"], font=font("bold", 28) if it.get("hl") else fd,
                   fill=field if it.get("hl") else "#5A5A5A")
            y += 40
        y += 14
    if spec.get("source"):
        sf = font("regular", 22)
        yy = SH - 108
        for ln in wrap(d, spec["source"], sf, SW - 160)[:2]:
            d.text((80, yy), ln, font=sf, fill="#6A6A6A")
            yy += 28
    d.text((SW / 2, SH - 40), "@realgroceries", font=font("semi", 24), fill=field, anchor="mm")
    return img


# --- 3x3 food photo grid (John, Dec 14 2026: "content like this does well") -------------------------------
# Format modeled on a cookingimprovement carousel John liked (format only): big two-line title on white pills,
# a small subtitle, then nine labelled studio food photos floating on a soft pastel background.
# Our own topics, numbers and AI images. Item photos are RGBA cutouts in content/gen/library/grid/<name>.png,
# cut from 4x3 "contact sheet" generations with a transparent background (scripts/cut_grid.py).

GRID_BG = {  # soft pastels, picked per slide with `bg`
    "peach": "#F6DDCF", "lavender": "#E6E0F2", "mint": "#DDEFE3", "butter": "#F7EDCB", "sky": "#DCE9F5",
    "blush": "#F6DCE2",
}
GRID_LIB = GEN_DIR / "library" / "grid"


def grid_photo_path(post: dict, name: str) -> Path | None:
    for key in (post.get("id"), post.get("photo_seed")):
        if key:
            p = GEN_DIR / key / f"{name}.png"
            if p.exists():
                return p
    p = GRID_LIB / f"{name}.png"
    return p if p.exists() else None


def _grain(size, rgb, seed: int) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.empty((size[1], size[0], 3), dtype=np.float32)
    arr[:] = rgb
    ys = np.linspace(-1, 1, size[1], dtype=np.float32)[:, None, None]
    arr *= 1 - 0.035 * ys ** 2  # faint vignette top and bottom
    arr += rng.normal(0, 3.2, (size[1], size[0], 1)).astype(np.float32)
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


def _shadowed(cut: Image.Image, box_w: int, box_h: int) -> tuple[Image.Image, int]:
    """Scale an RGBA cutout to fit the box and add a soft contact shadow under it. Returns (layer, item_h)."""
    from PIL import ImageFilter
    bb = cut.getbbox() or (0, 0, cut.width, cut.height)
    cut = cut.crop(bb)
    k = min(box_w / cut.width, box_h / cut.height)
    cut = cut.resize((max(1, int(cut.width * k)), max(1, int(cut.height * k))), Image.LANCZOS)
    pad = 40
    layer = Image.new("RGBA", (cut.width + 2 * pad, cut.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("L", layer.size, 0)
    ImageDraw.Draw(sh).ellipse((pad + cut.width * 0.08, pad + cut.height * 0.86,
                                pad + cut.width * 0.92, pad + cut.height * 1.04), fill=95)
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    layer.paste(Image.new("RGBA", layer.size, (60, 40, 30, 255)), (0, 0), sh)
    layer.alpha_composite(cut, (pad, pad))
    return layer, cut.height


def _pill_title(img: Image.Image, lines: list[str], y: int, size: int) -> int:
    d = ImageDraw.Draw(img)
    f = font("black", size)
    SW = img.width
    for ln in lines:
        while d.textlength(ln, font=f) > SW - 120 and f.size > 40:
            f = font("black", f.size - 4)
        tw = d.textlength(ln, font=f)
        h = int(f.size * 1.18)
        d.rounded_rectangle((SW / 2 - tw / 2 - 26, y, SW / 2 + tw / 2 + 26, y + h), radius=18, fill="#FFFFFF")
        d.text((SW / 2, y + h / 2 + 2), ln, font=f, fill="#141414", anchor="mm")
        y += h + 8
    return y


def slide_food_grid(spec: dict, idx: int, n: int, post: dict) -> Image.Image:
    """Title on white pills, subtitle, 3x3 labelled food cutouts on a pastel background.

    spec: title (str, "|" splits the two pill lines), sub, bg (GRID_BG key or hex), items: up to 9 of
    {photo, label, value, note}, source, counter (bool, default true). value (e.g. "926 mg") prints bold
    under the label; note (e.g. "1 medium") prints small after it.
    """
    SW, SH = SLIDE_SIZE
    bg = spec.get("bg", "peach")
    rgb = hexrgb(GRID_BG.get(bg, bg))
    img = _grain(SLIDE_SIZE, rgb, idx * 7919 + len(post.get("id", ""))).convert("RGBA")
    d = ImageDraw.Draw(img)
    title = spec.get("title") or ""
    lines = [t.strip() for t in title.split("|")] if "|" in title else None
    if lines is None:  # split into two balanced pill lines
        words = title.split()
        best = None
        for i in range(1, len(words)):
            a, b = " ".join(words[:i]), " ".join(words[i:])
            diff = abs(len(a) - len(b))
            if best is None or diff < best[0]:
                best = (diff, [a, b])
        lines = best[1] if best else [title]
    y = _pill_title(img, lines, 52, int(spec.get("size", 84)))
    d = ImageDraw.Draw(img)
    if spec.get("sub"):
        d.text((SW / 2, y + 26), spec["sub"], font=font("medium", 34), fill="#262626", anchor="mm")
        y += 58
    if spec.get("counter", True) and n > 1:
        t = f"{idx}/{n}"
        fc = font("semi", 26)
        tw = d.textlength(t, font=fc)
        d.rounded_rectangle((SW - 40 - tw - 28, 40, SW - 40, 88), radius=24, fill=(90, 80, 75, 150))
        d.text((SW - 40 - (tw + 28) / 2, 64), t, font=fc, fill="#FFFFFF", anchor="mm")
    items = (spec.get("items") or [])[:9]
    top = y + 18
    bottom = SH - (92 if spec.get("source") else 60)
    cols = 2 if len(items) == 4 else 3  # 4 items read better as 2x2
    rows = max(1, -(-len(items) // cols))
    avail = bottom - top
    ch = min(avail / rows, avail / 3 * 1.25)  # fewer rows: bigger tiles, but not giant
    top += (avail - ch * rows) / 2           # and the block sits in the middle
    cw = (SW - 40) / cols
    has_val = any(it.get("value") for it in items)
    label_h = 84 if has_val else 50
    fl, fv, fn = font("medium", 32), font("xbold", 34), font("regular", 24)
    for k, it in enumerate(items):
        in_row = min(cols, len(items) - (k // cols) * cols)  # a short last row is centered
        cx = 20 + (k % cols) * cw + cw / 2 + (cols - in_row) * cw / 2
        cy0 = top + (k // cols) * ch
        box_w, box_h = int(min(cw - 34, (SW - 40) / 3 * 1.25)), int(ch - label_h - 14)
        path = grid_photo_path(post, it["photo"]) if it.get("photo") else None
        if path:
            layer, ih = _shadowed(Image.open(path).convert("RGBA"), box_w, box_h)
            px = int(cx - layer.width / 2)
            py = int(cy0 + box_h - ih - 40 + 4)  # items sit on a common baseline
            img.alpha_composite(layer, (max(px, -40), max(py, -40)))
        d = ImageDraw.Draw(img)
        ly = cy0 + box_h + 14
        lab = it.get("label", "")
        f = fl
        while d.textlength(lab, font=f) > cw - 12 and f.size > 22:
            f = font("medium", f.size - 2)
        d.text((cx, ly + 18), lab, font=f, fill="#1B1B1B", anchor="mm")
        if it.get("value"):
            val = it["value"]
            note = f"  {it['note']}" if it.get("note") else ""
            vw, nw = d.textlength(val, font=fv), d.textlength(note, font=fn)
            x0 = cx - (vw + nw) / 2
            d.text((x0, ly + 56), val, font=fv, fill=PALETTE["tomato"], anchor="lm")
            if note:
                d.text((x0 + vw, ly + 58), note, font=fn, fill="#4A4A4A", anchor="lm")
    if spec.get("source"):
        sf = font("regular", 21)
        yy = SH - 74
        for ln in wrap(d, spec["source"], sf, SW - 300)[:2]:
            d.text((40, yy), ln, font=sf, fill="#4A4A4A")
            yy += 26
    fs = font("semi", 24)
    d.text((SW - 40, SH - 48), "@realgroceries", font=fs, fill="#2A2A2A", anchor="ra")
    if any(it.get("photo") for it in items):
        d.text((SW - 40, SH - 76), "AI images", font=font("regular", 21), fill="#4A4A4A", anchor="ra")
    return img.convert("RGB")
