# -*- coding: utf-8 -*-
"""The event pictures in every language of store/event-spring-2027.json.

An event card is a poster, so the words on it have to be in the reader's language. The picture is the
one from event_art.py (dusk sky, the sun's arc, the icon); only the words change, and they come from the
same JSON that App Store Connect gets: the card carries the event's name and its short description,
the details page the short description and the long one. English keeps the hand-set wording of
event_art.py, so en-US is skipped here.

Run:  python3 event_art_locales.py OUTDIR [store/event-spring-2027.json]
"""
import json
import math
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import event_art as art
from event_art import W, H, AVENIR, CREAM, GOLD, rounded_icon

OUT = Path(sys.argv[1])
SPEC = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parents[2] / "store/event-spring-2027.json"
HIRAGINO = "/System/Library/Fonts/Hiragino Sans GB.ttc"
SDGOTHIC = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
# (face file, heavy index, regular index). Avenir Next covers Latin, Latin Extended and Cyrillic here.
FACES = {"ja": (HIRAGINO, 2, 0), "zh-Hans": (HIRAGINO, 2, 0), "zh-Hant": (HIRAGINO, 2, 0),
         "ko": (SDGOTHIC, 6, 0)}
DEFAULT = (AVENIR, 0, 5)
CJK = {"ja", "zh-Hans", "zh-Hant", "ko"}
NO_LINE_START = set("、。，．,.！？!?：；」』）〉》】")
# The sun sits at about x=1000 on both pictures; the words stop before it.
LEFT, WIDTH = 130, 760


def measure(font, text, track):
    return sum(font.getlength(c) + track for c in text) - track


def pieces_of(text, by_char):
    """(piece, glue) pairs: words, split further after a hyphen; one by one for Chinese/Japanese/Korean."""
    if by_char:
        return [(c, "") for c in text]
    out = []
    for word in text.split(" "):
        parts = re.findall(r"[^-]+-?|-", word) or [word]
        for k, part in enumerate(parts):
            out.append((part, " " if k == 0 and out else ""))
    return out


def wrap(text, font, track, width, by_char):
    """Greedy line breaks; None when one unbreakable piece is wider than the line."""
    lines, line = [], ""
    for piece, glue in pieces_of(text, by_char):
        trial = piece if not line else line + glue + piece
        # A closing mark may not start a line (、。，！？」）): it hangs on the line before, a little past the edge.
        if measure(font, trial, track) <= width or (by_char and piece in NO_LINE_START and line):
            line = trial
        else:
            if not line:
                return None
            lines.append(line)
            line = piece
            if measure(font, line, track) > width:
                return None
    if line:
        lines.append(line)
    return lines


def fit(text, face, idx, sizes, max_lines, track, by_char):
    for size in sizes:
        font = ImageFont.truetype(face, size, index=idx)
        lines = wrap(text, font, track, WIDTH, by_char)
        if lines and len(lines) <= max_lines:
            return lines, size
    return None


def draw_lines(img, lines, face, idx, size, color, track, y):
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(face, size, index=idx)
    for line in lines:
        x = LEFT
        for ch in line:
            d.text((x, y), ch, font=font, fill=color)
            x += font.getlength(ch) + track
        y += int(size * 1.28)
    return y


def layout(locale, headline, sub, sub_max):
    """Largest headline, then the largest sub, such that both stay above the dark floor."""
    face, heavy, regular = FACES.get(locale, DEFAULT)
    cjk = locale in CJK
    track_h, track_s = (2, 1) if cjk else (1, 0.5)
    # Chinese, Japanese and Korean read best on one line, so try that (down to a still big size) before
    # breaking inside a phrase; the other scripts break at spaces.
    plans = [(1, range(118, 79, -2)), (2, range(118, 47, -2))] if cjk else [(2, range(118, 47, -2))]
    for lines_max, sizes in plans:
        for h_size in sizes:
            h = fit(headline, face, heavy, [h_size], lines_max, track_h, cjk)
            if not h:
                continue
            s = fit(sub, face, regular, range(46, 31, -2), sub_max, track_s, cjk)
            if not s:
                continue
            total = len(h[0]) * int(h_size * 1.28) + 24 + len(s[0]) * int(s[1] * 1.28)
            if total <= 480:
                return (face, heavy, regular, h, s, track_h, track_s)
    raise SystemExit(f"does not fit: {headline!r} / {sub!r}")


def poster(locale, headline, sub, sub_max, name):
    face, heavy, regular, h, s, track_h, track_s = layout(locale, headline, sub, sub_max)
    img = art.sky()
    img = Image.alpha_composite(img, art.arc_layer(W * 0.70, H * 0.84, 560, math.radians(52)))
    d = ImageDraw.Draw(img)
    d.rectangle([0, int(H * 0.84), W, H], fill=(18, 14, 24, 255))
    d.line([0, int(H * 0.84), W, int(H * 0.84)], fill=(255, 176, 92, 120), width=2)
    img.alpha_composite(rounded_icon(150), (LEFT, 150))
    art.text(img, [("SUNPLOT  ·  SPRING", (AVENIR, 2), 34, GOLD + (255,), 7)], LEFT, 340)
    y = draw_lines(img, h[0], face, heavy, h[1], CREAM + (255,), track_h, 400)
    draw_lines(img, s[0], face, regular, s[1], CREAM + (225,), track_s, y + 24)
    img.convert("RGB").save(OUT / name, quality=95)
    return h[1], s[1], len(h[0]), len(s[0])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for locale, t in json.loads(SPEC.read_text(encoding="utf-8"))["localizations"].items():
        if locale == "en-US":
            continue
        a = poster(locale, t["name"], t["shortDescription"], 3, f"{locale}-card.png")
        b = poster(locale, t["shortDescription"], t["longDescription"], 5, f"{locale}-details.png")
        print(locale, "card", a, "details", b)


main()
