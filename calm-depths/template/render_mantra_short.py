#!/usr/bin/env python3
"""Calm Depths mantra SHORT (1080x1920, 30 fps, < 60 s) cut from a long mantra video's audio + timing.
Same watercolour look as render_mantra_wc.py: hook at the top, mantra + meaning, a chant counter
(1..N within the Short) and karaoke words, all kept out of the Shorts UI zones (bottom ~22%, right edge).

  python3 template/render_mantra_short.py --day thursday --bg assets/mantra_bg/X.png \
      --audio work/x_30.wav --timing work/x_30_timing.json --first 20 --chants 8 \
      --hook "Chant this every Thursday" --sub "for wisdom & good fortune" --out exports/X_Short1.mp4
"""
import argparse, json, math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_mantra_wc import DAYS, font, fit, WHITE, GOLD
import render_mantra_wc as R

W, H, FPS = 1080, 1920, 30

def layer(fn, blur=6, alpha=180):
    R.W, R.H = W, H                                   # reuse the shadowed-text helper at Shorts size
    return R.shadowed(fn, blur, alpha)

def main():
    ap = argparse.ArgumentParser()
    for k in ("day", "bg", "audio", "timing", "out", "hook", "sub"): ap.add_argument("--" + k, required=k not in ("sub",))
    ap.add_argument("--first", type=int, default=20, help="index of the first chant used")
    ap.add_argument("--chants", type=int, default=8)
    ap.add_argument("--still", type=float, nargs="*")
    a = ap.parse_args(); cfg = DAYS[a.day]
    tm = json.load(open(a.timing)); S = tm["starts"]
    P = float(np.median(np.diff(S)))
    t0 = S[a.first] - 0.25
    starts = [s - t0 for s in S[a.first:a.first + a.chants]]
    dur = starts[-1] + P + 0.9
    wo = tm.get("om_len", 0.87) - 0.12

    # background: a 9:16 column of the watercolour plate around the sun, scaled up
    src = cv2.cvtColor(cv2.imread(a.bg), cv2.COLOR_BGR2RGB)
    sh, sw = src.shape[:2]; cw = int(sh * W / H); sx0 = min(sw - cw, max(0, cfg["sun"][0] - int(cw * 0.62)))
    base = cv2.resize(src[:, sx0:sx0 + cw], (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    dy = 150                                          # drop the sun below the hook text
    base = cv2.warpAffine(base, np.float32([[1, 0, 0], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)
    sun = ((cfg["sun"][0] - sx0) * W / cw, cfg["sun"][1] * H / sh + dy)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    band = np.clip(1 - np.abs(yy - 1060) / 620, 0, 1) ** 0.9 * 0.50 + np.clip(1 - yy / 380, 0, 1) * 0.35
    base *= (1 - band[..., None])
    gs = np.exp(-((xx - sun[0]) ** 2 + (yy - sun[1]) ** 2) / (2 * 170 ** 2))[..., None] * np.array(cfg.get("glow", (255, 196, 120)), np.float32)
    del xx, yy

    def static(d, o):
        c = lambda col: o if o else col
        d.text((W / 2, 200), a.hook, font=fit("Montserrat-Variable.ttf", 64, a.hook, 960, 800), fill=c(WHITE), anchor="mm")
        if a.sub: d.text((W / 2, 282), a.sub, font=fit("CormorantGaramond-Italic-Variable.ttf", 52, a.sub, 940), fill=c(GOLD), anchor="mm")
        d.text((W / 2, 760), cfg["mantra"], font=fit("TiroDevanagariSanskrit-Regular.ttf", 120, cfg["mantra"], 960), fill=c(WHITE), anchor="mm")
        d.text((W / 2, 880), cfg["translit"], font=fit("CormorantGaramond-Variable.ttf", 60, cfg["translit"], 960, 600), fill=c(GOLD), anchor="mm")
        d.text((W / 2, 945), "“" + cfg["meaning"] + "”", font=fit("CormorantGaramond-Italic-Variable.ttf", 44, cfg["meaning"], 940), fill=c(WHITE), anchor="mm")
        d.text((W / 2, 1440), "C A L M   D E P T H S", font=font("CormorantGaramond-Variable.ttf", 34, 500), fill=c(GOLD), anchor="mm")
    txt = np.asarray(layer(static, 7, 200), np.float32) / 255; ta = txt[..., 3:]
    plate = base * (1 - ta) + txt[..., :3] * 255 * ta

    big = font("Montserrat-Variable.ttf", 170, 300); small = font("Montserrat-Variable.ttf", 26, 600)
    def counter(n):
        def f(d, o):
            d.text((W / 2, 1110), str(n), font=big, fill=o if o else WHITE, anchor="mm")
            d.text((W / 2, 1215), "O F   " + "  ".join(str(len(starts))), font=small, fill=o if o else GOLD, anchor="mm")
        return layer(f, 6, 150)
    toks = cfg["words"]
    d0 = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    k = 1.0
    while True:
        dv = font("TiroDevanagariSanskrit-Regular.ttf", int(64 * k)); lt = font("CormorantGaramond-Italic-Variable.ttf", int(36 * k))
        gap = int(34 * k); ws = [max(d0.textlength(x, font=dv), d0.textlength(y, font=lt)) for x, y in toks]
        if sum(ws) + gap * (len(ws) - 1) <= 960 or k < 0.4: break
        k -= 0.05
    def words(phase):
        def f(d, o):
            x = (W - sum(ws) - gap * (len(ws) - 1)) / 2
            for i, ((dw, lw), w) in enumerate(zip(toks, ws)):
                lit = (phase == 1 and i == 0) or (phase == 2 and i > 0)
                col = o if o else ((255, 214, 130) if lit else (240, 232, 218))
                d.text((x + w / 2, 1310), dw, font=dv, fill=col, anchor="mm")
                d.text((x + w / 2, 1380), lw, font=lt, fill=col, anchor="mm")
                x += w + gap
        return layer(f, 5, 160)
    cc, wc = {}, {}
    rng = np.random.default_rng(7); ND = 40
    px, py, pv, pp = rng.uniform(0, W, ND), rng.uniform(0, H, ND), rng.uniform(6, 18, ND), rng.uniform(0, 6.3, ND)

    def frame(t):
        n = sum(1 for s in starts if s <= t + 0.03); last = max([s for s in starts if s <= t + 0.03], default=-99)
        pulse = math.exp(-max(0.0, t - last) / 1.4) if last > -50 else 0.0
        img = plate + gs * (0.10 + 0.24 * pulse) * (1 - ta)
        fr = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
        n = max(1, n)
        if n not in cc: cc.clear(); cc[n] = counter(n)
        fr.alpha_composite(cc[n])
        dt = t - last; ph = 1 if 0 <= dt < wo else (2 if wo <= dt < wo + 2.2 else 0)
        if ph not in wc: wc[ph] = words(ph)
        fr.alpha_composite(wc[ph])
        d = ImageDraw.Draw(fr)
        for i in range(ND):
            y = (py[i] - t * pv[i]) % (H + 40) - 20; x = px[i] + 14 * math.sin(t * 0.22 + pp[i])
            d.ellipse([x, y, x + 2.5, y + 2.5], fill=(255, 236, 200, 150))
        out = np.asarray(fr.convert("RGB"))
        fade = min(1.0, t / 0.3, max(0.0, (dur - t) / 0.8))
        return out if fade >= 1 else (out * fade).astype(np.uint8)

    if a.still:
        for t in a.still: Image.fromarray(frame(t)).save(f"{a.out}_t{int(t)}.png")
        return
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", a.audio,
                          "-af", f"afade=t=in:d=0.25,afade=t=out:st={dur - 1.2:.2f}:d=1.2",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    for i in range(int(dur * FPS)): p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait(); print(f"wrote {a.out}: {dur:.1f}s, {len(starts)} chants")

if __name__ == "__main__":
    main()
