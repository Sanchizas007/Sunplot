# -*- coding: utf-8 -*-
"""Sunplot creative-asset video for 'Header and Search Results' (21:9 3840x1646, plus a centre crop at 3:2 1920x1280).

One composition: all key content sits inside the centre 1394x662 px of the 21:9 frame, which is the art-safe area
of the 21:9 header AND, after the 3:2 centre crop, of the 3:2 search-results asset.  Starts and ends on the same
frame (the title card) so it loops without a jump.  Footage: Pexels (free licence), see stock-credits.txt next to this file: real people in real gardens, no drawn art.
Run:  python3 creative.py prep|shots|phone|text|assemble|crop|all   (work folder: SUNPLOT_VIDEO_WORK)
"""
import math, os, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import cine
from cine import Line, Block, run, CREAM, GOLD, DIDOT, AVENIR, render_overlay, phone_layers, ease_in_out

HERE = Path(os.environ.get("SUNPLOT_VIDEO_WORK", "/private/tmp/claude-501/s/682545184773/scratchpad"))
SRC = HERE / "stock-raw"          # Pexels files as downloaded: <id>-<quality>.mp4
VID = HERE / "vclean"            # recordings of the app, prepared by prep.sh
OUT = HERE / "cre"


def stock(clip_id):
    """The downloaded file for a Pexels id."""
    return next(SRC.glob(f"{clip_id}-*.mp4"))

SHOTS = OUT / "shots"
OVL = OUT / "ovl"
for d in (OUT, SHOTS, OVL):
    d.mkdir(parents=True, exist_ok=True)

W, H, FPS = 3840, 1646, 30
CX, CY = W // 2, H // 2
OVW, OVH = 2000, 800
OX, OY = (W - OVW) // 2, (H - OVH) // 2          # overlay window origin on the canvas
SAFE_W = 1360                                    # widest line allowed (safe area is 1394)

# kind: still (title card) | clip | bg (blurred) | phone (blurred + app captures)
SHOTS_SPEC = [
    dict(kind="still", dur=1.7, tr=("dissolve", 0.8)),
    dict(kind="clip", id="5126752", ss=2.2, dur=3.0, speed=1.0, zoom=(1.00, 1.06), cy=0.35, tr=("dissolve", 0.5)),
    dict(kind="clip", id="7655276", ss=1.0, dur=2.8, speed=1.0, zoom=(1.06, 1.00), cy=0.55, tr=("fade", 0.45)),
    dict(kind="clip", id="4203193", ss=9.0, dur=2.6, speed=0.6, zoom=(1.00, 1.07), cy=0.45, tr=("fadeblack", 0.5)),
    dict(kind="clip", id="9725042", ss=4.0, dur=2.6, speed=1.0, zoom=(1.00, 1.05), cy=0.40, tr=("dissolve", 0.6)),
    dict(kind="phone", id="6785543", ss=8.0, dur=6.0, speed=1.0, zoom=(1.00, 1.04), cy=0.5, tr=("dissolve", 0.7)),
    dict(kind="still", dur=3.3, tr=None),
]


def timeline():
    starts, t = [], 0.0
    for s in SHOTS_SPEC:
        starts.append(t)
        t += s["dur"] - (s["tr"][1] if s["tr"] else 0)
    return starts, starts[-1] + SHOTS_SPEC[-1]["dur"]


STARTS, TOTAL = timeline()

GRADE = ("eq=contrast=1.05:brightness=0.035:saturation=1.10:gamma=1.02,"
         "colorbalance=rs=0.03:bs=-0.04:rm=0.05:bm=-0.05:rh=0.05:gh=0.02:bh=-0.05,"
         "curves=all='0/0.03 0.22/0.22 0.55/0.58 0.85/0.89 1/0.99'")
BLOOM = ("split[a][b];[b]curves=all='0/0 0.55/0 0.85/0.45 1/1',scale=960:412,gblur=sigma=14,"
         f"scale={W}:{H}:flags=bicubic[g];[a][g]blend=all_mode=screen:all_opacity=0.5")
BLUR = f"scale=960:412,gblur=sigma=17,scale={W}:{H}:flags=bicubic,eq=brightness=0.02:saturation=1.05:contrast=1.04"


# Behind the phone the person stays recognisable: a soft focus, not a smear.
BLUR_PHONE = f"scale=1920:824,gblur=sigma=9,scale={W}:{H}:flags=bicubic,eq=brightness=0.0:saturation=1.1:contrast=1.04"


