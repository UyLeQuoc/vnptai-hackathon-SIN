#!/usr/bin/env python3
"""Render hand-crafted HTML/SVG proposal diagrams to 2x PNGs via headless Chrome
and verify layout geometry via real browser getBoundingClientRect().

Usage:
    python proposal/diagrams/render.py

Checks performed on every diagram:
    1. No <text> bounding box overflows or comes within 4 px of its container box.
    2. No two <text> elements overlap.
    3. Smallest text is at least 9.0 pt when printed 16 cm (160 mm) wide.
    4. In flow diagrams, the hero question is strictly the largest text.
    5. No forbidden internal/code words or [S..] source marks appear in diagram text.
    6. Rendered PNG is exact 2x pixel size.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

DIAGRAMS: List[Tuple[str, int, int]] = [
    ("flow.vi", 880, 690),
    ("flow.en", 880, 690),
    ("architecture.vi", 880, 610),
    ("architecture.en", 880, 610),
]

PRINTED_WIDTH_PT = 160.0 / 25.4 * 72.0  # 16 cm = 453.5433 pt
MIN_PRINTED_PT = 9.0

FORBIDDEN_PATTERNS = [
    re.compile(r"engine/", re.IGNORECASE),
    re.compile(r"\bkeep_waiting\b", re.IGNORECASE),
    re.compile(r"\boffer_extend\b", re.IGNORECASE),
    re.compile(r"\bhandover\b", re.IGNORECASE),
    re.compile(r"\bL[0-3]\b"),
    re.compile(r"\bR2\b"),
    re.compile(r"\bJSON\b", re.IGNORECASE),
    re.compile(r"\bPII\b", re.IGNORECASE),
    re.compile(r"\bE\d{1,2}\b"),
    re.compile(r"đơn điệu", re.IGNORECASE),
    re.compile(r"\bmonotonic\b", re.IGNORECASE),
    re.compile(r"prompt injection", re.IGNORECASE),
    re.compile(r"core banking", re.IGNORECASE),
    re.compile(r"\[S\d+[a-z]?\]"),
]

CHROME_CANDIDATES = [
    os.environ.get("CHROME_BIN", ""),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
    shutil.which("chromium-browser") or "",
]

INSPECT_SCRIPT = r"""
<script>
window.addEventListener('load', function() {
  var svg = document.querySelector('svg');
  var svgW = svg.getBoundingClientRect().width;
  var boxes = {};
  document.querySelectorAll('[data-box]').forEach(function(el) {
    var r = el.getBoundingClientRect();
    boxes[el.getAttribute('data-box')] = {
      left: r.left, right: r.right, top: r.top, bottom: r.bottom,
      width: r.width, height: r.height
    };
  });
  var texts = [];
  document.querySelectorAll('text').forEach(function(el) {
    var r = el.getBoundingClientRect();
    var cs = window.getComputedStyle(el);
    texts.push({
      text: el.textContent.trim(),
      boxId: el.getAttribute('data-in') || null,
      hero: el.getAttribute('data-hero') === 'true',
      fontSizePx: parseFloat(cs.fontSize),
      left: r.left, right: r.right, top: r.top, bottom: r.bottom,
      width: r.width, height: r.height
    });
  });
  var out = document.createElement('pre');
  out.id = 'bbox-report';
  out.textContent = JSON.stringify({ svgW: svgW, boxes: boxes, texts: texts });
  document.body.appendChild(out);
});
</script>
"""


def find_chrome() -> str:
    for c in CHROME_CANDIDATES:
        if c and Path(c).is_file():
            return c
    raise FileNotFoundError(
        "Headless Chrome not found. Install Google Chrome or set CHROME_BIN."
    )


def render_one(chrome: str, html_path: Path, png_path: Path, width: int, height: int) -> None:
    cmd = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--hide-scrollbars",
        "--force-device-scale-factor=2",
        f"--window-size={width},{height}",
        "--default-background-color=ffffffff",
        f"--screenshot={png_path}",
        html_path.resolve().as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or not png_path.is_file():
        raise RuntimeError(
            f"Chrome failed rendering {html_path.name} (rc={res.returncode}): {res.stderr.strip()}"
        )


def verify_png_size(png_path: Path, expected_w: int, expected_h: int) -> Tuple[int, int]:
    data = png_path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(f"Not a valid PNG: {png_path}")
    w = int.from_bytes(data[16:20], "big")
    h = int.from_bytes(data[20:24], "big")
    if (w, h) != (expected_w, expected_h):
        raise RuntimeError(
            f"{png_path.name} is {w}x{h}, expected {expected_w}x{expected_h}"
        )
    return w, h


def check_geometry_in_chrome(
    chrome: str, html_path: Path, stem: str, width: int, height: int
) -> Dict[str, Any]:
    html_text = html_path.read_text(encoding="utf-8")
    injected = html_text.replace("</body>", INSPECT_SCRIPT + "\n</body>")

    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tf:
        tf.write(injected)
        tmp_path = Path(tf.name)

    try:
        cmd = [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            f"--window-size={width},{height}",
            "--virtual-time-budget=1500",
            "--dump-dom",
            tmp_path.resolve().as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0:
            raise RuntimeError(f"Chrome dump-dom failed for {html_path.name}: {res.stderr}")
    finally:
        tmp_path.unlink(missing_ok=True)

    m = re.search(r'<pre id="bbox-report">(.*?)</pre>', res.stdout, re.DOTALL)
    if not m:
        raise RuntimeError(f"Missing bbox-report from Chrome DOM for {html_path.name}")
    # Unescape basic HTML entities inside <pre>
    raw_json = (
        m.group(1)
        .replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
    )
    data = json.loads(raw_json)

    svg_w = float(data["svgW"])
    boxes = data["boxes"]
    texts = data["texts"]

    errors: List[str] = []
    min_pt = 999.0
    max_pt = 0.0
    hero_px = 0.0
    non_hero_max_px = 0.0
    min_pad_x = 999.0

    for t in texts:
        txt = t["text"]
        # Forbidden word check
        for pat in FORBIDDEN_PATTERNS:
            if pat.search(txt):
                errors.append(f"Forbidden term '{pat.pattern}' in text: {txt!r}")

        pt = t["fontSizePx"] * PRINTED_WIDTH_PT / svg_w
        min_pt = min(min_pt, pt)
        max_pt = max(max_pt, pt)
        if pt < MIN_PRINTED_PT:
            errors.append(f"Font too small ({pt:.2f} pt < {MIN_PRINTED_PT} pt): {txt!r}")

        if t["hero"]:
            hero_px = max(hero_px, t["fontSizePx"])
        else:
            non_hero_max_px = max(non_hero_max_px, t["fontSizePx"])

        # Container containment check
        bid = t["boxId"]
        if bid not in boxes:
            errors.append(f"Text missing data-in container box: {txt!r}")
            continue
        b = boxes[bid]
        pad_l = t["left"] - b["left"]
        pad_r = b["right"] - t["right"]
        pad_t = t["top"] - b["top"]
        pad_b = b["bottom"] - t["bottom"]
        min_pad_x = min(min_pad_x, pad_l, pad_r)
        if pad_l < 4.0 or pad_r < 4.0 or pad_t < 2.0 or pad_b < 2.0:
            errors.append(
                f"Overflow/tight box '{bid}' for {txt!r}: "
                f"text_w={t['width']:.1f}, box_w={b['width']:.1f}, "
                f"pads=(L={pad_l:.1f}, R={pad_r:.1f}, T={pad_t:.1f}, B={pad_b:.1f})"
            )

    # Pairwise text overlap check
    for i in range(len(texts)):
        a = texts[i]
        for j in range(i + 1, len(texts)):
            b = texts[j]
            if a["left"] < b["right"] and a["right"] > b["left"] and a["top"] < b["bottom"] and a["bottom"] > b["top"]:
                errors.append(f"Text overlap: {a['text']!r} overlaps {b['text']!r}")

    # Hero strictly largest check for flow diagrams
    if stem.startswith("flow."):
        if hero_px <= non_hero_max_px:
            errors.append(
                f"Hero question ({hero_px}px) is not strictly larger than other text ({non_hero_max_px}px)"
            )

    return {
        "texts": len(texts),
        "min_pt": round(min_pt, 2),
        "max_pt": round(max_pt, 2),
        "min_pad_x_px": round(min_pad_x, 1),
        "errors": errors,
    }


def main() -> int:
    here = Path(__file__).resolve().parent
    chrome = find_chrome()
    had_error = False
    for stem, w, h in DIAGRAMS:
        html_path = here / f"{stem}.html"
        png_path = here / f"{stem}.png"
        if not html_path.is_file():
            sys.stderr.write(f"Missing source: {html_path}\n")
            return 1
        render_one(chrome, html_path, png_path, w, h)
        pw, ph = verify_png_size(png_path, w * 2, h * 2)
        geo = check_geometry_in_chrome(chrome, html_path, stem, w, h)
        size_kb = png_path.stat().st_size / 1024.0
        status = "OK" if not geo["errors"] else f"FAIL ({len(geo['errors'])})"
        print(
            f"{png_path.name}: {pw}x{ph} px ({size_kb:.1f} KB) | "
            f"texts={geo['texts']}, pt=[{geo['min_pt']}..{geo['max_pt']}] at 16cm, "
            f"min_x_pad={geo['min_pad_x_px']}px | {status}"
        )
        for err in geo["errors"]:
            sys.stderr.write(f"  ERROR [{stem}]: {err}\n")
            had_error = True
    return 1 if had_error else 0


if __name__ == "__main__":
    raise SystemExit(main())
