"""Speak video/film3d/voice.json with VieNeu-TTS on this computer.

    python video/film3d/voice.py <outdir> [--takes 3] [--only id,id] [--cast narrator=NAME]

Every line is spoken a few times. whisper.cpp reads each take back, and the take closest to the script wins.
"""
import argparse, json, os, re, subprocess, unicodedata
from difflib import SequenceMatcher
import numpy as np, soundfile as sf
from vieneu import Vieneu

HERE = os.path.dirname(os.path.abspath(__file__))
WHISPER = os.path.expanduser("~/.cache/whisper/ggml-small.bin")

def norm(s):
    s = unicodedata.normalize("NFC", s.lower())
    return re.sub(r"[^\w ]", "", s).split()

def heard(path):
    tmp = path[:-4] + ".16k.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-ar", "16000", "-ac", "1", tmp], check=True)
    r = subprocess.run(["whisper-cli", "-m", WHISPER, "-l", "vi", "-nt", "-np", "-f", tmp], capture_output=True, text=True)
    os.remove(tmp)
    return " ".join(r.stdout.split())

def trim(a, sr):
    env = np.convolve(np.abs(a), np.ones(int(sr * .01)) / int(sr * .01), "same")
    on = np.where(env > max(env.max() * .008, 5e-5))[0]
    return a[max(0, on[0] - int(sr * .06)): on[-1] + int(sr * .10)] if len(on) else a

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("out"); p.add_argument("--takes", type=int, default=3)
    p.add_argument("--only"); p.add_argument("--cast", action="append", default=[]); a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    spec = json.load(open(os.path.join(HERE, "voice.json"), encoding="utf8")); cast = {**spec["cast"], **dict(c.split("=") for c in a.cast)}
    tts, sr, report = Vieneu(), 48000, {}
    index = os.path.join(a.out, "index.json")
    if os.path.exists(index): report = json.load(open(index, encoding="utf8"))
    for L in spec["lines"]:
        if a.only and L["id"] not in a.only.split(","): continue
        best = None
        for t in range(a.takes):
            text = L.get("spoken", L["say"])
            x = trim(np.asarray(tts.infer(text, voice=cast[L["who"]]), dtype=np.float32).squeeze(), sr)
            f = os.path.join(a.out, f"{L['id']}.{t}.wav"); sf.write(f, x, sr); h = heard(f)
            want = L.get("show", L["say"]); score = SequenceMatcher(None, " ".join(norm(want if isinstance(want, str) else " ".join(want))), " ".join(norm(h))).ratio()
            if best is None or score > best[0]: best = (score, f, h, len(x) / sr)
        os.replace(best[1], os.path.join(a.out, L["id"] + ".wav"))
        report[L["id"]] = {"seconds": round(best[3], 2), "score": round(best[0], 2), "heard": best[2], "voice": cast[L["who"]]}
        print(L["id"], report[L["id"]], flush=True)
    json.dump(report, open(index, "w", encoding="utf8"), ensure_ascii=False, indent=1)
