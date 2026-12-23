#!/usr/bin/env python3
"""
SILENT PARTY - generator audio prosedural (SFX + musik loop).

Semua suara disintesis dari nol dengan numpy, jadi bebas lisensi (milik project).
Output WAV 16-bit mono ke assets/audio/. File loop diberi chunk 'smpl' sehingga
Godot otomatis mengimpornya sebagai loop (import option "Loop Mode: Detect From WAV").

    python tools/gen_audio.py
"""
import os
import struct

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "audio")
os.makedirs(OUT, exist_ok=True)
SR = 22050
rng = np.random.default_rng(42)


def write_wav(name, data, loop=False, sr=SR):
    data = np.asarray(data, dtype=np.float64)
    peak = np.max(np.abs(data)) or 1.0
    data = data / peak * 0.89
    pcm = (data * 32767).astype("<i2").tobytes()
    chunks = b""
    fmt = struct.pack("<HHIIHH", 1, 1, sr, sr * 2, 2, 16)
    chunks += b"fmt " + struct.pack("<I", len(fmt)) + fmt
    chunks += b"data" + struct.pack("<I", len(pcm)) + pcm
    if loop:
        n = len(data)
        smpl = struct.pack("<9I", 0, 0, int(1e9 / sr), 60, 0, 0, 0, 1, 0)
        smpl += struct.pack("<6I", 0, 0, 0, n - 1, 0, 0)
        chunks += b"smpl" + struct.pack("<I", len(smpl)) + smpl
    with open(os.path.join(OUT, name + ".wav"), "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", 4 + len(chunks)) + b"WAVE" + chunks)


def t_axis(dur, sr=SR):
    return np.arange(int(dur * sr)) / sr


def env_exp(n, k):
    return np.exp(-np.linspace(0, k, n))


def lowpass(x, cutoff, sr=SR):
    """Filter low-pass 1 kutub sederhana (cutoff bisa array)."""
    cutoff = np.broadcast_to(np.asarray(cutoff, dtype=np.float64), x.shape)
    a = 1 - np.exp(-2 * np.pi * cutoff / sr)
    y = np.zeros_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += a[i] * (x[i] - acc)
        y[i] = acc
    return y


def highpass(x, cutoff, sr=SR):
    return x - lowpass(x, cutoff, sr)


def noise(n):
    return rng.uniform(-1, 1, n)


def saw(freq, t):
    ph = np.cumsum(np.broadcast_to(freq, t.shape) / SR)
    return 2 * (ph % 1.0) - 1


def square(freq, t, duty=0.5):
    ph = np.cumsum(np.broadcast_to(freq, t.shape) / SR)
    return np.where((ph % 1.0) < duty, 1.0, -1.0)


def sine(freq, t):
    ph = np.cumsum(np.broadcast_to(freq, t.shape) / SR)
    return np.sin(2 * np.pi * ph)


def bandpass(x, lo, hi):
    return lowpass(highpass(x, lo), hi)


# ----------------------------------------------------------------------------- SFX
def sfx_stab():
    t = t_axis(0.18)
    n = len(t)
    whoosh = bandpass(noise(n), 800, 4000) * env_exp(n, 9)
    thud = sine(np.linspace(180, 60, n), t) * env_exp(n, 14)
    squish = bandpass(noise(n), 200, 900) * env_exp(n, 6) * (t > 0.03)
    return whoosh * 0.5 + thud + squish * 0.8


def sfx_splat():
    t = t_axis(0.35)
    n = len(t)
    x = lowpass(noise(n), np.linspace(2500, 300, n)) * env_exp(n, 7)
    drops = np.zeros(n)
    for k in range(5):
        s = int(rng.uniform(0.05, 0.3) * SR)
        m = min(400, n - s)
        drops[s:s + m] += sine(np.full(m, rng.uniform(300, 700)), t[:m]) * env_exp(m, 10) * 0.4
    return x + drops


def sfx_scream(base, dur=0.9, seed=0):
    r = np.random.default_rng(seed)
    t = t_axis(dur)
    n = len(t)
    pitch = base * (1 + 0.35 * np.sin(np.pi * np.clip(t / dur, 0, 1))) * (1 + 0.03 * np.sin(2 * np.pi * 7 * t))
    src = saw(pitch, t) + 0.3 * noise(n)
    # dua formant "aa"
    f1 = bandpass(src, 650, 1100)
    f2 = bandpass(src, 1100, 1900)
    v = f1 + 0.7 * f2
    env = np.minimum(1, t / 0.05) * np.minimum(1, (dur - t) / 0.25)
    return v * np.clip(env, 0, 1)


