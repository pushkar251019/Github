#!/usr/bin/env python3
"""Mantra-series thumbnail in the channel's ink-wash style (cream paper,
ink sun + red accents, bold Devanagari, yellow brush band).
Usage: python3 template/thumb_mantra.py --day sunday --out thumbnails/X.jpg
"""
import argparse, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = lambda n: os.path.join(ROOT, "assets", "fonts", n)
W, H = 1280, 720
INK = (34, 30, 24); RED = (200, 40, 30); CREAM = (250, 243, 230); YEL = (246, 196, 20)

DAYS = {"sunday": dict(deva="सूर्य मंत्र", latin="OM SURYAYA NAMAH", pill="SUNDAY  ·  108 CHANTS",
                       disc=(222, 70, 30), disc2=(245, 150, 40)),
        "monday": dict(deva="चन्द्र बीज मंत्र", latin="CHANDRA BEEJ MANTRA", pill="MONDAY  ·  30 MINUTES",
                       disc=(150, 170, 200), disc2=(238, 240, 245), accent=(40, 62, 120), rays=False),
        "tuesday": dict(deva="हनुमान मंत्र", latin="OM HUM HANUMATE NAMAH", pill="TUESDAY  ·  30 MINUTES",
                        disc=(196, 64, 22), disc2=(250, 160, 60), accent=(150, 42, 20)),
        "thursday": dict(deva="गुरु मंत्र", latin="OM BRIM BRIHASPATAYE NAMAH", pill="THURSDAY  ·  30 MINUTES",
                         disc=(206, 140, 20), disc2=(252, 214, 110), accent=(130, 84, 10)),
        "friday": dict(deva="लक्ष्मी मंत्र", latin="OM SHREEM MAHALAKSHMYAI NAMAH", pill="FRIDAY  ·  30 MINUTES",
                       disc=(196, 84, 104), disc2=(248, 196, 190), accent=(140, 40, 70)),
        "shiva1": dict(deva="शिव नक्षत्रमाला", latin="SHIVA STOTRAM · PART 1", pill="VERSES 1–5  ·  WITH MEANING",
                       disc=(44, 74, 112), disc2=(214, 222, 232), accent=(30, 52, 92), rays=False),
        "shiva2": dict(deva="शिव नक्षत्रमाला", latin="SHIVA STOTRAM · PART 2", pill="VERSES 6–10  ·  WITH MEANING",
                       disc=(44, 74, 112), disc2=(214, 222, 232), accent=(30, 52, 92), rays=False),
        "shiva3": dict(deva="शिव नक्षत्रमाला", latin="SHIVA STOTRAM · PART 3", pill="VERSES 11–15  ·  WITH MEANING",
                       disc=(44, 74, 112), disc2=(214, 222, 232), accent=(30, 52, 92), rays=False),
        "shiva4": dict(deva="शिव नक्षत्रमाला", latin="SHIVA STOTRAM · PART 4", pill="VERSES 16–20  ·  WITH MEANING",
                       disc=(44, 74, 112), disc2=(214, 222, 232), accent=(30, 52, 92), rays=False),
        "shiva5": dict(deva="शिव नक्षत्रमाला", latin="SHIVA STOTRAM · PART 5", pill="VERSES 21–25  ·  WITH MEANING",
                       disc=(44, 74, 112), disc2=(214, 222, 232), accent=(30, 52, 92), rays=False),
        "shiva6": dict(deva="शिव नक्षत्रमाला", latin="SHIVA STOTRAM · PART 6", pill="VERSES 26–28  ·  WITH MEANING",
                       disc=(44, 74, 112), disc2=(214, 222, 232), accent=(30, 52, 92), rays=False)}

