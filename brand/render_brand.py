"""Render the static brand kit: avatar, Reel cover template, carousel templates.

Run: python brand/render_brand.py   (writes PNGs into brand/)
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rg.brand import (PALETTE, REEL_SAFE, REEL_SIZE, SLIDE_SIZE, draw_lines, egg,  # noqa: E402
                      fit_text, font, handle_tag, hexrgb, new_canvas, price_card, wordmark)

OUT = Path(__file__).resolve().parent


def avatar():
    """1080x1080, designed to read inside Instagram's circular crop at 110 px."""
    s = 1080
    img = new_canvas((s, s), "field")
    d = ImageDraw.Draw(img)
    # Big "RG" monogram, centered inside the circle-safe area.
    f = font("black", 430)
    txt = "RG"
    w = d.textlength(txt, font=f)
    bbox = d.textbbox((0, 0), txt, font=f)
    th = bbox[3] - bbox[1]
    x = (s - w) / 2 - 20
    y = (s - th) / 2 - bbox[1] - 30
    d.text((x, y), txt, font=f, fill=PALETTE["cream"])
    # Tomato price-tag dot, the brand's one accent.
    r = 62
    cx, cy = x + w + 30, y + bbox[1] + 70
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=PALETTE["tomato"])
    # "AUSTIN" underline label.
    fa = font("xbold", 86)
    aw = d.textlength("AUSTIN", font=fa)
    d.text(((s - aw) / 2, 760), "AUSTIN", font=fa, fill=PALETTE["butter"])
    img.save(OUT / "avatar.png")
    # Preview with the circular crop applied, to check legibility.
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, s, s), fill=255)
    prev = Image.new("RGB", (s, s), (255, 255, 255))
    prev.paste(img, (0, 0), mask)
    prev.resize((180, 180), Image.LANCZOS).save(OUT / "avatar-preview-180px.png")


def reel_cover(series="LABEL BREAKDOWN", headline="Cage-free doesn't mean outside",
               footer="What each egg label tells you", path=None):
    img = new_canvas(REEL_SIZE, "field")
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = REEL_SAFE
    # Series pill
    fp = font("xbold", 40)
    pw = d.textlength(series, font=fp) + 56
    d.rounded_rectangle((x0, y0 + 40, x0 + pw, y0 + 112), radius=36, fill=hexrgb(PALETTE["butter"]))
    d.text((x0 + 28, y0 + 54), series, font=fp, fill=PALETTE["ink"])
    # Headline: the 4:5 grid crop shows y 285..1635, so the headline lives there.
    f, lines, size = fit_text(d, headline, "black", x1 - x0, 620, start=150)
    y = draw_lines(d, (x0, 470), lines, f, PALETTE["cream"], size, spacing=1.02)
    d.rectangle((x0, y + 30, x0 + 160, y + 46), fill=hexrgb(PALETTE["tomato"]))
    ff = font("semi", 52)
    for ln in __import__("rg.brand", fromlist=["wrap"]).wrap(d, footer, ff, x1 - x0):
        d.text((x0, y + 80), ln, font=ff, fill=PALETTE["cream"])
        y += 64
    # Egg row illustration
    for i, c in enumerate(["cream", "butter", "cream"]):
        egg(d, x0 + 90 + i * 170, 1420, 62, fill=PALETTE[c])
    wordmark(d, x0, 1700, scale=0.9)
    img.save(path or OUT / "template-reel-cover.png")
    return img


def carousel_templates():
    # Cover slide
    img = new_canvas(SLIDE_SIZE, "field")
    d = ImageDraw.Draw(img)
    fp = font("xbold", 36)
    label = "SMART GROCERY TIP"
    pw = d.textlength(label, font=fp) + 50
    d.rounded_rectangle((80, 90, 80 + pw, 154), radius=32, fill=hexrgb(PALETTE["butter"]))
    d.text((105, 102), label, font=fp, fill=PALETTE["ink"])
    f, lines, size = fit_text(d, "Headline goes here in five to eight words", "black", 920, 560, start=130)
    draw_lines(d, (80, 230), lines, f, PALETTE["cream"], size)
    handle_tag(d, 80, 1250)
    d.text((820, 1250), "Swipe  →", font=font("semi", 34), fill=PALETTE["butter"])
    img.save(OUT / "template-carousel-cover.png")
    # Content slide
    img = new_canvas(SLIDE_SIZE, "cream")
    d = ImageDraw.Draw(img)
    d.text((80, 90), "2 / 7", font=font("semi", 32), fill=PALETTE["field"])
    f, lines, size = fit_text(d, "One idea per slide, big enough to read without zooming", "black", 920, 360, start=96)
    y = draw_lines(d, (80, 160), lines, f, PALETTE["field"], size)
    price_card(img, 80, y + 60, 440, 420, "Store brand, 12 ct", "$0.00", "per dozen", sub="Store · date")
    price_card(img, 560, y + 60, 440, 420, "Name brand, 12 ct", "$0.00", "per dozen", sub="Store · date", hi=True)
    d.text((80, 1270), "Source line: retailer, store, date checked", font=font("regular", 28), fill=PALETTE["ink"])
    img.save(OUT / "template-carousel-content.png")


def palette_card():
    img = Image.new("RGB", (1200, 420), hexrgb(PALETTE["cream"]))
    d = ImageDraw.Draw(img)
    for i, (name, hx) in enumerate(PALETTE.items()):
        x = 40 + i * 190
        d.rounded_rectangle((x, 40, x + 170, 250), radius=20, fill=hexrgb(hx), outline=hexrgb(PALETTE["ink"]), width=2)
        d.text((x, 270), name, font=font("bold", 34), fill=PALETTE["ink"])
        d.text((x, 315), hx, font=font("regular", 28), fill=PALETTE["ink"])
    d.text((40, 365), "Inter Display Black / ExtraBold for headlines and prices, Inter for body (SIL OFL)",
           font=font("medium", 26), fill=PALETTE["ink"])
    img.save(OUT / "palette.png")


if __name__ == "__main__":
    avatar()
    reel_cover()
    carousel_templates()
    palette_card()
    print("brand kit written to", OUT)
