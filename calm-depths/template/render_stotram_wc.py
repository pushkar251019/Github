#!/usr/bin/env python3
"""Calm Depths stotram video (watercolour style, same look as the daily mantra videos).
Left: verse number and the verse's lines, the line being sung lit in gold.
Right: stotram title, part label and the English meaning of the current verse.

  python3 template/render_stotram_wc.py --text template/stotram_shiva_nakshatramala.json \
      --bg assets/mantra_bg/shiva_watercolour_crescent_1080.png --audio a.wav --timing t.json \
      --part "Part 1 of 6 · Verses 1–5" --out exports/X.mp4 [--still 30 60]
timing JSON: {"duration": s, "lines": [{"t": onset_s, "verse": n, "line": i}, ...]}
"""
import argparse, json, math, subprocess, textwrap
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
from render_mantra_wc import W, H, FPS, WHITE, GOLD, INK, font, fit, shadowed, scrim, counter

def static_text(st, part):
    cx = 1470
    def draw(d, o):
        c = lambda col: o if o else col
        d.text((cx, 372), "S O U N D S   ·   M I N D F U L N E S S   ·   I N N E R   C A L M",
               font=font("Montserrat-Variable.ttf", 17, 600), fill=c(WHITE), anchor="mm")
        d.text((cx, 430), "Calm Depths", font=font("CormorantGaramond-Italic-Variable.ttf", 54), fill=c(WHITE), anchor="mm")
        d.text((cx, 520), st["title_deva"], font=fit("TiroDevanagariSanskrit-Regular.ttf", 76, st["title_deva"], 800), fill=c(WHITE), anchor="mm")
        d.text((cx, 592), st["title"], font=fit("CormorantGaramond-Variable.ttf", 44, st["title"], 800, 600), fill=c(GOLD), anchor="mm")
        d.text((cx, 640), f"by {st['author']}  ·  {part}", font=fit("CormorantGaramond-Italic-Variable.ttf", 30, f"by {st['author']}  ·  {part}", 800), fill=c(WHITE), anchor="mm")
        d.text((cx, 1000), "C A L M   D E P T H S", font=font("CormorantGaramond-Variable.ttf", 30, 500), fill=c(GOLD), anchor="mm")
    return shadowed(draw, 7, 190)

def meaning_img(v):
    im = Image.new("RGBA", (900, 300), (0, 0, 0, 0))
    def draw(d, o):
        c = lambda col: o if o else col
        d.text((450, 18), f"V E R S E   {v['n']}   ·   M E A N I N G", font=font("Montserrat-Variable.ttf", 19, 700), fill=c(GOLD), anchor="mm")
        f = font("CormorantGaramond-Italic-Variable.ttf", 33)
        for i, ln in enumerate(textwrap.wrap(v["meaning"], 50)):
            d.text((450, 66 + i * 42), ln, font=f, fill=c(WHITE), anchor="mm")
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); draw(ImageDraw.Draw(sh), (5, 8, 16, 210)); sh = sh.filter(ImageFilter.GaussianBlur(6))
    draw(ImageDraw.Draw(sh), None); return sh

