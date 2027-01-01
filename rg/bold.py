"""The "bold" look (John, Jan 1 2027: the posts were "repetitive").

Grocery-flyer style: one loud flat color per post, a big cut-out food photo, short poster type. It replaces the
dimmed stock photo with centered serif text that every clip used. Beats and slides have different layouts, so two
posts in a row don't look alike, and each post picks its own color.

Reel (style: bold), list of `beats`, each with `kind`:
  hook    text + photo(s): big headline on top, food below
  versus  left / right: {photo, label, stamp, ok}: two halves, a stamp slams on each
  rows    title + rows [[left, right], ...] that land one by one
  map     title + pins [{name, lat, lng, note}]: sketch map of the Austin area
  end     added automatically: "Comment KEYWORD ..."
Common beat fields: bg (WORLDS key), say (narrated posts), secs, source.

Carousel (style: bold), slide `type`:
  bold_cover  title, sub, photos
  bold_item   title, kicker, lines, tag, photo
  bold_rows   title, rows [[left, right]], sub
  bold_split  title, heads [a, b], left [...], right [...]
Photos are cutouts in content/gen/library/grid/ (AI images, labelled on screen).
"""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import render
from .brand import FONTS, REEL_SIZE, SLIDE_SIZE, font, hexrgb, wrap

FPS = render.FPS
W, H = REEL_SIZE
# background, headline, accent (stripe, tags), text on accent
WORLDS = {
    "tomato": ("#E8452C", "#FFF6E5", "#FFC93C", "#1B1B1B"),
    "butter": ("#FFC93C", "#1B1B1B", "#E8452C", "#FFF6E5"),
    "sky": ("#A9D6F5", "#14304A", "#E8452C", "#FFF6E5"),
    "pink": ("#FFB9CB", "#5A1230", "#1F5E3B", "#FFF6E5"),
    "forest": ("#174A30", "#FFF6E5", "#FFC93C", "#1B1B1B"),
    "orange": ("#FF8B3D", "#2A1405", "#FFF6E5", "#2A1405"),
    "lilac": ("#CDBBF2", "#2C1A52", "#FFC93C", "#1B1B1B"),
    "cream": ("#FFF1D6", "#1B1B1B", "#1F5E3B", "#FFF6E5"),
}
GRID = Path(__file__).resolve().parent.parent / "content" / "gen" / "library" / "grid"
RED, GREEN = "#D9301A", "#1F7A45"


@lru_cache(maxsize=64)
def poster(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / "BowlbyOne.ttf"), size)


@lru_cache(maxsize=48)
def cutout(name: str, bw: int, bh: int) -> Image.Image:
    """A food cutout scaled to fit the box, with a soft contact shadow."""
    im = Image.open(GRID / f"{name}.png").convert("RGBA")
    k = min(bw / im.width, bh / im.height)
    im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
    pad = 50
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    a = Image.new("L", out.size, 0)
    a.paste(im.getchannel("A").point(lambda v: int(v * 0.32)), (pad, pad + 18))
    out.putalpha(a.filter(ImageFilter.GaussianBlur(16)))
    out.alpha_composite(im, (pad, pad))
    return out


def _over(x: float) -> float:
    """0 to 1 with a small overshoot."""
    x = min(max(x, 0.0), 1.0)
    c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def fit(d, text: str, max_w: int, max_h: int, start: int, low: int = 44) -> tuple[list[str], int]:
    size = start
    while size > low:
        f = poster(size)
        lines = wrap(d, text, f, max_w)
        if len(lines) * size * 1.12 <= max_h and all(d.textlength(x, font=f) <= max_w for x in lines):
            return lines, size
        size -= 4
    return wrap(d, text, poster(low), max_w), low


def stripes(d, w: int, h: int, world, y: int = 0):
    """Shop awning along the top: the one brand mark every bold post shares."""
    bg, fg, ac, _ = world
    n = 12
    s = w / n
    for i in range(n):
        c = ac if i % 2 == 0 else "#FFFFFF"
        d.rectangle((i * s, y, (i + 1) * s, y + h), fill=c)
        d.pieslice((i * s, y + h - s / 2, (i + 1) * s, y + h + s / 2), 0, 180, fill=c)