def sfx_explosion():
    t = t_axis(1.4)
    n = len(t)
    body = lowpass(noise(n), np.linspace(3000, 120, n)) * env_exp(n, 4)
    boom = sine(np.linspace(90, 30, n), t) * env_exp(n, 5) * 1.5
    crackle = (rng.uniform(0, 1, n) > 0.995) * noise(n) * env_exp(n, 3)
    return body * 1.6 + boom + crackle


def sfx_fire_loop():
    t = t_axis(2.0)
    n = len(t)
    roar = lowpass(noise(n), 400) * (0.6 + 0.4 * np.sin(2 * np.pi * 1.5 * t) ** 2)
    crack = np.zeros(n)
    for _ in range(40):
        s = rng.integers(0, n - 300)
        crack[s:s + 300] += bandpass(noise(300), 1500, 5000) * env_exp(300, 12) * rng.uniform(0.3, 1)
    x = roar * 2 + crack
    # crossfade ujung supaya loop mulus
    f = 2000
    x[:f] = x[:f] * np.linspace(0, 1, f) + x[-f:] * np.linspace(1, 0, f)
    return x[:-f]


def sfx_siren_loop():
    t = t_axis(2.0)
    f = np.where((t % 1.0) < 0.5, 960, 770)
    x = square(f, t, 0.5) * 0.4 + sine(f, t)
    return lowpass(x, 3000)


def sfx_alert():
    t = t_axis(0.35)
    n = len(t)
    a = square(np.where(t < 0.1, 880, 1320), t, 0.25) * env_exp(n, 5)
    return lowpass(a, 4000)


def sfx_question():
    t = t_axis(0.25)
    n = len(t)
    return sine(np.linspace(500, 820, n), t) * env_exp(n, 5)


def sfx_click():
    t = t_axis(0.05)
    return square(np.full(len(t), 1200), t, 0.3) * env_exp(len(t), 8)


def sfx_back():
    t = t_axis(0.08)
    return square(np.linspace(900, 500, len(t)), t, 0.3) * env_exp(len(t), 6)


def sfx_tick():
    t = t_axis(0.06)
    return bandpass(noise(len(t)), 2000, 6000) * env_exp(len(t), 10)


def sfx_sabotage():
    t = t_axis(0.5)
    n = len(t)
    ratchet = np.zeros(n)
    for k in range(6):
        s = int(k * 0.08 * SR)
        m = 500
        ratchet[s:s + m] += bandpass(noise(m), 1500, 5000) * env_exp(m, 9)
    return ratchet + 0.3 * sine(np.full(n, 140), t) * env_exp(n, 3)


def sfx_gulp():
    t = t_axis(0.4)
    n = len(t)
    x = np.zeros(n)
    for k in range(3):
        s = int(k * 0.12 * SR)
        m = int(0.1 * SR)
        tt = t[:m]
        x[s:s + m] += sine(np.linspace(250, 120, m), tt) * env_exp(m, 6)
    return x


def sfx_thud():
    t = t_axis(0.25)
    n = len(t)
    return sine(np.linspace(120, 45, n), t) * env_exp(n, 9) + lowpass(noise(n), 600) * env_exp(n, 14) * 0.6


def sfx_zap():
    t = t_axis(0.6)
    n = len(t)
    buzz = square(np.full(n, 110) + 30 * noise(n), t, 0.3) + bandpass(noise(n), 2000, 7000) * 0.6
    return buzz * env_exp(n, 4)


def sfx_phone():
    t = t_axis(0.8)
    n = len(t)
    ring = (sine(np.full(n, 440), t) + sine(np.full(n, 480), t)) * ((t % 0.4) < 0.25)
    return ring


def sfx_caught():
    t = t_axis(1.1)
    n = len(t)
    x = saw(np.linspace(300, 70, n), t) * env_exp(n, 2.5)
    return lowpass(x, np.linspace(4000, 300, n)) + sfx_thud_padded(n)


def sfx_thud_padded(n):
    y = np.zeros(n)
    th = sfx_thud()
    y[:len(th)] = th
    return y


