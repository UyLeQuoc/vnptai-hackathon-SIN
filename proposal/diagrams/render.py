#!/usr/bin/env python3
"""Render hand-crafted HTML/SVG proposal diagrams to 2x PNGs via headless Chrome.

Usage:
    python proposal/diagrams/render.py

No web fonts or network access required. Uses local Google Chrome / Chromium.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

DIAGRAMS: List[Tuple[str, int, int]] = [
    ("flow.vi", 900, 650),
    ("flow.en", 900, 650),
    ("architecture.vi", 900, 710),
    ("architecture.en", 900, 710),
]

CHROME_CANDIDATES = [
    os.environ.get("CHROME_BIN", ""),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
    shutil.which("chromium-browser") or "",
]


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
    # Read PNG IHDR directly (no external dependency required)
    data = png_path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(f"Not a valid PNG: {png_path}")
    w = int.from_bytes(data[16:20], "big")
    h = int.from_bytes(data[20:24], "big")
    if (w, h) != (expected_w, expected_h):
        print(
            f"Warning: {png_path.name} is {w}x{h}, expected {expected_w}x{expected_h}",
            file=sys.stderr,
        )
    return w, h


def main() -> int:
    here = Path(__file__).resolve().parent
    chrome = find_chrome()
    for stem, w, h in DIAGRAMS:
        html_path = here / f"{stem}.html"
        png_path = here / f"{stem}.png"
        if not html_path.is_file():
            sys.stderr.write(f"Missing source: {html_path}\n")
            return 1
        render_one(chrome, html_path, png_path, w, h)
        pw, ph = verify_png_size(png_path, w * 2, h * 2)
        size_kb = png_path.stat().st_size / 1024.0
        print(f"Rendered {png_path.name}: {pw}x{ph} px ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
