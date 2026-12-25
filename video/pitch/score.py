"""Music and sound effects for the pitch film, made from scratch in numpy, then mixed under the voice.

    python video/pitch/score.py <assets dir>     reads timeline.json, marks.json, voice.wav; writes mix.wav
"""
import json, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000; A = sys.argv[1]; TL = json.load(open(f"{A}/timeline.json", encoding="utf8")); M = json.load(open(f"{A}/marks.json")); L = TL["lines"]; DUR = TL["duration"]; N = int(DUR * SR) + SR; BEAT = 60 / TL["bpm"]; BAR = 4 * BEAT
rng = np.random.default_rng(11); music, fx, wet, echo = (np.zeros((N, 2)) for _ in range(4)); kicks = []
hz = lambda n: 440 * 2 ** ((n - 69) / 12)
T = lambda d: np.arange(int(d * SR)) / SR
flt = lambda x, f, kind, o=2: sosfilt(butter(o, f, kind, fs=SR, output="sos"), x)
low, high, band = lambda x, f: flt(x, f, "lowpass"), lambda x, f: flt(x, f, "highpass"), lambda x, a, b: flt(x, [a, b], "bandpass")
def put(bus, t, x, g=1.0, pan=0.0, send=.2, delay=0.0):
    i = int(t * SR)
    if i < 0: x, i = x[-i:], 0
    x = x[:max(0, N - i)]; s = np.stack([x * g * np.cos((pan + 1) * np.pi / 4), x * g * np.sin((pan + 1) * np.pi / 4)], 1) * 1.414
    bus[i:i + len(x)] += s; wet[i:i + len(x)] += s * send; echo[i:i + len(x)] += s * delay

# --- instruments
def bell(n, d=2.2, b=1.0): t, f = T(d), hz(n); return (np.sin(2 * np.pi * f * t) * np.exp(-t * 2.6) + .32 * b * np.sin(2 * np.pi * f * 2.001 * t) * np.exp(-t * 4.5) + .2 * b * np.sin(2 * np.pi * f * 4.02 * t) * np.exp(-t * 12)) * np.minimum(1, t / .002)
def keys(n, d=1.4, b=1.0): t, f = T(d), hz(n); m = np.sin(2 * np.pi * f * t) * 1.6 * b * np.exp(-t * 7); return np.sin(2 * np.pi * f * t + m) * np.exp(-t * 2.8) * np.minimum(1, t / .003) * np.minimum(1, (d - t) / .05)  # electric piano
def pluck(n, d=.7, b=1.0):
    t, f = T(d), hz(n); x = np.zeros(len(t))
    for det in (-.05, .06):
        for h in range(1, 14): x += np.sin(2 * np.pi * f * 2 ** (det / 12) * h * t + h) / h * np.exp(-t * (3 + h * 1.5 / b))
    return x * np.minimum(1, t / .003) * np.minimum(1, (d - t) / .04) * .5
def pad(notes, d, cut=1000, att=.8, rel=1.2, move=.3):
    t = T(d); x = np.zeros((len(t), 2))
    for n in notes:
        for k in range(6): f = hz(n) * (1 + (k - 2.5) * .0019); ph = rng.uniform(0, 6.28); w = sum(np.sin(2 * np.pi * f * h * t + ph * h) / h ** 1.25 for h in range(1, 8)); x[:, k % 2] += w; x[:, (k + 1) % 2] += .3 * w
    e = np.minimum(1, t / att) * np.minimum(1, (d - t) / rel) * (1 - move * .5 + move * .5 * np.sin(2 * np.pi * .18 * t)); return np.stack([low(x[:, c], cut) for c in (0, 1)], 1) * e[:, None] / (len(notes) * 5)
