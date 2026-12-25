"""Music and sound effects for the film, made from scratch in numpy, then mixed under the voice.

    python video/film3d/score.py <assets dir>     reads timeline.json, marks.json, voice.wav; writes mix.wav
"""
import json, os, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000; A = sys.argv[1]; TL = json.load(open(f"{A}/timeline.json", encoding="utf8")); M = json.load(open(f"{A}/marks.json")); DUR = TL["duration"]; N = int(DUR * SR) + SR; BEAT = 60 / TL["bpm"]
rng = np.random.default_rng(7); music, fx, wet = (np.zeros((N, 2)) for _ in range(3))
hz = lambda n: 440 * 2 ** ((n - 69) / 12)
T = lambda d: np.arange(int(d * SR)) / SR
band = lambda x, lo, hi: sosfilt(butter(2, [lo, hi], "bandpass", fs=SR, output="sos"), x)
low = lambda x, f: sosfilt(butter(2, f, "lowpass", fs=SR, output="sos"), x)
high = lambda x, f: sosfilt(butter(2, f, "highpass", fs=SR, output="sos"), x)

def put(bus, t, x, g=1.0, pan=0.0, send=.25):
    i = int(t * SR)
    if i < 0: x, i = x[-i:], 0
    x = x[:max(0, N - i)]; s = np.stack([x * g * np.cos((pan + 1) * np.pi / 4), x * g * np.sin((pan + 1) * np.pi / 4)], 1) * 1.414
    bus[i:i + len(x)] += s; wet[i:i + len(x)] += s * send

# --- instruments
def mallet(n, d=1.6, bright=1.0):
    t, f = T(d), hz(n); return (np.sin(2 * np.pi * f * t) * np.exp(-t * 3.2) + .28 * bright * np.sin(2 * np.pi * f * 3.98 * t) * np.exp(-t * 11) + .1 * bright * np.sin(2 * np.pi * f * 9.6 * t) * np.exp(-t * 28)) * np.minimum(1, t / .002)
def pluck(n, d=1.8, damp=.996, soft=.5):
    p = int(SR / hz(n)); b = rng.uniform(-1, 1, p); b = low(np.tile(b, 3), 900 + 5200 * soft)[p:2 * p]; out = np.empty(int(d * SR)); 
    for i in range(0, len(out), p):
        k = min(p, len(out) - i); out[i:i + k] = b[:k]; b = damp * (.5 * b + .5 * np.roll(b, 1))
    return out / (np.abs(out).max() + 1e-9)
def pad(notes, d, cut=900, att=1.2, rel=1.5):
    t = T(d); x = np.zeros((len(t), 2))
    for n in notes:
        for k in range(5):
            f = hz(n) * (1 + (k - 2) * .0022); ph = rng.uniform(0, 6.28); w = sum(np.sin(2 * np.pi * f * h * t + ph * h) / h ** 1.35 for h in range(1, 7)); x[:, k % 2] += w; x[:, (k + 1) % 2] += .35 * w
    e = np.minimum(1, t / att) * np.minimum(1, (d - t) / rel); return np.stack([low(x[:, c], cut) for c in (0, 1)], 1) * e[:, None] / (len(notes) * 5)
