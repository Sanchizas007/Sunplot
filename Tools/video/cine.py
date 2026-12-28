# -*- coding: utf-8 -*-
"""Shared helpers for the Sunplot store videos (from the Tintaq toolkit): animated type (ffmpeg here has no drawtext), icon,
phone mock-up layers.  Imported by app_preview.py and creative.py; never reads untrusted files."""
import math, os, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

CREAM = (255, 245, 232)
GOLD = (255, 176, 92)        # the amber of the sun path; the name stays GOLD so the helpers need no change
DIDOT = "/System/Library/Fonts/Supplemental/Didot.ttc"      # 0 regular, 1 italic, 2 bold
AVENIR = "/System/Library/Fonts/Avenir Next.ttc"            # 2 demi bold, 5 medium
ICON = Path(__file__).resolve().parents[2] / "Sunspot" / "Assets.xcassets" / "AppIcon.appiconset" / "AppIcon-1024.png"


def run(cmd, label=""):
    cmd = [str(c) for c in cmd]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(label, " ".join(cmd))
        print(r.stderr[-3000:])
        sys.exit(1)


def clamp(x):
    return max(0.0, min(1.0, x))


def ease_out(x):
    return 1 - (1 - clamp(x)) ** 3


def ease_in_out(x):
    x = clamp(x)
    return 3 * x * x - 2 * x ** 3


def ease_back(x):
    x = clamp(x)
    c1, c3 = 1.2, 2.2
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


class Line:
    def __init__(self, text, face, size, y, width, color=CREAM, track=0.0, align="center", x=None,
                 gold_from=None, opacity=1.0, rise=30.0, stagger=0.032):
        self.text, self.size, self.y, self.color, self.track = text, size, y, color, track
        self.gold_from, self.opacity, self.rise, self.stagger = gold_from, opacity, rise, stagger
        self.font = ImageFont.truetype(face[0], size, index=face[1])
        n = len(text)
        self.xs = [self.font.getlength(text[:i]) + i * track for i in range(n)]
        self.width = self.font.getlength(text) + (n - 1) * track
        self.x0 = (width - self.width) / 2 if align == "center" else (x or 0)


class Block:
    def __init__(self, t_in, t_out, lines, rule=None):
        self.t_in, self.t_out, self.lines, self.rule = t_in, t_out, lines, rule     # rule: (y, width, cx)


def rounded_icon(size):
    src = Image.open(ICON).convert("RGBA").resize((size, size), Image.LANCZOS)
    m = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size * 4 - 1, size * 4 - 1], radius=int(size * 4 * 0.2237), fill=255)
    src.putalpha(m.resize((size, size), Image.LANCZOS))
    return src


def _put(layer, tile, pos, W, H):
    x, y = int(pos[0]), int(pos[1])
    if x < 0 or y < 0 or x + tile.width > W or y + tile.height > H:
        cx0, cy0 = max(0, -x), max(0, -y)
        cx1, cy1 = min(tile.width, W - x), min(tile.height, H - y)
        if cx1 <= cx0 or cy1 <= cy0:
            return
        tile = tile.crop((cx0, cy0, cx1, cy1))
        x, y = x + cx0, y + cy0
    layer.alpha_composite(tile, (x, y))


def _char(ch, fnt, color, alpha, blur, dest_x, base_y):
    left, top, right, bottom = fnt.getbbox(ch, anchor="ls")
    pad = int(blur * 3) + 6
    tw, th = right - left + 2 * pad, bottom - top + 2 * pad
    if tw <= 0 or th <= 0:
        return None
    mask = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(mask).text((pad - left, pad - top), ch, font=fnt, fill=255, anchor="ls")
    if blur > 0.4:
        mask = mask.filter(ImageFilter.GaussianBlur(blur))
    mask = mask.point(lambda v, a=alpha: int(v * a))
    tile = Image.new("RGBA", (tw, th), color + (255,))
    tile.putalpha(mask)
    return tile, (dest_x + left - pad, int(base_y + top - pad))