def verse_img(v, lit):
    im = Image.new("RGBA", (980, 400), (0, 0, 0, 0)); L = v["lines"]
    f = min((fit("TiroDevanagariSanskrit-Regular.ttf", 50, l, 900) for l in L), key=lambda x: x.size)
    def draw(d, o, glow=False):
        for i, l in enumerate(L):
            on = i == lit
            if glow and not on: continue
            col = o if o else ((255, 214, 130) if on else (232, 226, 214, 150))
            d.text((490, 50 + i * 92), l, font=f, fill=col, anchor="mm")
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); draw(ImageDraw.Draw(sh), (5, 8, 16, 200)); sh = sh.filter(ImageFilter.GaussianBlur(6))
    gl = Image.new("RGBA", im.size, (0, 0, 0, 0)); draw(ImageDraw.Draw(gl), (255, 170, 70, 150), glow=True); gl = gl.filter(ImageFilter.GaussianBlur(14))
    sh.alpha_composite(gl); draw(ImageDraw.Draw(sh), None); return sh

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", required=True); ap.add_argument("--bg", required=True)
    ap.add_argument("--audio", required=True); ap.add_argument("--timing", required=True)
    ap.add_argument("--part", default=""); ap.add_argument("--out", required=True)
    ap.add_argument("--still", type=float, nargs="*"); ap.add_argument("--crf", type=int, default=20)
    ap.add_argument("--moon", default="1470,236"); ap.add_argument("--glow", default="190,210,235")
    a = ap.parse_args()
    st = json.load(open(a.text, encoding="utf-8")); V = {v["n"]: v for v in st["verses"]}
    tm = json.load(open(a.timing)); lines = tm["lines"]; dur = tm["duration"]; total = len(st["verses"])
    sx, sy = map(int, a.moon.split(",")); glow = np.array(list(map(float, a.glow.split(","))), np.float32)
    base = cv2.cvtColor(cv2.imread(a.bg), cv2.COLOR_BGR2RGB).astype(np.float32) * (1 - scrim())
    txt = np.asarray(static_text(st, a.part), np.float32) / 255; ta = txt[..., 3:]; T = txt[..., :3] * 255 * ta
    gx0, gx1, gy0, gy1 = max(0, sx - 480), min(W, sx + 480), max(0, sy - 480), min(H, sy + 480)
    yy, xx = np.mgrid[gy0:gy1, gx0:gx1].astype(np.float32)
    G = np.exp(-((xx - sx) ** 2 + (yy - sy) ** 2) / (2 * 150 ** 2))[..., None] * glow * (1 - ta[gy0:gy1, gx0:gx1])
    cfonts = (font("Montserrat-Variable.ttf", 200, 300), font("Montserrat-Variable.ttf", 28, 600))
    rng = np.random.default_rng(5); ND = 60
    dx0, dy0 = rng.uniform(0, W, ND), rng.uniform(0, H, ND); dsp, dph = rng.uniform(5, 16, ND), rng.uniform(0, 6.3, ND)
    bgc, cc, vc, mc = {}, {}, {}, {}

    def frame(t):
        cur = [l for l in lines if l["t"] <= t + 0.03]
        if cur: vn, li, last = cur[-1]["verse"], cur[-1]["line"], cur[-1]["t"]
        else: vn, li, last = lines[0]["verse"], -1, -99
        if cur and t > last + 9.0 and cur[-1] is lines[-1]: li = -1          # after the final line
        pulse = math.exp(-max(0.0, t - last) / 1.6) if last > 0 else 0.0
        zt = round(t / 2) * 2
        if zt not in bgc:
            z = 1.0 + 0.05 * (zt / max(dur, 1))
            M = np.float32([[z, 0, sx * (1 - z)], [0, z, sy * (1 - z)]])
            bgc.clear(); bgc[zt] = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) * (1 - ta) + T
        img = bgc[zt].copy(); img[gy0:gy1, gx0:gx1] += G * (0.08 + 0.18 * pulse)
        fr = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
        if vn not in cc: cc[vn] = counter(vn, cfonts, total)
        fr.paste(cc[vn], (330 - 350, 60), cc[vn])
        if (vn, li) not in vc: vc[(vn, li)] = verse_img(V[vn], li)
        fr.paste(vc[(vn, li)], (30, 560), vc[(vn, li)])
        if vn not in mc: mc[vn] = meaning_img(V[vn])
        fr.paste(mc[vn], (1470 - 450, 690), mc[vn])
        dd = ImageDraw.Draw(fr)
        for i in range(ND):
            y = (dy0[i] - t * dsp[i]) % (H + 40) - 20; x = dx0[i] + 14 * math.sin(t * 0.22 + dph[i])
            dd.point([(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)], fill=(235, 240, 250))
        out = np.asarray(fr)
        fade = min(1.0, t / 1.5, max(0.0, (dur - t) / 3.0))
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
