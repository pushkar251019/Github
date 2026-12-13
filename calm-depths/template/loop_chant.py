#!/usr/bin/env python3
"""Loop a short reference chant clip (e.g. made in Gemini) to an exact count.
Alternates the given chant cycles, keeps the clip's intro, and reprises it as the outro.
Writes <out>.wav and <out>_timing.json (starts/om_len/duration) for render_mantra.py.
  python3 template/loop_chant.py ref.wav out.wav --intro 4.10 --cycles 6.98:7.10+4.105:6.98 6.98:10.03:0.25  (start:end[:extra_pause], "+" joins parts) --count 108 --words-at 0.9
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
ap.add_argument("--room", default="6.74:7.00", help="quiet stretch of the clip used to fill extra pauses")
a = ap.parse_args()
x, sr = sf.read(a.ref, dtype="float32")
if x.ndim == 1: x = np.stack([x, x], 1)
xf = int(a.xf * sr); ramp = np.sin(np.linspace(0, np.pi / 2, xf))[:, None] ** 2
def cut1(part):
    p = part.split(":"); s, e = float(p[0]), float(p[1]); pad = float(p[2]) if len(p) > 2 else 0.0
    seg = x[int(s * sr):int(e * sr)].copy()
    if pad > 0:                                  # extra breath filled with the clip's own room tone
        rt = x[int(float(a.room.split(":")[0]) * sr):int(float(a.room.split(":")[1]) * sr)].copy()
        L = int(pad * sr) + 2 * xf
        tone = np.concatenate([rt] * (L // len(rt) + 1))[:L]
        seg = np.concatenate([seg[:-xf], seg[-xf:] * (1 - ramp) + tone[:xf] * ramp, tone[xf:]])
    return seg

def cut(c):
    """'s:e[:pad]' or several parts joined with '+' (e.g. copy the tabla stroke in front of a chant)."""
    out = None
    for part in c.split("+"):
        seg = cut1(part)
        out = seg if out is None else np.concatenate([out[:-xf], out[-xf:] * (1 - ramp) + seg[:xf] * ramp, seg[xf:]])
    return out
cyc = [cut(c) for c in a.cycles]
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