def shot_filter(s, frames):
    z0, z1 = s["zoom"]
    src_len = s["dur"] * s["speed"]
    f = (f"[0:v]trim=start={s['ss']}:duration={src_len + 0.3:.3f},setpts=(PTS-STARTPTS)/{s['speed']},"
         f"fps={FPS},scale=4608:2400:force_original_aspect_ratio=increase:flags=bicubic,"
         f"crop=4608:1975:0:(ih-1975)*{s['cy']},"
         f"zoompan=z='{z0}+({z1}-{z0})*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},")
    if s["kind"] == "bg":
        f += BLUR + ","
    elif s["kind"] == "phone":
        f += BLUR_PHONE + ","
    f += GRADE + "," + BLOOM + ",format=yuv420p[v]"
    return f


# ---------------------------------------------------------------------------------------
def cmd_prep():
    """Title-card background: one frame of the sun coming through leaves, strongly blurred (static, so the loop is exact)."""
    run(["ffmpeg", "-v", "error", "-y", "-ss", "12.0", "-i", stock("4203193"), "-frames:v", "1",
         "-vf", f"scale=4608:2400:force_original_aspect_ratio=increase,crop={W}:{H},{BLUR},gblur=sigma=10,eq=brightness=0.05:saturation=1.35,{GRADE}",
         OUT / "card-bg.png"], "card bg")
    # radial dark scrim behind the type
    small = Image.new("L", (480, 206), 0)
    px = small.load()
    for y in range(206):
        for x in range(480):
            d = math.hypot((x - 240) / 215.0, (y - 103) / 82.0)
            px[x, y] = int(255 * max(0.0, 1 - d) ** 0.8)
    a = small.resize((W, H), Image.BICUBIC)
    sc = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    sc.putalpha(a.point(lambda v: int(v * 0.50)))
    sc.save(OUT / "scrim.png")
    gs = Image.new("L", (480, 206), 0)
    gp = gs.load()
    for y in range(206):
        for x in range(480):
            d = math.hypot((x - PCX / 8.0) / 80.0, (y - CY / 8.0) / 70.0)
            gp[x, y] = int(255 * max(0.0, 1 - d) ** 1.5)
    gl = Image.new("RGBA", (W, H), (255, 170, 88, 255))
    gl.putalpha(gs.resize((W, H), Image.BICUBIC).point(lambda v: int(v * 0.42)))
    gl.save(OUT / "glow.png")
    print("prep ok")


def cmd_shots(only=None):
    for k, s in enumerate(SHOTS_SPEC):
        if only is not None and k not in only:
            continue
        frames = round(s["dur"] * FPS)
        out = SHOTS / (f"{k:02d}-bg.mp4" if s["kind"] == "phone" else f"{k:02d}.mp4")
        if s["kind"] == "still":
            run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", FPS, "-i", OUT / "card-bg.png",
                 "-frames:v", frames, "-vf", "format=yuv420p", "-c:v", "libx264", "-crf", "11", "-preset", "veryfast", out], f"still {k}")
        else:
            run(["ffmpeg", "-v", "error", "-y", "-i", stock(s["id"]), "-filter_complex", shot_filter(s, frames),
                 "-map", "[v]", "-frames:v", frames, "-r", FPS, "-c:v", "libx264", "-crf", "11", "-preset", "veryfast", out], f"shot {k}")
        print("shot", k, s["kind"], s.get("id", ""), "ok", flush=True)


# ---------------------------------------------------------------------------------------
PSH = 600
PSW = int(round(PSH * 1206 / 2622 / 2)) * 2
PMARGIN, PBEZEL, PRAD = 40, 5, 36
PCX = 2400                                        # phone centre x on the canvas
PX, PY = PCX - PSW // 2, CY - PSH // 2
CLIPS = [("today.mp4", 16.9, 2.3), ("map.mp4", 0.5, 2.7), ("year.mp4", 0.0, 2.4)]
XF = 0.4


