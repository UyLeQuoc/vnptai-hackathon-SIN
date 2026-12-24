"""Second Thought icon set, drawn for this project.

48x48 grid, 2.5 stroke, round ends, one amber accent per icon.
Writes one .svg per icon, and PNGs in three colourways for Word and PowerPoint:
    python3 proposal/icons/make_icons.py            # svg only
    python3 proposal/icons/make_icons.py --png DIR  # also PNG, through headless Chrome
"""
import argparse, os, pathlib, subprocess, tempfile, time

NAVY, TEAL, AMBER, RED, WHITE = "#0B2236", "#0F4F6E", "#E6A517", "#C2412D", "#FFFFFF"

# {c} main stroke, {a} accent stroke, {f} soft fill
ICONS = {
    # speech bubble holding a pause sign: "Khoan đã!"
    "logo": '<path d="M24 5C12.6 5 4 12.4 4 22c0 5.600 2.900 10.300 7.500 13.300L9.500 43l9.300-4.500c1.700.3 3.400.5 5.200.5 11.400 0 20-7.400 20-17S35.400 5 24 5Z" fill="{c}" stroke="none"/><path d="M19 15v14M29 15v14" stroke="{a}" stroke-width="5"/>',
    "bank": '<path d="M6 18 24 7l18 11v3H6z" fill="{f}"/><path d="M12 21v14M20 21v14M28 21v14M36 21v14"/><path d="M6 40h36" stroke="{a}"/>',
    "phone": '<rect x="13" y="4" width="22" height="40" rx="5" fill="{f}"/><path d="M21 38h6"/><path d="M19 14h10M19 21h10M19 28h5" stroke="{a}"/>',
    "clock": '<circle cx="24" cy="24" r="18" fill="{f}"/><path d="M24 13v11" stroke="{a}"/><path d="M24 24l8 5" stroke="{a}"/><path d="M24 6v2M24 40v2M6 24h2M40 24h2"/>',
    "script": '<path d="M11 5h19l8 8v30H11z" fill="{f}"/><path d="M30 5v8h8"/><path d="M18 22h13M18 29h13" stroke="{a}"/><path d="M18 36h7"/>',
    "match": '<circle cx="19" cy="15" r="8" fill="{f}"/><path d="M5 41c0-8 6-13 14-13 3 0 5.600.7 7.800 2"/><path d="M29 37l5 5 9-11" stroke="{a}"/>',
    "mismatch": '<circle cx="19" cy="15" r="8" fill="{f}"/><path d="M5 41c0-8 6-13 14-13 3 0 5.600.7 7.800 2"/><path d="M31 32l10 10M41 32 31 42" stroke="{a}"/>',
    "route": '<path d="M5 24h11"/><path d="M16 24c8 0 8-14 17-14h8M16 24h25M16 24c8 0 8 14 17 14h8" stroke="{a}"/><path d="M37 5l5 5-5 5M37 19l5 5-5 5M37 33l5 5-5 5"/>',
    "evidence": '<path d="M36 18v-5l-8-8H8v38h14" fill="{f}"/><path d="M28 5v8h8"/><path d="M15 20h11M15 27h6"/><circle cx="31" cy="30" r="7.500" stroke="{a}"/><path d="M36.500 35.500 43 42" stroke="{a}"/>',
    "specialist": '<circle cx="24" cy="17" r="8" fill="{f}"/><path d="M8 43c0-9 7-14 16-14s16 5 16 14"/><path d="M12 18v-1a12 12 0 0 1 24 0v1" stroke="{a}"/><path d="M12 17v5M36 17v5c0 3-2 5-6 5" stroke="{a}"/>',
    "voice": '<rect x="18" y="4" width="12" height="23" rx="6" fill="{f}"/><path d="M11 21c0 8 5.500 13 13 13s13-5 13-13" stroke="{a}"/><path d="M24 34v9M17 43h14"/>',
    "bot": '<path d="M42 21c0 8.300-8 15-18 15-2 0-3.900-.3-5.700-.8L9 40l2.200-8.200C8 29 6 25.200 6 21 6 12.700 14 6 24 6s18 6.700 18 15Z" fill="{f}"/><path d="M16 21h.1M24 21h.1M32 21h.1" stroke="{a}" stroke-width="5"/>',
    "scan": '<path d="M5 14V8a3 3 0 0 1 3-3h6M34 5h6a3 3 0 0 1 3 3v6M43 34v6a3 3 0 0 1-3 3h-6M14 43H8a3 3 0 0 1-3-3v-6"/><rect x="14" y="12" width="20" height="24" rx="2" fill="{f}"/><path d="M19 20h10M19 26h10" stroke="{a}"/>',
    "robot": '<rect x="9" y="15" width="30" height="21" rx="6" fill="{f}"/><path d="M24 15V8"/><circle cx="24" cy="6" r="2"/><path d="M18 24v3M30 24v3" stroke="{a}" stroke-width="4"/><path d="M4 23v6M44 23v6M17 36v7M31 36v7"/>',
    "switchoff": '<rect x="4" y="13" width="40" height="22" rx="11" fill="{f}"/><circle cx="15" cy="24" r="6" stroke="{a}"/><path d="M29 24h7"/>',
    "counter": '<path d="M4 28h40v5H4z" fill="{f}"/><path d="M8 33v10M40 33v10"/><circle cx="24" cy="11" r="6" stroke="{a}"/><path d="M13 28c0-6 4.500-9 11-9s11 3 11 9" stroke="{a}"/>',
    "hook": '<circle cx="33" cy="7" r="3"/><path d="M33 10v21a10 10 0 0 1-20 0v-7"/><path d="M13 23l-5 6M13 23l6 5" stroke="{a}"/>',
    "pressure": '<circle cx="24" cy="27" r="16" fill="{f}"/><path d="M19 4h10M24 4v7M37 12l3 3"/><path d="M24 18v10" stroke="{a}" stroke-width="3.500"/><path d="M24 34.500h.1" stroke="{a}" stroke-width="4.500"/>',
    "isolate": '<circle cx="24" cy="24" r="19" stroke-dasharray="5 5.500" stroke="{a}"/><circle cx="24" cy="18" r="5.500" fill="{f}"/><path d="M13 35c0-6.500 4.700-10 11-10s11 3.500 11 10"/>',
    "cover": '<path d="M5 10h26v18H18l-7 6v-6H5z" fill="{f}"/><path d="M12 17h12M12 22h7" stroke="{a}"/><path d="M37 19h6v18h-5v5l-6-5H22v-3"/>',
    "privacy": '<rect x="9" y="21" width="30" height="22" rx="4" fill="{f}"/><path d="M15 21v-6a9 9 0 0 1 18 0v6"/><path d="M24 29v6" stroke="{a}" stroke-width="4"/>',
    "money": '<rect x="4" y="12" width="40" height="25" rx="4" fill="{f}"/><circle cx="24" cy="24.500" r="6" stroke="{a}"/><path d="M11 24.500h.1M37 24.500h.1" stroke-width="4"/>',
    "signal": '<path d="M24 26v18M17 44h14"/><circle cx="24" cy="21" r="3.500" fill="{f}"/><path d="M15.500 29.500a12 12 0 0 1 0-17M32.500 12.500a12 12 0 0 1 0 17" stroke="{a}"/><path d="M9.500 35.500a20.500 20.500 0 0 1 0-29M38.500 6.500a20.500 20.500 0 0 1 0 29" stroke="{a}"/>',
    "tap": '<path d="M19 27V13a3.500 3.500 0 0 1 7 0v11l9.500 2.200A4.500 4.500 0 0 1 39 31l-1.500 8a5 5 0 0 1-5 4H23a6 6 0 0 1-4.600-2.200L10 31a3.200 3.200 0 0 1 4.600-4.400z" fill="{f}"/><path d="M12.500 17A10.500 10.500 0 1 1 32.500 17" stroke="{a}"/>',
    "rules": '<path d="M24 6v36M14 42h20M8 13h32"/><path d="M8 13 2.500 27h11zM40 13l-5.500 14h11z" fill="{f}" stroke="{a}"/>',
    "elder": '<circle cx="21" cy="11" r="6.500" fill="{f}"/><path d="M9 43V31c0-6 5-9.500 12-9.500S33 25 33 31v3"/><path d="M39 43V30a4 4 0 0 0-8 0" stroke="{a}"/>',
    "check": '<circle cx="24" cy="24" r="19" fill="{f}"/><path d="M15 25l6.500 6.500L34 18" stroke="{a}" stroke-width="3.500"/>',
    "plug": '<path d="M17 5v10M31 5v10"/><path d="M11 15h26v7a13 13 0 0 1-26 0z" fill="{f}"/><path d="M24 35v9" stroke="{a}" stroke-dasharray="3.500 5"/>',
}
WAYS = {  # colourway: main, accent, soft fill
    "teal": (TEAL, AMBER, "#E3EFF4"),
    "white": (WHITE, AMBER, "none"),
    "red": (RED, RED, "#FBE9E5"),
}


