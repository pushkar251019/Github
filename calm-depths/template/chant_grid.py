#!/usr/bin/env python3
"""Loop an AI chant clip (Gemini etc.) to a long track with every chant locked in time.

Why the old loops drifted: chant starts were found from loudness. A chant's loudness rises at
different points (soft "Om" vs strong "Hum"), so the detected starts wobbled by up to ±0.6 s,
alternating chant to chant. The counter and the loop seams inherited that wobble.

Here each chant is found by its SOUND: the voice is separated (Demucs) and every chant phrase is
located by matching it against a template of itself (MFCC + chroma). On Gemini's Hanuman clip
this gives a steady 6.40 s period (±0.04 s). The loop block is then a whole, even number of
chants cut at two matching chant starts, so the music, the alternating melody and the beat all
continue seamlessly, and the timing JSON holds the exact start of every chant.

  python3 template/chant_grid.py src.wav out.wav --minutes 30 [--block 8] [--sep DIR]
Writes out.wav (48 kHz, -17 LUFS) and out_timing.json {starts,total,duration,period}.
"""
import argparse, json, os, subprocess, sys
import numpy as np, librosa, scipy.signal as ss

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--minutes", type=float, default=30)
ap.add_argument("--block", type=int, default=0, help="chants per loop block (even); default: longest steady even run, max 12")
ap.add_argument("--sep", default="", help="Demucs output dir (separation runs if missing)")
ap.add_argument("--keep-intro", action="store_true", help="keep Gemini's free-tempo opening (its chants are not counted)")
ap.add_argument("--range", default="", help="A:B seconds of steady chanting to use (skips auto detection; for messy clips)")
ap.add_argument("--tol", type=float, default=0.03, help="max relative deviation of a steady gap")
a = ap.parse_args()

