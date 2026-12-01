#!/usr/bin/env python3
"""Neutral Calm Depths background: charcoal gradient with slow drifting gold bokeh (for the universal intro)."""
import sys, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, __import__("os").path.dirname(__file__)); import brand as B
W, H, FPS, DUR = 1920, 1080, 30, float(sys.argv[2]) if len(sys.argv) > 2 else 13.0
out = sys.argv[1]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.46) / (H * 0.7)) ** 2)
base = np.clip(1 - r, 0, 1) ** 1.4
bg = np.zeros((H, W, 3), np.float32)
for c, (lo, hi) in enumerate(zip((10, 10, 12), (34, 30, 30))): bg[..., c] = lo + (hi - lo) * base
rng = np.random.default_rng(3)
N = 46
P = dict(x=rng.uniform(0, W, N), y=rng.uniform(0, H, N), r=rng.uniform(6, 46, N), vx=rng.uniform(-9, 9, N),
         vy=rng.uniform(-16, -4, N), a=rng.uniform(0.10, 0.42, N), ph=rng.uniform(0, 6.28, N), blur=rng.uniform(2, 9, N))
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
for fi in range(int(DUR * FPS)):
    t = fi / FPS
    layer = Image.new("RGB", (W // 2, H // 2), (0, 0, 0)); d = ImageDraw.Draw(layer)
    for i in range(N):
        x = (P["x"][i] + P["vx"][i] * t) % W / 2; y = (P["y"][i] + P["vy"][i] * t) % H / 2
        a = P["a"][i] * (0.75 + 0.25 * np.sin(t * 0.7 + P["ph"][i])); rr = P["r"][i] / 2
        col = tuple(int(c * a) for c in B.GOLD); d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col)
    layer = layer.filter(ImageFilter.GaussianBlur(4)).resize((W, H), Image.BILINEAR)
    fr = np.clip(bg + np.asarray(layer, np.float32) + rng.uniform(-1.5, 1.5, (H, W, 1)).astype(np.float32), 0, 255).astype(np.uint8)  # dither: no banding
    p.stdin.write(fr.tobytes())
p.stdin.close(); p.wait(); print("wrote", out)