def sfx_victory():
    notes = [523.25, 659.25, 783.99, 1046.5, 783.99, 1046.5]
    seg = []
    for i, f in enumerate(notes):
        d = 0.12 if i < 4 else 0.25
        t = t_axis(d)
        seg.append((square(np.full(len(t), f), t, 0.25) * 0.6 + sine(np.full(len(t), f), t)) * env_exp(len(t), 3))
    return np.concatenate(seg)


def sfx_gameover():
    notes = [392, 349.23, 311.13, 233.08]
    seg = []
    for f in notes:
        t = t_axis(0.22)
        seg.append(square(np.full(len(t), f), t, 0.5) * env_exp(len(t), 2))
    return lowpass(np.concatenate(seg), 2500)


def sfx_multikill():
    t = t_axis(0.5)
    n = len(t)
    f = np.where(t < 0.1, 660, np.where(t < 0.2, 880, 1320))
    return square(f, t, 0.25) * env_exp(n, 3)


def sfx_door():
    t = t_axis(0.3)
    n = len(t)
    return lowpass(noise(n), 900) * env_exp(n, 8) + sine(np.full(n, 90), t) * env_exp(n, 10)


def sfx_crowd_loop():
    """Gumaman kerumunan: banyak 'suku kata' formant acak."""
    dur = 6.0
    t = t_axis(dur)
    n = len(t)
    x = lowpass(noise(n), 500) * 0.3
    for _ in range(90):
        s = rng.integers(0, n - 4000)
        m = int(rng.uniform(0.08, 0.2) * SR)
        tt = t[:m]
        f0 = rng.uniform(110, 260)
        v = saw(f0 * (1 + 0.1 * np.sin(2 * np.pi * 3 * tt)), tt)
        v = bandpass(v, rng.uniform(400, 700), rng.uniform(900, 1600))
        v *= np.sin(np.pi * np.linspace(0, 1, m)) * rng.uniform(0.2, 0.6)
        x[s:s + m] += v
    f = 3000
    x[:f] = x[:f] * np.linspace(0, 1, f) + x[-f:] * np.linspace(1, 0, f)
    return x[:-f]


# ----------------------------------------------------------------------------- MUSIK
BPM = 124
BEAT = 60 / BPM
MSR = 22050


def kick(sr=MSR):
    t = np.arange(int(0.3 * sr)) / sr
    f = 50 + 120 * np.exp(-t * 35)
    ph = np.cumsum(f / sr)
    return np.sin(2 * np.pi * ph) * np.exp(-t * 9)


def hat(open_=False, sr=MSR):
    d = 0.18 if open_ else 0.04
    n = int(d * sr)
    return highpass(noise(n), 7000, sr) * env_exp(n, 4 if open_ else 9) * 0.5


def clap(sr=MSR):
    n = int(0.2 * sr)
    x = bandpass(noise(n), 900, 3000) * env_exp(n, 8)
    return x * 0.8


def note_freq(m):
    return 440 * 2 ** ((m - 69) / 12)


def synth_bass(m, dur, sr=MSR, cutoff=900):
    t = np.arange(int(dur * sr)) / sr
    f = np.full(len(t), note_freq(m))
    x = saw(f, t) * 0.6 + square(f * 0.5, t) * 0.4
    x = lowpass(x, cutoff * np.exp(-t * 6) + 150, sr)
    return x * np.minimum(1, (dur - t) / 0.02) * np.minimum(1, t / 0.005)


def synth_chord(ms, dur, sr=MSR):
    t = np.arange(int(dur * sr)) / sr
    x = np.zeros(len(t))
    for m in ms:
        for det in (-0.08, 0.08):
            x += saw(np.full(len(t), note_freq(m + det)), t)
    x = lowpass(x / (len(ms) * 2), 1800 * np.exp(-t * 5) + 300, sr)
    return x * np.exp(-t * 4)


def synth_lead(m, dur, sr=MSR):
    t = np.arange(int(dur * sr)) / sr
    x = square(np.full(len(t), note_freq(m)), t, 0.25)
    return lowpass(x, 3500, sr) * np.exp(-t * 7)


def place(buf, sample, at, gain=1.0):
    s = int(at * MSR)
    e = min(len(buf), s + len(sample))
    buf[s:e] += sample[:e - s] * gain


