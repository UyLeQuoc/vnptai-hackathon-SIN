"""Put the prototype screenshots together for the proposal: python proposal/build/screens.py

Reads proposal/dist/shots (made by shots.mjs) and writes docs/images/{screens,desk}.jpg.
"""
import pathlib
from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parents[2]; SHOT, OUT = ROOT / "proposal/dist/shots", ROOT / "docs/images"


def panel(w, h, shots, name):
    """Screens on one soft panel, each at (file, x, y, width)."""
    im = Image.new("RGBA", (w, h)); d = ImageDraw.Draw(im); d.rounded_rectangle((0, 0, w - 1, h - 1), 44, fill="#DCE8EE")
    for file, x, y, sw in shots:
        s = Image.open(SHOT / f"{file}.png").convert("RGBA"); s = s.resize((sw, round(s.height * sw / s.width)), Image.LANCZOS)
        if file == "evidence":
            m = Image.new("L", s.size); ImageDraw.Draw(m).rounded_rectangle((0, 0, s.width - 1, s.height - 1), 22, fill=255); s.putalpha(m)
        shade = Image.new("RGBA", im.size); shade.paste((4, 18, 28, 70), (x, y + 18), s.getchannel("A")); im.alpha_composite(shade.filter(ImageFilter.GaussianBlur(24))); im.alpha_composite(s, (x, y))
    out = Image.new("RGB", im.size, "white"); out.paste(im, mask=im.getchannel("A")); out.save(OUT / f"{name}.jpg", quality=90, subsampling=0, optimize=True)


panel(2000, 1250, [("phone-hoa", 92, 60, 536), ("phone-lan", 732, 60, 536), ("phone-script", 1372, 60, 536)], "screens")
panel(2000, 1180, [("evidence", 60, 60, 1880)], "desk")
