# -*- coding: utf-8 -*-
"""Sunplot App Preview (screen captures of the app only, App Review 2.3.4): 886x1920, 30 fps.

Everything on screen is the app itself, procedural graphics (bokeh backdrop, type) and the app icon.
Run:  python3 app_preview.py bg|layers|text|assemble|all   (work folder: SUNPLOT_VIDEO_WORK, see env.sh)
"""
import math, os, random, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import cine
from cine import (Line, Block, run, CREAM, GOLD, DIDOT, AVENIR, render_overlay, phone_layers)

HERE = Path(os.environ.get("SUNPLOT_VIDEO_WORK", "/private/tmp/claude-501/s/682545184773/scratchpad"))
VID = HERE / "vclean"
OUT = HERE / "apv"
OVL = OUT / "ovl"
OUT.mkdir(exist_ok=True)

W, H, FPS = 886, 1920, 30
S = 2                                   # supersample for the phone scene
W2, H2 = W * S, H * S
SW, SH = 690 * S, 1500 * S              # screen
MARGIN, BEZEL, RADIUS = 80 * S, 9 * S, 106 * S
PX, PY = (W2 - SW) // 2, 392 * S
FADE = 0.5

# (clip, start in the clip, seconds, freeze extra seconds, caption line 1, caption line 2)
# Every clip is a recording of the app itself, in the demo garden, on one fixed day (App Review 2.3.4).
# A clip that is not there yet is left out, so the film can be built as the recordings come in.
SCENE_DEFS = [
    ("today.mp4",   16.9, 3.7, 0.0, "How much sun", "does this spot get?"),
    ("sky.mp4",     0.0,  3.4, 0.0, "Trace the roofs", "and the trees"),
    ("map.mp4",     0.5,  4.0, 0.0, "Follow the sun", "through the day"),
    ("year.mp4",    0.0,  3.4, 0.0, "The whole year,", "week by week"),
    ("compare.mp4", 0.0,  3.2, 0.0, "Spot against spot,", "side by side"),
    ("plants.mp4",  0.3,  3.5, 0.0, "And what will", "grow there"),
]
SCENES = [(n, ss, d, fz) for (n, ss, d, fz, _, _) in SCENE_DEFS if (VID / n).exists()]
CAPTIONS = [(a, b) for (n, _, _, _, a, b) in SCENE_DEFS if (VID / n).exists()]

T_TITLE = 3.4                           # phone content starts here
STARTS_REL, t = [], 0.0
for i, (_, _, d, f) in enumerate(SCENES):
    STARTS_REL.append(t)
    t += d + f - FADE
CHAIN_END = t + FADE                    # relative end of the last scene
PHONE_IN, PHONE_OUT = T_TITLE - 0.75, T_TITLE + CHAIN_END - 0.85
TOTAL = T_TITLE + CHAIN_END + 3.4
STARTS = [T_TITLE + s for s in STARTS_REL]


