#!/usr/bin/env python3
"""Calm Depths mantra audio: a sung "Om" (formant synthesis, small-choir layering) + the mantra words
(free Kokoro Hindi voices, doubled like a group) repeated N times over a synthesised tanpura drone,
soft earthy air and singing bowls. Writes the mixed WAV and a JSON of chant start times (for the counter).

  python3 template/mantra_audio.py --words "सूर्याय नमः" --out work/mantra_sunday/mantra.wav --count 108
"""
import argparse, json, os, subprocess
import numpy as np, soundfile as sf, scipy.signal as ss

SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(108)


def reverb(x, secs=2.6, wet=0.32, seed=1):
    r = np.random.default_rng(seed); n = int(secs * SR)
    ir = r.standard_normal((n, 2)).astype(np.float32) * np.exp(-np.arange(n) / (SR * secs / 6.5))[:, None]
    b, a = ss.butter(1, 5000 / (SR / 2)); ir = ss.lfilter(b, a, ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0))
    if x.ndim == 1: x = np.stack([x, x], 1)
    y = np.stack([ss.fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in range(2)], 1)
    return (1 - wet) * x + wet * y * 3.0


def sung_om(f0=110.0, dur=2.5):
    """'Ooo...mmm' with a glottal-like harmonic source shaped by moving formants."""
    n = int(dur * SR); t = np.arange(n) / SR
    m = np.clip((t - dur * 0.52) / (dur * 0.18), 0, 1)                 # o -> m morph
    vib = 1 + 0.004 * np.sin(2 * np.pi * 4.8 * t) * np.clip(t / 0.6, 0, 1)
    out = np.zeros(n)
    for voice, (det, gain) in enumerate([(1.0, 1.0), (1.004, 0.55), (0.996, 0.55), (0.5, 0.35)]):
        ph = 2 * np.pi * np.cumsum(f0 * det * vib * (1 + 0.0015 * rng.standard_normal(n).cumsum() / np.sqrt(n))) / SR
        for h in range(1, 40):
            fh = f0 * det * h
            if fh > 6000: break
            o = (np.exp(-((fh - 450) / 90) ** 2) + 0.6 * np.exp(-((fh - 800) / 110) ** 2) + 0.08 * np.exp(-((fh - 2830) / 200) ** 2))
            mm = 1.2 * np.exp(-((fh - 250) / 70) ** 2) + 0.05 * np.exp(-((fh - 2200) / 300) ** 2)
            amp = (h ** -0.9) * ((1 - m) * o + m * mm + 0.01)
            out += gain * amp * np.sin(h * ph + rng.uniform(0, 6.28))
    breath = ss.lfilter(*ss.butter(2, [300 / (SR / 2), 3000 / (SR / 2)], 'band'), rng.standard_normal(n)) * 0.02 * (1 - m)
    env = np.minimum(1, t / 0.18) * np.minimum(1, (dur - t) / 0.35) * (1 - 0.35 * m)
    y = (out + breath) * env
    return (y / np.abs(y).max()).astype(np.float32)


def kokoro_words(text, voice, speed):
    from kokoro_onnx import Kokoro
    M = os.environ.get("KOKORO_DIR")
    k = Kokoro(os.path.join(M, "kokoro.onnx"), os.path.join(M, "voices-v1.0.bin"))
    a, sr = k.create(text, voice=voice, speed=speed, lang="hi")
    return a.astype(np.float32), sr


def resample_pitch(a, sr, ratio):
    """Pitch-shift by `ratio` keeping duration (via ffmpeg rubberband-free asetrate+atempo)."""
    tmp_in = "/dev/shm/_m_in.wav"; tmp_out = "/dev/shm/_m_out.wav"; sf.write(tmp_in, a, sr)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp_in, "-af",
                    f"asetrate={sr*ratio:.0f},aresample={SR},atempo={1/ratio:.5f}", tmp_out], check=True)
    y, _ = sf.read(tmp_out, dtype="float32"); return y


def to_sr(a, sr):
    return ss.resample_poly(a, SR, sr).astype(np.float32) if sr != SR else a


def trim(a, thr=0.01):
    idx = np.where(np.abs(a) > thr)[0]; return a[max(0, idx[0] - 200): idx[-1] + 2000]


_PL = {}


def pluck(f):
    """One Karplus-Strong string (computed once per pitch, vectorised per period)."""
    if f not in _PL:
        L = int(6.5 * SR); p = int(SR / f); buf = rng.uniform(-1, 1, p); y = np.empty(L)
        for i in range(0, L, p):
            k = min(p, L - i); y[i:i + k] = buf[:k]; buf = 0.4985 * (buf + np.roll(buf, -1))
        _PL[f] = np.tanh(2.2 * y) * np.exp(-np.arange(L) / (SR * 2.6))
    return _PL[f]


