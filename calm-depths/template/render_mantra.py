#!/usr/bin/env python3
"""Calm Depths - weekday mantra video (earthy look, 108-bead counter).

Usage:
  python3 template/render_mantra.py --day sunday --audio work/mantra_sunday/mantra.wav \
      --timing work/mantra_sunday/mantra_timing.json --out exports/CalmDepths_Mantra_Sunday.mp4

Layers: textured clay background + info panel (static), soft sun glow that
pulses on every chant, slowly rotating mandala, centre disc with live counter,
ring of 108 mala beads that fill as the count advances.
"""
import argparse, json, math, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = lambda n: os.path.join(ROOT, "assets", "fonts", n)
W, H, FPS = 1920, 1080, 30

# palette
BROWN = (43, 23, 14); CLAY = (92, 46, 24); TERRA = (181, 83, 43)
OCHRE = (201, 137, 47); GOLD = (232, 178, 82); SAND = (236, 214, 172)
SAFFRON = (240, 128, 40)

DAYS = {
    "sunday": dict(
        day="SUNDAY", local="Ravivar", series="Day 1 of 7  ·  Weekly Mantra Series",
        deity="Surya Dev", deity_sub="The Sun God", mantra="ॐ सूर्याय नमः", words=[("ॐ", "Om"), ("सूर्याय", "Sūryāya"), ("नमः", "Namaḥ")],
        translit="Om Sūryāya Namaḥ", meaning="“Salutations to the Sun”",
        facts=[("Colour", "Red & Saffron"), ("Best time", "Sunrise"), ("Element", "Fire")],
        benefits=["Vitality and inner energy", "Confidence and clarity",
                  "Discipline and leadership", "Respect and recognition"],
        accent=SAFFRON),
}

def font(name, size, wght=None):
    f = ImageFont.truetype(F(name), size)
    if wght is not None:
        try: f.set_variation_by_axes([wght])
        except Exception: pass
    return f

SHAPES = True