def sub(n, d): t = T(d); f = hz(n); return np.tanh(1.4 * (np.sin(2 * np.pi * f * t) + .18 * np.sin(4 * np.pi * f * t))) * np.minimum(1, t / .01) * np.minimum(1, (d - t) / .06)
def kick(): t = T(.42); return np.sin(2 * np.pi * np.cumsum(47 + 125 * np.exp(-t * 38)) / SR) * np.exp(-t * 8.5) + .16 * high(rng.normal(size=len(t)), 2500) * np.exp(-t * 220)
def clap(): t = T(.3); e = sum(np.exp(-np.maximum(0, t - k) * 70) * (t >= k) for k in (0, .011, .022)) * .4 + .3 * np.exp(-t * 17); return band(rng.normal(size=len(t)), 950, 5200) * e
def hat(d=.05): t = T(d); return high(rng.normal(size=len(t)), 7800) * np.exp(-t * 4.2 / d)
def boom(d=2.0, f0=130, f1=36): t = T(d); return np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t * 15)) / SR) * np.exp(-t * 2.4)
def tick(f=2400, d=.045): t = T(d); return (np.sin(2 * np.pi * f * t) + .3 * rng.normal(size=len(t))) * np.exp(-t * 150)
def popp(f=520): t = T(.13); return np.sin(2 * np.pi * np.cumsum(f * (1 + .9 * np.exp(-t * 55))) / SR) * np.exp(-t * 34) * np.minimum(1, t / .001)  # a bubble arriving
def click(): t = T(.06); return (np.sin(2 * np.pi * 1700 * t) * np.exp(-t * 190) + .5 * high(rng.normal(size=len(t)), 3000) * np.exp(-t * 330) + .8 * np.sin(2 * np.pi * 210 * t) * np.exp(-t * 90))
def whoosh(d, lo=220, hi=5200, peak=.6):
    n = int(d * SR); x = rng.normal(size=n); u = np.arange(n) / n; e = np.where(u < peak, (u / peak) ** 2.2, ((1 - u) / (1 - peak)) ** 1.6); k = np.clip(u / peak, 0, 1)
    return e * (band(x, lo, lo * 3) * (1 - k) + band(x, lo * 3, hi * .6) * np.sin(np.pi * k * .8 + .3) + band(x, hi * .5, hi) * k ** 2)
def bed(a, b, notes, g=.5, cut=1100, att=.5, rel=.7): p = pad(notes, max(.3, b - a), cut, att, rel); i = int(max(0, a) * SR); p = p[:N - i]; music[i:i + len(p)] += p * g; wet[i:i + len(p)] += p * g * .3
up = lambda a, q=1: np.ceil(a / (BEAT * q) - .02) * BEAT * q  # the next beat