def tanpura(n, f0=110.0):
    """Pa-Sa-Sa-Sa' plucked cycle (Karplus-Strong with a buzzy 'jawari' bridge)."""
    out = np.zeros((n, 2), np.float32); cycle = [(f0 * 0.75, 0.0, -0.3), (f0, 1.05, 0.2), (f0, 2.1, -0.1), (f0 / 2, 3.15, 0.3)]
    T = 4.2; k = 0
    while k * T * SR < n:
        for f, off, pan in cycle:
            s = int((k * T + off) * SR)
            if s >= n: break
            L = int(min(6.5 * SR, n - s)); y = pluck(f)[:L]
            out[s:s + L, 0] += y * (0.5 - pan / 2); out[s:s + L, 1] += y * (0.5 + pan / 2)
        k += 1
    return out


def bowl(dur=9.0, f=196.0):
    t = np.arange(int(dur * SR)) / SR
    y = sum(a * np.sin(2 * np.pi * f * r * t + 0.3 * np.sin(2 * np.pi * 3.1 * t)) * np.exp(-t / d)
            for r, a, d in [(1, 1, 3.2), (2.71, 0.5, 2.2), (5.12, 0.25, 1.4), (8.0, 0.1, 0.8)])
    return (y * np.minimum(1, t / 0.01) / 2.2).astype(np.float32)


def pad(n, f0=110.0, unit=5.42, lead=14.0):
    """Warm sustained chords (Sa-Pa drone family) that slowly crossfade."""
    t = np.arange(n) / SR
    chords = [[1, 1.5, 2, 2.5], [0.75 * 2 / 2, 1.125 * 2 / 2, 1.5, 2], [1, 1.5, 2, 3], [0.889, 1.333, 1.778, 2.222]]
    seg = unit * 4; out = np.zeros(n, np.float32)
    for ci in range(int(n / SR / seg) + 2):
        st = ci * seg - 3; en = st + seg + 6
        m = (t >= st) & (t < en)
        if not m.any(): continue
        tt = t[m]; env = np.clip((tt - st) / 3, 0, 1) * np.clip((en - tt) / 3, 0, 1)
        y = np.zeros(m.sum(), np.float32)
        for r in chords[ci % len(chords)]:
            f = f0 * r
            for det in (-0.15, 0.0, 0.15):
                ph = 2 * np.pi * (f + det) * tt
                y += (np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.08 * np.sin(3 * ph)).astype(np.float32)
        out[m] += y * env
    out *= (0.8 + 0.2 * np.sin(2 * np.pi * t / 11.0)).astype(np.float32)
    out /= np.abs(out).max() + 1e-9
    return np.stack([out, np.roll(out, int(0.011 * SR))], 1)


def flute_note(f, dur):
    t = np.arange(int(dur * SR)) / SR
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t) * np.clip((t - 0.3) / 0.4, 0, 1)
    ph = 2 * np.pi * f * np.cumsum(vib) / SR
    y = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.05 * np.sin(3 * ph)
    br = ss.lfilter(*ss.butter(2, [f * 0.8 / (SR / 2), min(0.99, f * 3 / (SR / 2))], 'band'), rng.standard_normal(len(t)))
    y = y + 0.25 * br / (np.abs(br).max() + 1e-9)
    env = np.minimum(1, t / 0.12) * np.minimum(1, (dur - t) / 0.5)
    return (y * env).astype(np.float32)


def bansuri(n, f0=110.0, every=10.8, lead=4.0):
    """Sparse bansuri-like phrases in Bhupali (Sa Re Ga Pa Dha)."""
    sc = [1, 9 / 8, 5 / 4, 3 / 2, 5 / 3, 2]
    phrases = [[(2, 1.2), (3, 0.9), (4, 2.4)], [(4, 0.8), (3, 0.8), (2, 1.0), (0, 2.6)],
               [(3, 1.0), (4, 1.0), (5, 2.2), (4, 1.4)], [(2, 0.9), (1, 0.9), (0, 3.0)]]
    out = np.zeros(n, np.float32); k = 0; at = lead
    while at * SR < n:
        s = int(at * SR)
        for deg, d in phrases[k % len(phrases)]:
            if s >= n: break
            y = flute_note(f0 * 4 * sc[deg], d + 0.4); e = min(n, s + len(y))
            out[s:e] += y[:e - s]; s += int(d * SR)
        k += 1; at += every
    return np.stack([out * 0.9, out], 1)