def bass(n, d): t = T(d); f = hz(n); return np.tanh(1.6 * (np.sin(2 * np.pi * f * t) + .25 * np.sin(4 * np.pi * f * t))) * np.minimum(1, t / .008) * np.minimum(1, (d - t) / .05) * np.exp(-t * .9)
def boom(d=1.8, f0=120, f1=38): t = T(d); return np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t * 16)) / SR) * np.exp(-t * 2.7)
def slam(d=.5, lo=90, hi=3400): t = T(d); return band(rng.normal(size=len(t)), lo, hi) * np.exp(-t * 17)
def thud(g=1.0): t = T(.4); return g * (np.sin(2 * np.pi * np.cumsum(70 + 110 * np.exp(-t * 42)) / SR) * np.exp(-t * 13) + .25 * band(rng.normal(size=len(t)), 300, 2600) * np.exp(-t * 60))
def tick(f=2600, d=.05): t = T(d); return (np.sin(2 * np.pi * f * t) + .4 * rng.normal(size=len(t))) * np.exp(-t * 130)
def whoosh(d, lo=250, hi=5200, peak=.6):
    n = int(d * SR); x = rng.normal(size=n); u = np.arange(n) / n; e = np.where(u < peak, (u / peak) ** 2.2, ((1 - u) / (1 - peak)) ** 1.6); a, b, c = band(x, lo, lo * 3), band(x, lo * 3, hi * .6), band(x, hi * .5, hi); k = np.clip(u / peak, 0, 1); return e * (a * (1 - k) + b * np.sin(np.pi * np.clip(k, 0, 1) * .8 + .3) + c * k ** 2)
def snap(): t = T(.22); return high(rng.normal(size=len(t)), 1800) * np.exp(-t * 95) + .5 * np.sin(2 * np.pi * np.cumsum(900 * np.exp(-t * 30) + 120) / SR) * np.exp(-t * 30)

# --- the hits everything hangs on
def hit(t, g=1.0, n=62):
    put(fx, t, boom(), .85 * g, 0, .25); put(fx, t, slam(), .8 * g, 0, .5); put(fx, t, mallet(n, 2.4), .3 * g, -.1, .6); put(fx, t, mallet(n + 7, 2.4), .22 * g, .15, .6); put(fx, t - .34, whoosh(.36, 400, 7000, .92), .3 * g, 0, .1)
hit(M["h1"], 1.0, 62); hit(M["h2"], 1.12, 66)

# 1. the strings: D minor, dark, one plucked string for every word the scammer gives away
h1 = M["h1"]; dr = pad([26, 38, 45], h1 - .45, 420, 1.0, .12); music[:len(dr)] += dr * 1.5
for k, s in enumerate(M["scamW"]): put(fx, s - .02, pluck([50, 53, 57, 58, 57][k], 2.6, .997, .4), .5, -.4 + .2 * k, .5); put(fx, s - .3, whoosh(.34, 500, 3600, .9), .11, 0, .1)
for k, s in enumerate(M["lanW"]): put(fx, s, pluck([50, 53, 57, 58, 62][k], 2.2, .996, .35), .34, .4 - .2 * k, .5)
for s in np.arange(.3, M["freeze"] - .3, 1.25): put(fx, s, band(rng.normal(size=int(.16 * SR)), 260, 700) * np.hanning(int(.16 * SR)), .07, rng.uniform(-.5, .5), .4)  # wood creaks
for s in np.arange(1.25, M["freeze"] - .2, BEAT * 2): put(music, s, boom(.5, 70, 44), .28, 0, .05); put(music, s + .19, boom(.4, 62, 42), .17, 0, .05)