def paste(img, cut, cx, cy, scale=1.0, angle=0.0):
    c = cut
    if angle:
        c = c.rotate(angle, Image.BICUBIC, expand=True)
    if abs(scale - 1) > 0.004:
        c = c.resize((max(1, int(c.width * scale)), max(1, int(c.height * scale))), Image.BILINEAR)
    img.paste(c, (int(cx - c.width / 2), int(cy - c.height / 2)), c)


def stamp(img, cx, cy, text, color, k: float, size=70, angle=-7):
    if k <= 0:
        return
    f = poster(size)
    tw = ImageDraw.Draw(img).textlength(text, font=f)
    lay = Image.new("RGBA", (int(tw + 80), size + 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle((0, 0, lay.width - 1, lay.height - 1), 22, fill=hexrgb(color), outline="#FFFFFF", width=7)
    d.text((lay.width / 2, lay.height / 2 - 2), text, font=f, fill="#FFFFFF", anchor="mm")
    lay = lay.rotate(angle, Image.BICUBIC, expand=True)
    paste(img, lay, cx, cy, 1.5 - 0.5 * min(k, 1))


def label(img, text, x, y, fg="#1B1B1B", size=24, anchor="lm"):
    ImageDraw.Draw(img).text((x, y), text, font=font("medium", size), fill=fg, anchor=anchor)


# ------------------------------------------------------------------ Reel beats
TOP, SIDE, RIGHT = 250, 80, 940  # Instagram and TikTok cover the top, right edge and bottom


def _head(img, text, world, t, max_h=520, start=128, y=TOP, center=False):
    d = ImageDraw.Draw(img)
    lines, size = fit(d, text, RIGHT - SIDE, max_h, start)
    for i, ln in enumerate(lines):
        k = _over((t - 0.07 * i) / 0.28) if t < 3 else 1
        yy = y + i * size * 1.12 + (1 - k) * 90
        d.text((SIDE, yy), ln, font=poster(size), fill=world[1], anchor="la")
    return y + len(lines) * size * 1.12


def _sub(img, text, world, y, t, size=46):
    d = ImageDraw.Draw(img)
    for ln in wrap(d, text, font("bold", size), RIGHT - SIDE):
        if t > 0:
            d.text((SIDE, y), ln, font=font("bold", size), fill=world[1], anchor="la")
        y += size * 1.25
    return y


def beat_hook(img, b, world, t, dur):
    y = _head(img, b["text"], world, t, start=b.get("size", 140), max_h=620)
    if b.get("sub"):
        y = _sub(img, b["sub"], world, y + 34, t - 0.5)
    ph = b.get("photos") or ([b["photo"]] if b.get("photo") else [])
    top, bottom = y + 50, 1570
    cy = (top + bottom) / 2 + 20
    n = len(ph)
    for i, name in enumerate(ph):
        bw = 840 if n == 1 else (520 if n == 2 else 430)
        c = cutout(name, bw, int(min((bottom - top) * 0.9, 860) if n == 1 else min(bottom - top - 250, 540)))
        k = _over((t - 0.15 - 0.16 * i) / 0.4)
        x = W / 2 if n == 1 else (300 + (W - 600) * i / (n - 1))
        yy = cy + (0 if n == 1 else (-130 if i % 2 == 0 else 130))
        paste(img, c, x, yy + (1 - k) * 900 + 10 * math.sin(t * 2.1 + i), 1 + 0.05 * t / max(dur, 1),
              (4 if i % 2 else -4) + 2.5 * math.sin(t * 1.4 + i))
    if b.get("price"):
        k = (t - b.get("price_at", 0.8)) / 0.2
        stamp(img, 760, min(bottom - 90, cy + 300), b["price"], RED, k, 104, 6)


def beat_versus(img, b, world, t, dur):
    d = ImageDraw.Draw(img)
    a, c = b["left"], b["right"]
    mid = 905
    w2 = WORLDS[b.get("bg2", "cream")]
    d.rectangle((0, mid, W, H), fill=w2[0])
    for side, top, bot, wd, t0, x in ((a, 150, mid, world, 0.0, 300), (c, mid, 1610, w2, b.get("second_at", 0.9), 300)):
        if t < t0:
            continue
        lt = t - t0
        k = _over(lt / 0.35)
        cut = cutout(side["photo"], 480, 480)
        sgn = -1 if side is a else 1
        paste(img, cut, x - (1 - k) * 700, (top + bot) / 2 + 30, 1, 3 * sgn + 2 * math.sin(t * 1.6))
        lines, size = fit(d, side["label"], 400, 330, 74, 38)
        y = (top + bot) / 2 - len(lines) * size * 0.56 - 50
        for ln in lines:
            d.text((565, y), ln, font=poster(size), fill=wd[1], anchor="la")
            y += size * 1.12
        stamp(img, 745, y + 100, side["stamp"], GREEN if side.get("ok") else RED, (lt - 0.55) / 0.16, 62,
              -6 if side is a else 5)


def beat_rows(img, b, world, t, dur):
    y = _head(img, b["text"], world, t, start=b.get("size", 104), max_h=360) + 40
    y0 = y
    d = ImageDraw.Draw(img)
    rows = b["rows"]
    pic = b.get("photo") or b.get("photos")
    rh = min(b.get("row_h", 200), ((1180 if pic else 1560) - y) / len(rows))
    gap = b.get("gap", 0.45)
    for i, (l, r) in enumerate(rows):
        k = _over((t - 0.5 - gap * i) / 0.3)
        if k <= 0:
            continue
        x = SIDE - (1 - k) * 900
        d.rounded_rectangle((x, y, x + RIGHT - SIDE, y + rh - 18), 26, fill="#FFFFFF")
        cy = y + (rh - 18) / 2
        fr = poster(46)
        lw = d.textlength(l, font=fr)
        sz = 46
        while lw > 400 and sz > 30:
            sz -= 2
            lw = d.textlength(l, font=poster(sz))
        d.text((x + 34, cy), l, font=poster(sz), fill="#1B1B1B", anchor="lm")
        rl = wrap(d, r, font("bold", 40), RIGHT - SIDE - 34 * 2 - max(lw, 240) - 20)
        for j, ln in enumerate(rl[:3]):
            d.text((x + RIGHT - SIDE - 34, cy + (j - (len(rl[:3]) - 1) / 2) * 46), ln, font=font("bold", 40),
                   fill=RED, anchor="rm")
        y += rh
    if pic:  # food along the bottom, so a short list doesn't leave the frame empty
        names = [pic] if isinstance(pic, str) else pic
        top = y0 + rh * len(rows) + 10
        for i, name in enumerate(names):
            c = cutout(name, 760 if len(names) == 1 else 430, int(1600 - top))
            k = _over((t - 0.25 - 0.15 * i) / 0.4)
            x = W / 2 - 30 if len(names) == 1 else 290 + 440 * i / (len(names) - 1)
            paste(img, c, x, (top + 1600) / 2 + (1 - k) * 800, 1, (-3 if i % 2 == 0 else 4) + 2 * math.sin(t * 1.4 + i))


RIVER = [(30.392, -97.907), (30.36, -97.87), (30.325, -97.84), (30.33, -97.80), (30.294, -97.786), (30.265, -97.77),
         (30.261, -97.745), (30.25, -97.713), (30.246, -97.69), (30.215, -97.62), (30.21, -97.50), (30.16, -97.40),
         (30.11, -97.32), (30.05, -97.20)]
I35 = [(30.75, -97.66), (30.633, -97.69), (30.51, -97.68), (30.34, -97.70), (30.265, -97.735), (30.216, -97.751),
       (30.08, -97.82), (29.88, -97.92), (29.8, -98.0)]


def draw_map(img, box, pins, world, t=99.0, gap=0.5, start=0.5):
    """Sketch map: river, I-35 and pins projected from real coordinates."""
    x0, y0, x1, y1 = box
    lay = Image.new("RGB", (x1 - x0, y1 - y0), hexrgb("#FFF8EA"))
    d = ImageDraw.Draw(lay)
    las, los = [p["lat"] for p in pins], [p["lng"] for p in pins]
    la0, la1, lo0, lo1 = min(las + [30.2]), max(las + [30.34]), min(los + [-97.82]), max(los + [-97.68])
    k = math.cos(math.radians(30.3))
    s = min((lay.width - 260) / ((lo1 - lo0) * k), (lay.height - 260) / (la1 - la0))
    cx, cy = (lo0 + lo1) / 2, (la0 + la1) / 2

    def xy(la, lo):
        return (lay.width / 2 + (lo - cx) * k * s, lay.height / 2 - (la - cy) * s)

    d.line([xy(*p) for p in RIVER], fill="#8CC7EE", width=26, joint="curve")
    d.line([xy(*p) for p in I35], fill="#D8CDB8", width=14, joint="curve")
    for txt, p, c in (("I-35", (30.43, -97.69), "#8A7E68"), ("Colorado River", (30.212, -97.56), "#3C86B5")):
        q = xy(*p)
        if 40 < q[0] < lay.width - 120 and 30 < q[1] < lay.height - 30:
            d.text((q[0] + 14, q[1] - 8), txt, font=font("semi", 26), fill=c, anchor="lb")
    d.text((20, lay.height - 18), "Sketch map. Pins are approximate.", font=font("medium", 20), fill="#8A7E68", anchor="ls")
    used = []
    for i, p in enumerate(pins):
        kk = (t - start - gap * i) / 0.22
        if kk <= 0:
            continue
        px, py = xy(p["lat"], p["lng"])
        py -= (1 - min(kk, 1)) * 200
        r = 32
        d.polygon([(px - 24, py - 36), (px + 24, py - 36), (px, py)], fill=RED)
        d.ellipse((px - r, py - 30 - 2 * r + 10, px + r, py - 20), fill=RED, outline="#FFFFFF", width=5)
        d.text((px, py - 52), str(i + 1), font=poster(30), fill="#FFFFFF", anchor="mm")
    m = Image.new("L", lay.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, *lay.size), 36, fill=255)
    img.paste(lay, (x0, y0), m)


def beat_map(img, b, world, t, dur):
    y = int(_head(img, b["text"], world, t, start=b.get("size", 100), max_h=340)) + 30
    gap = b.get("gap", 0.6)
    pins = b["pins"]
    lh = 84
    bot = 1570 - lh * len(pins)
    draw_map(img, (SIDE, y, RIGHT + 20, bot - 20), pins, world, t, gap)
    d = ImageDraw.Draw(img)
    for i, p in enumerate(pins):
        if t < 0.5 + gap * i:
            continue
        yy = bot + lh * i + lh / 2
        d.ellipse((SIDE, yy - 28, SIDE + 56, yy + 28), fill=RED)
        d.text((SIDE + 28, yy), str(i + 1), font=poster(28), fill="#FFFFFF", anchor="mm")
        d.text((SIDE + 76, yy), p["name"], font=font("xbold", 40), fill=world[1], anchor="lm")
        d.text((RIGHT + 20, yy), p.get("note", ""), font=font("bold", 36), fill=world[1], anchor="rm")


def beat_end(img, b, world, t, dur):
    d = ImageDraw.Draw(img)
    _head(img, "Comment", world, t, start=110, y=430)
    f = poster(190)
    size = 190
    while d.textlength(b["keyword"], font=poster(size)) > RIGHT - SIDE - 60:
        size -= 6
    tw = d.textlength(b["keyword"], font=poster(size))
    k = _over((t - 0.2) / 0.3)
    if k > 0:
        d.rounded_rectangle((SIDE - 10, 590, SIDE + tw + 50, 610 + size * 1.3), 34, fill=world[2])
        d.text((SIDE + 20, 600 + size * 0.65), b["keyword"], font=poster(size), fill=world[3], anchor="lm")
    _sub(img, f"and we'll send you {b['asset']}.", world, 660 + size * 1.3, t - 0.5, 50)
    d.text((SIDE, 1500), "@realgroceries", font=font("xbold", 46), fill=world[1], anchor="la")


BEATS = {"hook": beat_hook, "versus": beat_versus, "rows": beat_rows, "map": beat_map, "end": beat_end}


def frame_of(b, t, dur) -> Image.Image:
    world = WORLDS[b.get("bg", "tomato")]
    img = Image.new("RGB", (W, H), hexrgb(world[0]))
    BEATS[b.get("kind", "hook")](img, b, world, t, dur)
    d = ImageDraw.Draw(img)
    stripes(d, W, 90, world)
    fg = world[1] if b.get("kind") != "versus" else WORLDS[b.get("bg2", "cream")][1]
    if b.get("source"):
        label(img, b["source"], SIDE, 1640, fg, 26)
    if b.get("photo") or b.get("photos") or b.get("kind") == "versus":
        label(img, "AI images", SIDE, 1676, fg, 22)
    return img


def render_bold(post: dict, out_dir: Path, music: Path | None, music_db: float = -4.0,
                voice_cfg: dict | None = None) -> dict:
    from . import formats
    beats = [dict(b) for b in post["beats"]]
    if post.get("end"):
        e = post["end"]
        beats.append({"kind": "end", "bg": post.get("end_bg") or beats[0].get("bg", "tomato"), "keyword": e["keyword"],
                      "asset": e["asset"], "say": e["say"], "secs": 2.4})
    durs = [float(b.get("secs", 3.0)) for b in beats]
    audio = None
    if post.get("voice"):
        from . import tts
        audio, starts, words = formats._voice([b["say"] for b in beats], voice_cfg)
        bounds = [0.0] + [s - 0.08 for s in starts[1:]] + [len(audio) / tts.SR + 0.6]
        durs = [bounds[i + 1] - bounds[i] for i in range(len(beats))]
        for b, dur in zip(beats, durs):  # rows and pins land across the time the voice takes
            n = len(b.get("rows") or b.get("pins") or [])
            if n:
                b["gap"] = max(0.3, (dur - 1.6) / n)
            if b.get("kind") == "versus":
                b["second_at"] = max(0.9, dur * 0.45)
    XF = 0.16

    def frame(t):
        acc = 0.0
        for i, dur in enumerate(durs):
            if t < acc + dur or i == len(durs) - 1:
                img = frame_of(beats[i], t - acc, dur)
                if i and t - acc < XF:  # the new color wipes up over the old beat
                    prev = frame_of(beats[i - 1], durs[i - 1], durs[i - 1])
                    cut = int(H * (1 - (t - acc) / XF))
                    img.paste(prev.crop((0, 0, W, cut)), (0, 0))
                return img
            acc += dur
    return formats._encode(post, out_dir, frame, sum(durs), music, music_db, photos=[False], audio=audio)


# ------------------------------------------------------------------ carousel slides
def _slide_base(spec, idx, n, post):
    SW, SH = SLIDE_SIZE
    world = WORLDS[spec.get("bg") or post.get("bg", "tomato")]
    img = Image.new("RGB", SLIDE_SIZE, hexrgb(world[0]))
    d = ImageDraw.Draw(img)
    stripes(d, SW, 44, world)
    d.text((60, SH - 46), "@realgroceries", font=font("xbold", 28), fill=world[1], anchor="lm")
    d.text((SW - 60, SH - 46), f"{idx}/{n}", font=font("xbold", 28), fill=world[1], anchor="rm")
    if spec.get("source"):
        d.text((60, SH - 84), spec["source"], font=font("medium", 23), fill=world[1], anchor="lm")
    return img, d, world


def _slide_title(d, text, world, y, max_h, start, w=960):
    lines, size = fit(d, text, w, max_h, start)
    for ln in lines:
        d.text((60, y), ln, font=poster(size), fill=world[1], anchor="la")
        y += size * 1.12
    return y


def _ai(d, world):
    d.text((SLIDE_SIZE[0] / 2, SLIDE_SIZE[1] - 46), "AI images", font=font("medium", 22), fill=world[1], anchor="mm")


def slide_cover(spec, idx, n, post):
    img, d, world = _slide_base(spec, idx, n, post)
    y = _slide_title(d, spec["title"], world, 130, 560, 132)
    if spec.get("sub"):
        for ln in wrap(d, spec["sub"], font("bold", 42), 940):
            d.text((60, y + 20), ln, font=font("bold", 42), fill=world[1], anchor="la")
            y += 52
    ph = spec.get("photos") or []
    top, bot = y + 50, SLIDE_SIZE[1] - 110
    for i, name in enumerate(ph):
        m = len(ph)
        c = cutout(name, {1: 880, 2: 540}.get(m, 480), int(bot - top if m < 3 else (bot - top) * 0.82))
        x = 540 if m == 1 else 250 + 580 * i / (m - 1)
        paste(img, c, x, (top + bot) / 2 + (0 if m < 3 else (28 if i % 2 == 0 else -28)), 1, -5 if i % 2 == 0 else 5)
    if ph:
        _ai(d, world)
    return img


def slide_item(spec, idx, n, post):
    img, d, world = _slide_base(spec, idx, n, post)
    if spec.get("photo"):
        paste(img, cutout(spec["photo"], 880, 600), 540, 465, 1, spec.get("angle", -4))
        _ai(d, world)
    if spec.get("kicker"):
        f = font("xbold", 34)
        tw = d.textlength(spec["kicker"], font=f)
        d.rounded_rectangle((60, 90, 60 + tw + 48, 150), 30, fill=world[2])
        d.text((84, 120), spec["kicker"], font=f, fill=world[3], anchor="lm")
    y = _slide_title(d, spec["title"], world, 830, 240, 96) + 24
    for ln in spec.get("lines") or []:
        for w_ in wrap(d, ln, font("bold", 42), 950):
            d.text((60, y), w_, font=font("bold", 42), fill=world[1], anchor="la")
            y += 50
        y += 10
    if spec.get("tag"):
        stamp(img, 810, 715, spec["tag"], RED, 1, 60, 6)
    return img


def slide_rows(spec, idx, n, post):
    img, d, world = _slide_base(spec, idx, n, post)
    y = _slide_title(d, spec["title"], world, 100, 230, 88) + 6
    if spec.get("sub"):
        d.text((60, y + 10), spec["sub"], font=font("bold", 38), fill=world[1], anchor="la")
        y += 62
    y += 16
    rows = spec["rows"]
    rh = min(165, (SLIDE_SIZE[1] - 120 - y) / len(rows))
    if spec.get("photo"):  # a short list leaves room for food
        top = y + rh * len(rows) + 20
        paste(img, cutout(spec["photo"], 760, int(SLIDE_SIZE[1] - 110 - top)), 540, (top + SLIDE_SIZE[1] - 100) / 2, 1, -3)
        _ai(d, world)
    for l, r in rows:
        d.rounded_rectangle((60, y, 1020, y + rh - 14), 24, fill="#FFFFFF")
        cy = y + (rh - 14) / 2
        sz = 40
        while d.textlength(l, font=poster(sz)) > 430 and sz > 24:
            sz -= 2
        d.text((88, cy), l, font=poster(sz), fill="#1B1B1B", anchor="lm")
        lw = d.textlength(l, font=poster(sz))
        rl = wrap(d, r, font("bold", 30), 960 - 56 - lw - 30)[:3]
        for j, ln in enumerate(rl):
            d.text((992, cy + (j - (len(rl) - 1) / 2) * 36), ln, font=font("bold", 30), fill=RED, anchor="rm")
        y += rh
    return img


def slide_split(spec, idx, n, post):
    img, d, world = _slide_base(spec, idx, n, post)
    y0 = int(_slide_title(d, spec["title"], world, 100, 200, 84)) + 24
    bot = SLIDE_SIZE[1] - 120
    for i, (head, items, c) in enumerate(((spec["heads"][0], spec["left"], GREEN), (spec["heads"][1], spec["right"], RED))):
        x = 60 + i * 490
        d.rounded_rectangle((x, y0, x + 470, bot), 30, fill="#FFFFFF")
        d.rounded_rectangle((x, y0, x + 470, y0 + 96), 30, fill=c)
        d.rectangle((x, y0 + 50, x + 470, y0 + 96), fill=c)
        d.text((x + 235, y0 + 48), head, font=poster(44), fill="#FFFFFF", anchor="mm")
        step = (bot - y0 - 110) / max(len(items), 1)
        for j, it in enumerate(items):
            name, note = it if isinstance(it, list) else (it, "")
            cy = y0 + 104 + step * (j + 0.5)
            d.text((x + 28, cy - (18 if note else 0)), name, font=font("xbold", 34), fill="#1B1B1B", anchor="lm")
            if note:
                d.text((x + 28, cy + 22), note, font=font("medium", 26), fill="#555555", anchor="lm")
    return img


def slide_map(spec, idx, n, post):
    img, d, world = _slide_base(spec, idx, n, post)
    y = int(_slide_title(d, spec["title"], world, 100, 200, 84)) + 20
    pins = spec["pins"]
    lh = 62
    bot = SLIDE_SIZE[1] - 110 - lh * len(pins)
    draw_map(img, (60, y, 1020, bot - 16), pins, world)
    for i, p in enumerate(pins):
        yy = bot + lh * i + lh / 2
        d.ellipse((60, yy - 23, 106, yy + 23), fill=RED)
        d.text((83, yy), str(i + 1), font=poster(24), fill="#FFFFFF", anchor="mm")
        d.text((124, yy), p["name"], font=font("xbold", 32), fill=world[1], anchor="lm")
        d.text((1020, yy), p.get("note", ""), font=font("bold", 30), fill=world[1], anchor="rm")
    return img


SLIDES = {"bold_cover": slide_cover, "bold_item": slide_item, "bold_rows": slide_rows, "bold_split": slide_split,
          "bold_map": slide_map}


def slide(spec, idx, n, post) -> Image.Image:
    return SLIDES[spec["type"]](spec, idx, n, post)
