# -*- coding: utf-8 -*-
"""Artwork for the App Store in-app event (card and details page, 1920x1080 each).

An in-app event card is a poster for a date, not a screenshot, so this is drawn: the dusk of the
app's own sky, the sun's path as an amber arc with the sun on it, the icon, and the words.
Run:  python3 event_art.py [outdir]
"""
import math, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import cine
from cine import AVENIR, CREAM, GOLD, rounded_icon

W, H = 1920, 1080
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")


def sky():
    top, mid, low = (14, 17, 40), (52, 30, 74), (214, 104, 52)
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        u = y / (H - 1)
        if u < 0.62:
            t = u / 0.62
            c = [top[k] + (mid[k] - top[k]) * t for k in range(3)]
        else:
            t = ((u - 0.62) / 0.38) ** 1.4
            c = [mid[k] + (low[k] - mid[k]) * t for k in range(3)]
        for x in range(W):
            px[x, y] = (int(c[0]), int(c[1]), int(c[2]))
    return img.convert("RGBA")


def arc_layer(cx, cy, r, sun_angle):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # the sun's path: a dotted arc over the horizon line
    n = 90
    for i in range(n + 1):
        a = math.pi * i / n
        x, y = cx - r * math.cos(a), cy - r * math.sin(a)
        if i % 2 == 0:
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=GOLD + (210,))
    # the sun
    sx, sy = cx - r * math.cos(sun_angle), cy - r * math.sin(sun_angle)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([sx - 150, sy - 150, sx + 150, sy + 150], fill=(255, 190, 110, 150))
    glow = glow.filter(ImageFilter.GaussianBlur(60))
    layer = Image.alpha_composite(glow, layer)
    d = ImageDraw.Draw(layer)
    d.ellipse([sx - 46, sy - 46, sx + 46, sy + 46], fill=(255, 226, 150, 255))
    return layer


def text(img, lines, x, y0):
    d = ImageDraw.Draw(img)
    y = y0
    for s, (face, idx), size, color, track in lines:
        f = ImageFont.truetype(face, size, index=idx)
        cx = x
        for ch in s:
            d.text((cx, y), ch, font=f, fill=color)
            cx += f.getlength(ch) + track
        y += int(size * 1.28)


def make(name, headline, sub, kicker, left):
    img = sky()
    img = Image.alpha_composite(img, arc_layer(W * 0.70, H * 0.84, 560, math.radians(52)))
    # a dark floor so the horizon reads as ground, not as a gradient that stops
    d = ImageDraw.Draw(img)
    d.rectangle([0, int(H * 0.84), W, H], fill=(18, 14, 24, 255))
    d.line([0, int(H * 0.84), W, int(H * 0.84)], fill=(255, 176, 92, 120), width=2)
    icon = rounded_icon(150)
    img.alpha_composite(icon, (left, 150))
    text(img, [(kicker, (AVENIR, 2), 34, GOLD + (255,), 7)], left, 340)
    text(img, [(l, (AVENIR, 0), 118, CREAM + (255,), 1) for l in headline] , left, 400)
    text(img, [(l, (AVENIR, 5), 46, CREAM + (225,), 0.5) for l in sub], left, 400 + int(118 * 1.28) * len(headline) + 24)
    img.convert("RGB").save(OUT / name, quality=95)


if __name__ == "__main__":
    make("event-card-1920x1080.png", ["Spring sun", "check"], ["How many hours of sun will", "your garden really get?"],
         "SUNPLOT  ·  SPRING", 130)
    make("event-details-1920x1080.png", ["Know your sun", "before you plant"], ["Trace the roofs and trees around a bed,", "then plant what will thrive."],
         "SUNPLOT  ·  SPRING", 130)
    print("written to", OUT)
