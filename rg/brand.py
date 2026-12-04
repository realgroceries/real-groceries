"""Real Groceries visual identity: palette, fonts and drawing helpers.

Every rendered asset (avatar, Reel frames, carousel slides) goes through here,
so the look stays consistent at phone size.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "brand" / "fonts"

# Palette. Contrast pairs used for text all pass WCAG AA at large sizes.
PALETTE = {
    "field": "#1F5E3B",    # primary green: backgrounds, wordmark
    "cream": "#FFF6E5",    # light background, text on green
    "tomato": "#E2482D",   # prices and the one thing to look at
    "butter": "#F6C94C",   # highlights, chart accents
    "ink": "#1B1B1B",      # body text on cream
    "sage": "#DCE8D2",     # quiet panels on cream
}

FONT_FILES = {
    "black": "InterDisplay-Black.otf",
    "xbold": "InterDisplay-ExtraBold.otf",
    "bold": "InterDisplay-Bold.otf",
    "semi": "Inter-SemiBold.otf",
    "medium": "Inter-Medium.otf",
    "regular": "Inter-Regular.otf",
    "serif": "DejaVuSerif-Bold.ttf",  # Bitstream Vera/DejaVu license, see DejaVu-LICENSE.txt
}

REEL_SIZE = (1080, 1920)
SLIDE_SIZE = (1080, 1350)
# Instagram overlays the caption, buttons and progress bar on Reels.
# Keep text inside this box: 120 px top, 360 px bottom, 150 px right margins.
REEL_SAFE = (80, 220, 930, 1560)


def hexrgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


@lru_cache(maxsize=64)
def font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / FONT_FILES[weight]), size)


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_w: int) -> list[str]:
    lines: list[str] = []
    for para in text.split("\n"):
        words, cur = para.split(), ""
        for w in words:
            trial = f"{cur} {w}".strip()
            if draw.textlength(trial, font=fnt) <= max_w:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def fit_text(draw, text, weight, max_w, max_h, start=140, min_size=36, spacing=1.08):
    """Largest font size whose wrapped text fits the box."""
    size = start
    while size >= min_size:
        f = font(weight, size)
        lines = wrap(draw, text, f, max_w)
        h = len(lines) * size * spacing
        if h <= max_h:
            return f, lines, size
        size -= 4
    f = font(weight, min_size)
    return f, wrap(draw, text, f, max_w), min_size


def draw_lines(draw, xy, lines, fnt, fill, size, spacing=1.08, align="left", box_w=None):
    x, y = xy
    for ln in lines:
        if align == "center" and box_w:
            w = draw.textlength(ln, font=fnt)
            draw.text((x + (box_w - w) / 2, y), ln, font=fnt, fill=fill)
        else:
            draw.text((x, y), ln, font=fnt, fill=fill)
        y += size * spacing
    return y


def wordmark(draw, x, y, scale=1.0, on="field"):
    """Two-line wordmark: REAL / GROCERIES with a tomato price-tag dot."""
    fg = PALETTE["cream"] if on == "field" else PALETTE["field"]
    f1 = font("black", int(64 * scale))
    draw.text((x, y), "REAL", font=f1, fill=fg)
    draw.text((x, y + int(62 * scale)), "GROCERIES", font=f1, fill=fg)
    r = int(12 * scale)
    w = draw.textlength("REAL", font=f1)
    cx, cy = x + w + int(22 * scale), y + int(34 * scale)
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=PALETTE["tomato"])


def handle_tag(draw, x, y, text="@realgroceries · Austin", on="field", size=34):
    fg = PALETTE["cream"] if on == "field" else PALETTE["field"]
    draw.text((x, y), text, font=font("semi", size), fill=fg)


def price_card(img, x, y, w, h, label, price, unit, sub="", hi=False):
    d = ImageDraw.Draw(img)
    bg = PALETTE["butter"] if hi else PALETTE["sage"]
    d.rounded_rectangle((x, y, x + w, y + h), radius=28, fill=bg)
    f_label = font("semi", 34)
    lab_lines = wrap(d, label, f_label, w - 56)
    yy = y + 28
    for ln in lab_lines[:3]:
        d.text((x + 28, yy), ln, font=f_label, fill=PALETTE["ink"])
        yy += 42
    d.text((x + 28, y + h - 150), price, font=font("black", 96), fill=PALETTE["tomato"])
    d.text((x + 28, y + h - 50), unit, font=font("medium", 30), fill=PALETTE["ink"])
    if sub:
        sw = d.textlength(sub, font=font("medium", 26))
        d.text((x + w - 28 - sw, y + h - 46), sub, font=font("medium", 26), fill=PALETTE["ink"])


def egg(draw, cx, cy, r, fill, outline=None):
    """Simple egg glyph (original illustration)."""
    draw.ellipse((cx - r, cy - int(r * 1.3), cx + r, cy + r), fill=fill, outline=outline, width=4)


def new_canvas(size, bg="field"):
    return Image.new("RGB", size, hexrgb(PALETTE[bg]))
