#!/usr/bin/env python3
"""Calm Depths mantra video - watercolour style (matches the Gemini reference).
No shapes: clean watercolour plate with a slow drift toward the sun, a sun glow
that breathes on every chant, white typography, ink counter and karaoke captions.

  python3 template/render_mantra_wc.py --bg work/.../clean_1080.png --audio a.wav \
      --timing a_timing.json --out exports/X.mp4 [--still 10 20]
"""
import argparse, json, math, os, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = lambda n: os.path.join(ROOT, "assets", "fonts", n)
W, H, FPS = 1920, 1080, 30
WHITE = (250, 244, 232); GOLD = (244, 200, 96); INK = (34, 46, 70); SUN = (255, 196, 120)

DAYS = {"sunday": dict(
    mantra="ॐ सूर्याय नमः", translit="Om Sūryāya Namaḥ", meaning="Salutations to the Sun",
    words=[("ॐ", "Om"), ("सूर्याय", "Sūryāya"), ("नमः", "Namaḥ")],
    day="SUNDAY · RAVIVAR", deity="Surya Dev · the Sun God",
    benefit="Traditionally chanted for vitality, confidence and clarity",
    sun=(1470, 236), glow=(255, 196, 120)),
  "monday": dict(
    mantra="ॐ श्रां श्रीं श्रौं सः चन्द्रमसे नमः", translit="Om Shrāṁ Shrīṁ Shrauṁ Saḥ Chandramase Namaḥ",
    meaning="Salutations to the Moon",
    words=[("ॐ", "Om"), ("श्रां", "Shrāṁ"), ("श्रीं", "Shrīṁ"), ("श्रौं", "Shrauṁ"), ("सः", "Saḥ"),
           ("चन्द्रमसे", "Chandramase"), ("नमः", "Namaḥ")],
    day="MONDAY · SOMVAR", deity="Chandra Dev · the Moon God",
    benefit="Traditionally chanted for a calm mind, emotional balance and intuition",
    sun=(1470, 236), glow=(205, 220, 255)),
  "tuesday": dict(
    mantra="ॐ हं हनुमते नमः", translit="Om Hum Hanumate Namaḥ", meaning="Salutations to Lord Hanuman",
    words=[("ॐ", "Om"), ("हं", "Hum"), ("हनुमते", "Hanumate"), ("नमः", "Namaḥ")],
    day="TUESDAY · MANGALVAR", deity="Hanuman Ji · Lord of strength and devotion",
    benefit="Traditionally chanted for strength, courage and protection",
    sun=(1470, 236), glow=(255, 170, 80)),
  "thursday": dict(
    mantra="ॐ बृं बृहस्पतये नमः", translit="Om Bṛṁ Bṛhaspataye Namaḥ", meaning="Salutations to Guru Brihaspati",
    words=[("ॐ", "Om"), ("बृं", "Bṛṁ"), ("बृहस्पतये", "Bṛhaspataye"), ("नमः", "Namaḥ")],
    day="THURSDAY · GURUVAR", deity="Guru Brihaspati · teacher of the gods",
    benefit="Traditionally chanted for wisdom, learning and good fortune",
    sun=(1470, 236), glow=(255, 210, 110)),
  "friday": dict(
    mantra="ॐ श्रीं महालक्ष्म्यै नमः", translit="Om Shrīṁ Mahālakṣmyai Namaḥ", meaning="Salutations to Goddess Mahalakshmi",
    words=[("ॐ", "Om"), ("श्रीं", "Shrīṁ"), ("महालक्ष्म्यै", "Mahālakṣmyai"), ("नमः", "Namaḥ")],
    day="FRIDAY · SHUKRAVAR", deity="Maa Lakshmi · goddess of abundance and grace",
    benefit="Traditionally chanted for abundance, prosperity and peace at home",
    sun=(1470, 236), glow=(255, 190, 170))}

def fit(name, size, text, maxw, wght=None):
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    while size > 20:
        f = font(name, size, wght)
        if d.textlength(text, font=f) <= maxw: return f
        size -= 2
    return font(name, size, wght)

def font(name, size, wght=None):
    f = ImageFont.truetype(F(name), size)
    if wght is not None:
        try: f.set_variation_by_axes([wght])
        except Exception: pass
    return f

