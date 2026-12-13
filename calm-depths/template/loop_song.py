#!/usr/bin/env python3
"""Extend a full chant song (e.g. a Suno/ElevenLabs track) to a target length by repeating a
musically matched block, and track every chant so the on-screen counter is exact.
  python3 template/loop_song.py ref.wav out.wav --seam 48.20:112.95 --repeats 25 \
      --onsets 48.70,64.89,81.08,97.27,113.46,129.65 --word-times 0,0.75,4.9,5.9,7.9,8.9,11.8
The song plays from the start to the seam end, jumps back to the seam start `repeats` times,
then plays through to its natural ending. Writes <out>_timing.json (starts, total, word_times)."""
import argparse, json, os, subprocess
import numpy as np, soundfile as sf
ap = argparse.ArgumentParser()
ap.add_argument("ref"); ap.add_argument("out")
ap.add_argument("--seam", required=True, help="A:B — B jumps back to A (the audio at A and B must match)")
ap.add_argument("--repeats", type=int, required=True)
ap.add_argument("--onsets", required=True, help="chant onsets (s) in the original song")
ap.add_argument("--word-times", default="")
ap.add_argument("--xf", type=float, default=0.6)
a = ap.parse_args()
x, sr = sf.read(a.ref, dtype="float32")
if x.ndim == 1: x = np.stack([x, x], 1)
A, B = map(float, a.seam.split(":")); ia, ib = int(A * sr), int(B * sr); L = ib - ia
on = [float(v) for v in a.onsets.split(",")]
xf = int(a.xf * sr); r = np.linspace(0, np.pi / 2, xf); fo, fi = np.cos(r)[:, None], np.sin(r)[:, None]
h = xf // 2                                           # crossfade centred on the seam
parts = [x[:ib - h]]; starts = [t for t in on if t < B]
pos = ib - h                                         # samples written so far (seam region pending)
for k in range(a.repeats + 1):
    blend = x[ib - h:ib + h] * fo + x[ia - h:ia + h] * fi
    parts.append(blend); pos += xf
    base = (pos - h) / sr - A                           # output time of original time A in this pass
    if k < a.repeats:
        parts.append(x[ia + h:ib - h]); pos += L - xf
        starts += [round(t + base, 3) for t in on if A <= t < B]
    else:
        parts.append(x[ia + h:]); pos += len(x) - ia - h
        starts += [round(t + base, 3) for t in on if t >= A]
out = np.concatenate(parts + [np.zeros((int(1.0 * sr), 2), np.float32)])
tmp = a.out + ".raw.wav"; sf.write(tmp, out, sr, subtype="FLOAT")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-17:TP=-1.5:LRA=9", "-ar", "48000",
                "-c:a", "pcm_s24le", a.out], check=True); os.remove(tmp)
d = len(out) / sr; tm = {"starts": starts, "total": len(starts), "duration": d, "om_len": 0.87,
                         "unit": float(np.mean(np.diff(starts)))}
if a.word_times: tm["word_times"] = [float(v) for v in a.word_times.split(",")]
json.dump(tm, open(os.path.splitext(a.out)[0] + "_timing.json", "w"))
print(f"wrote {a.out}: {int(d//60)}:{d%60:04.1f}, {len(starts)} chants, gaps {np.diff(starts).min():.2f}-{np.diff(starts).max():.2f}s")