def cmd_phone():
    phone_layers(OUT, PSW, PSH, PMARGIN, PBEZEL, PRAD, sc_out=PSH / 1500)
    k = next(i for i, s in enumerate(SHOTS_SPEC) if s["kind"] == "phone")
    s = SHOTS_SPEC[k]
    frames = round(s["dur"] * FPS)
    t_in, t_out = 0.25, s["dur"] - 0.95
    off = H - PY + PMARGIN
    ye = f"{PY}+{off}*(pow(1-min(1,max(0,(t-{t_in})/0.95)),3)+pow(min(1,max(0,(t-{t_out})/0.75)),3))"
    ins, fc = ["-i", SHOTS / f"{k:02d}-bg.mp4"], []
    for i, (src, ss, d) in enumerate(CLIPS):
        ins += ["-i", VID / src]
        fc.append(f"[{i + 1}:v]trim=start={ss}:duration={d + 0.1:.2f},setpts=PTS-STARTPTS,fps={FPS},"
                  f"scale={PSW}:{PSH}:flags=lanczos,format=yuv420p[c{i}]")
    # sequence of captures with cross-fades; offsets from cumulative durations
    label, t = "[c0]", CLIPS[0][2]
    for i in range(1, len(CLIPS)):
        fc.append(f"{label}[c{i}]xfade=transition=fade:duration={XF}:offset={t - XF:.3f}[xx{i}]")
        label, t = f"[xx{i}]", t - XF + CLIPS[i][2]
    base = len(CLIPS) + 1
    ins += ["-loop", "1", "-framerate", FPS, "-i", OUT / "phone-mask.png",
            "-loop", "1", "-framerate", FPS, "-i", OUT / "phone-shadow.png",
            "-loop", "1", "-framerate", FPS, "-i", OUT / "phone-bezel.png",
            "-loop", "1", "-framerate", FPS, "-i", OUT / "glow.png"]
    fc.append(f"{label}format=rgba[cc];[{base}:v]format=gray[m];[cc][m]alphamerge[cm]")
    fc.append(f"[0:v][{base + 3}:v]overlay=0:0:format=auto[g0]")
    fc.append(f"[g0][{base + 1}:v]overlay=x={PX - PMARGIN}:y='{ye}-{PMARGIN}':format=auto[b1]")
    fc.append(f"[b1][cm]overlay=x={PX}:y='{ye}':format=auto[b2]")
    fc.append(f"[b2][{base + 2}:v]overlay=x={PX - PMARGIN}:y='{ye}-{PMARGIN}':format=auto,format=yuv420p[v]")
    run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[v]", "-frames:v", frames, "-r", FPS,
         "-c:v", "libx264", "-crf", "11", "-preset", "veryfast", SHOTS / f"{k:02d}.mp4"], "phone")
    print("phone ok", PSW, PSH)


# ---------------------------------------------------------------------------------------
def L(text, face, size, y, maxw=SAFE_W, **kw):
    while True:
        ln = Line(text, face, size, y, OVW, **kw)
        if ln.width <= maxw or size < 40:
            return ln
        size -= 4


def wy(y_canvas):
    return y_canvas - OY


def build_blocks():
    S = STARTS
    B = []
    AV = lambda i: (AVENIR, i)
    # 1 the packet
    B.append(Block(S[1] + 0.45, S[1] + 2.75, [
        L("EVERY SEED PACKET", AV(0), 92, wy(640), track=4, stagger=0.03),
        L("SAYS \u201cFULL SUN\u201d.", AV(0), 92, wy(757), track=4, color=GOLD, gold_from=0, stagger=0.03)]))
    # 2 the question
    B.append(Block(S[2] + 0.30, S[2] + 2.50, [
        L("BUT HOW MUCH SUN", AV(0), 92, wy(640), track=4, stagger=0.03),
        L("DOES YOUR BED GET?", AV(0), 92, wy(757), track=4, color=GOLD, gold_from=0, stagger=0.03)]))
    # 3 what decides it
    B.append(Block(S[3] + 0.40, S[3] + 2.25, [
        L("THE ROOFS, THE FENCE", AV(0), 88, wy(640), track=4, stagger=0.03),
        L("AND THE TREES DECIDE.", AV(0), 88, wy(757), track=4, color=GOLD, gold_from=0, stagger=0.03)]))
    # 4 any spot
    B.append(Block(S[4] + 0.35, S[4] + 2.30, [
        L("ANY GARDEN.", AV(0), 120, wy(640), track=4, stagger=0.035),
        L("ANY BALCONY.", AV(0), 120, wy(775), track=4, color=GOLD, gold_from=0, stagger=0.035)]))
    # 5 the app, text left of the phone (phone centre x = PCX)
    left = 1255 - OX
    B.append(Block(S[5] + 0.65, S[5] + 3.05, [
        L("Trace the skyline.", AV(0), 84, 400 - 15, maxw=900, align="left", x=left, track=1.0, stagger=0.04),
        L("See the hours.", AV(2), 84, 400 + 105, maxw=900, align="left", x=left, track=1.0, color=GOLD, gold_from=0, stagger=0.04)]))
    B.append(Block(S[5] + 3.3, S[5] + 5.1, [
        L("Real hours of sun,", AV(0), 76, 400 - 12, maxw=900, align="left", x=left, track=1.0, stagger=0.035),
        L("for any spot.", AV(2), 76, 400 + 98, maxw=900, align="left", x=left, track=1.0, color=GOLD, gold_from=0, stagger=0.04)]))
    # 6 title card: visible and complete on the first frame (loop point), animated in again at the end
    card = lambda t_in, t_out: Block(t_in, t_out, [
        L("Sunplot", AV(0), 140, wy(825), track=3, stagger=0.06),
        L("HOURS OF REAL SUNLIGHT", AV(2), 52, wy(935), track=7, stagger=0.02, rise=16),
        L("FOR ANY GARDEN, BALCONY OR ROOF", AV(2), 44, wy(1005), track=5, color=GOLD, gold_from=0, stagger=0.02, rise=16)],
        rule=(wy(862), 130, OVW / 2))
    B.append(card(-5.0, S[1] - 0.15))
    B.append(card(S[6] + 0.55, TOTAL + 2))
    return B