# 2 onwards: D major, 96 beats a minute, an arpeggio that grows; chords by chapter
CH = {"D": ([50, 57, 62, 66, 69, 74], 38), "Bm": ([47, 54, 59, 62, 66, 71], 35), "G": ([43, 50, 55, 59, 62, 67], 31), "A": ([45, 52, 57, 61, 64, 69], 33), "Em": ([52, 55, 59, 64, 67, 71], 28), "F#m": ([42, 49, 54, 57, 61, 66], 30)}
def groove(a, b, prog, level=1.0, drums=1, bright=1.0, bars=1):
    s = np.ceil(a / BEAT - .01) * BEAT; k = 0
    while s < b - .05:
        notes, root = CH[prog[int(k // (16 * bars)) % len(prog)]]; q = k % 16
        if q in (0, 3, 6, 8, 11, 14): put(music, s, mallet(notes[[0, 2, 4, 3, 5, 2][(0, 3, 6, 8, 11, 14).index(q)]] + 12, 1.1, bright), .125 * level, [-.5, .3, -.2, .5, 0, -.35][(0, 3, 6, 8, 11, 14).index(q)], .5)
        if drums > 1 and q % 2: put(music, s, mallet(notes[(k * 5) % 6] + 24, .5, .6), .035 * level, .6 * np.sin(k), .6)
        if q in (0, 6, 10): put(music, s, bass(root, BEAT * (1.4 if q == 0 else .8)), .2 * level, 0, 0)
        if drums and q in (0, 8) + ((10,) if drums > 1 else ()): put(music, s, thud(), .34 * level, 0, .03)
        if drums and q in (4, 12): put(music, s, band(rng.normal(size=int(.14 * SR)), 1100, 6500) * np.exp(-T(.14)[:int(.14 * SR)] * 34), .15 * level, .1, .2)
        if drums > 1 and q % 4 == 2: put(music, s, high(rng.normal(size=int(.05 * SR)), 7000) * np.exp(-T(.05)[:int(.05 * SR)] * 90), .055 * level, -.3, .05)
        s += BEAT / 4; k += 1
def bed(a, b, notes, g=.5, cut=1100, att=.5, rel=.6): p = pad(notes, b - a, cut, att, rel); i = int(a * SR); p = p[:N - i]; music[i:i + len(p)] += p * g; wet[i:i + len(p)] += p * g * .3
bed(M["h2"] + .1, M["enterB"] + .4, [50, 57, 62, 66], .8, 1300, .05)
groove(M["enterB"] - .4, M["stop"], ["D", "Bm", "G"], .8, 1)
stream = high(rng.normal(size=int((M["stop"] - M["enterB"] + .6) * SR)), 2600) * (rng.random(int((M["stop"] - M["enterB"] + .6) * SR)) < .012); tt = np.arange(len(stream)) / SR; put(fx, M["enterB"] - .6, stream * np.minimum(1, tt / 1.2), .55, -.2, .15)  # the river of tiles
put(fx, M["stop"], slam(.3, 200, 5000), .5, -.2, .4); put(fx, M["form"] - .1, whoosh(1.3, 300, 5200, .55), .34, 0, .3)
for i in range(60): put(fx, M["form"] + .35 + 1.1 * rng.random() ** .7, tick(rng.uniform(1800, 4200), .04), .05, rng.uniform(-.6, .6), .3)
[put(fx, M["form"] + 1.45, mallet(n, 2.4), .17, p, .7) for n, p in ((62, -.4), (69, 0), (74, .3), (78, .5))]; bed(M["form"] + 1.2, M["drain"] + .3, [43, 55, 59, 62], .75, 1200, .4)
groove(M["form"] + 1.45, M["drain"], ["G", "A"], .6, 0)
d = M["dive"] - M["drain"] + .9; put(fx, M["drain"] - .1, whoosh(d, 180, 4200, .8), .55, .2, .3); t = T(d); put(fx, M["drain"], np.sin(2 * np.pi * np.cumsum(420 * (1 - t / d) ** 2 + 45) / SR) * (t / d) * np.minimum(1, (d - t) / .1), .2, 0, .3)

# 3. twenty-four hours, then the cord
tC, up, full, shut = M["tC"], M["up"], M["full"], M["shut"]; put(fx, tC, boom(2.4, 90, 34), .55, 0, .4); bed(tC - .2, up + .3, [35, 47, 54, 59, 62], 1.0, 800, .6)
for i, s in enumerate(np.arange(np.ceil(tC / BEAT) * BEAT, up, BEAT)): put(fx, s, tick(1500 if i % 2 else 2000, .06), .16, .3 * (-1) ** i, .4)
SC = [47, 50, 52, 54, 57, 59, 62, 64, 66, 69, 71, 74]
for i in range(24): s = up + (full - up) * i / 23; put(fx, s, thud(), .16, np.sin(i / 24 * 6.28) * .7, .2); put(fx, s, mallet(SC[i // 2] + 12 * (i % 2), 1.0), .1, np.sin(i / 24 * 6.28) * .7, .5)
hit(full + .28, .5, 59); bed(full + .1, shut - .05, [35, 42, 47, 50], 1.2, 520, .3, .1)
for s in np.arange(np.ceil((full + .9) / BEAT) * BEAT, shut - .2, BEAT * 1.5): put(fx, s, boom(.5, 74, 44), .46, 0, .1); put(fx, s + .2, boom(.4, 64, 42), .3, 0, .1)
t = T(2.4); buzz = band(np.sign(np.sin(2 * np.pi * 50 * t)) * .5 + rng.normal(size=len(t)) * .5, 900, 2600) * np.minimum(1, t / 1.6) ** 2 * np.minimum(1, (2.4 - t) / .05); put(fx, shut - 2.45, buzz, .07, .3, .2)
hit(shut + .02, 1.05, 62)

# 4. two people
op, a1, a2, tE = M["open"], M["aH1"], M["aH2"], M["tE"]; bed(shut + .1, op + .3, [50, 57, 62, 66, 69], .9, 1700, .04); put(fx, op - .1, whoosh(.9, 300, 5200, .5), .3, 0, .3)
groove(op + .3, M["hitL"] - .25, ["D", "G", "Bm", "A"], .85, 1)
[put(fx, M["dockH"], x, g, -.2, .4) for x, g in ((thud(), .5), (mallet(74, 1.6), .22), (mallet(81, 1.6), .18))]
[put(fx, M["hitL"], x, g, .2, .4) for x, g in ((thud(), .8), (slam(.3), .35), (mallet(51, 1.6, 2), .25), (mallet(57, 1.6, 2), .2))]; bed(M["hitL"], a1 - .1, [35, 47, 53, 56], .9, 700, .1, .1)
hit(a1, .95, 62); hit(a2, 1.05, 66); [put(fx, (a1 if i % 2 else a2) + .05 * rng.random(), snap(), .16, rng.uniform(-.6, .6), .3) for i in range(12)]; [put(fx, a1 + .75 + .4 * rng.random(), thud(), .1, rng.uniform(-.7, .7), .3) for i in range(12)]
put(fx, M["lift"], whoosh(.8, 400, 4200, .4), .2, 0, .3); bed(a2 + .1, tE, [43, 50, 55, 59, 62], .8, 1300, .3); put(fx, tE - .55, whoosh(1.0, 300, 6000, .55), .35, 0, .2)

# 5. every way round, one more note each time
groove(tE + .1, M["pg"], ["Bm", "G", "D", "A"], .95, 2)
for s, ns in ((M["s1"], (59, 66)), (M["s2"], (62, 69)), (M["s3"], (66, 74))): put(fx, s, thud(), .85, -.1, .15); [put(fx, s, mallet(n + 12, 1.8), .16, 0, .5) for n in ns]
put(fx, M["bang"], slam(.35, 150, 3000), .5, .2, .3); put(fx, M["flipT"] + .1, tick(900, .08), .5, .4, .2); put(fx, M["cutT"], snap(), .5, .4, .3)
put(fx, M["pg"] - .1, whoosh(.9, 300, 4600, .6), .3, 0, .3); put(fx, M["pg"] + .5, thud(), .6, 0, .2); bed(M["pg"], M["popT"][0] + .2, [43, 55, 59, 62, 66], .8, 1400, .3)
for s, n in zip(M["popT"], (62, 66, 69)): put(fx, s, thud(), .5, 0, .2); put(fx, s, mallet(n + 12, 1.8), .2, 0, .5); put(fx, s, mallet(n, 1.8), .2, 0, .5)
groove(M["popT"][0], M["f0"], ["D", "A"], .8, 1)

# 6. twenty-nine
f0, g0 = M["f0"], M["g0"]; [put(fx, f0 + .15 + .022 * i, mallet(SC[i % 12] + 12, .5, .5), .055, np.sin(i), .4) for i in range(29)]
groove(f0 + .6, M["sit"], ["G", "D"], .7, 1); groove(M["sit"], g0, ["D", "Bm", "G", "A"], 1.0, 2)
s1, s2 = M["sweep1"], M["sweep2"]; put(fx, s1[0] - .1, whoosh(s1[1] - s1[0] + .3, 300, 2600, .5), .16, 0, .2); [put(fx, s1[0] + (s1[1] - s1[0]) * (i + .5) / 5, mallet(50 + 2 * i, 1, .6), .16, -.5 + .25 * i, .4) for i in range(5)]
put(fx, s2[0] - .1, whoosh(s2[1] - s2[0] + .4, 300, 6000, .6), .42, 0, .3); [put(fx, s2[0] + (s2[1] - s2[0]) * (i + .5) / 21, mallet(SC[i // 2] + 12 + 12 * (i % 2), 1.3), .13, -.7 + .07 * i, .5) for i in range(21)]; hit(s2[1] + .1, .55, 62)

# 7. she needed one question: quiet, then the two bars, then the name
b1, b2 = M["b1"], M["b2"]; put(fx, g0 - .1, whoosh(1.2, 200, 3200, .5), .28, 0, .3); bed(g0, b1 - .05, [43, 50, 59, 62, 66], 1.0, 1000, .5, .15)
for i, s in enumerate(np.arange(np.ceil((g0 + .8) / BEAT) * BEAT, b1 - .1, BEAT)): put(music, s, mallet([74, 71, 69, 66, 67, 71][i % 6], 2.2, .5), .13, .2 * (-1) ** i, .7)
hit(b1, .95, 62); hit(b2, 1.1, 66); end = TL["lines"]["end"]["at"]; bed(b2 + .1, end + .1, [38, 50, 57, 62, 66], 1.0, 1500, .1, .5); bed(end - .3, DUR, [38, 50, 57, 62, 66, 69], 1.25, 1900, .4, 2.2)
for i, n in enumerate((62, 66, 69, 74, 78, 81)): put(fx, end - .05 + i * BEAT / 4, mallet(n, 3), .15, -.4 + .16 * i, .8)
put(fx, end + 1.75 * BEAT * 2, mallet(86, 3), .1, .2, .9); put(fx, end - .02, boom(2.4, 80, 37), .4, 0, .3)

# --- room, ducking, master
t = T(2.2); ir = np.stack([band(rng.normal(size=len(t)), 220, 6500) * np.exp(-t * 3.4) for _ in (0, 1)], 1); ir[:int(.012 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0)); room = np.stack([fftconvolve(wet[:, c], ir[:, c])[:N] for c in (0, 1)], 1)
gate = np.ones(N); i0, i1 = int((M["freeze"] + .05) * SR), int((M["h1"] - .36) * SR); gate[i0:i1] = .0; gate = np.convolve(gate, np.ones(2400) / 2400, "same")  # the held breath before the first hit
voice, _ = sf.read(f"{A}/voice.wav"); v = np.zeros((N, 2)); v[:min(N, len(voice))] = voice[:N]
env = np.convolve((np.abs(v).max(1) > .012).astype(float), np.ones(int(.09 * SR)) / int(.09 * SR), "same"); env = np.clip(env * 2, 0, 1); env = np.convolve(env, np.hanning(int(.22 * SR)) / np.hanning(int(.22 * SR)).sum(), "same")
back = (music * (1 - .74 * env)[:, None] + fx * (1 - .6 * env)[:, None] + room * .42 * (1 - .66 * env)[:, None]) * gate[:, None]
mix = back * .66 + v * .98; fade = np.clip((DUR - np.arange(N) / SR) / .5, 0, 1); mix = np.tanh(mix * .8 * fade[:, None])[:int(DUR * SR)]; mix *= .89 / np.abs(mix).max(); sf.write(f"{A}/mix.wav", mix, SR, subtype="PCM_24"); vb = v[env > .5]; bb = back[env > .5] * .66
print("speech over music", round(20 * np.log10(np.sqrt((vb * .98) ** 2).mean() / np.sqrt(bb ** 2).mean()), 1), "dB")