def render_overlay(outdir, size, blocks, icons, total, fps, label="overlay", shadow_blur=17, shadow_dy=5):
    """RGBA PNG sequence `%05d.png` of animated type + icon pop-ins.
    size: (W, H) of the overlay window.  icons: (t_in, t_out, cx, cy, px_size)."""
    W, H = size
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    for old in outdir.glob("0*.png"):
        old.unlink()
    blank = outdir / "blank.png"
    Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(blank, compress_level=1)
    icon_cache = {}
    n = int(math.ceil(total * fps)) + 1
    for fi in range(n):
        t = fi / fps
        frame = None
        for (t0, t1, cx, cy, px) in icons:
            if t0 - 0.05 <= t <= t1 + 0.45:
                pin = ease_back((t - t0) / 0.7)
                pout = clamp((t - t1) / 0.4)
                a = clamp((t - t0) / 0.4) * (1 - pout)
                sc = (0.78 + 0.22 * pin) * (1 + 0.04 * pout)
                if a > 0.005:
                    frame = frame or Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    s2 = int(px * sc)
                    if px not in icon_cache:
                        icon_cache[px] = rounded_icon(px)
                    im = icon_cache[px].resize((s2, s2), Image.LANCZOS)
                    g = int(s2 * 0.5)
                    gm = Image.new("L", (s2 + 2 * g, s2 + 2 * g), 0)
                    ImageDraw.Draw(gm).rounded_rectangle([g, g, g + s2, g + s2], radius=int(s2 * 0.22), fill=110)
                    gm = gm.filter(ImageFilter.GaussianBlur(max(8, s2 * 0.14)))
                    glow = Image.new("RGBA", gm.size, GOLD + (255,))
                    glow.putalpha(gm.point(lambda v, aa=a: int(v * aa)))
                    _put(frame, glow, (cx - s2 / 2 - g, cy - s2 / 2 - g), W, H)
                    im.putalpha(im.getchannel("A").point(lambda v, aa=a: int(v * aa)))
                    _put(frame, im, (cx - s2 / 2, cy - s2 / 2), W, H)
        for b in [b for b in blocks if b.t_in - 0.01 <= t <= b.t_out + 0.5]:
            frame = frame or Image.new("RGBA", (W, H), (0, 0, 0, 0))
            text_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            shadow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            pout = ease_in_out((t - b.t_out) / 0.4)
            top, bottom = H, 0
            for line in b.lines:
                for i, ch in enumerate(line.text):
                    if ch == " ":
                        continue
                    pin = ease_out((t - b.t_in - i * line.stagger) / 0.62)
                    alpha = pin * (1 - pout) * line.opacity
                    if alpha < 0.01:
                        continue
                    dy = (1 - pin) * line.rise - pout * 16
                    blur = (1 - pin) * 7.0 + pout * 5.0
                    col = GOLD if (line.gold_from is not None and i >= line.gold_from) else line.color
                    got = _char(ch, line.font, col, alpha, blur, line.x0 + line.xs[i], line.y + dy)
                    if not got:
                        continue
                    tile, pos = got
                    _put(text_layer, tile, pos, W, H)
                    dark = Image.new("RGBA", tile.size, (0, 0, 0, 255))
                    dark.putalpha(tile.getchannel("A").point(lambda v: int(v * 0.9)))
                    _put(shadow_layer, dark, (pos[0], pos[1] + shadow_dy), W, H)
                    top, bottom = min(top, pos[1]), max(bottom, pos[1] + tile.height)
            if b.rule:
                ry, rw, rcx = b.rule
                pr = ease_out((t - b.t_in - 0.55) / 0.7) * (1 - pout)
                if pr > 0.01:
                    ImageDraw.Draw(text_layer).rectangle([rcx - rw * pr / 2, ry, rcx + rw * pr / 2, ry + 3],
                                                         fill=GOLD + (int(255 * pr),))
                    top, bottom = min(top, ry - 10), max(bottom, ry + 14)
            if bottom > top and shadow_blur:
                y0, y1 = max(0, top - 60), min(H, bottom + 60)
                band = shadow_layer.crop((0, y0, W, y1)).filter(ImageFilter.GaussianBlur(shadow_blur))
                band.putalpha(band.getchannel("A").point(lambda v: min(255, int(v * 1.15))))
                frame.alpha_composite(band, (0, y0))
            frame.alpha_composite(text_layer)
        if frame is None:
            os.link(blank, outdir / f"{fi:05d}.png")
        else:
            frame.save(outdir / f"{fi:05d}.png", compress_level=1)
        if fi % 100 == 0:
            print(label, fi, "/", n, flush=True)


def phone_layers(out, sw, sh, margin, bezel, radius, sc_out=1):
    """Mask (screen), bezel ring and soft shadow PNGs for a phone whose screen is sw x sh (px, at output scale)."""
    ss = 4
    mask = Image.new("L", (sw * ss, sh * ss), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw * ss - 1, sh * ss - 1], radius=radius * ss, fill=255)
    mask.resize((sw, sh), Image.LANCZOS).save(out / "phone-mask.png")
    size = (sw + 2 * margin, sh + 2 * margin)
    ring = Image.new("RGBA", (size[0] * ss, size[1] * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(ring)
    o = [(margin - bezel) * ss, (margin - bezel) * ss, (margin + sw + bezel) * ss, (margin + sh + bezel) * ss]
    d.rounded_rectangle(o, radius=(radius + bezel) * ss, fill=(30, 22, 17, 255))
    edge = max(2, round(bezel * 0.22))
    d.rounded_rectangle([o[0] + edge * ss, o[1] + edge * ss, o[2] - edge * ss, o[3] - edge * ss],
                        radius=(radius + bezel - edge) * ss, fill=(201, 160, 100, 255))
    hole = Image.new("L", ring.size, 0)
    ImageDraw.Draw(hole).rounded_rectangle([margin * ss, margin * ss, (margin + sw) * ss, (margin + sh) * ss],
                                           radius=radius * ss, fill=255)
    # the inner dark ring sits inside the gold edge; the screen hole is transparent
    inner = Image.new("RGBA", ring.size, (0, 0, 0, 0))
    ImageDraw.Draw(inner).rounded_rectangle([o[0] + edge * ss, o[1] + edge * ss, o[2] - edge * ss, o[3] - edge * ss],
                                            radius=(radius + bezel - edge) * ss, fill=(14, 10, 8, 255))
    ring = Image.alpha_composite(ring, inner)
    ring.putalpha(Image.composite(Image.new("L", ring.size, 0), ring.getchannel("A"), hole))
    ring.resize(size, Image.LANCZOS).save(out / "phone-bezel.png")
    shadow = Image.new("L", size, 0)
    off = int(26 * sc_out)
    ImageDraw.Draw(shadow).rounded_rectangle([margin - bezel, margin - bezel + off, margin + sw + bezel, margin + sh + bezel + off],
                                             radius=radius + bezel, fill=210)
    shadow = shadow.filter(ImageFilter.GaussianBlur(30 * sc_out))
    blk = Image.new("RGBA", size, (0, 0, 0, 255))
    blk.putalpha(shadow)
    blk.save(out / "phone-shadow.png")
