#!/usr/bin/env python3
"""Build a 108-chant track in the Gemini style from a single designed voice take,
borrowing the intro, tabla stroke and room tone from a reference (Gemini) clip.

  python3 template/assemble_chant.py --voice take.wav --ref ref.wav --out out.wav \
      --intro 0:4.10 --tabla 6.98:7.09 --room 6.74:7.00 --count 108 --words 7
Writes out.wav and out_timing.json (starts, word_times, duration) for render_mantra_wc.py.
"""
import argparse, json, os, subprocess
import numpy as np, soundfile as sf, scipy.signal as ss

ap = argparse.ArgumentParser()
ap.add_argument("--voice", required=True); ap.add_argument("--ref", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--intro", default="0:4.10"); ap.add_argument("--tabla", default="6.98:7.09"); ap.add_argument("--room", default="6.74:7.00")
ap.add_argument("--count", type=int, default=108); ap.add_argument("--pause", type=float, default=0.32)
ap.add_argument("--max-gap", type=float, default=0.38, help="cap silences inside the take")
ap.add_argument("--words", type=int, default=0, help="number of caption words (for word_times)")
ap.add_argument("--semitones", type=float, default=0.0)
ap.add_argument("--dip-db", type=float, default=-27.0)
ap.add_argument("--split", type=float, nargs="*", default=[], help="extra word onsets (s, in take time) not separated by a dip")
ap.add_argument("--last-word-from", default="")
a = ap.parse_args()

ref, sr = sf.read(a.ref, dtype="float32")
if ref.ndim == 1: ref = np.stack([ref, ref], 1)
rng_ = lambda s: ref[int(float(s.split(":")[0]) * sr):int(float(s.split(":")[1]) * sr)].copy()

# ---- voice: resample, optional pitch, tighten long silences, reverb ----
v, vsr = sf.read(a.voice, dtype="float32")
if v.ndim > 1: v = v.mean(1)
v = ss.resample_poly(v, sr, vsr).astype(np.float32)
if a.semitones:
    tmp = "/dev/shm/_v.wav"; sf.write(tmp, v, sr)
    r = 2 ** (a.semitones / 12)
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", tmp, "-af", f"asetrate={int(sr*r)},aresample={sr},atempo={1/r:.6f}",
                          "-f", "f32le", "-ac", "1", "-"], capture_output=True, check=True).stdout
    v = np.frombuffer(out, np.float32).copy(); os.remove(tmp)
v = ss.sosfilt(ss.butter(2, 55, "high", fs=sr, output="sos"), v)
h = int(0.01 * sr); e = np.array([np.sqrt((v[i:i + h] ** 2).mean()) for i in range(0, len(v) - h, h)])
thr = 10 ** (-38 / 20) * np.abs(v).max() * 3
keep = np.ones(len(e), bool); run = 0; cap = int(a.max_gap * 100)
for i, x in enumerate(e):
    run = run + 1 if x < thr else 0
    if run > cap: keep[i] = False
first = np.argmax(e >= thr); last = len(e) - np.argmax(e[::-1] >= thr)
keep[:max(0, first - 3)] = False; keep[last + 25:] = False
idx = np.concatenate([np.arange(i * h, (i + 1) * h) for i in np.where(keep)[0]])
v = v[idx]; v /= np.abs(v).max(); v_dry = v.copy()
# gentle compression for a steady, present voice
env = ss.sosfilt(ss.butter(1, 6, fs=sr, output="sos"), np.abs(v)); g = 1 / np.maximum(env / (env.max() * 0.35), 1) ** 0.5
v = v * g; v /= np.abs(v).max()
ir_t = np.arange(int(2.2 * sr)) / sr; rng = np.random.default_rng(4)
ir = np.stack([rng.standard_normal(len(ir_t)) * np.exp(-ir_t / 0.55) for _ in range(2)], 1) * 0.02
wet = np.stack([ss.fftconvolve(v, ir[:, k])[:len(v) + int(1.2 * sr)] for k in range(2)], 1)
dry = np.pad(np.stack([v, v], 1), ((0, int(1.2 * sr)), (0, 0)))
voice = dry * 0.85 + wet * 0.35; voice /= np.abs(voice).max()

# ---- word onsets inside the take (energy dips; chanting confuses ASR timing) ----
word_times = []
if a.words:
    m1 = v_dry; hh = int(0.02 * sr)
    ev = 20 * np.log10(np.array([np.sqrt((m1[i:i + hh] ** 2).mean()) for i in range(0, len(m1) - hh, hh)]) / np.abs(m1).max() + 1e-9)
    ev = np.convolve(ev, np.ones(3) / 3, "same")
    word_times = [0.0]; i = 0; n = len(ev)
    while i < n:
        if ev[i] < a.dip_db:
            j = i
            while j < n and ev[j] < a.dip_db: j += 1
            if j - i >= 4 and j < n and ev[j:j + 30].max() > a.dip_db + 10: word_times.append(round(j * 0.02, 2))
            i = j
        else: i += 1
    if len(word_times) < a.words and a.last_word_from:      # e.g. "Chandramase|Namah" share one breath
        pass
    word_times = sorted(set(word_times + list(a.split)))[:a.words]
# ---- assemble: intro, then [tabla + voice + pause] x count, outro ----
tabla = rng_(a.tabla); f = int(0.015 * sr); tabla[-f:] *= np.linspace(1, 0, f)[:, None]
room = rng_(a.room); intro = rng_(a.intro)
xf = int(0.02 * sr); ramp = np.sin(np.linspace(0, np.pi / 2, xf))[:, None] ** 2
def bed(n):
    t = np.concatenate([room] * (n // len(room) + 2))[:n]; return t
unit_len = len(tabla) + len(voice) - int(1.2 * sr) + int(a.pause * sr)   # reverb tail overlaps the pause
total = len(intro) + a.count * unit_len + len(intro) + int(2 * sr)
mix = bed(total) * 0.9
def add(at, seg):
    e2 = min(total, at + len(seg)); mix[at:e2] += seg[:e2 - at]
mix[:len(intro)] = intro                                     # intro replaces the bed
pos = len(intro); starts = []
for i in range(a.count):
    starts.append(round(pos / sr, 3))
    add(pos, tabla); add(pos + len(tabla) - int(0.01 * sr), voice * (0.97 + 0.03 * np.sin(i)) * 0.55)
    pos += unit_len
outro = intro * np.linspace(1, 0, len(intro))[:, None] ** 1.5; add(pos, outro)
mix = mix[:pos + len(outro) + int(1.5 * sr)]
tmp = a.out + ".raw.wav"; sf.write(tmp, mix, sr, subtype="FLOAT")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-17:TP=-1.5:LRA=7", "-ar", str(sr), "-c:a", "pcm_s24le", a.out], check=True)
os.remove(tmp)
off = len(tabla) / sr
json.dump({"starts": starts, "word_times": [round(off + t, 3) for t in word_times], "om_len": off + (word_times[1] if len(word_times) > 1 else 1.0) + 0.12,
           "duration": len(mix) / sr, "unit": unit_len / sr}, open(os.path.splitext(a.out)[0] + "_timing.json", "w"))
print("wrote", a.out, round(len(mix) / sr, 1), "s; unit", round(unit_len / sr, 2), "s; words", [round(t, 2) for t in word_times])
