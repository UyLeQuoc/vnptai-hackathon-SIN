"""Place the spoken lines on the beat, find when each word starts, and mix the voice track.

    python video/pitch/timeline.py <voice dir> <assets dir>     writes timeline.json and voice.wav
"""
import json, os, re, subprocess, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt

SR, HERE = 48000, os.path.dirname(os.path.abspath(__file__))
TEMPO = {"narrator": 1.05, "scammer": .98, "lan": .92}

def load(path, tempo):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-af", f"rubberband=tempo={tempo}:pitch=1" if RB else f"atempo={tempo}", "-ar", str(SR), "-ac", "1", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

RB = "rubberband" in subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout

def words(x, text):
    """Vietnamese has one syllable a word: split at the pauses, then share the time by syllables."""
    env = np.convolve(np.abs(x), np.ones(480) / 480, "same"); loud = env > env.max() * .06; on = np.where(loud)[0]; a, b = on[0], on[-1]
    phrases = [p.split() for p in re.split(r"[,.!?:]+", text) if p.strip()]; gaps, i = [], a
    while i < b:
        if not loud[i]:
            j = i
            while not loud[j]: j += 1
            if j - i > SR * .05: gaps.append((j - i, i, j))
            i = j
        else: i += 1
    weight = lambda w: 3.6 if w == "VNPT" else 1.7 if re.search(r"Second|Smart|AI", w) else 1.0  # V-N-P-T is read letter by letter
    total, acc, cut = sum(weight(w) for p in phrases for w in p), 0, []
    for p in phrases[:-1]:  # a long pause close to where the comma should be
        acc += sum(map(weight, p)); want = a + (b - a) * acc / total; left = [g for g in gaps if not cut or g[1] > cut[-1][1]]
        if left: cut.append(max(left, key=lambda g: g[0] / SR - .6 * abs((g[1] + g[2]) / 2 - want) / SR))
    if len(cut) < len(phrases) - 1: phrases, cut = [text.split()], []
    out, start = [], a
    for k, p in enumerate(phrases):
        stop = cut[k][1] if k < len(cut) else b; tot = sum(map(weight, p)); acc = 0
        for w in p: out.append((start + (stop - start) * acc / tot) / SR); acc += weight(w)
        if k < len(cut): start = cut[k][2]
    return out

if __name__ == "__main__":
    vdir, adir = sys.argv[1:3]; spec = json.load(open(os.path.join(HERE, "voice.json"), encoding="utf8")); beat = 60 / spec["bpm"]
    t, lines, clips = 0.0, {}, []
    for L in spec["lines"]:
        x = load(os.path.join(vdir, L["id"] + ".wav"), TEMPO[L["who"]] * L.get("tempo", 1)); x *= .5 / np.sqrt(np.mean(x[np.abs(x) > .02] ** 2)) * .35
        at = t + L["gap"]
        if L.get("beat"): at = np.ceil(at / (beat * L["beat"]) - .05) * beat * L["beat"]
        w = words(x, L["say"]); at -= w[0] if L.get("beat") else 0  # the first word, not the first sample, is on the beat
        n = len(L["say"].replace("!", " ").split()); assert len(w) >= 1
        lines[L["id"]] = {"at": round(at + w[0], 3), "dur": round(len(x) / SR - w[0] - .08, 3), "words": [round(at + v, 3) for v in w], "say": L["say"], "show": L.get("show", L["say"]), "en": L["en"], "caption": L.get("caption", "en"), "split": L.get("split")}
        clips.append((at, x, L["who"])); t = at + len(x) / SR - .08
    dur = np.ceil((t + spec["tail"]) * 30) / 30; mix = np.zeros((int(dur * SR) + SR, 2), np.float32)
    for at, x, who in clips:
        if who == "scammer":  # down the telephone
            y = sosfilt(butter(4, [380, 3100], "bandpass", fs=SR, output="sos"), x); y = np.tanh(y * 3.2) * .42; pan = (.8, 1.0)
        else:
            y = sosfilt(butter(2, 80, "highpass", fs=SR, output="sos"), x); y = np.tanh(y * 1.25) * .86; pan = (1, 1)
        i = int(at * SR); mix[i:i + len(y), 0] += y * pan[0]; mix[i:i + len(y), 1] += y * pan[1]
    sf.write(os.path.join(adir, "voice.wav"), mix[:int(dur * SR)], SR, subtype="PCM_24")
    env = {}
    for who in spec["cast"]:  # how loud each voice is, 60 times a second, so that the waveform on screen is the real one
        e = np.zeros(int(dur * 60) + 1)
        for at, x, w in clips:
            if w != who: continue
            for k in range(int(len(x) / SR * 60)):
                j = int(at * 60) + k
                if j < len(e): e[j] = np.sqrt(np.mean(x[k * SR // 60:(k + 1) * SR // 60] ** 2))
        env[who] = [round(float(v), 2) for v in np.clip(e / (e.max() + 1e-9), 0, 1)]
    json.dump({"env": env, "bpm": spec["bpm"], "duration": float(dur), "lines": lines}, open(os.path.join(adir, "timeline.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print("duration", round(float(dur), 2)); print("\n".join(f"{k:10} {v['at']:6.2f} {v['at'] + v['dur']:6.2f}" for k, v in lines.items()))