# ---------------------------------------------------------------------------------------
def cmd_bg():
    """A dusk sky with soft sun-coloured bokeh, drawn procedurally (no stock footage in an App Preview)."""
    rnd = random.Random(11)
    base = Image.new("RGB", (W, H))
    px = base.load()
    top, mid, bot = (14, 17, 40), (46, 28, 66), (60, 30, 34)
    for y in range(H):
        u = y / (H - 1)
        c = [top[k] + (mid[k] - top[k]) * (u / 0.55) if u < 0.55 else mid[k] + (bot[k] - mid[k]) * ((u - 0.55) / 0.45) for k in range(3)]
        for x in range(W):
            px[x, y] = (int(c[0]), int(c[1]), int(c[2]))
    glow = Image.new("L", (W // 4, H // 4), 0)
    gp = glow.load()
    for y in range(H // 4):
        for x in range(W // 4):
            d = math.hypot((x - W / 8) / (W / 8 * 1.25), (y - H * 0.55 / 4) / (H / 4 * 0.5))
            gp[x, y] = int(255 * max(0.0, 1 - d) ** 1.7)
    glow = glow.resize((W, H), Image.BICUBIC)
    warm = Image.new("RGB", (W, H), (232, 118, 44))
    base = Image.composite(Image.blend(base, warm, 0.38), base, glow)
    teal = Image.new("L", (W // 4, H // 4), 0)
    tp = teal.load()
    for y in range(H // 4):
        for x in range(W // 4):
            d = math.hypot((x - W / 4 * 1.05) / (W / 4 * 0.7), (y - H / 4 * 0.95) / (H / 4 * 0.45))
            tp[x, y] = int(255 * max(0.0, 1 - d) ** 2)
    teal = teal.resize((W, H), Image.BICUBIC)
    base = Image.composite(Image.blend(base, Image.new("RGB", (W, H), (38, 52, 120)), 0.34), base, teal)
    base = base.convert("RGBA")

    palette = [(255, 176, 96), (255, 206, 140), (255, 140, 120), (255, 150, 70), (120, 140, 230)]
    sprites = []
    for _ in range(18):
        r = rnd.randint(26, 118)
        col = rnd.choices(palette, weights=[5, 4, 4, 3, 1])[0]
        a = rnd.uniform(0.05, 0.16)
        sp = Image.new("RGBA", (r * 2 + 8, r * 2 + 8), (0, 0, 0, 0))
        d = ImageDraw.Draw(sp)
        d.ellipse([4, 4, 4 + 2 * r, 4 + 2 * r], fill=col + (int(255 * a * 0.55),), outline=col + (int(255 * a),), width=max(2, r // 14))
        sp = sp.filter(ImageFilter.GaussianBlur(2.2))
        sprites.append(dict(img=sp, r=r, x=rnd.uniform(0, W), y=rnd.uniform(0, H), vy=-rnd.uniform(7, 20),
                            amp=rnd.uniform(6, 22), ph=rnd.uniform(0, 6.28), per=rnd.uniform(9, 17)))
    n = int(TOTAL * FPS) + 2
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-crf", "12", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(OUT / "bg.mp4")],
                           stdin=subprocess.PIPE)
    for fi in range(n):
        t = fi / FPS
        fr = base.copy()
        for s in sprites:
            y = (s["y"] + s["vy"] * t) % (H + 2 * s["r"]) - s["r"]
            x = s["x"] + s["amp"] * math.sin(2 * math.pi * t / s["per"] + s["ph"])
            fr.alpha_composite(s["img"], (int(x - s["r"] - 4), int(y - s["r"] - 4)))
        enc.stdin.write(fr.convert("RGB").tobytes())
    enc.stdin.close()
    enc.wait()
    print("bg ok", n, "frames")


# ---------------------------------------------------------------------------------------
def cmd_layers():
    phone_layers(OUT, SW, SH, MARGIN, BEZEL, RADIUS, sc_out=S)
    print("layers ok")


# ---------------------------------------------------------------------------------------
def blocks():
    B, L = [], Line
    # title card
    B.append(Block(0.35, T_TITLE - 1.15, [
        L("Sunplot", (AVENIR, 0), 150, 905, W, track=3, stagger=0.06),
        L("HOURS OF REAL SUNLIGHT", (AVENIR, 2), 33, 1052, W, track=7, stagger=0.02, rise=16),
        L("FOR ANY GARDEN, BALCONY OR ROOF", (AVENIR, 2), 28, 1104, W, track=5, stagger=0.02, rise=16, color=GOLD, gold_from=0)],
        rule=(962, 120, W / 2)))
    # per-scene captions
    for i, (a, b) in enumerate(CAPTIONS):
        t0 = STARTS[i] + 0.30 if i else STARTS[0] + 0.20
        t1 = (STARTS[i + 1] + 0.10) if i + 1 < len(CAPTIONS) else T_TITLE + CHAIN_END - 1.1
        B.append(Block(t0, t1, [
            L(a, (AVENIR, 0), 70, 200, W, track=1.0, stagger=0.04, rise=26),
            L(b, (AVENIR, 2), 70, 295, W, track=1.0, stagger=0.04, rise=26, color=GOLD, gold_from=0)]))
    # end card
    te = T_TITLE + CHAIN_END - 0.15
    B.append(Block(te + 0.55, TOTAL - 0.55, [
        L("Sunplot", (AVENIR, 0), 140, 1010, W, track=3, stagger=0.06),
        L("TRACE.  MEASURE.  PLANT.", (AVENIR, 2), 38, 1120, W, track=8, color=GOLD, gold_from=0, stagger=0.022, rise=16),
        L("HOURS OF DIRECT SUN,", (AVENIR, 5), 27, 1210, W, track=6, opacity=0.8, rise=10, stagger=0.014),
        L("AFTER THE ROOFS AND TREES HAVE TAKEN THEIR SHARE", (AVENIR, 5), 22, 1252, W, track=4, opacity=0.8, rise=10, stagger=0.012),
        L("OPTIONAL IN-APP PURCHASE", (AVENIR, 5), 21, 1785, W, track=5, opacity=0.5, rise=8, stagger=0.01)],
        rule=(1055, 120, W / 2)))
    return B


def cmd_text():
    te = T_TITLE + CHAIN_END - 0.15
    icons = [(0.25, T_TITLE - 1.15, W / 2, 640, 250), (te + 0.30, TOTAL - 0.55, W / 2, 700, 240)]
    render_overlay(OVL, (W, H), blocks(), icons, TOTAL, FPS, label="apv-type", shadow_blur=14)


# ---------------------------------------------------------------------------------------
def cmd_assemble(final="Sunplot-AppPreview-886x1920.mp4"):
    ins = ["-i", OUT / "bg.mp4"]
    for src, ss, d, fz in SCENES:
        ins += ["-i", VID / src]
    k0 = len(SCENES) + 1
    ins += ["-loop", "1", "-framerate", FPS, "-i", OUT / "phone-mask.png",
            "-loop", "1", "-framerate", FPS, "-i", OUT / "phone-shadow.png",
            "-loop", "1", "-framerate", FPS, "-i", OUT / "phone-bezel.png",
            "-framerate", FPS, "-i", OVL / "%05d.png",
            "-f", "lavfi", "-t", f"{TOTAL:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
    mask_i, shadow_i, bezel_i, ovl_i, sil_i = k0, k0 + 1, k0 + 2, k0 + 3, k0 + 4
    f = [f"[0:v]vignette=angle=PI/4.2:mode=forward,scale={W2}:{H2}:flags=bicubic,format=yuv420p[bg]"]
    for i, (src, ss, d, fz) in enumerate(SCENES):
        pad = f",tpad=stop_mode=clone:stop_duration={fz}" if fz else ""
        f.append(f"[{i + 1}:v]trim=start={ss}:duration={d + 0.1:.3f},setpts=PTS-STARTPTS,fps={FPS},"
                 f"scale={SW}:{SH}:flags=lanczos,format=yuv420p{pad}[s{i}]")
    label = "[s0]"
    for i in range(1, len(SCENES)):
        f.append(f"{label}[s{i}]xfade=transition=fade:duration={FADE}:offset={STARTS_REL[i]:.3f}[x{i}]")
        label = f"[x{i}]"
    f.append(f"{label}tpad=start_mode=clone:start_duration={T_TITLE},format=rgba[c1]")
    f.append(f"[{mask_i}:v]format=gray[m];[c1][m]alphamerge[cm]")
    off = H2 - PY + MARGIN
    ye = f"{PY}+{off}*(pow(1-min(1,max(0,(t-{PHONE_IN})/0.95)),3)+pow(min(1,max(0,(t-{PHONE_OUT})/0.8)),3))"
    f.append(f"[bg][{shadow_i}:v]overlay=x={PX - MARGIN}:y='{ye}-{MARGIN}':format=auto[b1]")
    f.append(f"[b1][cm]overlay=x={PX}:y='{ye}':format=auto[b2]")
    f.append(f"[b2][{bezel_i}:v]overlay=x={PX - MARGIN}:y='{ye}-{MARGIN}':format=auto[b3]")
    zoom = f"1.018+0.022*(1-cos(2*PI*on/{FPS}/{TOTAL:.2f}*1.0))/2"
    f.append(f"[b3]zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS}[cam]")
    f.append(f"[cam][{ovl_i}:v]overlay=0:0:format=auto,noise=alls=3:allf=t+u,"
             f"fade=t=in:st=0:d=0.45,fade=t=out:st={TOTAL - 0.7:.3f}:d=0.7,format=yuv420p[v]")
    cmd = ["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(f), "-map", "[v]", "-map", f"{sil_i}:a",
           "-c:v", "libx264", "-profile:v", "high", "-level:v", "4.0", "-preset", "slow", "-b:v", "10M", "-maxrate", "12M", "-bufsize", "24M",
           "-pix_fmt", "yuv420p", "-r", FPS, "-c:a", "aac", "-b:a", "256k", "-ar", "44100", "-movflags", "+faststart",
           "-t", f"{TOTAL:.3f}", OUT / final]
    run(cmd, "assemble")
    print("final", OUT / final, f"{TOTAL:.1f}s")


if __name__ == "__main__":
    what = sys.argv[1:] or ["all"]
    for w in what:
        if w in ("bg", "all"):
            cmd_bg()
        if w in ("layers", "all"):
            cmd_layers()
        if w in ("text", "all"):
            cmd_text()
        if w in ("assemble", "all"):
            cmd_assemble()