def background(cfg):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = 640, 540
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / 1100
    t = np.clip(r, 0, 1)[..., None]
    inner = np.array(CLAY, np.float32) * 1.15
    img = inner * (1 - t) + np.array(BROWN, np.float32) * t
    rng = np.random.default_rng(3)
    # low-frequency clay mottling
    mott = Image.fromarray((rng.random((H // 24, W // 24)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    mott = np.asarray(mott.filter(ImageFilter.GaussianBlur(18)), np.float32) / 255 - 0.5
    img *= (1 + 0.16 * mott)[..., None]
    # fine grain (paper / earth)
    img += (rng.normal(0, 5.5, (H, W, 1))).astype(np.float32)
    # vignette
    v = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    img *= (1 - 0.35 * np.clip(v - 0.55, 0, 1))[..., None]
    bg = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(bg)

    # ---- right info panel ----
    x0, x1 = 1130, 1830
    panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if SHAPES: ImageDraw.Draw(panel).rounded_rectangle((x0 - 50, 104, x1 + 20, 992), 28, fill=(25, 12, 6, 120),
                                            outline=OCHRE + (90,), width=2)
    bg.alpha_composite(panel)
    mont = lambda s, w=500: font("Montserrat-Variable.ttf", s, w)
    corm = lambda s, w=500: font("CormorantGaramond-Variable.ttf", s, w)
    deva = lambda s: ImageFont.truetype(F("TiroDevanagariSanskrit-Regular.ttf"), s)
    y = 142
    d.text((x0, y), cfg["series"].upper(), font=mont(20, 500), fill=OCHRE, spacing=4); y += 44
    d.text((x0, y), cfg["day"], font=mont(64, 700), fill=SAND)
    dw = d.textlength(cfg["day"], font=mont(64, 700))
    d.text((x0 + dw + 22, y + 22), "·  " + cfg["local"], font=corm(40, 500), fill=GOLD); y += 88
    d.text((x0, y), "Deity", font=mont(20, 500), fill=OCHRE); y += 30
    d.text((x0, y), cfg["deity"], font=corm(54, 600), fill=SAND)
    dw = d.textlength(cfg["deity"], font=corm(54, 600))
    d.text((x0 + dw + 18, y + 18), "— " + cfg["deity_sub"], font=corm(32, 400), fill=GOLD); y += 76
    if SHAPES: d.line((x0, y, x1 - 40, y), fill=OCHRE + (160,), width=2)
    y += 26
    d.text((x0, y), cfg["mantra"], font=deva(74), fill=GOLD); y += 102
    d.text((x0, y), cfg["translit"], font=corm(42, 600), fill=SAND); y += 54
    d.text((x0, y), cfg["meaning"], font=font("CormorantGaramond-Italic-Variable.ttf", 34), fill=(220, 190, 140)); y += 60
    if SHAPES: d.line((x0, y, x1 - 40, y), fill=OCHRE + (160,), width=2)
    y += 24
    fx = x0
    for k, v in cfg["facts"]:
        d.text((fx, y), k.upper(), font=mont(17, 500), fill=OCHRE)
        d.text((fx, y + 26), v, font=corm(32, 600), fill=SAND)
        fx += 230
    y += 80
    d.text((x0, y), "TRADITIONALLY CHANTED FOR", font=mont(17, 500), fill=OCHRE); y += 34
    for b in cfg["benefits"]:
        if SHAPES: d.ellipse((x0 + 2, y + 13, x0 + 12, y + 23), fill=cfg["accent"])
        d.text((x0 + (28 if SHAPES else 0), y), b, font=corm(34, 500), fill=SAND); y += 44
    # watermark
    wm = Image.open(os.path.join(ROOT, "assets/brand/CalmDepths_Watermark_transparent.png")).convert("RGBA")
    s = 230 / wm.width; wm = wm.resize((230, int(wm.height * s)), Image.LANCZOS)
    a = np.asarray(wm).copy(); a[..., 3] = (a[..., 3] * 0.55).astype(np.uint8)
    bg.alpha_composite(Image.fromarray(a), (W - 230 - 46, H - wm.height - 40))
    return bg

CX, CY = 640, 505

def mandala(R=330, ss=2):
    S = 2 * R * ss + 8; c = S / 2
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def poly(n, r0, r1, half, col):
        for i in range(n):
            a = 2 * math.pi * i / n
            pts = [(c + r0 * ss * math.cos(a - half), c + r0 * ss * math.sin(a - half)),
                   (c + r1 * ss * math.cos(a), c + r1 * ss * math.sin(a)),
                   (c + r0 * ss * math.cos(a + half), c + r0 * ss * math.sin(a + half))]
            d.polygon(pts, fill=col)
    poly(24, 175, R, 0.055, GOLD + (150,))
    poly(24, 175, R * 0.80, 0.05, OCHRE + (130,))
    d.polygon([], fill=None) if False else None
    # rotate second set half a step
    im2 = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d2 = ImageDraw.Draw(im2)
    for i in range(24):
        a = 2 * math.pi * (i + 0.5) / 24
        for r0, r1, half, col in [(172, R * 0.72, 0.045, TERRA + (170,))]:
            pts = [(c + r0 * ss * math.cos(a - half), c + r0 * ss * math.sin(a - half)),
                   (c + r1 * ss * math.cos(a), c + r1 * ss * math.sin(a)),
                   (c + r0 * ss * math.cos(a + half), c + r0 * ss * math.sin(a + half))]
            d2.polygon(pts, fill=col)
    im.alpha_composite(im2)
    # lotus petals ring
    for i in range(16):
        a = 2 * math.pi * i / 16
        pts = []
        for k in range(41):
            u = k / 40 * math.pi
            rr = 160 + 70 * math.sin(u)
            ang = a + 0.17 * math.cos(u)
            pts.append((c + rr * ss * math.cos(ang), c + rr * ss * math.sin(ang)))
        d.polygon(pts, fill=(120, 55, 25, 150), outline=GOLD + (200,), width=2 * ss)
    for r, w, col in [(R * 0.98, 2, GOLD + (120,)), (250, 2, OCHRE + (140,)), (162, 3, GOLD + (220,))]:
        d.ellipse((c - r * ss, c - r * ss, c + r * ss, c + r * ss), outline=col, width=w * ss)
    for i in range(72):   # dotted ring
        a = 2 * math.pi * i / 72; r = 270
        x, y = c + r * ss * math.cos(a), c + r * ss * math.sin(a)
        d.ellipse((x - 3 * ss, y - 3 * ss, x + 3 * ss, y + 3 * ss), fill=SAND + (150,))
    return im.resize((S // ss, S // ss), Image.LANCZOS)

def glow_layer(R=470):
    S = 2 * R
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    r = np.sqrt((xx - R) ** 2 + (yy - R) ** 2) / R
    a = np.clip(1 - r, 0, 1) ** 2.2
    g = np.zeros((S, S, 4), np.float32)
    g[..., :3] = np.array(SAFFRON, np.float32)
    g[..., 3] = a * 255
    return g

def disc_and_beads(n, starts_len, fonts, ss=2):
    """Centre sun disc with counter + bead ring; n = completed count."""
    S = 1000; c = S // 2
    im = Image.new("RGBA", (S * ss, S * ss), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    C = c * ss
    # sun disc (radial gradient)
    R = 150
    for k in range(R * ss, 0, -2):
        t = k / (R * ss)
        col = tuple(int(SAFFRON[j] * (1 - t) * 0.0 + (GOLD[j] * (1 - t) + TERRA[j] * t)) for j in range(3))
        d.ellipse((C - k, C - k, C + k, C + k), fill=col + (255,))
    d.ellipse((C - R * ss, C - R * ss, C + R * ss, C + R * ss), outline=SAND + (230,), width=3 * ss)
    # beads: meru at top, 108 beads clockwise
    Rb = 405; total = 109
    for i in range(total):
        a = -math.pi / 2 + 2 * math.pi * i / total
        x, y = C + Rb * ss * math.cos(a), C + Rb * ss * math.sin(a)
        if i == 0:
            r = 15; fill = TERRA + (255,); out = GOLD + (255,)
        else:
            r = 9
            done = i <= n
            cur = i == n
            fill = (GOLD if done else (70, 38, 22)) + (255,)
            out = (SAND if cur else (OCHRE if done else (110, 62, 34))) + (255,)
            if cur:
                r = 12
        d.ellipse((x - r * ss, y - r * ss, x + r * ss, y + r * ss), fill=fill, outline=out, width=2 * ss)
        if i > 0 and i <= n:  # tiny highlight
            d.ellipse((x - 3 * ss - 2, y - 4 * ss, x - 0, y - 1 * ss), fill=(255, 240, 200, 160))
    im = im.resize((S, S), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    big, small = fonts
    txt = str(n)
    d.text((c, c - 14), txt, font=big, fill=BROWN, anchor="mm")
    d.text((c, c + 56), "of 108", font=small, fill=(70, 30, 12), anchor="mm")
    return im

def counter_text(n):
    """Typography-only counter: faint large Om behind a big count."""
    S = 1000; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    om = ImageFont.truetype(F("TiroDevanagariSanskrit-Regular.ttf"), 620)
    d.text((S / 2, S / 2 + 30), "ॐ", font=om, fill=GOLD + (26,), anchor="mm")
    num = font("CormorantGaramond-Variable.ttf", 300, 600)
    g = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(g).text((S / 2, S / 2 - 40), str(n), font=num, fill=SAFFRON + (150,), anchor="mm")
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(22)))
    d.text((S / 2, S / 2 - 40), str(n), font=num, fill=SAND, anchor="mm")
    lab = font("Montserrat-Variable.ttf", 28, 500)
    d.text((S / 2, S / 2 + 175), "O F   1 0 8", font=lab, fill=GOLD, anchor="mm")
    return im

def caption(cfg, phase):
    """Karaoke line under the mandala. phase: 0 idle, 1 'Om' lit, 2 rest lit."""
    im = Image.new("RGBA", (1200, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    dv = ImageFont.truetype(F("TiroDevanagariSanskrit-Regular.ttf"), 54)
    lt = ImageFont.truetype(F("CormorantGaramond-Italic-Variable.ttf"), 34)
    toks = cfg["words"]; gap = 34
    ws = [max(d.textlength(a, font=dv), d.textlength(b, font=lt)) for a, b in toks]
    x = (1200 - sum(ws) - gap * (len(ws) - 1)) / 2
    for i, ((a, b), w) in enumerate(zip(toks, ws)):
        lit = (phase == 1 and i == 0) or (phase == 2 and i > 0)
        col = GOLD if lit else (150, 112, 80)
        cx = x + w / 2
        if lit:
            g = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(g).text((cx, 48), a, font=dv, fill=SAFFRON + (200,), anchor="mm")
            im.alpha_composite(g.filter(ImageFilter.GaussianBlur(9)))
        d.text((cx, 48), a, font=dv, fill=col, anchor="mm")
        d.text((cx, 112), b, font=lt, fill=SAND if lit else (150, 112, 80), anchor="mm")
        x += w + gap
    return im

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default="sunday")
    ap.add_argument("--audio", required=True)
    ap.add_argument("--timing", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--still", type=float, nargs="*", help="only write PNG stills at these times")
    ap.add_argument("--crf", type=int, default=21)
    ap.add_argument("--no-shapes", action="store_true")
    ap.add_argument("--style", default="classic", choices=["classic", "modern"])
    a = ap.parse_args()
    cfg = DAYS[a.day]
    tm = json.load(open(a.timing))
    starts = tm["starts"]; dur = tm["duration"]
    global SHAPES
    SHAPES = not a.no_shapes
    bg = background(cfg)
    md = mandala()
    glow = glow_layer()
    fonts = (font("Montserrat-Variable.ttf", 92, 700), font("Montserrat-Variable.ttf", 24, 600))
    cache = {}; ccache = {}
    wo = tm.get("om_len", 2.5) - 0.12

    bg_rgb = np.asarray(bg.convert("RGB"), np.float32)
    ly, lx = np.mgrid[0:108, 0:192].astype(np.float32)
    blobs = [((1.00, 0.62, 0.38), 0.07, 0.11, 0.0, 70), ((0.95, 0.75, 0.45), 0.05, 0.08, 2.0, 60),
             ((0.85, 0.45, 0.30), 0.04, 0.06, 4.1, 80)]
    def light(t):
        m = np.zeros((108, 192, 3), np.float32)
        for col, fx, fy, ph, rad in blobs:
            bx = 96 + 70 * math.sin(fx * t + ph); by = 54 + 35 * math.sin(fy * t + ph * 1.7)
            w = np.exp(-((lx - bx) ** 2 + (ly - by) ** 2) / (2 * (rad / 2) ** 2))
            m += w[..., None] * np.array(col, np.float32) * 0.28
        # slow diagonal beam
        pos = 0.5 + 0.35 * math.sin(t * 0.045)
        band = np.exp(-(((lx / 192) * 0.8 + (ly / 108) * 0.6 - pos - 0.2) ** 2) / 0.006) * 0.12
        m += band[..., None] * np.array((1.0, 0.8, 0.55), np.float32)
        img = Image.fromarray(np.clip((0.82 + m) * 100, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
        return np.asarray(img, np.float32) / 100
    drng = np.random.default_rng(5); ND = 90
    dx0 = drng.uniform(0, W, ND); dy0 = drng.uniform(0, H, ND); dsp = drng.uniform(6, 22, ND)
    dph = drng.uniform(0, 6.28, ND); drd = drng.uniform(1.2, 3.4, ND)
    def dust(t):
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(L)
        for i in range(ND):
            y = (dy0[i] - t * dsp[i]) % (H + 40) - 20; x = dx0[i] + 18 * math.sin(t * 0.25 + dph[i])
            al = int(60 + 110 * (0.5 + 0.5 * math.sin(t * 0.9 + dph[i] * 3)))
            if 1070 < x < 1860 and 95 < y < 1000: continue
            r = drd[i]; dd.ellipse((x - r, y - r, x + r, y + r), fill=GOLD + (al,))
        return L

    def frame(t):
        n = sum(1 for s in starts if s <= t + 0.05)
        last = max([s for s in starts if s <= t + 0.05], default=-99)
        pulse = math.exp(-max(0.0, t - last) / 1.6) if last > -1 else 0.0
        if a.style == "modern":
            fr = Image.fromarray(np.clip(bg_rgb * light(t), 0, 255).astype(np.uint8)).convert("RGBA")
            fr.alpha_composite(dust(t))
        else:
            fr = bg.copy()
        g = glow.copy(); g[..., 3] *= 0.22 + 0.38 * pulse
        gi = Image.fromarray(g.astype(np.uint8), "RGBA")
        fr.alpha_composite(gi, (CX - gi.width // 2, CY - gi.height // 2))
        if SHAPES:
            rot = md.rotate(-t * 3.0, resample=Image.BICUBIC)       # 1 rev / 120 s
            fr.alpha_composite(rot, (CX - rot.width // 2, CY - rot.height // 2))
        if n not in cache:
            cache.clear(); cache[n] = disc_and_beads(n, len(starts), fonts) if SHAPES else counter_text(n)
        db = cache[n]
        fr.alpha_composite(db, (CX - db.width // 2, CY - db.height // 2))
        dt = t - last
        phase = 1 if 0 <= dt < wo else (2 if wo <= dt < wo + 2.3 else 0)
        if phase not in ccache: ccache[phase] = caption(cfg, phase)
        fr.alpha_composite(ccache[phase], (CX - 600, 925))
        out = np.asarray(fr.convert("RGB"), np.float32)
        fade = min(1.0, t / 2.0, max(0.0, (dur - t) / 3.0))
        if fade < 1: out *= fade
        return out.astype(np.uint8)

    if a.still:
        for t in a.still:
            Image.fromarray(frame(t)).save(f"{a.out}_t{int(t)}.png")
        return
    nf = int(dur * FPS)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", a.audio,
                          "-c:v", "libx264", "-preset", "medium", "-crf", str(a.crf), "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out],
                         stdin=subprocess.PIPE)
    for i in range(nf):
        p.stdin.write(frame(i / FPS).tobytes())
        if i % 1800 == 0: print(f"{i}/{nf}", flush=True)
    p.stdin.close(); p.wait()
    print("wrote", a.out)

if __name__ == "__main__":
    main()