def music_party():
    bars = 8
    total = bars * 4 * BEAT
    n = int(total * MSR)
    drums = np.zeros(n)
    bass = np.zeros(n)
    keys = np.zeros(n)
    lead = np.zeros(n)
    k, hc, ho, cl = kick(), hat(), hat(True), clap()
    # Am - F - C - G (2 bar per chord di 8 bar)
    prog = [(57, [69, 72, 76]), (53, [65, 69, 72]), (48, [64, 67, 72]), (55, [67, 71, 74])]
    for b in range(bars):
        root, chord = prog[(b // 2) % 4]
        for beat in range(4):
            t0 = (b * 4 + beat) * BEAT
            place(drums, k, t0, 1.0)
            place(drums, ho, t0 + BEAT / 2, 0.5)
            place(drums, hc, t0 + BEAT / 4, 0.3)
            place(drums, hc, t0 + 3 * BEAT / 4, 0.3)
            if beat in (1, 3):
                place(drums, cl, t0, 0.7)
            # bass offbeat
            place(bass, synth_bass(root - 12, BEAT * 0.45), t0 + BEAT / 2, 0.8)
        # chord stab sinkop
        for off in (0.5, 1.5, 2.75):
            place(keys, synth_chord(chord, BEAT * 0.5), (b * 4 + off) * BEAT, 0.6)
        # arpeggio di 4 bar terakhir
        if b >= 4:
            arp = chord + [chord[1] + 12]
            for i in range(8):
                place(lead, synth_lead(arp[i % 4] + 12, BEAT * 0.4), (b * 4 + i * 0.5) * BEAT, 0.25)
    mix = drums * 0.9 + bass * 0.7 + keys * 0.5 + lead * 0.4
    return np.tanh(mix * 1.2)


def music_tense():
    bars = 8
    total = bars * 4 * BEAT
    n = int(total * MSR)
    drums = np.zeros(n)
    bass = np.zeros(n)
    pad = np.zeros(n)
    k, hc = kick(), hat()
    roots = [45, 45, 46, 46, 45, 45, 44, 44]  # A A Bb Bb A A Ab Ab (mencekam)
    for b in range(bars):
        for beat in range(4):
            t0 = (b * 4 + beat) * BEAT
            place(drums, k, t0, 1.0)
            for s in range(4):
                place(drums, hc, t0 + s * BEAT / 4, 0.25 if s % 2 else 0.4)
        for s in range(16):
            t0 = (b * 4) * BEAT + s * BEAT / 4
            place(bass, synth_bass(roots[b] - 12 + (12 if s % 4 == 3 else 0), BEAT * 0.22, cutoff=1400), t0, 0.7)
    # pad disonan
    t = np.arange(n) / MSR
    pad = (saw(np.full(n, note_freq(69)), t) + saw(np.full(n, note_freq(70.1)), t)) * 0.5
    pad = lowpass(pad, 700 + 400 * np.sin(2 * np.pi * t / total))
    # alarm stab tiap 2 bar
    for b in range(0, bars, 2):
        place(drums, synth_lead(81, BEAT * 0.8), b * 4 * BEAT, 0.35)
    mix = drums * 0.9 + bass * 0.8 + pad * 0.25
    return np.tanh(mix * 1.3)


def main():
    write_wav("stab", sfx_stab())
    write_wav("splat", sfx_splat())
    write_wav("scream_1", sfx_scream(320, 0.9, 1))
    write_wav("scream_2", sfx_scream(240, 0.8, 2))
    write_wav("scream_3", sfx_scream(420, 1.0, 3))
    write_wav("explosion", sfx_explosion())
    write_wav("fire_loop", sfx_fire_loop(), loop=True)
    write_wav("siren_loop", sfx_siren_loop(), loop=True)
    write_wav("alert", sfx_alert())
    write_wav("question", sfx_question())
    write_wav("ui_click", sfx_click())
    write_wav("ui_back", sfx_back())
    write_wav("tick", sfx_tick())
    write_wav("sabotage", sfx_sabotage())
    write_wav("gulp", sfx_gulp())
    write_wav("thud", sfx_thud())
    write_wav("zap", sfx_zap())
    write_wav("phone", sfx_phone())
    write_wav("caught", sfx_caught())
    write_wav("victory", sfx_victory())
    write_wav("gameover", sfx_gameover())
    write_wav("multikill", sfx_multikill())
    write_wav("door", sfx_door())
    write_wav("crowd_loop", sfx_crowd_loop(), loop=True)
    write_wav("music_party", music_party(), loop=True, sr=MSR)
    write_wav("music_tense", music_tense(), loop=True, sr=MSR)
    print("audio files:", len(os.listdir(OUT)))


if __name__ == "__main__":
    main()
