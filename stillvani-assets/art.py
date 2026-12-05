import numpy as np
from PIL import Image, ImageFilter
import sys, os

W, H = 1200, 1680
OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def hexc(h): h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], np.float32) / 255

def vgrad(stops):
    """stops: list of (pos0..1, hex)"""
    t = yy / (H - 1)
    img = np.zeros((H, W, 3), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (t >= p0) & (t <= p1)
        k = ((t - p0) / max(p1 - p0, 1e-6))[..., None]
        k = k * k * (3 - 2 * k)
        img = np.where(m[..., None], hexc(c0) * (1 - k) + hexc(c1) * k, img)
    return img

def blur(a, r):
    out = []
    for c in range(a.shape[2]):
        ch = Image.fromarray(np.clip(a[..., c] * 255 / max(a[..., c].max(), 1e-6), 0, 255).astype(np.uint8))
        out.append(np.asarray(ch.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255 * max(a[..., c].max(), 1e-6))
    return np.stack(out, -1)

def blur1(m, r):
    mx = max(m.max(), 1e-6)
    im = Image.fromarray(np.clip(m / mx * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im, np.float32) / 255 * mx

def glow(cx, cy, r, col, power=1.0, falloff=2.0):
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    return (np.exp(-d ** falloff) * power)[..., None] * hexc(col)

def disc(cx, cy, r, soft=2.0):
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    return np.clip((r - d) / soft + 0.5, 0, 1)

def ring(cx, cy, r, w=1.6):
    d = np.abs(np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) - r)
    return np.clip(1 - d / w, 0, 1)

def ridge(base, amp, octaves=4, seed=0, rough=0.38):
    r = np.random.default_rng(seed)
    x = np.arange(W, dtype=np.float32)
    y = np.zeros(W, np.float32)
    a, f = amp, 1.0 / 600
    for _ in range(octaves):
        ph = r.uniform(0, 6.28)
        y += a * np.sin(x * f * 6.28 + ph) * (0.6 + 0.4 * np.sin(x * f * 2.1 + ph * 3))
        a *= rough; f *= 2.1
    return base + y

def layer(img, top_y, col, alpha=1.0, soft=1.5):
    m = np.clip((yy - top_y[None, :]) / soft + 0.5, 0, 1) * alpha
    return img * (1 - m[..., None]) + hexc(col) * m[..., None]

def mist(img, y0, thick, col, strength, seed):
    r = np.random.default_rng(seed)
    n = r.random((H // 24 + 2, W // 24 + 2)).astype(np.float32)
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    n = blur1(n, 30)
    band = np.exp(-((yy - y0) / thick) ** 2)
    m = band * (0.5 + n) * strength
    return img + m[..., None] * hexc(col)

def reflect(img, horizon, ripple=3.0, darken=0.55, seed=1):
    """mirror everything above horizon into below with ripples"""
    out = img.copy()
    r = np.random.default_rng(seed)
    h = int(horizon)
    for y in range(h, H):
        dy = y - h
        src = h - 1 - dy
        if src < 0: src = 0
        amp = ripple * (1 + dy / 120)
        shift = (np.sin(xx[0] / (14 + dy * 0.05) + dy * 0.9) * amp * 0.6 +
                 np.sin(xx[0] / 37 + dy * 0.37) * amp * 0.4).astype(int)
        idx = np.clip(np.arange(W) + shift, 0, W - 1)
        sy = int(np.clip(src + np.sin(dy * 0.8) * min(dy * 0.04, 6), 0, h - 1))
        fade = darken * (1 - 0.35 * dy / (H - h))
        out[y] = img[sy, idx] * fade
    return out

def grain_vignette(img, g=0.025, v=0.55):
    n = rng.normal(0, g, (H, W, 1)).astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.75)) ** 2)
    vig = 1 - v * np.clip(d, 0, 1) ** 2
    img = img * vig[..., None] + n
    # bottom darkening for caption legibility
    b = np.clip((yy - H * 0.72) / (H * 0.28), 0, 1) ** 1.5
    img = img * (1 - 0.6 * b[..., None])
    return img

def tone(img):
    img = np.clip(img, 0, None)
    img = 1 - np.exp(-img * 1.15)  # filmic shoulder
    return np.clip(img / (1 - np.exp(-1.15)), 0, 1)

def save(img, name):
    a = (np.clip(img, 0, 1) ** (1 / 1.0) * 255).astype(np.uint8)
    im = Image.fromarray(a)
    im.save(f'{OUT}/{name}.webp', quality=86, method=6)
    im.resize((W // 2, H // 2), Image.LANCZOS).save(f'{OUT}/{name}-600.webp', quality=82, method=6)
    im.save(f'{OUT}/{name}.jpg', quality=90)

def stars(n, ymax, seed, col='#f3e6c8'):
    r = np.random.default_rng(seed)
    s = np.zeros((H, W), np.float32)
    xs = r.integers(0, W, n); ys = (r.random(n) ** 1.6 * ymax).astype(int)
    s[ys, xs] = r.random(n) ** 3 * 2.2
    s = blur1(s, 0.8) * 3 + s * 0.5
    return s[..., None] * hexc(col)

# ---------- 1. Breathe in stillness (warm amber, breath rings) ----------
def art1():
    img = vgrad([(0, '#0f0905'), (0.35, '#2e1b0c'), (0.55, '#6e4219'), (0.6, '#3a2310'), (1, '#0c0704')])
    hz = H * 0.6
    sx, sy = W / 2, hz - 230
    img += glow(sx, sy, 520, '#c27a2c', 0.35, 1.2)
    img += glow(sx, sy, 210, '#f0b45e', 0.9, 1.6)
    sun = disc(sx, sy, 150, 3)[..., None] * (hexc('#ffd892') * (0.95 - 0.25 * np.clip((yy - (sy - 150)) / 300, 0, 1))[..., None])
    img = img * (1 - disc(sx, sy, 150, 3)[..., None]) + sun
    rings = np.zeros((H, W), np.float32)
    for i, rr in enumerate([230, 300, 385, 485, 600, 735]):
        rings += ring(sx, sy, rr, 1.3) * (0.55 - i * 0.07)
    rings *= (yy < hz)
    img += blur1(rings, 1.2)[..., None] * hexc('#f2c27a') * 0.9
    img = layer(img, ridge(hz - 70, 40, seed=3), '#3a2311', 1.0)
    img = mist(img, hz - 90, 60, '#c98a45', 0.35, 4)
    img = layer(img, ridge(hz - 28, 22, seed=5), '#24160b', 1.0)
    img = mist(img, hz - 15, 30, '#e0a35a', 0.35, 6)
    img = np.where((yy < hz)[..., None], img, 0)
    img = reflect(img, hz, ripple=2.2, darken=0.62, seed=2)
    img += glow(sx, hz + 160, 260, '#f0b45e', 0.18, 1.4) * (yy > hz)[..., None]
    img = grain_vignette(img)
    save(tone(img), 'reflection-1-breathe')

# ---------- 2. The depth you seek (indigo, moon, light shaft into depth) ----------
def art2():
    img = vgrad([(0, '#05070f'), (0.45, '#12203a'), (0.52, '#2b3a5c'), (0.53, '#0e1830'), (1, '#03050b')])
    hz = H * 0.52
    img += stars(1400, hz - 60, 9) * (yy < hz - 20)[..., None]
    mx, my = W * 0.5, H * 0.2
    img += glow(mx, my, 380, '#4d5f8f', 0.45, 1.3)
    img += glow(mx, my, 130, '#e9d6a8', 0.6, 1.8)
    moon = np.clip(disc(mx, my, 92, 2) - disc(mx + 38, my - 22, 86, 2), 0, 1)
    img = img * (1 - moon[..., None]) + moon[..., None] * hexc('#fbe9bf')
    img = layer(img, ridge(hz - 50, 30, seed=11, rough=0.5), '#0a1224', 1.0)
    img = mist(img, hz - 15, 25, '#6a7aa8', 0.22, 12)
    img = np.where((yy < hz)[..., None], img, 0)
    img = reflect(img, hz, ripple=1.6, darken=0.5, seed=3)
    # light shaft descending into the depths
    sh = np.exp(-((xx - mx) / (40 + (yy - hz) * 0.18)) ** 2) * np.clip((yy - hz) / 40, 0, 1) * np.exp(-(yy - hz) / 700)
    img += blur1(sh * (yy > hz), 6)[..., None] * hexc('#d9b77a') * 0.5
    # rising particles
    r = np.random.default_rng(21); p = np.zeros((H, W), np.float32)
    n = 260; px = (mx + r.normal(0, 120, n)).astype(int).clip(0, W - 1); py = r.integers(int(hz + 40), H - 40, n)
    p[py, px] = r.random(n) ** 2 * 3
    img += (blur1(p, 1.5) * 2.5)[..., None] * hexc('#f0d39a')
    img = grain_vignette(img, v=0.5)
    save(tone(img), 'reflection-2-depth')

# ---------- 3. Sound first (golden waveform over dark water) ----------
def art3():
    img = vgrad([(0, '#120b07'), (0.45, '#2e1b0e'), (0.5, '#4d2e14'), (0.51, '#21140a'), (1, '#0b0705')])
    hz = H * 0.5
    img += glow(W / 2, hz, 480, '#9a5a20', 0.5, 1.4)
    wave = np.zeros((H, W), np.float32)
    x = xx[0]
    env = np.exp(-((x - W / 2) / 230) ** 2)
    for k, (f, a, ph, w, s) in enumerate([(0.045, 300, 0, 2.2, 1.0), (0.06, 210, 1.3, 1.6, 0.7),
                                          (0.032, 250, 2.1, 1.4, 0.55), (0.075, 150, 0.6, 1.2, 0.45),
                                          (0.025, 120, 2.8, 1.0, 0.35)]):
        yv = hz - 6 - np.abs(np.sin(x * f + ph)) * a * env * (0.55 + 0.45 * np.cos(x * 0.011 + k))
        d = np.abs(yy - yv[None, :])
        wave += np.clip(1 - d / w, 0, 1) * s * (yy < hz)
    core = blur1(wave, 1.0)
    img += core[..., None] * hexc('#ffd38a') * 1.4
    img += blur1(wave, 10)[..., None] * hexc('#e08a35') * 1.6
    img += blur1(wave, 40)[..., None] * hexc('#b0601f') * 1.6
    img = np.where((yy < hz)[..., None], img, 0)
    img = reflect(img, hz, ripple=2.6, darken=0.55, seed=5)
    rings = sum(ring(W / 2, (yy[..., 0] if False else hz + 260), rr, 1.2) for rr in []) if False else 0
    # elliptical ripples on water
    rp = np.zeros((H, W), np.float32)
    for i, rr in enumerate([120, 220, 340, 480, 640]):
        d = np.abs(np.sqrt(((xx - W / 2) / 1.0) ** 2 + ((yy - (hz + 330)) * 3.2) ** 2) - rr)
        rp += np.clip(1 - d / 2.0, 0, 1) * (0.5 - i * 0.08)
    img += blur1(rp * (yy > hz), 1.5)[..., None] * hexc('#e7a65a') * 0.8
    img = grain_vignette(img)
    save(tone(img), 'reflection-3-sound')

# ---------- 4. One quiet minute (green dawn, misty hills) ----------
def art4():
    img = vgrad([(0, '#08120f'), (0.3, '#163028'), (0.5, '#5a6b4a'), (0.56, '#c9a46a'), (0.6, '#2a3a2e'), (1, '#050a08')])
    hz = H * 0.6
    sx, sy = W * 0.5, hz - 70
    img += glow(sx, sy, 520, '#a88a50', 0.45, 1.3)
    img += glow(sx, sy, 120, '#ffe2a6', 0.9, 1.7)
    img = img * (1 - disc(sx, sy, 62, 3)[..., None]) + disc(sx, sy, 62, 3)[..., None] * hexc('#fff0c8')
    # god rays
    ang = np.arctan2(yy - sy, xx - sx)
    rays = (0.5 + 0.5 * np.sin(ang * 17)) ** 3 * np.exp(-np.sqrt((xx - sx) ** 2 + (yy - sy) ** 2) / 520) * (yy < sy + 20)
    img += blur1(rays, 14)[..., None] * hexc('#f3d8a0') * 0.09
    cols = ['#2f4a3c', '#22382d', '#172a21', '#0e1d16', '#08130e']
    for i, c in enumerate(cols):
        base = hz - 170 + i * 36
        img = layer(img, ridge(base, 48 - i * 5, seed=30 + i), c, 1.0)
        img = mist(img, base + 30, 34, '#9fb59a', 0.22 - i * 0.03, 40 + i)
    img = np.where((yy < hz)[..., None], img, 0)
    img = reflect(img, hz, ripple=1.8, darken=0.55, seed=7)
    img += glow(sx, hz + 120, 200, '#f0cf8a', 0.15, 1.4) * (yy > hz)[..., None]
    img = grain_vignette(img)
    save(tone(img), 'reflection-4-quiet-minute')

which = sys.argv[2:] or ['1', '2', '3', '4']
for w in which:
    globals()['art' + w]()
    print('done', w)