name = os.path.splitext(os.path.basename(a.src))[0]
sep = a.sep or os.path.join(os.path.dirname(os.path.abspath(a.out)), "sep")
vp = os.path.join(sep, "htdemucs", name, "vocals.wav")
if not os.path.exists(vp):
    subprocess.run([sys.executable, "-m", "demucs", "--two-stems=vocals", "-n", "htdemucs", "-o", sep, a.src],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# ---- 1. features of the separated voice
sr, h = 22050, 256
y, _ = librosa.load(vp, sr=sr)
F = np.vstack([librosa.feature.mfcc(y=y, sr=sr, hop_length=h, n_mfcc=20)[1:],
               librosa.feature.chroma_stft(y=y, sr=sr, hop_length=h)])
F = (F - F.mean(1, keepdims=True)) / (F.std(1, keepdims=True) + 1e-6)
fps = sr / h

def match(t0, L):
    """similarity of every position to the phrase starting at t0 (length L s)."""
    i0, n = int(t0 * fps), int(L * fps)
    T = F[:, i0:i0 + n]; tn = np.linalg.norm(T)
    W = np.lib.stride_tricks.sliding_window_view(F, n, axis=1)       # (d, N, n)
    num = np.einsum("dkn,dn->k", W, T); den = np.sqrt(np.einsum("dkn,dkn->k", W, W)) * tn + 1e-9
    return num / den

# ---- 2. rough chant starts from loudness, only to seed the templates and the period
rms = librosa.feature.rms(y=y, hop_length=h)[0]
db = np.convolve(20 * np.log10(rms + 1e-6), np.ones(5) / 5, "same"); th = db.max() - 25
t = np.arange(len(db)) / fps
rough = []
for x in [t[i] for i in range(1, len(db)) if db[i] > th >= db[i - 1]]:
    if not rough or x - rough[-1] > 2.0: rough.append(x)
P0 = float(np.median(np.diff(rough)))
L = 0.55 * P0                                                     # template length: well inside one chant

# ---- 3. one template from a steady chant gives the melody's cycle (1 chant, or 2 when the tune
#         alternates A/B); then each phase of the cycle gets its own template and its matches
gr = np.diff(rough); mid = int(np.argmin(np.abs(gr - P0)[1:])) + 1 if len(gr) > 2 else 0
seed = rough[mid]
c = match(seed, L); pk, _ = ss.find_peaks(c, height=0.45, distance=int(0.8 * P0 * fps))
C = float(np.median(np.diff(pk))) / fps
m = max(1, int(round(C / P0)))
print(f"melody cycle {C:.3f}s = {m} chant(s)")
starts = []
for j in range(m):
    sj = seed + j * C / m
    cj = match(sj, L); pj, _ = ss.find_peaks(cj, height=0.45, distance=int(0.8 * C * fps))
    # refine the phase seed to its own best match near the estimate
    near = [p for p in pj if abs(p / fps - sj) < 0.25 * C / m]
    if near and j:
        cj = match(near[0] / fps, L); pj, _ = ss.find_peaks(cj, height=0.45, distance=int(0.8 * C * fps))
    starts += [p / fps for p in pj]
starts = sorted(starts)
P = float(np.median(np.diff(starts)))
# chants sung to another tune (a variation) are not matched: fill whole-period holes between
# matched chants, and take loud chant starts after the last match (the ending)
filled = [starts[0]]
for x in starts[1:]:
    n = int(round((x - filled[-1]) / P))
    filled += [filled[-1] + (x - filled[-1]) * q / n for q in range(1, n)] + [x]
for r_ in rough:
    if r_ > filled[-1] + 0.7 * P: filled.append(r_)
# snap: split at real pauses (a gap that is not a whole number of periods), then put each section's
# chants on its own exact grid (phase = median fit), filling skipped chants. Gemini keeps its tempo
# across a pause, so this removes detector wobble without moving any chant by more than ~0.3 s.
segs = [[filled[0]]]
for x in filled[1:]:
    q = (x - segs[-1][-1]) / P
    (segs[-1] if abs(q - round(q)) < 0.2 and round(q) >= 1 else segs.append([]) or segs[-1]).append(x)
if a.range:
    # manual: steady chanting between A and B. Period = the spacing whose grid lands on the most
    # silent points (the breaths) of the voice; the breath/phase step below places each chant.
    A_, B_ = map(float, a.range.split(":"))
    ef = 20 * np.log10(librosa.feature.rms(y=y, hop_length=128, frame_length=1024)[0] + 1e-6)
    ef = np.convolve(ef, np.ones(9) / 9, "same"); fqq = sr / 128
    best = min((np.mean(ef[(np.arange(A_ + p0, B_, Pc) * fqq).astype(int)]), Pc)
               for Pc in np.arange(0.85 * P0, 1.25 * P0, 0.005) for p0 in np.arange(0, Pc, 0.02))
    P = float(best[1]); segs = [[A_ + 1.2 * P, B_ - P]]
    print(f"manual range {A_:.1f}-{B_:.1f}s: period {P:.3f}s")
# phase: the template match only knows the period, not where a chant BEGINS (choirs sustain, so the
# matched spot can sit mid-chant). Every chant starts right after the singers' breath, so fold the
# voice energy over one period per section, find the breath dip, and start each chant where the
# voice rises out of it.
hf = 128; fq = sr / hf
e = 20 * np.log10(librosa.feature.rms(y=y, hop_length=hf, frame_length=1024)[0] + 1e-6)
e = np.convolve(e, np.ones(9) / 9, "same"); emed = float(np.median(e))
at = lambda x: e[min(len(e) - 1, max(0, int(x * fq)))]
starts = []
for sg in segs:
    lo, hi = sg[0] - 1.2 * P, sg[-1] + P
    ph = np.arange(0, P, 0.02)
    prof = [np.mean([at(x) for x in np.arange(lo + p0, hi, P)]) for p0 in ph]
    d0 = lo + ph[int(np.argmin(prof))]
    def rise(d):                                   # seconds until the voice is back (None: it isn't, within 1 s)
        x = d
        while x < d + 1.0 and at(x) < emed - 8: x += 1 / fq
        return x - d if x < d + 1.0 else None
    grid = list(np.arange(d0, hi, P))
    real = [i for i, d in enumerate(grid) if at(d) < emed - 12 and rise(d) is not None]
    if not real: continue
    dips = grid[real[0]:real[-1] + 1]              # every slot between the first and last real breath
    r = float(np.median([rise(grid[i]) for i in real]))
    ss_ = [d + r for d in dips]
    sung = lambda x: np.mean([at(x + q) > emed - 8 for q in np.arange(0, 2.0, 0.05)]) > 0.6
    while ss_ and not sung(ss_[-1]): ss_.pop()      # a faint tail sound is not a chant
    while ss_ and not sung(ss_[0]): ss_.pop(0)
    starts += ss_
    print(f"section {sg[0]:.1f}-{sg[-1]:.1f}s: {len(dips)} chants, voice rises {r:.2f}s after each breath")
print(f"sections between pauses: {[len(sg) for sg in segs]}")
g = np.diff(starts)
print(f"{len(starts)} chants; period {P:.3f}s; starts {np.round(starts, 2).tolist()}")

# ---- 4. loop block: an even number of chants with steady gaps (keeps the A/B melody alternation)
ok = np.abs(g - P) < a.tol * P
best = (0, 0)
i = 0
while i < len(ok):
    if ok[i]:
        j = i
        while j < len(ok) and ok[j]: j += 1
        if j - i > best[1] - best[0]: best = (i, j)
        i = j
    else: i += 1
i0, i1 = best; k = a.block or min(12, (i1 - i0) // 2 * 2)
if k < 2: sys.exit("no steady run of chants found")
i1 = i0 + k
A, B = starts[i0] - 0.15, starts[i1] - 0.15                       # seam just before a chant onset
loop_s = (B - A) / P
print(f"loop block: chants {i0 + 1}-{i1} ({k} chants, {B - A:.2f}s = {loop_s:.3f} periods)")
total = a.minutes * 60
fixed = A + (rough[-1] + 8 - B)                                    # intro + outro length
# Gemini's opening chants are often sung freely before the tune settles. Unless --keep-intro,
# start on the first steady chant over 3 s of the music alone (fading in), so every chant you
# hear is counted and on the beat.
import soundfile as sf
src = a.src; on = [x for x in starts]
if not a.keep_intro and starts[0] > 4:
    x, fsr = sf.read(a.src, dtype="float32")
    bed, _ = sf.read(os.path.join(sep, "htdemucs", name, "no_vocals.wav"), dtype="float32")
    cut = int((starts[0] - 0.4) * fsr); pre = int(3 * fsr)
    lead = bed[cut - pre:cut] * np.linspace(0, 1, pre)[:, None]
    xf = int(0.2 * fsr); body = x[cut:].copy(); body[:xf] = body[:xf] * np.linspace(0, 1, xf)[:, None] + bed[cut:cut + xf] * np.linspace(1, 0, xf)[:, None]
    src = os.path.splitext(a.out)[0] + "_src.wav"; sf.write(src, np.concatenate([lead, body]), fsr)
    shift = starts[0] - 0.4 - 3
    on = [v - shift for v in starts]; A -= shift; B -= shift; fixed -= shift
    print(f"intro skipped: song starts at chant 1 after 3 s of music")
reps = max(0, int((total - fixed) / (B - A)))
here = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, os.path.join(here, "loop_song.py"), src, a.out,
                "--seam", f"{A:.3f}:{B:.3f}", "--repeats", str(reps),
                "--onsets", ",".join(f"{v:.3f}" for v in on), "--xf", "0.3"], check=True)
if src != a.src: os.remove(src)
tj = os.path.splitext(a.out)[0] + "_timing.json"
d = json.load(open(tj)); d["period"] = P; json.dump(d, open(tj, "w"))
print(f"{d['total']} chants, {d['duration'] / 60:.1f} min -> {a.out}")