# --- the band: D major, four chords, one a bar
CH = {"D": ([62, 66, 69, 73, 76], 38), "Bm": ([59, 62, 66, 69, 73], 35), "G": ([59, 62, 67, 69, 74], 31), "A": ([57, 62, 64, 69, 73], 33), "Em": ([59, 64, 67, 71, 74], 28)}
RIFF = [(0, 0), (3, 2), (6, 4), (8, 1), (10, 3), (14, 2)]
def band_(a, b, prog=("D", "Bm", "G", "A"), drums=2, riff=1.0, chords=1.0, bass=1.0, first=0):
    s = up(a); k = first * 16
    while s < b - .04:
        notes, root = CH[prog[(k // 16) % len(prog)]]; q = k % 16
        if chords and q in (0, 6, 11): [put(music, s + .004 * i, keys(n, .9 if q else 1.5), .058 * chords * (1 if q == 0 else .7), -.5 + .25 * i, .35, .12) for i, n in enumerate(notes)]
        for w, i in RIFF:
            if riff and q == w: put(music, s, pluck(notes[i % 5] + 12, .45, .9), .05 * riff, .55 * np.sin(k * 1.7), .3, .4)
        if bass and q in (0, 3, 8, 11): put(music, s, sub(root + 12 * (q == 11), BEAT * (.68 if q in (0, 8) else .42)), .19 * bass, 0, 0)
        if drums and q % 8 == 0 or drums > 1 and q == 10: put(music, s, kick(), .46, 0, .02); kicks.append(s)
        if drums and q % 8 == 4: put(music, s, clap(), .17 if drums > 1 else .1, .08, .3)
        if drums > 1 and q % 2 == 0: put(music, s + (.012 if q % 4 else 0), hat(.03 if q % 4 == 0 else .07), .05 if q % 4 == 0 else .075, -.25, .05)
        s += BEAT / 4; k += 1

w = lambda i: L[i]["words"]
def land(t, g=1.0, notes=(50, 57, 62, 66, 69)): put(fx, t, boom(), .8 * g, 0, .2); put(fx, t, band(rng.normal(size=int(.5 * SR)), 90, 3000) * np.exp(-T(.5) * 16), .55 * g, 0, .5); [put(fx, t, bell(n + 12, 2.8), .1 * g, -.5 + .25 * i, .6) for i, n in enumerate(notes)]

# 1. the call: a low note, a slow pulse, words that change mouths
fly, real = M["fly"], M["real"]; bed(-.1, real + .15, [26, 38, 45, 50], 1.5, 380, 1.2, .3); put(fx, .1, popp(330), .5, 0, .4)
for s in np.arange(up(.6), real - .4, BEAT * 2): put(music, s, boom(.55, 74, 42), .34, 0, .05); put(music, s + .2, boom(.42, 64, 40), .2, 0, .05)
[put(fx, s - .03, pluck([50, 53, 57, 53, 58][i % 5], 1.4, .5), .055, .5 * np.sin(i), .5, .3) for i, s in enumerate(w("scam")[8:13])]
put(fx, fly - .5, popp(560), .42, -.4, .3); put(fx, fly - .1, whoosh(.95, 300, 5200, .55), .3, .2, .3); [put(fx, fly + .5 + i * .05, popp(420 + 40 * i), .16, .1 + .1 * i, .3) for i in range(5)]
put(fx, M["thread"] - .05, whoosh(.8, 900, 7000, .85), .14, .3, .4); put(fx, M["thread"] + .65, boom(1.2, 84, 35), .5, .3, .3); [put(fx, M["thread"] + .65, bell(n, 2.6, 1.5), .06, .3, .6) for n in (56, 62, 63)]

# 2. it is real: light, then the money starts to slide
app, save = M["app"], M["save"]; land(real + .02, .55, (47, 54, 59, 62, 66)); bed(real, save + .1, [47, 54, 59, 62, 66], .8, 1500, .05); hat0 = L["hatinh"]["at"]
for i, s in enumerate(np.arange(up(real + .4), save - .1, BEAT)): put(music, s, keys([66, 69, 73, 71, 74, 69][i % 6], 1.8), .1, .3 * (-1) ** i, .4, .35)
d = save - hat0 - 1.2; t = T(d); put(fx, hat0 + 1.2, np.sin(2 * np.pi * np.cumsum(500 * (1 - t / d) ** 1.6 + 60) / SR) * (t / d) ** 1.4 * np.minimum(1, (d - t) / .03), .13, .3, .3); put(fx, hat0 + 1.2, whoosh(d + .05, 200, 4200, .96), .3, .4, .2)
land(save, .85); bed(save, app + .2, [50, 57, 62, 66, 69], 1.0, 1900, .03, .5); [put(music, save + BEAT * (1 + i), keys(n, 2.0), .11, .2 * (-1) ** i, .4, .35) for i, n in enumerate((74, 78, 81, 78))]

# 3. nobody there: one note, a tap
wait = M["wait"]; bed(app - .1, wait + .3, [43, 50, 57, 62], .85, 900, .6, .5); put(fx, app - .15, whoosh(1.0, 200, 4200, .5), .3, .3, .3); [put(music, s, bell(n, 3, .5), .09, p, .7, .3) for s, n, p in ((up(app + .5), 74, -.3), (up(app + 1.7), 69, .3), (up(app + 2.6), 71, 0))]; put(fx, M["sendAt"], click(), .5, .45, .15); put(fx, M["sendAt"] + .2, whoosh(.4, 500, 4200, .4), .13, .45, .1)

# 4. twenty-four ticks, then the caller again
fill, line, hold = M["fill"], M["line"], M["hold"]; bed(wait, line + .3, [47, 54, 59, 62], .8, 1200, .4, .5); SC = [59, 62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86]
for i in range(24): put(fx, wait + .25 + i * .016, tick(1500 + 40 * i), .06, -.7 + .06 * i, .2); s = fill - .55 + i * .034; put(fx, s, bell(SC[i // 2], .9, .8), .055, -.7 + .06 * i, .5); put(fx, s, tick(1900), .07, -.7 + .06 * i, .1)
land(fill + .32, .45, (47, 54, 59, 62, 66)); stop = M["beforeHold"]; bed(line - .1, stop + .06, [26, 38, 41, 45], 1.5, 420, .3, .03); put(fx, line, boom(1.8, 86, 34), .6, 0, .3)
for i, s in enumerate(np.arange(up(line + .3), stop - .1, BEAT)): put(fx, s, tick(1400 if i % 2 else 1900, .06), .2, .3 * (-1) ** i, .3); put(music, s, boom(.5, 76, 42), .34, 0, .05)
d = stop - line - .5; t = T(d); put(fx, line + .5, band(rng.normal(size=len(t)), 700, 5200) * (t / d) ** 2.4 * np.minimum(1, (d - t) / .01), .11, 0, .1)
put(fx, hold - .3, whoosh(.32, 300, 6000, .95), .34, 0, .05); h2 = w("hold")[1]; land(hold - .02, 1.0); land(h2, 1.1, (54, 57, 62, 66, 74))

# 5. the name, then the band comes in
logo, same, ask, beat = M["logo"], M["same"], M["ask"], M["beat"]; put(fx, logo - .15, whoosh(.9, 260, 5200, .5), .3, 0, .3); [put(fx, logo + .45 + i * .07, bell(n, 3), .12, -.4 + .2 * i, .7) for i, n in enumerate((62, 66, 69, 74, 78))]; bed(h2 + .1, up(same - .5) + .2, [50, 57, 62, 66, 69], 1.0, 1700, .1, .3)
g0 = up(same - .6); band_(g0, ask - .1, drums=1, riff=.7); put(fx, same - .25, whoosh(.9, 220, 4200, .55), .3, -.3, .2); put(fx, same - .1, whoosh(.9, 220, 4200, .55), .3, .3, .2)
for a, p in ((same + .45, -.4), (w("same")[2] - .02, -.4), (w("same")[2] + .07, .4), (w("same")[2] + .75, 0), (w("same")[2] + 1.25, 0)): put(fx, a, popp(500 if a == same + .45 else 620), .3, p, .2)
hoa, lan = M["hoa"], M["lan"]; put(fx, hoa + .05, whoosh(.9, 300, 3800, .5), .2, .4, .2); put(fx, lan - .05, whoosh(1.0, 300, 3800, .5), .22, -.4, .2); [put(fx, w("hoa")[4], bell(n, 2), .15, .3, .5) for n in (74, 81)]; put(fx, w("hoa")[2] - .1, popp(480), .3, .3, .2); put(fx, w("stranger")[2] - .1, popp(480), .3, -.3, .2)
v = w("stranger")[7] - .1; put(fx, v, boom(1.4, 96, 38), .6, -.2, .3); [put(fx, v, bell(n, 1.8, 1.6), .11, -.2, .5) for n in (57, 58, 64)]
put(fx, ask + .2, whoosh(.8, 200, 5200, .6), .32, .2, .3); bed(ask, beat + .2, [43, 50, 55, 59, 62, 69], 1.05, 1300, .3, .4); land(w("ask")[0] - .05, .5, (43, 50, 59, 62, 69)); [put(music, up(ask + 1.0) + i * BEAT, keys(n, 2.2), .09, .25 * (-1) ** i, .5, .4) for i, n in enumerate((74, 71, 69, 66, 67, 69))]; put(fx, M["tapDeny"], click(), .6, .3, .15)

# 6. go on, beat it: the band at full strength, one more hit for each piece of evidence
page, trio, test = M["page"], M["trio"], M["test"]; band_(beat, page - .05, ("Bm", "G", "D", "A"), 2, 1.0, 1.1, 1.1); put(fx, beat - .1, whoosh(.6, 300, 4800, .5), .28, -.4, .2)
put(fx, M["hitAt"], kick(), .8, .4, .2); put(fx, M["hitAt"], band(rng.normal(size=int(.2 * SR)), 200, 1800) * np.exp(-T(.2) * 40), .5, .3, .2); put(fx, M["offAt"], click(), .75, -.1, .15); put(fx, M["splitAt"], band(rng.normal(size=int(.18 * SR)), 700, 7000) * np.exp(-T(.18) * 40), .4, -.4, .3); put(fx, M["splitAt"], popp(300), .4, -.4, .2)
for a, ns in ((M["e2"], (66, 73)), (M["e3"], (69, 78))): put(fx, a, whoosh(.45, 500, 5200, .7), .24, .2, .1); put(fx, a + .36, kick(), .6, .4, .1); [put(fx, a + .36, bell(n + 12, 2), .13, .4, .5) for n in ns]
put(fx, page - .1, whoosh(1.0, 200, 5200, .55), .36, 0, .3); land(page + .5, .6); band_(page + .3, trio - .1, ("D", "A"), 1, .6, 1.0, 1.0); [put(fx, page + .5 + .07 * i, popp(540 + 90 * i), .26, -.4, .2) for i in range(3)]; put(fx, M["pickAt"], click(), .75, .4, .15); put(fx, M["okAt"], click(), .75, .4, .15); [put(fx, M["okAt"] + .12 + .06 * i, bell(n, 2.4), .13, .3, .5) for i, n in enumerate((74, 78, 81))]

# 7. three jobs, three chords
tw = M["trioW"]
for a, b, ns in ((tw[0], tw[3], (55, 59, 62, 66, 69)), (tw[3], tw[9], (57, 61, 64, 69, 71)), (tw[9], test, (50, 57, 62, 66, 73))): land(a, .5, ns); bed(a, b + .15, [n - 12 for n in ns[:2]] + list(ns), .9, 1700, .03, .2)
[put(fx, tw[3] + .25 + .2 * i, tick(1500 + 300 * i), .3, .4, .2) for i in range(3)]; put(fx, tw[11] + .42, click(), .75, .5, .15); [put(fx, tw[11] + .5, bell(n, 2), .13, .5, .5) for n in (81, 86)]

# 8. twenty-nine, five, twenty-one
rest, need = M["rest"], M["need"]; bed(test - .05, M["five"] + .1, [47, 54, 59, 62], .9, 900, .3, .3); [put(fx, test + .14 + .02 * i, popp(300 + 9 * i), .09, np.sin(i), .3) for i in range(29)]; [put(music, s, boom(.5, 74, 43), .3, 0, .05) for s in np.arange(up(test + .4), M["twentyone"] - .3, BEAT * 2)]
[put(fx, M["five"] + .05 * i, bell(59 + 2 * i, 1.0, .6), .15, -.5 + .2 * i, .4) for i in range(5)]; x = M["twentyone"]; put(fx, x - .5, whoosh(.55, 400, 6000, .95), .26, 0, .1); [put(fx, x + .042 * i, bell(SC[i // 2] + 12 * (i % 2), 1.4, .8), .1, -.7 + .07 * i, .5) for i in range(21)]; land(x + .9, .9); band_(x, rest + .1, ("D", "A"), 2, 1.0, 1.1, 1.1)
bed(rest - .1, need + .1, [43, 50, 57, 59, 62], .95, 1300, .2, .3); [put(music, s, keys([74, 71, 69, 66, 67, 71, 74, 78][i % 8], 1.8), .09, .3 * (-1) ** i, .45, .4) for i, s in enumerate(np.arange(up(rest + .3), need - .2, BEAT))]
tools = M["tools"]; band_(tools + .1, need - .1, ("G", "D"), 1, .5, .9, .9); put(fx, tools - .1, whoosh(.8, 260, 4600, .5), .28, 0, .3)
for i, (s, n) in enumerate(zip(M["toolW"], (74, 78, 81))): put(fx, s, bell(n, 2.4), .17, -.5 + .5 * i, .5); put(fx, s, popp(420 + 90 * i), .3, -.5 + .5 * i, .2)

# 9. warnings pile up, everything stops, one question
clear, one, end = M["clear"], M["one"], M["end"]; bed(need, clear + .25, [26, 38, 41, 44], 1.2, 480, .3, .15)
for i in range(8): s = M["warn"] + .19 * i; put(fx, s, boom(.4, 150, 60), .34, .4 * (-1) ** i, .1); put(fx, s, bell([81, 80, 82, 79, 81, 78, 82, 80][i], .7, 2), .1, .5 * (-1) ** i, .25)
put(fx, clear - .05, whoosh(.55, 200, 3000, .35), .34, 0, .3); [put(fx, one + .02 + .05 * i, bell(n, 3.2, .7), .19, -.2 + .2 * i, .8) for i, n in enumerate((69, 74, 78))]; bed(one, end + .1, [50, 57, 62, 66], .9, 1200, .1, .3)

# 10. the name again
put(fx, end - .35, whoosh(.6, 260, 6000, .75), .4, 0, .2); land(w("end")[0] - .02, 1.05); bed(end + .15, DUR, [38, 50, 57, 62, 66, 69, 73], 1.35, 2100, .2, 2.4)
for i, n in enumerate((62, 66, 69, 73, 74, 78, 81, 86)): put(fx, w("end")[0] + .1 + i * BEAT / 4, bell(n, 3), .11, -.5 + .14 * i, .8, .2)
s = up(w("end")[2] - .3); band_(s, DUR - 2.0, ("G", "D"), 1, .5, .9, .9); land(up(L["end"]["at"] + L["end"]["dur"] + .1), .7, (50, 57, 62, 69, 74))

# --- echo, room, pumping, ducking under the voice, master
dl = int(BEAT * .75 * SR); e = echo.copy(); acc = np.zeros_like(echo)
for k in range(1, 6): e = np.roll(e, dl, 0)[:, ::-1] * .52; e[:dl * k] = 0; acc += np.stack([low(e[:, c], 3600) for c in (0, 1)], 1)
music += acc; t = T(2.4); ir = np.stack([band(rng.normal(size=len(t)), 240, 7000) * np.exp(-t * 3.1) for _ in (0, 1)], 1); ir[:int(.014 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0)); room = np.stack([fftconvolve(wet[:, c], ir[:, c])[:N] for c in (0, 1)], 1)
pump = np.ones(N)
for s in kicks: i = int(s * SR); n = int(.26 * SR); u = np.arange(n) / n; j = min(n, N - i); pump[i:i + j] = np.minimum(pump[i:i + j], (.62 + .38 * u ** .8)[:j])
gate = np.ones(N); gate[int((M["beforeHold"] + .04) * SR):int((hold - .33) * SR)] = 0; gate = np.convolve(gate, np.ones(1600) / 1600, "same")  # the held breath
voice, _ = sf.read(f"{A}/voice.wav"); v = np.zeros((N, 2)); v[:min(N, len(voice))] = voice[:N]
env = np.convolve((np.abs(v).max(1) > .012).astype(float), np.ones(int(.09 * SR)) / int(.09 * SR), "same"); env = np.clip(env * 2, 0, 1); hn = np.hanning(int(.24 * SR)); env = np.convolve(env, hn / hn.sum(), "same")
back = (music * pump[:, None] * (1 - .68 * env)[:, None] + fx * (1 - .5 * env)[:, None] + room * .4 * (1 - .6 * env)[:, None]) * gate[:, None]
mix = back * .6 + v * 1.0; fade = np.clip((DUR - np.arange(N) / SR) / .6, 0, 1); mix = np.tanh(mix * .82 * fade[:, None])[:int(DUR * SR)]; mix *= .89 / np.abs(mix).max(); sf.write(f"{A}/mix.wav", mix, SR, subtype="PCM_24")
vb, bb = v[env > .5], back[env > .5] * .6; print("speech over music", round(20 * np.log10(np.sqrt((vb ** 2).mean()) / np.sqrt((bb ** 2).mean())), 1), "dB, peak of the bed", round(float(np.abs(back).max()), 2))