def svg(name, way="teal", size=48):
    c, a, f = WAYS[way]
    body = ICONS[name].format(c=c, a=a, f=f)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="{size}" height="{size}" fill="none" '
            f'stroke="{c}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">{body}</svg>')


def chrome():
    return os.environ.get("CHROME_BIN", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def shoot(html_path, out, w, h, transparent=False):
    """One headless Chrome screenshot; stops as soon as the file is complete."""
    out = pathlib.Path(out); out.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as prof:
        cmd = [chrome(), "--headless=new", "--no-first-run", f"--user-data-dir={prof}", "--hide-scrollbars",
               f"--window-size={w},{h}", f"--screenshot={out}"]
        if transparent:
            cmd.append("--default-background-color=00000000")
        p = subprocess.Popen(cmd + [pathlib.Path(html_path).resolve().as_uri()], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        end = time.time() + 25
        while time.time() < end and p.poll() is None and not (out.exists() and out.stat().st_size):
            time.sleep(0.1)
        time.sleep(0.3)
        p.kill(); p.wait()
    if not out.exists():
        raise SystemExit(f"Chrome made no image for {html_path}")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--png"); ap.add_argument("--sheet")
    o = ap.parse_args(); here = pathlib.Path(__file__).parent
    for n in ICONS:
        (here / f"{n}.svg").write_text(svg(n) + "\n", encoding="utf8")
    if o.png:
        from PIL import Image
        d = pathlib.Path(o.png); d.mkdir(parents=True, exist_ok=True); s = 288
        names = list(ICONS); ways = list(WAYS)
        cells = "".join(f'<div style="position:absolute;left:{i*s}px;top:{j*s}px;width:{s}px;height:{s}px">{svg(n, w, s)}</div>'
                        for j, n in enumerate(names) for i, w in enumerate(ways))
        page = d / "_all.html"; page.write_text(f'<body style="margin:0;background:transparent">{cells}</body>', encoding="utf8")
        shoot(page, d / "_all.png", s * len(ways), s * len(names), True)
        im = Image.open(d / "_all.png").convert("RGBA")
        for j, n in enumerate(names):
            for i, w in enumerate(ways):
                im.crop((i * s, j * s, (i + 1) * s, (j + 1) * s)).save(d / f"{n}-{w}.png")
        page.unlink(); (d / "_all.png").unlink()
    if o.sheet:
        cells = "".join(f'<div class="k"><div class="a">{svg(n, "teal", 96)}</div><div class="b">{svg(n, "white", 56)}</div><p>{n}</p></div>' for n in ICONS)
        p = pathlib.Path(o.sheet).with_suffix(".html")
        p.write_text('<style>body{margin:16px;font:14px Arial;display:grid;grid-template-columns:repeat(7,1fr);gap:10px}.k{text-align:center}.a{padding:8px}.b{background:#0B2236;padding:6px}p{margin:3px}</style>' + cells, encoding="utf8")
        shoot(p, o.sheet, 1300, 900)
    print(f"{len(ICONS)} icons")


if __name__ == "__main__":
    main()