def noise(shape, scale, seed, blur):
    rng = np.random.default_rng(seed)
    n = Image.fromarray((rng.random((shape[0] // scale + 1, shape[1] // scale + 1)) * 255).astype(np.uint8))
    n = n.resize((shape[1], shape[0]), Image.BICUBIC).filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(n, np.float32) / 255

def ink_layer(mask, color, alpha=1.0):
    a = (np.clip(mask, 0, 1) * 255 * alpha).astype(np.uint8)
    im = Image.new("RGBA", (W, H), color + (0,)); im.putalpha(Image.fromarray(a)); return im

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--day", default="sunday"); ap.add_argument("--out", required=True)
    a = ap.parse_args(); cfg = DAYS[a.day]
    rng = np.random.default_rng(11)
    paper = np.ones((H, W, 3), np.float32) * np.array(CREAM, np.float32)
    paper *= (1 + 0.04 * (noise((H, W), 40, 1, 25) - 0.5))[..., None]
    paper += rng.normal(0, 3, (H, W, 1))
    img = Image.fromarray(np.clip(paper, 0, 255).astype(np.uint8)).convert("RGBA")
    cx, cy = 300, 375
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    # smoke / ink wash
    sm = noise((H, W), 18, 2, 14) * noise((H, W), 60, 3, 30)
    fall = np.clip(1 - r / 430, 0, 1) ** 1.3
    img.alpha_composite(ink_layer(np.clip((sm - 0.18) * 2.4, 0, 1) * fall, (60, 55, 50), 0.55))
    # rays: ink strokes
    rays = Image.new("L", (W, H), 0); d = ImageDraw.Draw(rays)
    for i in range(36):
        ang = 2 * math.pi * i / 36 + rng.normal(0, 0.01)
        L = (300 if i % 2 == 0 else 225) * rng.uniform(0.9, 1.08); hw = 0.05 if i % 2 == 0 else 0.035
        r0 = 168
        pts = [(cx + r0 * math.cos(ang - hw), cy + r0 * math.sin(ang - hw)),
               (cx + L * math.cos(ang), cy + L * math.sin(ang)),
               (cx + r0 * math.cos(ang + hw), cy + r0 * math.sin(ang + hw))]
        d.polygon(pts, fill=int(255 * rng.uniform(0.55, 0.9)))
    if not cfg.get('rays', True): rays = Image.new('L', (W, H), 0)
    rm = np.asarray(rays.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    rm *= np.clip(noise((H, W), 6, 4, 2) * 1.6, 0, 1)            # dry-brush breakup
    img.alpha_composite(ink_layer(rm, INK, 0.9))
    # rough ink rings
    ring = Image.new("L", (W, H), 0); d = ImageDraw.Draw(ring)
    for rr, w in [(176, 9), (305, 3)]:
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=230, width=w)
    rg = np.asarray(ring.filter(ImageFilter.GaussianBlur(1.0)), np.float32) / 255
    rg *= np.clip(noise((H, W), 5, 5, 1.5) * 1.8, 0, 1)
    img.alpha_composite(ink_layer(rg, INK, 0.95))
    # sun disc (watercolour)
    t = np.clip(r / 160, 0, 1)
    disc = np.zeros((H, W, 4), np.float32)
    disc[..., :3] = np.array(cfg["disc2"], np.float32) * (1 - t[..., None]) + np.array(cfg["disc"], np.float32) * t[..., None]
    edge = 160 + 8 * (noise((H, W), 10, 6, 3) - 0.5) * 2
    disc[..., 3] = np.clip((edge - r) / 3, 0, 1) * (0.88 + 0.12 * noise((H, W), 8, 7, 4)) * 255
    img.alpha_composite(Image.fromarray(disc.astype(np.uint8), "RGBA"))
    # 108-bead mala in ink around the sun
    d = ImageDraw.Draw(img)
    for i in range(108):
        an = -math.pi / 2 + 2 * math.pi * i / 108; R = 330
        x, y = cx + R * math.cos(an), cy + R * math.sin(an)
        d.ellipse((x - 4.5, y - 4.5, x + 4.5, y + 4.5), fill=INK + (210,))
    x, y = cx, cy - 330; d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=cfg.get('accent', RED) + (255,))
    # red ribbon strokes
    rib = Image.new("L", (W, H), 0); d2 = ImageDraw.Draw(rib)
    for k, (y0, amp, ph) in enumerate([(600, 40, 0.0), (630, 30, 1.3)]):
        pts = []
        for s in np.linspace(0, 1, 80):
            x = -20 + s * 640; y = y0 + amp * math.sin(s * 6.0 + ph) - 120 * s
            pts.append((x, y))
        for j in range(len(pts) - 1):
            wdt = int(3 + 9 * math.sin(math.pi * j / len(pts)) * (1 - 0.4 * k))
            d2.line([pts[j], pts[j + 1]], fill=220, width=int(wdt*1.4))
    rb = np.asarray(rib.filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255 * np.clip(noise((H, W), 7, 8, 2) * 1.7, 0, 1)
    img.alpha_composite(ink_layer(rb, cfg.get('accent', RED), 0.85))
    # ---- text stack (right) ----
    d = ImageDraw.Draw(img); tx = 950
    mont = ImageFont.truetype(F("Montserrat-Variable.ttf"), 17)
    try: mont.set_variation_by_axes([700])
    except Exception: pass
    d.text((tx, 62), "S O U N D S  ·  M I N D F U L N E S S  ·  I N N E R  C A L M", font=mont, fill=INK, anchor="mm")
    corm = ImageFont.truetype(F("CormorantGaramond-Italic-Variable.ttf"), 78)
    d.text((tx, 128), "Calm Depths", font=corm, fill=INK, anchor="mm")
    cw = d.textlength("Calm Depths", font=corm)
    d.line((tx - cw / 2 - 150, 150, tx - cw / 2 - 30, 150), fill=INK, width=2)
    d.line((tx + cw / 2 + 30, 150, tx + cw / 2 + 150, 150), fill=INK, width=2)
    deva = ImageFont.truetype(F("Mukta-ExtraBold.ttf"), 118)
    d.text((tx, 285), cfg["deva"], font=deva, fill=INK, anchor="mm")
    # yellow brush band
    ls = 54
    while ImageDraw.Draw(img).textlength(cfg["latin"], font=ImageFont.truetype(F("Mukta-ExtraBold.ttf"), ls)) > 470: ls -= 2
    lat = ImageFont.truetype(F("Mukta-ExtraBold.ttf"), ls)
    lw = d.textlength(cfg["latin"], font=lat)
    band = Image.new("L", (W, H), 0); db = ImageDraw.Draw(band)
    x0, x1, y0, y1 = tx - lw / 2 - 50, tx + lw / 2 + 50, 372, 452
    db.polygon([(x0 + 12, y0), (x1 - 4, y0 + 4), (x1 + 6, (y0 + y1) / 2), (x1 - 8, y1), (x0 - 6, y1 - 3), (x0 + 4, (y0 + y1) / 2)], fill=255)
    bm = np.asarray(band.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    bm *= np.clip(0.75 + noise((H, W), 4, 9, 1.2) * 0.6, 0, 1)
    img.alpha_composite(ink_layer(bm, YEL, 1.0))
    d = ImageDraw.Draw(img)
    d.text((tx, 414), cfg["latin"], font=lat, fill=INK, anchor="mm")
    # pill
    pf = ImageFont.truetype(F("Montserrat-Variable.ttf"), 30)
    try: pf.set_variation_by_axes([700])
    except Exception: pass
    pw = d.textlength(cfg["pill"], font=pf)
    d.rounded_rectangle((tx - pw / 2 - 34, 492, tx + pw / 2 + 34, 552), 30, outline=INK, width=3, fill=(255, 250, 240, 255))
    d.text((tx, 522), cfg["pill"], font=pf, fill=INK, anchor="mm")
    # divider with small sun
    d.line((tx - 240, 600, tx - 40, 600), fill=INK, width=2); d.line((tx + 40, 600, tx + 240, 600), fill=INK, width=2)
    d.ellipse((tx - 16, 584, tx + 16, 616), fill=cfg.get('accent', RED))
    for i in (range(12) if cfg.get('rays', True) else []):
        an = 2 * math.pi * i / 12
        d.line((tx + 21 * math.cos(an), 600 + 21 * math.sin(an), tx + 29 * math.cos(an), 600 + 29 * math.sin(an)), fill=INK, width=3)
    img.convert("RGB").save(a.out, quality=92)
    print("wrote", a.out)

if __name__ == "__main__":
    main()