def epiano(f, dur):
    """Rhodes-like FM tone."""
    t = np.arange(int(dur * SR)) / SR
    idx = 1.6 * np.exp(-t / 0.35) + 0.25
    y = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t)) * np.exp(-t / 2.6)
    y += 0.12 * np.sin(2 * np.pi * f * 4.0 * t) * np.exp(-t / 0.18)          # tine
    return (y * np.minimum(1, t / 0.004)).astype(np.float32)


def kick(f0=58.0, dur=0.9):
    t = np.arange(int(dur * SR)) / SR
    f = f0 * (1 + 1.4 * np.exp(-t / 0.035))
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.28)
    skin = ss.lfilter(*ss.butter(2, [180 / (SR / 2), 900 / (SR / 2)], 'band'), rng.standard_normal(len(t))) * np.exp(-t / 0.05) * 0.25
    return (y + skin).astype(np.float32)


def shaker(dur=0.18):
    t = np.arange(int(dur * SR)) / SR
    y = ss.lfilter(*ss.butter(2, 5500 / (SR / 2), 'high'), rng.standard_normal(len(t)))
    return (y * np.minimum(1, t / 0.03) * np.exp(-t / 0.05)).astype(np.float32)


def modern_bed(n, f0, unit, lead):
    """Earthy-modern groove: frame-drum heartbeat, soft shaker, e-piano chords, sub bass."""
    out = np.zeros((n, 2), np.float32); beat = unit / 4
    K, S = kick(), shaker()
    prog = [[1, 1.25, 1.5, 2], [0.889, 1.111, 1.333, 1.778], [0.833, 1.0, 1.25, 1.667], [0.75, 1.0, 1.125, 1.5]]
    bars = int(n / SR / unit) + 1
    for b in range(bars):
        t0 = lead - 4 * beat + b * unit
        groove_on = t0 >= lead - 0.01
        for k in range(4):
            tb = t0 + k * beat; s = int(tb * SR)
            if s < 0 or s >= n: continue
            if groove_on and k in (0, 2):
                g = 1.3 if k == 0 else 0.7; e = min(n, s + len(K)); out[s:e] += (K[:e - s] * g)[:, None]
            if groove_on:
                for half, g, pan in ((0.5, 1.8, 0.7), (0.75, 0.9, 0.3)):
                    ss_ = int((tb + half * beat) * SR); e = min(n, ss_ + len(S))
                    if ss_ < n: out[ss_:e, 0] += S[:e - ss_] * g * (1 - pan); out[ss_:e, 1] += S[:e - ss_] * g * pan
        ch = prog[(b // 2) % len(prog)]
        if b % 2 == 0:                       # chord every 2 chants, gently rolled
            for j, r in enumerate(ch):
                s = int((t0 + j * 0.06) * SR)
                if 0 <= s < n:
                    y = epiano(f0 * 2 * r, 2 * unit); e = min(n, s + len(y)); pan = 0.3 + 0.13 * j
                    out[s:e, 0] += y[:e - s] * 0.5 * (1 - pan); out[s:e, 1] += y[:e - s] * 0.5 * pan
            s = int(t0 * SR)
            if 0 <= s < n:                   # sub bass
                L = min(n - s, int(2 * unit * SR)); tt = np.arange(L) / SR
                sub = np.sin(2 * np.pi * f0 / 2 * ch[0] * tt) * np.minimum(1, tt / 0.4) * np.minimum(1, (2 * unit - tt) / 0.6)
                out[s:s + L] += (sub * 0.55)[:, None]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--words", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--count", type=int, default=108); ap.add_argument("--lead", type=float, default=14.0)
    ap.add_argument("--gap", type=float, default=0.9); ap.add_argument("--f0", type=float, default=110.0)
    ap.add_argument("--music", type=float, default=1.0, help="0 disables pad + bansuri")
    ap.add_argument("--voice", help="pre-recorded/designed chant take (full mantra incl. Om)")
    ap.add_argument("--om-end", type=float, default=1.35, help="seconds into --voice where the words begin")
    ap.add_argument("--tanpura", type=float, default=1.0, help="0 removes the tanpura")
    ap.add_argument("--voice-gain", type=float, default=1.0)
    ap.add_argument("--style", default="classic", choices=["classic", "modern"])
    a = ap.parse_args()

    if a.voice:
        v, vsr = sf.read(a.voice, dtype="float32")
        if v.ndim > 1: v = v.mean(1)
        v = trim(to_sr(v, vsr), 0.004); v = ss.lfilter(*ss.butter(2, 60 / (SR / 2), 'high'), v)
        v /= np.abs(v).max()
        unit_len = len(v) + int(a.gap * SR)
        unit = np.zeros((unit_len, 2), np.float32); unit[:len(v), 0] = v; unit[:len(v), 1] = v
        unit = reverb(unit, 2.2, 0.22)
        om = np.zeros(int((a.om_end + 0.12) * SR), np.float32)
    else:
        om = sung_om(a.f0, 2.5)
        w1, sr = kokoro_words(a.words, "hm_omega", 0.6); w2, _ = kokoro_words(a.words, "hm_psi", 0.6)
        w1 = trim(to_sr(w1, sr)); w2 = trim(resample_pitch(w2, sr, 0.86))
        L = max(len(w1), len(w2)); w1 = np.pad(w1, (0, L - len(w1))); w2 = np.pad(w2, (0, L - len(w2)))
        d = int(0.028 * SR); words = np.stack([w1 * 0.9 + np.pad(w2, (d, 0))[:L] * 0.35, w1 * 0.9 + np.pad(w2, (0, 0))[:L] * 0.45], 1)
        words = ss.lfilter(*ss.butter(2, 70 / (SR / 2), 'high'), words, axis=0)
        words /= np.abs(words).max()
        om_st = np.stack([om, om], 1) * 0.85
        ov = int(0.12 * SR)                                     # Om runs straight into the words
        unit_len = len(om) - ov + len(words) + int(a.gap * SR)
        unit = np.zeros((unit_len, 2), np.float32); unit[:len(om)] += om_st
        unit[len(om) - ov: len(om) - ov + len(words)] += words
        unit = reverb(unit, 2.4, 0.28)
    lead = int(a.lead * SR); tail = int(9 * SR); n = lead + a.count * unit_len + tail
    mix = np.zeros((n, 2), np.float32); starts = []
    for i in range(a.count):
        s = lead + i * unit_len; g = 1 + 0.03 * rng.standard_normal()
        mix[s:s + unit_len] += unit * g * 0.55 * a.voice_gain; starts.append(round(s / SR, 3))
    # drone, air, bowls
    tp = tanpura(n, a.f0) if a.tanpura > 0 else np.zeros((n, 2), np.float32); tp /= np.abs(tp).max() + 1e-9; mix += a.tanpura * reverb(tp, 3.0, 0.4, 2) * 0.16 * np.minimum(1, np.arange(n) / (SR * 4))[:, None]
    air = ss.lfilter(*ss.butter(2, [80 / (SR / 2), 1200 / (SR / 2)], 'band'), rng.standard_normal((n, 2)), axis=0)
    air *= (0.75 + 0.25 * np.sin(2 * np.pi * np.arange(n) / SR / 23))[:, None]
    mix += air.astype(np.float32) * 0.012
    if a.music > 0:
        fade = np.minimum(1, np.arange(n) / (SR * 5))[:, None]
        mix += reverb(pad(n, a.f0, unit_len / SR), 3.5, 0.45, 3) * 0.055 * a.music * fade
        mix += reverb(bansuri(n, a.f0, 2 * unit_len / SR), 3.0, 0.5, 4) * 0.05 * a.music
        if a.style == "modern":
            bed = modern_bed(n, a.f0, unit_len / SR, a.lead)
            bed = bed / (np.abs(bed).max() + 1e-9)
            mix += reverb(bed, 1.8, 0.22, 5) * 0.10 * a.music
    for at in (1.0, (lead + a.count * unit_len) / SR + 0.6):
        b = bowl(); s = int(at * SR); e = min(n, s + len(b)); mix[s:e] += np.stack([b, b], 1)[:e - s] * 0.35
    mix[-int(6 * SR):] *= np.linspace(1, 0, int(6 * SR))[:, None]
    tmp = a.out + ".raw.wav"; sf.write(tmp, mix, SR, subtype="FLOAT")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", ("loudnorm=I=-18:TP=-1.5:LRA=9" if not os.environ.get("NO_NORM") else "anull"), "-ar", str(SR),
                    "-c:a", "pcm_s24le", a.out], check=True); os.remove(tmp)
    json.dump({"starts": starts, "unit": unit_len / SR, "duration": n / SR, "om_len": len(om) / SR},
              open(os.path.splitext(a.out)[0] + "_timing.json", "w"))
    print("wrote", a.out, round(n / SR, 1), "s; unit", round(unit_len / SR, 2), "s")


if __name__ == "__main__":
    main()
