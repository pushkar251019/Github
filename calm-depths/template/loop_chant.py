#!/usr/bin/env python3
"""Loop a short reference chant clip (e.g. made in Gemini) to an exact count.
Alternates the given chant cycles, keeps the clip's intro, and reprises it as the outro.
Writes <out>.wav and <out>_timing.json (starts/om_len/duration) for render_mantra.py.
  python3 template/loop_chant.py ref.wav out.wav --intro 4.10 --cycles 4.10:7.02:0.15 7.02:10.03:0.35  (start:end[:extra_pause]) --count 108 --words-at 0.9
"""
import argparse, json, os, subprocess
import numpy as np, soundfile as sf
ap = argparse.ArgumentParser()
ap.add_argument("ref"); ap.add_argument("out")
ap.add_argument("--intro", type=float, required=True)
ap.add_argument("--cycles", nargs="+", required=True)
ap.add_argument("--count", type=int, default=108)
ap.add_argument("--words-at", type=float, default=0.9)
ap.add_argument("--xf", type=float, default=0.02)
a = ap.parse_args()
x, sr = sf.read(a.ref, dtype="float32")
if x.ndim == 1: x = np.stack([x, x], 1)
def cut(c):
    p = c.split(":"); s, e = float(p[0]), float(p[1]); pad = float(p[2]) if len(p) > 2 else 0.0
    seg = x[int(s * sr):int(e * sr)].copy()
    if pad > 0:                                  # extra breath: fade the tail, then quiet room tone
        f = int(0.06 * sr); seg[-f:] *= np.linspace(1, 0.15, f)[:, None]
        tone = seg[-f:].mean() * 0 + np.random.default_rng(0).normal(0, 1e-4, (int(pad * sr), 2)).astype(np.float32)
        seg = np.concatenate([seg, tone])
    return seg
cyc = [cut(c) for c in a.cycles]
xf = int(a.xf * sr); ramp = np.sin(np.linspace(0, np.pi / 2, xf))[:, None] ** 2
def append(buf, seg):
    if not len(buf): return seg.copy()
    seg = seg.copy(); head = buf[-xf:] * (1 - ramp) + seg[:xf] * ramp
    return np.concatenate([buf[:-xf], head, seg[xf:]])
intro = x[:int(a.intro * sr)].copy()
out = intro; starts = []
for i in range(a.count):
    starts.append(round((len(out) - (xf if len(out) else 0)) / sr, 3))
    out = append(out, cyc[i % len(cyc)])
outro = intro.copy(); outro *= np.linspace(1, 0, len(outro))[:, None] ** 1.5
out = append(out, outro)
out = np.concatenate([out, np.zeros((int(1.5 * sr), 2), np.float32)])
tmp = a.out + ".raw.wav"; sf.write(tmp, out, sr, subtype="FLOAT")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-17:TP=-1.5:LRA=7", "-ar", str(sr),
                "-c:a", "pcm_s24le", a.out], check=True); os.remove(tmp)
json.dump({"starts": starts, "om_len": a.words_at + 0.12, "duration": len(out) / sr,
           "unit": float(np.mean(np.diff(starts))) if len(starts) > 1 else 0},
          open(os.path.splitext(a.out)[0] + "_timing.json", "w"))
print("wrote", a.out, round(len(out) / sr, 1), "s;", a.count, "chants")