def shadowed(layer_fn, blur=6, alpha=170):
    """Draw text via layer_fn(draw, fill_override) twice: soft dark shadow + text."""
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); layer_fn(ImageDraw.Draw(sh), (10, 14, 24, alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    tx = Image.new("RGBA", (W, H), (0, 0, 0, 0)); layer_fn(ImageDraw.Draw(tx), None)
    sh.alpha_composite(tx); return sh

def static_text(cfg):
    cx = 1470
    def draw(d, o):
        c = lambda col: o if o else col
        d.text((cx, 372), "S O U N D S   ·   M I N D F U L N E S S   ·   I N N E R   C A L M",
               font=font("Montserrat-Variable.ttf", 17, 600), fill=c(WHITE), anchor="mm")
        d.text((cx, 430), "Calm Depths", font=font("CormorantGaramond-Italic-Variable.ttf", 54), fill=c(WHITE), anchor="mm")
        d.text((cx, 540), cfg["mantra"], font=fit("TiroDevanagariSanskrit-Regular.ttf", 96, cfg["mantra"], 780), fill=c(WHITE), anchor="mm")
        d.text((cx, 640), cfg["translit"], font=fit("CormorantGaramond-Variable.ttf", 50, cfg["translit"], 800, 600), fill=c(GOLD), anchor="mm")
        d.text((cx, 690), "“" + cfg["meaning"] + "”", font=font("CormorantGaramond-Italic-Variable.ttf", 36), fill=c(WHITE), anchor="mm")
        d.text((cx, 790), cfg["day"], font=font("Montserrat-Variable.ttf", 24, 700), fill=c(GOLD), anchor="mm")
        d.text((cx, 832), cfg["deity"], font=font("CormorantGaramond-Variable.ttf", 36, 500), fill=c(WHITE), anchor="mm")
        d.text((cx, 878), cfg["benefit"], font=fit("CormorantGaramond-Italic-Variable.ttf", 30, cfg["benefit"], 820), fill=c(WHITE), anchor="mm")
        d.text((cx, 990), "C A L M   D E P T H S", font=font("CormorantGaramond-Variable.ttf", 30, 500), fill=c(GOLD), anchor="mm")
    return shadowed(draw, 7, 190)

def scrim():
    """Soft darkening behind the right text column (keeps it legible, not a visible shape)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a = np.clip((xx - 980) / 500, 0, 1) ** 1.4 * np.clip(1 - np.abs(yy - 640) / 560, 0, 1) ** 0.8 * 0.42
    return a[..., None]

def counter(n, fonts, total=108):
    big, small = fonts; im = Image.new("RGBA", (700, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((350, 170), str(n), font=big, fill=INK + (235,), anchor="mm")
    d.text((350, 330), "O F   " + " ".join(str(total)), font=small, fill=INK + (200,), anchor="mm")
    return im

def caption(cfg, phase):
    im = Image.new("RGBA", (1000, 200), (0, 0, 0, 0)); d0 = ImageDraw.Draw(im); toks = cfg["words"]
    k = 1.0
    while True:                                  # shrink long mantras to fit under the counter area
        dv = font("TiroDevanagariSanskrit-Regular.ttf", int(72 * k)); lt = font("CormorantGaramond-Italic-Variable.ttf", int(40 * k))
        gap = int(40 * k); ws = [max(d0.textlength(a, font=dv), d0.textlength(b, font=lt)) for a, b in toks]
        if sum(ws) + gap * (len(ws) - 1) <= 900 or k < 0.4: break
        k -= 0.05
    def draw(d, o, glow=False):
        x = 60
        for i, ((a, b), w) in enumerate(zip(toks, ws)):
            lit = (i == phase[1]) if isinstance(phase, tuple) else ((phase == 1 and i == 0) or (phase == 2 and i > 0))
            if glow and not lit: x += w + gap; continue
            col = o if o else ((255, 214, 130) if lit else (232, 226, 214, 150))
            d.text((x + w / 2, 70), a, font=dv, fill=col, anchor="mm")
            d.text((x + w / 2, 150), b, font=lt, fill=col if o else (WHITE if lit else (232, 226, 214, 140)), anchor="mm")
            x += w + gap
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); draw(ImageDraw.Draw(sh), (5, 8, 16, 200)); sh = sh.filter(ImageFilter.GaussianBlur(6))
    gl = Image.new("RGBA", im.size, (0, 0, 0, 0)); draw(ImageDraw.Draw(gl), (255, 170, 70, 170), glow=True); gl = gl.filter(ImageFilter.GaussianBlur(14))
    sh.alpha_composite(gl); draw(ImageDraw.Draw(sh), None); return sh

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default="sunday"); ap.add_argument("--bg", required=True)
    ap.add_argument("--audio", required=True); ap.add_argument("--timing", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--still", type=float, nargs="*")
    ap.add_argument("--crf", type=int, default=20)
    a = ap.parse_args(); cfg = DAYS[a.day]
    tm = json.load(open(a.timing)); starts = tm["starts"]; dur = tm["duration"]; wo = tm["om_len"] - 0.12; wt = tm.get("word_times", [])
    base = cv2.cvtColor(cv2.imread(a.bg), cv2.COLOR_BGR2RGB).astype(np.float32)
    base = base * (1 - scrim()) + 0 * scrim()
    txt = static_text(cfg); txt_a = np.asarray(txt, np.float32) / 255
    fonts = (font("Montserrat-Variable.ttf", 230, 300), font("Montserrat-Variable.ttf", 30, 600))
    sx, sy = cfg["sun"]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rng = np.random.default_rng(5); ND = 60
    dx0, dy0 = rng.uniform(0, W, ND), rng.uniform(0, H, ND); dsp, dph = rng.uniform(5, 16, ND), rng.uniform(0, 6.3, ND)
    cc, capc = {}, {}

    # cached layers: background+text recomputed every 2 s (zoom drift is sub-pixel), glow only near the sun/moon
    ta = txt_a[..., 3:]; T = txt_a[..., :3] * 255 * ta
    gx0, gx1, gy0, gy1 = max(0, sx - 480), min(W, sx + 480), max(0, sy - 480), min(H, sy + 480)
    gs = np.exp(-((xx[gy0:gy1, gx0:gx1] - sx) ** 2 + (yy[gy0:gy1, gx0:gx1] - sy) ** 2) / (2 * 150 ** 2))
    G = gs[..., None] * np.array(cfg.get("glow", SUN), np.float32) * (1 - ta[gy0:gy1, gx0:gx1])
    del xx, yy
    bgc = {}

    def frame(t):
        n = sum(1 for s in starts if s <= t + 0.03)
        last = max([s for s in starts if s <= t + 0.03], default=-99)
        pulse = math.exp(-max(0.0, t - last) / 1.4) if last > 0 else 0.0
        zt = round(t / 2) * 2
        if zt not in bgc:
            z = 1.0 + 0.06 * (zt / max(dur, 1))           # slow drift toward the sun
            M = np.float32([[z, 0, sx * (1 - z)], [0, z, sy * (1 - z)]])
            img = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            bgc.clear(); bgc[zt] = img * (1 - ta) + T
        img = bgc[zt].copy()
        img[gy0:gy1, gx0:gx1] += G * (0.10 + 0.22 * pulse)
        fr = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
        if n not in cc: cc.clear(); cc[n] = counter(n, fonts, tm.get("total", 108))
        fr.paste(cc[n], (330 - 350, 200), cc[n])
        dt = t - last
        if wt and len(wt) == len(cfg["words"]):
            k = max([i for i, w in enumerate(wt) if dt >= w - 0.05], default=-1)
            phase = ("w", k) if 0 <= k and dt < wt[-1] + 1.6 else 0
        else:
            phase = 1 if 0 <= dt < wo else (2 if wo <= dt < wo + 2.0 else 0)
        if phase not in capc: capc[phase] = caption(cfg, phase)
        fr.paste(capc[phase], (20, 820), capc[phase])
        dd = ImageDraw.Draw(fr)
        for i in range(ND):
            y = (dy0[i] - t * dsp[i]) % (H + 40) - 20; x = dx0[i] + 14 * math.sin(t * 0.22 + dph[i])
            al = int(40 + 70 * (0.5 + 0.5 * math.sin(t * 0.8 + dph[i] * 3)))
            dd.point([(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)], fill=(255, 236, 200))
        out = np.asarray(fr)
        fade = min(1.0, t / 1.5, max(0.0, (dur - t) / 2.5))
        return out if fade >= 1 else (out * fade).astype(np.uint8)

    if a.still:
        for t in a.still: Image.fromarray(frame(t)).save(f"{a.out}_t{int(t)}.png")
        return
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", a.audio, "-c:v", "libx264", "-preset", "medium",
                          "-crf", str(a.crf), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest",
                          "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    for i in range(int(dur * FPS)):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait(); print("wrote", a.out)

if __name__ == "__main__":
    main()