ICONS = [(-5.0, STARTS[1] - 0.15, OVW / 2, wy(610), 190), (STARTS[6] + 0.35, TOTAL + 2, OVW / 2, wy(610), 190)]


def cmd_text():
    render_overlay(OVL, (OVW, OVH), build_blocks(), ICONS, TOTAL, FPS, label="cre-type", shadow_blur=22, shadow_dy=7)


# ---------------------------------------------------------------------------------------
SCRIM_WIN = [(STARTS[1] + 0.2, STARTS[2] + 0.1, 0.9), (STARTS[2] + 0.2, STARTS[3] + 0.1, 0.9), (STARTS[3] + 0.3, STARTS[4] + 0.1, 0.9), (STARTS[4] + 0.2, STARTS[5] + 0.1, 0.9), (STARTS[5] + 0.35, STARTS[6] + 0.1, 0.9)]


def cmd_assemble(final="Sunplot-header-21x9-3840x1646.mp4"):
    n = len(SHOTS_SPEC)
    ins = []
    for k in range(n):
        ins += ["-i", SHOTS / f"{k:02d}.mp4"]
    chain, label = [], "[0:v]"
    for k in range(1, n):
        tt, td = SHOTS_SPEC[k - 1]["tr"]
        chain.append(f"{label}[{k}:v]xfade=transition={tt}:duration={td}:offset={STARTS[k]:.3f}[x{k}]")
        label = f"[x{k}]"
    ins += ["-loop", "1", "-framerate", FPS, "-i", OUT / "scrim.png"]
    scrim_i = n
    ins += ["-framerate", FPS, "-i", OVL / "%05d.png"]
    ovl_i = n + 1
    ins += ["-f", "lavfi", "-t", f"{TOTAL:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
    sil_i = n + 2
    chain.append(f"{label}vignette=angle=PI/2.6:mode=forward[vg0]")
    label = "[vg0]"
    for j, (a, b, st) in enumerate(SCRIM_WIN):
        chain.append(f"[{scrim_i}:v]format=rgba,fade=t=in:st={a:.2f}:d=0.5:alpha=1,fade=t=out:st={b - 0.5:.2f}:d=0.5:alpha=1[sc{j}]")
        chain.append(f"{label}[sc{j}]overlay=0:0:format=auto:shortest=0[vs{j}]")
        label = f"[vs{j}]"
    chain.append(f"{label}[{ovl_i}:v]overlay={OX}:{OY}:format=auto,noise=alls=6:allf=t+u,format=yuv420p[v]")
    run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(chain), "-map", "[v]", "-map", f"{sil_i}:a",
         "-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-crf", "16", "-maxrate", "40M", "-bufsize", "80M",
         "-pix_fmt", "yuv420p", "-r", FPS, "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-movflags", "+faststart",
         "-t", f"{TOTAL:.3f}", OUT / final], "assemble")
    print("final", OUT / final, f"{TOTAL:.2f}s")


def cmd_crop(src="Sunplot-header-21x9-3840x1646.mp4", dst="Sunplot-search-3x2-1920x1280.mp4"):
    cw = 2468
    run(["ffmpeg", "-v", "error", "-y", "-i", OUT / src, "-vf", f"crop={cw}:{H}:{(W - cw) // 2}:0,scale=1920:1280:flags=lanczos,format=yuv420p",
         "-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-crf", "15", "-maxrate", "16M", "-bufsize", "32M",
         "-r", FPS, "-c:a", "copy", "-movflags", "+faststart", OUT / dst], "crop")
    print("crop ok", OUT / dst)


if __name__ == "__main__":
    print("timeline", [round(s, 2) for s in STARTS], round(TOTAL, 2))
    what = sys.argv[1:] or ["all"]
    for w in what:
        if w in ("prep", "all"):
            cmd_prep()
        if w.startswith("shots") or w == "all":
            cmd_shots([int(x) for x in w.split(":")[1].split(",")] if ":" in w else None)
        if w in ("phone", "all"):
            cmd_phone()
        if w in ("text", "all"):
            cmd_text()
        if w in ("assemble", "all"):
            cmd_assemble()
        if w in ("crop", "all"):
            cmd_crop()
