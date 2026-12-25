"""Turn the Inter glyphs the film needs into outlines: python video/film3d/font.py <Inter-Variable.ttf> <out.json>"""
import json, sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.recordingPen import DecomposingRecordingPen

LETTERS = "AĂÂBCDĐEÊGHIKLMNOÔƠPQRSTUƯVXYFJWZ"
MARKED = "ÀÁẢÃẠẰẮẲẴẶẦẤẨẪẬÈÉẺẼẸỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌỒỐỔỖỘỜỚỞỠỢÙÚỦŨỤỪỨỬỮỰỲÝỶỸỴ"
CHARS = sorted(set(LETTERS + LETTERS.lower() + MARKED + MARKED.lower() + "0123456789 .,:;!?/+-–%()“”\"'·→×"))
src, out = sys.argv[1:3]; data = {}
for name, wght in (("heavy", 800), ("bold", 650)):
    f = instantiateVariableFont(TTFont(src), {"wght": wght, "opsz": 32}); gs, cmap, upm = f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm
    G = {}
    for c in CHARS:
        if ord(c) not in cmap: print("missing", c); continue
        g = cmap[ord(c)]; pen = DecomposingRecordingPen(gs); gs[g].draw(pen)
        G[c] = {"w": round(gs[g].width / upm, 4), "p": [[op, [[round(v / upm, 4) for v in pt] if pt else None for pt in a]] for op, a in pen.value]}
    data[name] = G
json.dump(data, open(out, "w"), ensure_ascii=False, separators=(",", ":")); print(len(CHARS), "characters,", upm, "units")
