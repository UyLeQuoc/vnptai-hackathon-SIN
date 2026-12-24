#!/usr/bin/env python3
"""Build a 16:9 PowerPoint (.pptx) presentation from a structured JSON deck file.

Usage:
    python make_pptx.py deck.vi.json out.pptx

All text, labels, footer strings, tables, and speaker notes come from the JSON
input so another language version only requires a translated JSON file.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageFont
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

# Standard 16:9 widescreen dimensions
SLIDE_W = Inches(13.333333)
SLIDE_H = Inches(7.5)

FONT_NAME = "Arial"

# Default palette (Second Thought); may also be overridden by JSON "theme"
DEFAULT_THEME = {
    "navy": "0B2235",
    "teal": "0D4F6C",
    "amber": "E8A317",
    "white": "FFFFFF",
    "navy_card": "13314A",
    "tint": "F4F7FA",
    "tint_teal": "E7F1F6",
    "tint_amber": "FDF4DF",
    "muted": "4A6073",
    "light_text": "D6E2EC",
    "border": "CBD5E1",
    "slate": "94A3B8",
    "green_bg": "EBF8F2",
    "green_ink": "0E563D",
    "red_bg": "FEF2F2",
    "red_ink": "991B1B",
}

FONT_PATHS_REGULAR = [
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/Library/Fonts/Arial.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]
FONT_PATHS_BOLD = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def hex_to_rgb(h: str) -> RGBColor:
    h = h.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def get_theme(deck: dict) -> Dict[str, RGBColor]:
    merged = dict(DEFAULT_THEME)
    merged.update(deck.get("theme", {}))
    return {k: hex_to_rgb(v) for k, v in merged.items()}


def get_theme_hex(deck: dict) -> Dict[str, str]:
    merged = dict(DEFAULT_THEME)
    merged.update(deck.get("theme", {}))
    return {k: v.lstrip("#") for k, v in merged.items()}


# ---------------------------------------------------------------------------
# Shape & styling primitives
# ---------------------------------------------------------------------------

def set_slide_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    fill_color: RGBColor,
    border_color: Optional[RGBColor] = None,
    border_pt: float = 0.75,
    rounded: bool = False,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(
        shape_type, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    if rounded:
        try:
            shp.adjustments[0] = 0.08
        except Exception:
            pass
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    if border_color is not None:
        shp.line.color.rgb = border_color
        shp.line.width = Pt(border_pt)
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def add_arrow_right(
    slide, left: float, top: float, width: float, height: float, fill_color: RGBColor
):
    shp = slide.shapes.add_shape(
        MSO_SHAPE.CHEVRON, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def _resolve_image_path(raw_path: str, base_dir: Optional[Path] = None) -> Path:
    p = Path(raw_path)
    if p.is_absolute() and p.is_file():
        return p
    if p.is_file():
        return p.resolve()
    if base_dir is not None:
        cand = (base_dir / p).resolve()
        if cand.is_file():
            return cand
    # Also try relative to repo root (two levels above proposal/build)
    repo_root = Path(__file__).resolve().parents[2]
    cand2 = (repo_root / p).resolve()
    if cand2.is_file():
        return cand2
    raise FileNotFoundError(f"Slide image not found: {raw_path}")


def add_picture_fitted(
    slide,
    img_path: str,
    left: float,
    top: float,
    max_w: float,
    max_h: float,
    border_color: Optional[RGBColor] = None,
    border_pt: float = 1.0,
    bg_color: Optional[RGBColor] = None,
    base_dir: Optional[Path] = None,
):
    resolved = _resolve_image_path(img_path, base_dir=base_dir)
    with Image.open(resolved) as im:
        iw, ih = im.size
    aspect = iw / max(ih, 1)
    if max_w / max(max_h, 0.01) > aspect:
        ph = max_h
        pw = ph * aspect
    else:
        pw = max_w
        ph = pw / aspect
    px = left + (max_w - pw) / 2.0
    py = top + (max_h - ph) / 2.0

    if border_color is not None or bg_color is not None:
        pad = 0.03
        add_rect(
            slide,
            px - pad,
            py - pad,
            pw + 2 * pad,
            ph + 2 * pad,
            bg_color or RGBColor(255, 255, 255),
            border_color=border_color,
            border_pt=border_pt,
        )

    pic = slide.shapes.add_picture(
        str(resolved), Inches(px), Inches(py), width=Inches(pw), height=Inches(ph)
    )
    return pic, (px, py, pw, ph)


def add_textbox(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    lines: List[Dict[str, Any]],
    anchor: MSO_ANCHOR = MSO_ANCHOR.TOP,
    margin_lr: float = 0.06,
    margin_tb: float = 0.04,
):
    tb = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(margin_lr)
    tf.margin_right = Inches(margin_lr)
    tf.margin_top = Inches(margin_tb)
    tf.margin_bottom = Inches(margin_tb)

    for idx, item in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = item.get("align", PP_ALIGN.LEFT)
        p.space_before = Pt(item.get("space_before", 0))
        p.space_after = Pt(item.get("space_after", 4 if idx < len(lines) - 1 else 0))
        if "line_spacing" in item:
            p.line_spacing = item["line_spacing"]

        runs_spec = item.get("runs")
        if runs_spec is None:
            runs_spec = [
                {
                    "text": item.get("text", ""),
                    "size": item.get("size", 19),
                    "bold": item.get("bold", False),
                    "italic": item.get("italic", False),
                    "color": item.get("color"),
                }
            ]
        for rspec in runs_spec:
            r = p.add_run()
            r.text = rspec["text"]
            r.font.name = FONT_NAME
            r.font.size = Pt(rspec.get("size", 19))
            r.font.bold = bool(rspec.get("bold", False))
            r.font.italic = bool(rspec.get("italic", False))
            if rspec.get("color") is not None:
                r.font.color.rgb = rspec["color"]
    return tb


def set_cell_borders_pptx(
    cell,
    top: Optional[str] = None,
    bottom: Optional[str] = None,
    left: Optional[str] = None,
    right: Optional[str] = None,
    width_emu: int = 12700,
) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for tag, color_hex in (
        ("a:lnT", top),
        ("a:lnB", bottom),
        ("a:lnL", left),
        ("a:lnR", right),
    ):
        existing = tcPr.find(qn(tag))
        if existing is not None:
            tcPr.remove(existing)
        ln = OxmlElement(tag)
        if color_hex is None:
            ln.append(OxmlElement("a:noFill"))
        else:
            ln.set("w", str(width_emu))
            ln.set("cap", "flat")
            ln.set("cmpd", "sng")
            ln.set("algn", "ctr")
            sf = OxmlElement("a:solidFill")
            srgb = OxmlElement("a:srgbClr")
            srgb.set("val", color_hex.lstrip("#"))
            sf.append(srgb)
            ln.append(sf)
        tcPr.append(ln)


def style_table_cell(
    cell,
    text: str,
    fill_color: RGBColor,
    text_color: RGBColor,
    size_pt: float = 18.0,
    bold: bool = False,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    border_bottom_hex: Optional[str] = None,
    border_top_hex: Optional[str] = None,
    margin_lr: float = 0.12,
    margin_tb: float = 0.08,
) -> None:
    cell.fill.solid()
    cell.fill.fore_color.rgb = fill_color
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = Inches(margin_lr)
    cell.margin_right = Inches(margin_lr)
    cell.margin_top = Inches(margin_tb)
    cell.margin_bottom = Inches(margin_tb)
    set_cell_borders_pptx(cell, top=border_top_hex, bottom=border_bottom_hex)

    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    p.space_before = Pt(0)
    p.space_after = Pt(0)
    p.line_spacing = 1.12
    r = p.add_run()
    r.text = text
    r.font.name = FONT_NAME
    r.font.size = Pt(size_pt)
    r.font.bold = bold
    r.font.color.rgb = text_color


def add_standard_header_footer(
    slide,
    spec: dict,
    theme: Dict[str, RGBColor],
    deck_footer: str,
    slide_num: int,
    total_slides: int,
    dark: bool = False,
    compact_header: bool = False,
) -> None:
    if not dark:
        set_slide_bg(slide, theme["white"])
        # Top accent stripe: Navy + Amber left segment
        add_rect(slide, 0.0, 0.0, 13.333333, 0.08, theme["navy"])
        add_rect(slide, 0.0, 0.0, 2.75, 0.08, theme["amber"])

        # Eyebrow
        eyebrow = spec.get("eyebrow", "")
        if eyebrow:
            add_textbox(
                slide,
                0.65,
                0.18 if compact_header else 0.22,
                10.5,
                0.36 if compact_header else 0.38,
                [{"text": eyebrow, "size": 18, "bold": True, "color": theme["teal"]}],
                margin_lr=0,
                margin_tb=0,
            )

        # Slide title (one message)
        tb_title = add_textbox(
            slide,
            0.65,
            0.52 if compact_header else 0.62,
            12.03,
            0.66 if compact_header else 1.10,
            [
                {
                    "text": spec["title"],
                    "size": spec.get("title_size", 23.5 if compact_header else 24.5),
                    "bold": True,
                    "color": theme["navy"],
                    "line_spacing": 1.12,
                }
            ],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0,
            margin_tb=0,
        )
        tb_title.name = "slide_title"

        # Crisp rule under title
        rule_y = 1.24 if compact_header else 1.78
        add_rect(slide, 0.65, rule_y, 1.65, 0.04, theme["amber"])
        add_rect(slide, 2.30, rule_y + 0.015, 10.38, 0.015, theme["border"])

        # Bottom bar: optional source line (>= 10pt) on left + slide number (>= 18pt) on right
        src_line = spec.get("source_line", "")
        if src_line:
            tb_src = add_textbox(
                slide,
                0.65,
                6.94,
                10.72,
                0.44,
                [
                    {
                        "text": src_line,
                        "size": 10.5,
                        "color": theme["muted"],
                        "line_spacing": 1.12,
                    }
                ],
                anchor=MSO_ANCHOR.MIDDLE,
                margin_lr=0,
                margin_tb=0,
            )
            tb_src.name = "source_line"
            add_textbox(
                slide,
                11.45,
                6.94,
                1.23,
                0.42,
                [
                    {
                        "text": f"{slide_num} / {total_slides}",
                        "size": 18,
                        "color": theme["muted"],
                        "align": PP_ALIGN.RIGHT,
                    }
                ],
                anchor=MSO_ANCHOR.MIDDLE,
                margin_lr=0,
                margin_tb=0,
            )
        else:
            footer_txt = f"{deck_footer}  ·  {slide_num} / {total_slides}" if deck_footer else f"{slide_num} / {total_slides}"
            add_textbox(
                slide,
                0.65,
                6.94,
                12.03,
                0.38,
                [
                    {
                        "text": footer_txt,
                        "size": 18,
                        "color": theme["muted"],
                        "align": PP_ALIGN.RIGHT,
                    }
                ],
                anchor=MSO_ANCHOR.MIDDLE,
                margin_lr=0,
                margin_tb=0,
            )
    else:
        set_slide_bg(slide, theme["navy"])
        add_rect(slide, 0.0, 0.0, 13.333333, 0.10, theme["amber"])


def set_notes(slide, notes_text: str) -> None:
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = notes_text


# ---------------------------------------------------------------------------
# Slide layout builders
# ---------------------------------------------------------------------------

def build_cover(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], _footer: str, _idx: int, _total: int) -> None:
    set_slide_bg(slide, theme["navy"])
    # Architectural accents (geometric shapes only, zero clip art)
    add_rect(slide, 12.88, 0.0, 0.453333, 7.5, theme["teal"])
    add_rect(slide, 0.65, 0.92, 0.14, 5.56, theme["amber"])

    if spec.get("eyebrow"):
        add_textbox(
            slide,
            1.08,
            0.92,
            11.2,
            0.46,
            [{"text": spec["eyebrow"], "size": 18, "bold": True, "color": theme["amber"]}],
            margin_lr=0,
            margin_tb=0,
        )

    tb_cov_title = add_textbox(
        slide,
        1.08,
        1.55,
        11.2,
        1.25,
        [{"text": spec["title"], "size": 46, "bold": True, "color": theme["white"]}],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0,
        margin_tb=0,
    )
    tb_cov_title.name = "slide_title"

    if spec.get("tagline"):
        add_textbox(
            slide,
            1.08,
            2.82,
            11.2,
            0.58,
            [{"text": spec["tagline"], "size": 24, "bold": True, "color": theme["amber"]}],
            margin_lr=0,
            margin_tb=0,
        )

    # One-sentence idea card
    add_rect(slide, 1.08, 3.55, 11.15, 2.00, theme["navy_card"])
    add_textbox(
        slide,
        1.32,
        3.72,
        10.68,
        1.68,
        [
            {
                "text": spec["one_sentence"],
                "size": 23,
                "color": theme["white"],
                "line_spacing": 1.26,
            }
        ],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.05,
        margin_tb=0.05,
    )

    if spec.get("meta"):
        add_textbox(
            slide,
            1.08,
            5.90,
            11.15,
            0.52,
            [{"text": spec["meta"], "size": 19, "color": theme["light_text"]}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0,
            margin_tb=0,
        )

    if spec.get("source_line"):
        tb_src = add_textbox(
            slide,
            1.08,
            6.88,
            11.15,
            0.40,
            [{"text": spec["source_line"], "size": 10.5, "color": theme["light_text"]}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0,
            margin_tb=0,
        )
        tb_src.name = "source_line"


def build_two_cases_compare(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    """Two real published cases side by side + bottom takeaway strip."""
    add_standard_header_footer(slide, spec, theme, footer, idx, total, compact_header=True)

    gap = 0.39
    cw = (12.03 - gap) / 2.0
    xs = [0.65, 0.65 + cw + gap]
    top_y = 1.44
    card_h = 4.44

    for c_i, case in enumerate([spec["left"], spec["right"]]):
        x = xs[c_i]
        tone = case.get("tone", "kept" if c_i == 0 else "lost")
        is_kept = tone == "kept"
        hdr_bg = theme["teal"] if is_kept else theme["navy"]
        hdr_fg = theme["white"] if is_kept else theme["amber"]
        body_bg = theme["tint_teal"] if is_kept else theme["tint_amber"]
        stat_fg = theme["teal"] if is_kept else theme["red_ink"]
        badge_bg = theme["green_ink"] if is_kept else theme["red_ink"]
        badge_fg = theme["white"]

        # Header band
        add_rect(slide, x, top_y, cw, 0.68, hdr_bg)
        add_textbox(
            slide,
            x + 0.20,
            top_y + 0.04,
            cw - 0.40,
            0.60,
            [{"text": case["heading"], "size": 20, "bold": True, "color": hdr_fg}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.02,
        )

        # Card body
        add_rect(slide, x, top_y + 0.68, cw, card_h - 0.68, body_bg, border_color=theme["border"], border_pt=0.75)

        # Hero number
        add_textbox(
            slide,
            x + 0.22,
            top_y + 0.80,
            cw - 0.44,
            0.82,
            [{"text": case["amount"], "size": 36, "bold": True, "color": stat_fg}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.02,
        )
        if case.get("subhead"):
            add_textbox(
                slide,
                x + 0.22,
                top_y + 1.60,
                cw - 0.44,
                0.42,
                [{"text": case["subhead"], "size": 18, "bold": True, "color": theme["muted"]}],
                anchor=MSO_ANCHOR.MIDDLE,
                margin_lr=0.04,
                margin_tb=0.0,
            )

        # Bullets
        b_lines = [
            {
                "text": f"•  {b}",
                "size": 19,
                "color": theme["navy"],
                "space_after": 8,
                "line_spacing": 1.18,
            }
            for b in case["bullets"]
        ]
        add_textbox(
            slide,
            x + 0.22,
            top_y + 2.08,
            cw - 0.44,
            1.60,
            b_lines,
            anchor=MSO_ANCHOR.TOP,
            margin_lr=0.04,
            margin_tb=0.02,
        )

        # Outcome pill
        add_rect(slide, x + 0.22, top_y + card_h - 0.72, cw - 0.44, 0.56, badge_bg, rounded=True)
        add_textbox(
            slide,
            x + 0.30,
            top_y + card_h - 0.70,
            cw - 0.60,
            0.52,
            [{"text": case["outcome"], "size": 19, "bold": True, "color": badge_fg, "align": PP_ALIGN.CENTER}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.02,
        )

    # Bottom takeaway bar
    if spec.get("takeaway"):
        add_rect(slide, 0.65, 6.04, 12.03, 0.78, theme["navy"])
        add_rect(slide, 0.65, 6.04, 0.14, 0.78, theme["amber"])
        tb_tk = add_textbox(
            slide,
            0.96,
            6.08,
            11.55,
            0.70,
            [{"text": spec["takeaway"], "size": 19, "bold": True, "color": theme["white"], "line_spacing": 1.16}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.02,
        )
        tb_tk.name = "takeaway_bar"


def build_screenshot_hero(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    """Large readable product screenshot + top context, fictional-data label, and optional EN caption under image."""
    add_standard_header_footer(slide, spec, theme, footer, idx, total, compact_header=True)

    # Top context + screenshot label bar
    label_w = 5.05
    ctx_w = 12.03 - label_w - 0.18
    if spec.get("caption"):
        add_rect(slide, 0.65, 1.36, ctx_w, 0.50, theme["tint"])
        add_rect(slide, 0.65, 1.36, 0.11, 0.50, theme["teal"])
        add_textbox(
            slide,
            0.84,
            1.37,
            ctx_w - 0.24,
            0.48,
            [{"text": spec["caption"], "size": 18, "bold": True, "color": theme["navy"]}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.0,
        )

    if spec.get("shot_label"):
        lx = 0.65 + ctx_w + 0.18
        add_rect(slide, lx, 1.36, label_w, 0.50, theme["tint_amber"], border_color=theme["amber"], border_pt=1.0, rounded=True)
        add_textbox(
            slide,
            lx + 0.06,
            1.37,
            label_w - 0.12,
            0.48,
            [{"text": spec["shot_label"], "size": 18, "bold": True, "color": theme["navy"], "align": PP_ALIGN.CENTER}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.0,
        )

    has_under = bool(spec.get("under_caption"))
    img_max_h = 4.34 if has_under else 4.86

    # Large product screenshot
    add_picture_fitted(
        slide,
        spec["image"],
        left=0.65,
        top=1.94,
        max_w=12.03,
        max_h=img_max_h,
        border_color=theme["border"],
        border_pt=1.0,
        bg_color=theme["white"],
    )

    if has_under:
        add_rect(slide, 0.65, 6.38, 12.03, 0.46, theme["tint_teal"], border_color=theme["border"], border_pt=0.6)
        add_textbox(
            slide,
            0.78,
            6.39,
            11.77,
            0.44,
            [{"text": spec["under_caption"], "size": 18, "bold": False, "color": theme["navy"], "align": PP_ALIGN.CENTER}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.0,
        )


def build_flow_and_shots(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    """Compact 4-step ribbon at top + two large side-by-side product screenshots + optional per-shot under-captions + label bar."""
    add_standard_header_footer(slide, spec, theme, footer, idx, total, compact_header=True)

    # Compact 4-step top ribbon
    steps = spec.get("steps", [])
    if steps:
        n = len(steps)
        gap = 0.28
        sw = (12.03 - gap * (n - 1)) / n
        sy = 1.32
        sh = 0.46
        for s_i, st in enumerate(steps):
            sx = 0.65 + s_i * (sw + gap)
            bg = theme["navy"] if s_i % 2 == 0 else theme["teal"]
            add_rect(slide, sx, sy, sw, sh, bg, rounded=True)
            add_textbox(
                slide,
                sx + 0.10,
                sy + 0.01,
                sw - 0.20,
                sh - 0.02,
                [
                    {
                        "runs": [
                            {"text": f"{st['num']} ", "size": 18, "bold": True, "color": theme["amber"]},
                            {"text": st["title"], "size": 18, "bold": True, "color": theme["white"]},
                        ],
                        "align": PP_ALIGN.CENTER,
                    }
                ],
                anchor=MSO_ANCHOR.MIDDLE,
                margin_lr=0.02,
                margin_tb=0.0,
            )
            if s_i < n - 1:
                add_arrow_right(slide, sx + sw + 0.05, sy + 0.09, gap - 0.10, 0.28, theme["amber"])

    has_under = bool(spec["left_shot"].get("under_caption") or spec["right_shot"].get("under_caption"))
    shot_gap = 0.40
    shot_top = 1.84
    hdr_h = 0.38
    img_top = shot_top + hdr_h + 0.04
    img_h = 3.56 if has_under else 4.02

    dims = []
    for side in (spec["left_shot"], spec["right_shot"]):
        rp = _resolve_image_path(side["image"])
        with Image.open(rp) as im:
            iw, ih = im.size
        dims.append((iw / max(ih, 1)) * img_h)

    total_pair_w = dims[0] + shot_gap + dims[1]
    scale = min(1.0, (12.03 - 0.12) / max(total_pair_w, 0.01))
    w_left = dims[0] * scale
    w_right = dims[1] * scale
    real_img_h = img_h * scale
    start_x = 0.65 + (12.03 - (w_left + shot_gap + w_right)) / 2.0

    # If EN under-captions exist, give each caption slightly wider container if helpful without colliding
    col_specs = [
        (spec["left_shot"], start_x, w_left, theme["teal"], 0.65, 5.45),
        (spec["right_shot"], start_x + w_left + shot_gap, w_right, theme["navy"], 6.32, 6.36),
    ]

    for side, sx, sw, hdr_bg, cap_x, cap_w in col_specs:
        add_rect(slide, sx - 0.03, shot_top, sw + 0.06, hdr_h, hdr_bg)
        add_textbox(
            slide,
            sx + 0.08,
            shot_top + 0.01,
            sw - 0.16,
            hdr_h - 0.02,
            [{"text": side["label"], "size": 18, "bold": True, "color": theme["white"] if hdr_bg == theme["teal"] else theme["amber"]}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.0,
        )
        add_picture_fitted(
            slide,
            side["image"],
            left=sx,
            top=img_top,
            max_w=sw,
            max_h=real_img_h,
            border_color=theme["border"],
            border_pt=1.0,
            bg_color=theme["white"],
        )
        if side.get("under_caption"):
            cy = img_top + real_img_h + 0.06
            add_rect(slide, cap_x, cy, cap_w, 0.42, theme["tint_teal"], border_color=theme["border"], border_pt=0.5)
            add_textbox(
                slide,
                cap_x + 0.06,
                cy + 0.01,
                cap_w - 0.12,
                0.40,
                [{"text": side["under_caption"], "size": 18, "color": theme["navy"], "align": PP_ALIGN.CENTER}],
                anchor=MSO_ANCHOR.MIDDLE,
                margin_lr=0.02,
                margin_tb=0.0,
            )

    # Bottom bar: invariant on left + fictional screenshot label on right
    bar_y = 6.38
    bar_h = 0.48
    label_w = 5.05
    inv_w = 12.03 - label_w - 0.18
    if spec.get("invariant"):
        add_rect(slide, 0.65, bar_y, inv_w, bar_h, theme["navy"])
        add_rect(slide, 0.65, bar_y, 0.12, bar_h, theme["amber"])
        add_textbox(
            slide,
            0.84,
            bar_y + 0.02,
            inv_w - 0.24,
            bar_h - 0.04,
            [{"text": spec["invariant"], "size": 18, "bold": False, "color": theme["white"]}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.0,
        )
    if spec.get("shot_label"):
        lx = 0.65 + inv_w + 0.18
        add_rect(slide, lx, bar_y, label_w, bar_h, theme["tint_amber"], border_color=theme["amber"], border_pt=1.0, rounded=True)
        add_textbox(
            slide,
            lx + 0.06,
            bar_y + 0.02,
            label_w - 0.12,
            bar_h - 0.04,
            [{"text": spec["shot_label"], "size": 18, "bold": True, "color": theme["navy"], "align": PP_ALIGN.CENTER}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.0,
        )


def build_workarounds_and_shot(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    """Left column: 3 compact workarounds; right column: large cropped result panel screenshot + label + optional EN under-caption."""
    add_standard_header_footer(slide, spec, theme, footer, idx, total, compact_header=True)

    left_w = 4.95
    gap = 0.24
    right_x = 0.65 + left_w + gap
    right_w = 12.03 - left_w - gap

    # Left: 3 stacked workaround cards
    items = spec["workarounds"]
    top_y = 1.40
    total_h = 5.44
    card_gap = 0.14
    card_h = (total_h - card_gap * (len(items) - 1)) / max(len(items), 1)
    y = top_y
    for it in items:
        add_rect(slide, 0.65, y, left_w, 0.42, theme["navy"])
        add_textbox(
            slide,
            0.78,
            y + 0.01,
            left_w - 0.24,
            0.40,
            [
                {
                    "runs": [
                        {"text": f"{it['num']}  ", "size": 18, "bold": True, "color": theme["amber"]},
                        {"text": it["title"], "size": 18, "bold": True, "color": theme["white"]},
                    ]
                }
            ],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.0,
        )
        add_rect(slide, 0.65, y + 0.42, left_w, card_h - 0.42, theme["tint"], border_color=theme["border"], border_pt=0.6)
        add_rect(slide, 0.65, y + 0.42, 0.10, card_h - 0.42, theme["teal"])
        add_textbox(
            slide,
            0.82,
            y + 0.45,
            left_w - 0.24,
            card_h - 0.48,
            [
                {
                    "runs": [
                        {"text": it["gap_label"] + ": ", "size": 18, "bold": True, "color": theme["muted"]},
                        {"text": it["gap"], "size": 18, "color": theme["navy"]},
                    ],
                    "space_after": 3,
                    "line_spacing": 1.13,
                },
                {
                    "runs": [
                        {"text": it["watch_label"] + ": ", "size": 18, "bold": True, "color": theme["teal"]},
                        {"text": it["watch"], "size": 18, "bold": True, "color": theme["navy"]},
                    ],
                    "line_spacing": 1.13,
                },
            ],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.01,
        )
        y += card_h + card_gap

    # Right: label strip + large cropped result panel screenshot (+ optional EN caption under image)
    add_rect(slide, right_x, top_y, right_w, 0.48, theme["tint_amber"], border_color=theme["amber"], border_pt=1.0)
    add_rect(slide, right_x, top_y, 0.12, 0.48, theme["amber"])
    add_textbox(
        slide,
        right_x + 0.18,
        top_y + 0.02,
        right_w - 0.24,
        0.44,
        [{"text": spec["shot_label"], "size": 18, "bold": True, "color": theme["navy"]}],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.02,
        margin_tb=0.0,
    )
    has_under = bool(spec.get("under_caption"))
    img_max_h = (total_h - 0.56 - 0.50) if has_under else (total_h - 0.56)
    add_picture_fitted(
        slide,
        spec["image"],
        left=right_x,
        top=top_y + 0.54,
        max_w=right_w,
        max_h=img_max_h,
        border_color=theme["border"],
        border_pt=1.0,
        bg_color=theme["white"],
    )
    if has_under:
        uy = top_y + total_h - 0.44
        add_rect(slide, right_x, uy, right_w, 0.44, theme["tint_teal"], border_color=theme["border"], border_pt=0.6)
        add_textbox(
            slide,
            right_x + 0.08,
            uy + 0.01,
            right_w - 0.16,
            0.42,
            [{"text": spec["under_caption"], "size": 18, "color": theme["navy"], "align": PP_ALIGN.CENTER}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.0,
        )


def build_chart_and_insights(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    """Slide 10: native PowerPoint bar chart on left + insights on right + synthetic warning bar."""
    add_standard_header_footer(slide, spec, theme, footer, idx, total, compact_header=True)

    top_y = 1.40
    main_h = 4.62
    left_w = 6.18
    gap = 0.28
    right_x = 0.65 + left_w + gap
    right_w = 12.03 - left_w - gap

    # Left panel container for native PowerPoint bar chart + total scams line
    add_rect(slide, 0.65, top_y, left_w, main_h, theme["tint"], border_color=theme["border"], border_pt=0.75)

    cspec = spec["chart"]
    chart_data = CategoryChartData()
    chart_data.categories = cspec["categories"]
    chart_data.add_series(cspec.get("series_name", "Cases"), cspec["values"])

    chart_shape = slide.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED,
        Inches(0.77),
        Inches(top_y + 0.06),
        Inches(left_w - 0.24),
        Inches(main_h - 0.72),
        chart_data,
    )
    chart = chart_shape.chart
    chart.has_legend = False

    # Chart title
    chart.has_title = True
    ct_tf = chart.chart_title.text_frame
    ct_tf.clear()
    cp = ct_tf.paragraphs[0]
    cp.alignment = PP_ALIGN.CENTER
    cr = cp.add_run()
    cr.text = cspec["title"]
    cr.font.name = FONT_NAME
    cr.font.size = Pt(18)
    cr.font.bold = True
    cr.font.color.rgb = theme["navy"]

    # Value axis
    val_ax = chart.value_axis
    val_ax.minimum_scale = 0.0
    val_ax.maximum_scale = float(cspec.get("max_value", 29))
    val_ax.major_unit = float(cspec.get("major_unit", 10))
    val_ax.has_major_gridlines = True
    val_ax.major_gridlines.format.line.color.rgb = theme["border"]
    val_ax.tick_labels.font.name = FONT_NAME
    val_ax.tick_labels.font.size = Pt(18)
    val_ax.tick_labels.font.color.rgb = theme["muted"]

    # Category axis
    cat_ax = chart.category_axis
    cat_ax.tick_labels.font.name = FONT_NAME
    cat_ax.tick_labels.font.size = Pt(18)
    cat_ax.tick_labels.font.bold = True
    cat_ax.tick_labels.font.color.rgb = theme["navy"]

    # Bars & data labels
    plot = chart.plots[0]
    plot.gap_width = 85
    plot.has_data_labels = True
    dls = plot.data_labels
    dls.position = XL_LABEL_POSITION.OUTSIDE_END
    dls.show_value = True
    dls.font.name = FONT_NAME
    dls.font.size = Pt(18)
    dls.font.bold = True
    dls.font.color.rgb = theme["navy"]

    bar_colors = [theme["slate"], theme["teal"], theme["amber"]]
    series = plot.series[0]
    for p_i, pt in enumerate(series.points):
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = bar_colors[p_i % len(bar_colors)]

    # Compact footer inside chart card (total scams out of 60 + upper bound)
    if spec.get("chart_note"):
        add_rect(slide, 0.77, top_y + main_h - 0.54, left_w - 0.24, 0.46, theme["white"], border_color=theme["border"], border_pt=0.5)
        add_textbox(
            slide,
            0.85,
            top_y + main_h - 0.53,
            left_w - 0.40,
            0.44,
            [{"text": spec["chart_note"], "size": 18, "bold": True, "color": theme["navy"], "align": PP_ALIGN.CENTER}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.0,
        )

    # Right stacked insight cards
    insights = spec["insights"]
    ins_gap = 0.18
    ins_h = (main_h - ins_gap * (len(insights) - 1)) / max(len(insights), 1)
    iy = top_y
    for ins in insights:
        tone = ins.get("tone", "amber")
        bg = theme["tint_amber"] if tone == "amber" else theme["tint_teal"]
        bar = theme["amber"] if tone == "amber" else theme["teal"]
        add_rect(slide, right_x, iy, right_w, ins_h, bg, border_color=theme["border"], border_pt=0.75)
        add_rect(slide, right_x, iy, 0.14, ins_h, bar)
        add_textbox(
            slide,
            right_x + 0.24,
            iy + 0.06,
            right_w - 0.34,
            0.44,
            [{"text": ins["heading"], "size": 18.5, "bold": True, "color": theme["navy"]}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.0,
        )
        add_textbox(
            slide,
            right_x + 0.24,
            iy + 0.50,
            right_w - 0.34,
            ins_h - 0.56,
            [{"text": ins["body"], "size": 18, "color": theme["navy"], "line_spacing": 1.13}],
            anchor=MSO_ANCHOR.TOP,
            margin_lr=0.02,
            margin_tb=0.02,
        )
        iy += ins_h + ins_gap

    # Bottom synthetic-data warning strip
    add_rect(slide, 0.65, 6.14, 12.03, 0.68, theme["navy"])
    add_rect(slide, 0.65, 6.14, 0.14, 0.68, theme["amber"])
    add_textbox(
        slide,
        0.92,
        6.16,
        11.62,
        0.64,
        [{"text": spec["warning"], "size": 18, "bold": True, "color": theme["white"]}],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.02,
        margin_tb=0.02,
    )


def build_market_hero(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    """Slide 11: one large break-even number + formula + 3 smaller TAM/SAM/SOM cards + right GTM panel."""
    add_standard_header_footer(slide, spec, theme, footer, idx, total, compact_header=True)

    top_y = 1.42
    left_w = 6.32
    gap = 0.28
    right_x = 0.65 + left_w + gap
    right_w = 12.03 - left_w - gap

    # Top-left Navy focal hero card for break-even
    hero = spec["hero"]
    hero_h = 3.06
    add_rect(slide, 0.65, top_y, left_w, hero_h, theme["navy"])
    add_rect(slide, 0.65, top_y, left_w, 0.10, theme["amber"])
    add_textbox(
        slide,
        0.90,
        top_y + 0.20,
        left_w - 0.50,
        0.42,
        [{"text": hero["eyebrow"], "size": 18, "bold": True, "color": theme["amber"]}],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.0,
        margin_tb=0.0,
    )
    add_textbox(
        slide,
        0.90,
        top_y + 0.66,
        left_w - 0.50,
        1.06,
        [{"text": hero["big_number"], "size": 44, "bold": True, "color": theme["white"]}],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.0,
        margin_tb=0.0,
    )
    add_textbox(
        slide,
        0.90,
        top_y + 1.72,
        left_w - 0.50,
        0.48,
        [{"text": hero["formula"], "size": 21, "bold": True, "color": theme["amber"]}],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.0,
        margin_tb=0.0,
    )
    add_textbox(
        slide,
        0.90,
        top_y + 2.24,
        left_w - 0.50,
        0.72,
        [{"text": hero["note"], "size": 18, "color": theme["light_text"], "line_spacing": 1.16}],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.0,
        margin_tb=0.0,
    )

    # Bottom-left 3 smaller TAM, SAM, SOM cards
    ms = spec["market_sizes"]
    ms_y = top_y + hero_h + 0.16
    add_rect(slide, 0.65, ms_y, left_w, 0.44, theme["tint_teal"], border_color=theme["border"], border_pt=0.6)
    add_textbox(
        slide,
        0.78,
        ms_y + 0.01,
        left_w - 0.26,
        0.42,
        [{"text": ms["heading"], "size": 18, "bold": True, "color": theme["navy"]}],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.02,
        margin_tb=0.0,
    )
    tiles = ms["tiles"]
    t_gap = 0.16
    tw = (left_w - t_gap * (len(tiles) - 1)) / max(len(tiles), 1)
    ty = ms_y + 0.50
    th = 1.66
    for t_i, tile in enumerate(tiles):
        tx = 0.65 + t_i * (tw + t_gap)
        add_rect(slide, tx, ty, tw, th, theme["tint_amber"] if t_i == 2 else theme["tint"], border_color=theme["border"], border_pt=0.75)
        add_rect(slide, tx, ty, tw, 0.08, theme["amber"] if t_i == 2 else theme["teal"])
        add_textbox(
            slide,
            tx + 0.10,
            ty + 0.14,
            tw - 0.20,
            0.38,
            [{"text": tile["label"], "size": 18, "bold": True, "color": theme["teal"], "align": PP_ALIGN.CENTER}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.0,
            margin_tb=0.0,
        )
        add_textbox(
            slide,
            tx + 0.08,
            ty + 0.52,
            tw - 0.16,
            0.66,
            [{"text": tile["value"], "size": 28, "bold": True, "color": theme["navy"], "align": PP_ALIGN.CENTER}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.0,
            margin_tb=0.0,
        )
        add_textbox(
            slide,
            tx + 0.08,
            ty + 1.18,
            tw - 0.16,
            0.40,
            [{"text": tile["sub"], "size": 18, "color": theme["muted"], "align": PP_ALIGN.CENTER}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.0,
            margin_tb=0.0,
        )

    # Right panel: Buyer & Go-to-Market
    gtm = spec["gtm"]
    gtm_h = 5.38
    add_rect(slide, right_x, top_y, right_w, 0.72, theme["teal"])
    add_textbox(
        slide,
        right_x + 0.20,
        top_y + 0.04,
        right_w - 0.40,
        0.64,
        [{"text": gtm["heading"], "size": 20, "bold": True, "color": theme["white"]}],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.02,
        margin_tb=0.0,
    )
    add_rect(slide, right_x, top_y + 0.72, right_w, gtm_h - 0.72, theme["tint"], border_color=theme["border"], border_pt=0.75)
    add_rect(slide, right_x, top_y + 0.72, 0.12, gtm_h - 0.72, theme["teal"])
    items = gtm["items"]
    slot_h = (gtm_h - 0.96) / max(len(items), 1)
    iy = top_y + 0.84
    for it in items:
        add_textbox(
            slide,
            right_x + 0.24,
            iy,
            right_w - 0.40,
            slot_h - 0.06,
            [
                {
                    "runs": [
                        {"text": it["label"] + ": ", "size": 19, "bold": True, "color": theme["teal"]},
                        {"text": it["text"], "size": 19, "color": theme["navy"]},
                    ],
                    "line_spacing": 1.18,
                }
            ],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.02,
        )
        iy += slot_h


def build_today_vs_round2(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    """Slide 12: unmistakable split between Today, Round 2, and optional Step 3 bank pilot."""
    add_standard_header_footer(slide, spec, theme, footer, idx, total, compact_header=True)

    has_pilot = bool(spec.get("pilot"))
    top_y = 1.38
    panel_h = 3.58 if has_pilot else 4.56
    mid_gap = 0.50
    pw = (12.03 - mid_gap) / 2.0
    xs = [0.65, 0.65 + pw + mid_gap]

    # Center chevron showing progression Today -> Round 2
    add_arrow_right(slide, 0.65 + pw + 0.07, top_y + panel_h / 2.0 - 0.24, mid_gap - 0.14, 0.48, theme["amber"])

    for p_i, pan in enumerate([spec["today"], spec["round2"]]):
        x = xs[p_i]
        is_today = p_i == 0
        hdr_bg = theme["teal"] if is_today else theme["navy"]
        hdr_fg = theme["white"] if is_today else theme["amber"]
        badge_bg = theme["green_ink"] if is_today else theme["amber"]
        badge_fg = theme["white"] if is_today else theme["navy"]
        body_bg = theme["tint_teal"] if is_today else theme["tint_amber"]
        accent = theme["teal"] if is_today else theme["amber"]

        # Panel header + status badge
        hdr_h = 0.62 if has_pilot else 0.72
        add_rect(slide, x, top_y, pw, hdr_h, hdr_bg)
        badge_w = 1.75
        add_textbox(
            slide,
            x + 0.18,
            top_y + 0.03,
            pw - badge_w - 0.36,
            hdr_h - 0.06,
            [{"text": pan["heading"], "size": 19.5 if has_pilot else 20, "bold": True, "color": hdr_fg}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.0,
        )
        add_rect(slide, x + pw - badge_w - 0.14, top_y + (hdr_h - 0.40) / 2.0, badge_w, 0.40, badge_bg, rounded=True)
        add_textbox(
            slide,
            x + pw - badge_w - 0.10,
            top_y + (hdr_h - 0.38) / 2.0,
            badge_w - 0.08,
            0.38,
            [{"text": pan["badge"], "size": 18, "bold": True, "color": badge_fg, "align": PP_ALIGN.CENTER}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.0,
            margin_tb=0.0,
        )

        # Panel body
        add_rect(slide, x, top_y + hdr_h, pw, panel_h - hdr_h, body_bg, border_color=theme["border"], border_pt=0.75)
        add_rect(slide, x, top_y + hdr_h, 0.12, panel_h - hdr_h, accent)

        items = pan["items"]
        slot_h = (panel_h - hdr_h - 0.14) / max(len(items), 1)
        iy = top_y + hdr_h + 0.07
        for it in items:
            add_textbox(
                slide,
                x + 0.22,
                iy,
                pw - 0.34,
                slot_h - 0.02,
                [
                    {
                        "runs": [
                            {"text": it["label"] + ": ", "size": 18, "bold": True, "color": theme["teal"] if is_today else theme["navy"]},
                            {"text": it["text"], "size": 18, "color": theme["navy"]},
                        ],
                        "line_spacing": 1.12,
                    }
                ],
                anchor=MSO_ANCHOR.MIDDLE,
                margin_lr=0.02,
                margin_tb=0.01,
            )
            iy += slot_h

    # Optional Step 3: proposed bank-pilot extension (after Round 2)
    if has_pilot:
        pil = spec["pilot"]
        py = top_y + panel_h + 0.14
        ph = 1.14
        add_rect(slide, 0.65, py, 12.03, ph, theme["tint"], border_color=theme["teal"], border_pt=1.0)
        add_rect(slide, 0.65, py, 0.14, ph, theme["teal"])
        p_badge_w = 1.92
        add_rect(slide, 12.68 - p_badge_w - 0.12, py + 0.08, p_badge_w, 0.38, theme["navy"], rounded=True)
        add_textbox(
            slide,
            12.68 - p_badge_w - 0.08,
            py + 0.09,
            p_badge_w - 0.08,
            0.36,
            [{"text": pil["badge"], "size": 18, "bold": True, "color": theme["amber"], "align": PP_ALIGN.CENTER}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.0,
            margin_tb=0.0,
        )
        add_textbox(
            slide,
            0.88,
            py + 0.07,
            12.03 - p_badge_w - 0.38,
            0.42,
            [{"text": pil["heading"], "size": 18, "bold": True, "color": theme["navy"]}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.0,
        )
        add_textbox(
            slide,
            0.88,
            py + 0.50,
            11.68,
            0.60,
            [{"text": pil["detail"], "size": 18, "color": theme["navy"], "line_spacing": 1.12}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.0,
        )

    # Bottom milestone bar
    ms_y = 6.34 if has_pilot else 6.14
    ms_h = 0.50 if has_pilot else 0.68
    add_rect(slide, 0.65, ms_y, 12.03, ms_h, theme["navy"])
    add_rect(slide, 0.65, ms_y, 0.14, ms_h, theme["amber"])
    add_textbox(
        slide,
        0.92,
        ms_y + 0.02,
        11.62,
        ms_h - 0.04,
        [{"text": spec["milestone"], "size": 18, "bold": True, "color": theme["white"]}],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.02,
        margin_tb=0.01,
    )


def build_hero_stat_story(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    add_standard_header_footer(slide, spec, theme, footer, idx, total)

    # Left Navy stat block
    add_rect(slide, 0.65, 2.05, 4.35, 4.65, theme["navy"])
    add_rect(slide, 0.65, 2.05, 4.35, 0.12, theme["amber"])
    add_textbox(
        slide,
        0.90,
        2.55,
        3.85,
        1.85,
        [
            {
                "text": spec["stat_value"],
                "size": 44,
                "bold": True,
                "color": theme["amber"],
                "line_spacing": 1.08,
            }
        ],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.04,
        margin_tb=0.04,
    )
    add_rect(slide, 0.94, 4.55, 1.40, 0.04, theme["teal"])
    add_textbox(
        slide,
        0.90,
        4.76,
        3.85,
        1.65,
        [
            {
                "text": spec["stat_caption"],
                "size": 20,
                "color": theme["white"],
                "line_spacing": 1.24,
            }
        ],
        anchor=MSO_ANCHOR.TOP,
        margin_lr=0.04,
        margin_tb=0.04,
    )

    # Right stacked narrative cards
    points = spec["points"]
    n = len(points)
    gap = 0.24
    total_h = 4.65
    card_h = (total_h - gap * (n - 1)) / n
    y = 2.05
    for i_pt, pt in enumerate(points):
        is_last = i_pt == n - 1
        bg = theme["tint_amber"] if is_last else theme["tint"]
        bar = theme["amber"] if is_last else theme["teal"]
        add_rect(slide, 5.32, y, 7.36, card_h, bg)
        add_rect(slide, 5.32, y, 0.13, card_h, bar)
        add_textbox(
            slide,
            5.64,
            y + 0.10,
            6.88,
            card_h - 0.20,
            [
                {
                    "text": pt,
                    "size": 21,
                    "bold": is_last,
                    "color": theme["navy"],
                    "line_spacing": 1.20,
                }
            ],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.06,
            margin_tb=0.04,
        )
        y += card_h + gap


def build_table_highlight(slide, spec: dict, theme: Dict[str, RGBColor], thex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    compact = bool(spec.get("compact_header", True))
    add_standard_header_footer(slide, spec, theme, footer, idx, total, compact_header=compact)

    headers: List[str] = spec["headers"]
    rows: List[List[str]] = spec["rows"]
    col_fracs: List[float] = spec.get("col_widths") or [1.0 / len(headers)] * len(headers)
    hi_row: Optional[int] = spec.get("highlight_row")  # 1-indexed data row
    hi_col: Optional[int] = spec.get("highlight_col")  # 0-indexed column
    font_size = float(spec.get("table_font_size", 18.5))

    note_bar = spec.get("note_bar", "")
    # Decide compact single-line vs multi-line note bar using real Arial width
    long_note = bool(note_bar) and (_measure_text_px(note_bar, 18.0, True) * 1.04 > 11.50 * 96.0)
    base_top = 1.46 if compact else 2.04
    table_top = base_top
    if note_bar:
        table_h = (4.00 if compact else 3.44) if long_note else (4.54 if compact else 3.92)
    else:
        table_h = 5.26 if compact else 4.66
    table_w = 12.03
    nrows = 1 + len(rows)
    ncols = len(headers)

    tbl_shape = slide.shapes.add_table(
        nrows, ncols, Inches(0.65), Inches(table_top), Inches(table_w), Inches(table_h)
    )
    tbl = tbl_shape.table

    for c_idx, frac in enumerate(col_fracs):
        tbl.columns[c_idx].width = Inches(table_w * frac)

    # Row heights: header slightly compact, body rows evenly split
    hdr_h = 0.62 if long_note else 0.72
    body_h = (table_h - hdr_h) / max(len(rows), 1)
    tbl.rows[0].height = Inches(hdr_h)
    for r_idx in range(1, nrows):
        tbl.rows[r_idx].height = Inches(body_h)

    # Render header row
    for c_idx, htext in enumerate(headers):
        is_hc = hi_col is not None and c_idx == hi_col
        style_table_cell(
            tbl.cell(0, c_idx),
            htext,
            fill_color=theme["navy"],
            text_color=theme["amber"] if is_hc else theme["white"],
            size_pt=font_size,
            bold=True,
            align=PP_ALIGN.LEFT,
            border_bottom_hex=thex["amber"],
            margin_lr=0.10,
            margin_tb=0.04 if long_note else 0.06,
        )

    # Render data rows
    for r_i, row in enumerate(rows):
        is_hr = hi_row is not None and (r_i + 1) == hi_row
        for c_idx, val in enumerate(row):
            is_hc = hi_col is not None and c_idx == hi_col
            if is_hr:
                bg = theme["tint_amber"]
            elif is_hc:
                bg = theme["tint_teal"]
            else:
                bg = theme["white"] if r_i % 2 == 0 else theme["tint"]
            style_table_cell(
                tbl.cell(r_i + 1, c_idx),
                val,
                fill_color=bg,
                text_color=theme["navy"],
                size_pt=font_size,
                bold=(is_hr or is_hc or c_idx == 0),
                align=PP_ALIGN.LEFT,
                border_bottom_hex=thex["amber"] if is_hr else thex["border"],
                margin_lr=0.10,
                margin_tb=0.04 if long_note else 0.06,
            )

    if note_bar:
        if long_note:
            bar_y, bar_h = 5.56, 1.24
            add_rect(slide, 0.65, bar_y, 12.03, bar_h, theme["navy"])
            add_rect(slide, 0.65, bar_y, 0.14, bar_h, theme["amber"])
            add_textbox(
                slide,
                0.94,
                bar_y + 0.06,
                11.58,
                bar_h - 0.12,
                [
                    {
                        "text": note_bar,
                        "size": 18,
                        "bold": False,
                        "color": theme["white"],
                        "line_spacing": 1.16,
                    }
                ],
                anchor=MSO_ANCHOR.MIDDLE,
                margin_lr=0.04,
                margin_tb=0.02,
            )
        else:
            add_rect(slide, 0.65, 6.14, 12.03, 0.64, theme["navy"])
            add_rect(slide, 0.65, 6.14, 0.12, 0.64, theme["amber"])
            add_textbox(
                slide,
                0.92,
                6.18,
                11.60,
                0.56,
                [{"text": note_bar, "size": 18, "bold": True, "color": theme["white"]}],
                anchor=MSO_ANCHOR.MIDDLE,
                margin_lr=0.04,
                margin_tb=0.02,
            )


def build_split_compare(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    add_standard_header_footer(slide, spec, theme, footer, idx, total)

    # Shared quote banner
    add_rect(slide, 0.65, 2.02, 12.03, 0.78, theme["tint_amber"])
    add_rect(slide, 0.65, 2.02, 0.14, 0.78, theme["amber"])
    add_textbox(
        slide,
        0.95,
        2.06,
        11.55,
        0.70,
        [
            {
                "text": spec["shared_quote"],
                "size": 22,
                "bold": True,
                "color": theme["navy"],
            }
        ],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.04,
        margin_tb=0.02,
    )

    cols = [spec["left"], spec["right"]]
    xs = [0.65, 6.88]
    col_w = 5.80
    for c_i, col in enumerate(cols):
        x = xs[c_i]
        is_alert = col.get("tone") == "alert"
        hdr_bg = theme["navy"] if is_alert else theme["teal"]
        hdr_fg = theme["amber"] if is_alert else theme["white"]
        badge_bg = theme["amber"] if is_alert else theme["teal"]
        badge_fg = theme["navy"] if is_alert else theme["white"]

        # Header
        add_rect(slide, x, 3.02, col_w, 0.74, hdr_bg)
        add_textbox(
            slide,
            x + 0.18,
            3.06,
            col_w - 0.36,
            0.66,
            [{"text": col["heading"], "size": 21, "bold": True, "color": hdr_fg}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.02,
        )

        # Body card
        add_rect(slide, x, 3.76, col_w, 2.94, theme["tint"], border_color=theme["border"], border_pt=0.75)
        lines = [
            {
                "text": f"•  {b}",
                "size": 20,
                "color": theme["navy"],
                "space_after": 10,
                "line_spacing": 1.18,
            }
            for b in col["bullets"]
        ]
        add_textbox(
            slide,
            x + 0.20,
            3.92,
            col_w - 0.40,
            1.88,
            lines,
            anchor=MSO_ANCHOR.TOP,
            margin_lr=0.04,
            margin_tb=0.04,
        )

        # Outcome badge
        add_rect(slide, x + 0.20, 5.92, col_w - 0.40, 0.62, badge_bg, rounded=True)
        add_textbox(
            slide,
            x + 0.28,
            5.96,
            col_w - 0.56,
            0.54,
            [
                {
                    "text": col["outcome"],
                    "size": 19,
                    "bold": True,
                    "color": badge_fg,
                    "align": PP_ALIGN.CENTER,
                }
            ],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.02,
        )


def build_process_flow(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    add_standard_header_footer(slide, spec, theme, footer, idx, total)

    steps = spec["steps"]
    n = len(steps)
    gap = 0.36
    card_w = (12.03 - gap * (n - 1)) / n
    top_y = 2.12
    card_h = 3.48

    for s_i, st in enumerate(steps):
        x = 0.65 + s_i * (card_w + gap)
        hdr_bg = theme["navy"] if s_i % 2 == 0 else theme["teal"]
        # Header band
        add_rect(slide, x, top_y, card_w, 1.05, hdr_bg)
        add_textbox(
            slide,
            x + 0.14,
            top_y + 0.08,
            card_w - 0.28,
            0.90,
            [
                {
                    "text": st["num"],
                    "size": 19,
                    "bold": True,
                    "color": theme["amber"],
                    "space_after": 2,
                },
                {
                    "text": st["title"],
                    "size": 21,
                    "bold": True,
                    "color": theme["white"],
                },
            ],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.02,
        )

        # Body box
        add_rect(
            slide,
            x,
            top_y + 1.05,
            card_w,
            card_h - 1.05,
            theme["tint"],
            border_color=theme["border"],
            border_pt=0.75,
        )
        add_textbox(
            slide,
            x + 0.14,
            top_y + 1.16,
            card_w - 0.28,
            card_h - 1.28,
            [
                {
                    "text": st["body"],
                    "size": 20,
                    "color": theme["navy"],
                    "line_spacing": 1.24,
                }
            ],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.04,
        )

        # Connector chevron
        if s_i < n - 1:
            add_arrow_right(
                slide,
                x + card_w + 0.07,
                top_y + 1.50,
                gap - 0.14,
                0.42,
                theme["amber"],
            )

    # Bottom invariant bar
    add_rect(slide, 0.65, 5.88, 12.03, 0.84, theme["navy"])
    add_rect(slide, 0.65, 5.88, 0.14, 0.84, theme["amber"])
    add_textbox(
        slide,
        0.96,
        5.94,
        11.55,
        0.72,
        [
            {
                "text": spec["invariant"],
                "size": 20,
                "bold": True,
                "color": theme["white"],
            }
        ],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.04,
        margin_tb=0.02,
    )


def build_three_columns(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    add_standard_header_footer(slide, spec, theme, footer, idx, total)

    cols = spec["columns"]
    gap = 0.30
    col_w = (12.03 - gap * 2) / 3.0
    top_y = 2.08

    for c_i, col in enumerate(cols):
        x = 0.65 + c_i * (col_w + gap)
        # Top Navy header
        add_rect(slide, x, top_y, col_w, 0.90, theme["navy"])
        add_textbox(
            slide,
            x + 0.16,
            top_y + 0.06,
            col_w - 0.32,
            0.78,
            [
                {
                    "runs": [
                        {"text": f"{col['num']}  ", "size": 21, "bold": True, "color": theme["amber"]},
                        {"text": col["title"], "size": 20, "bold": True, "color": theme["white"]},
                    ]
                }
            ],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.02,
        )

        # Gap block (warm amber tint)
        add_rect(slide, x, top_y + 0.90, col_w, 1.72, theme["tint_amber"])
        add_textbox(
            slide,
            x + 0.18,
            top_y + 1.02,
            col_w - 0.36,
            1.48,
            [
                {"text": col["gap_label"], "size": 18, "bold": True, "color": theme["teal"], "space_after": 6},
                {"text": col["gap"], "size": 19, "color": theme["navy"], "line_spacing": 1.18},
            ],
            anchor=MSO_ANCHOR.TOP,
            margin_lr=0.04,
            margin_tb=0.02,
        )

        # Response block (light teal tint + left teal bar)
        add_rect(slide, x, top_y + 2.62, col_w, 2.02, theme["tint_teal"])
        add_rect(slide, x, top_y + 2.62, 0.12, 2.02, theme["teal"])
        add_textbox(
            slide,
            x + 0.24,
            top_y + 2.74,
            col_w - 0.40,
            1.78,
            [
                {"text": col["fix_label"], "size": 18, "bold": True, "color": theme["teal"], "space_after": 6},
                {"text": col["fix"], "size": 19, "bold": True, "color": theme["navy"], "line_spacing": 1.18},
            ],
            anchor=MSO_ANCHOR.TOP,
            margin_lr=0.04,
            margin_tb=0.02,
        )


def build_architecture_split(slide, spec: dict, theme: Dict[str, RGBColor], thex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    add_standard_header_footer(slide, spec, theme, footer, idx, total, compact_header=True)

    # Left panel: Deterministic rules
    left = spec["rules_panel"]
    add_rect(slide, 0.65, 1.52, 4.65, 5.18, theme["navy"])
    add_rect(slide, 0.65, 1.52, 4.65, 0.11, theme["amber"])
    add_textbox(
        slide,
        0.84,
        1.76,
        4.28,
        0.58,
        [{"text": left["heading"], "size": 20, "bold": True, "color": theme["amber"]}],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.02,
        margin_tb=0.0,
    )

    # 3 state chips
    chips = left["states"]
    chip_styles = [
        (theme["teal"], theme["white"]),
        (theme["amber"], theme["navy"]),
        (theme["white"], theme["navy"]),
    ]
    cy = 2.48
    for i_c, st_txt in enumerate(chips):
        bg, fg = chip_styles[i_c % len(chip_styles)]
        add_rect(slide, 0.88, cy, 4.20, 0.72, bg, rounded=True)
        add_textbox(
            slide,
            0.96,
            cy + 0.04,
            4.04,
            0.64,
            [{"text": st_txt, "size": 19, "bold": True, "color": fg, "align": PP_ALIGN.CENTER}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.02,
        )
        cy += 0.86

    add_textbox(
        slide,
        0.88,
        5.18,
        4.20,
        1.34,
        [{"text": left["footer"], "size": 19, "color": theme["white"], "line_spacing": 1.22}],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.04,
        margin_tb=0.04,
    )

    # Right panel: Native table of VNPT products + exclusion row
    rows = spec["vnpt_rows"]
    headers = spec["vnpt_headers"]
    nrows = 1 + len(rows)
    tbl_shape = slide.shapes.add_table(
        nrows, 2, Inches(5.54), Inches(1.52), Inches(7.14), Inches(5.18)
    )
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(2.65)
    tbl.columns[1].width = Inches(4.49)

    hdr_h = 0.76
    row_h = (5.18 - hdr_h) / max(len(rows), 1)
    tbl.rows[0].height = Inches(hdr_h)
    for r_idx in range(1, nrows):
        tbl.rows[r_idx].height = Inches(row_h)

    for c_idx, htxt in enumerate(headers):
        style_table_cell(
            tbl.cell(0, c_idx),
            htxt,
            fill_color=theme["teal"],
            text_color=theme["white"],
            size_pt=18.5,
            bold=True,
            border_bottom_hex=thex["amber"],
        )

    for r_i, row in enumerate(rows):
        is_excluded = bool(row.get("excluded", False))
        bg = theme["tint_amber"] if is_excluded else (theme["white"] if r_i % 2 == 0 else theme["tint"])
        style_table_cell(
            tbl.cell(r_i + 1, 0),
            row["product"],
            fill_color=bg,
            text_color=theme["navy"],
            size_pt=18.5,
            bold=True,
            border_bottom_hex=thex["amber"] if is_excluded else thex["border"],
        )
        style_table_cell(
            tbl.cell(r_i + 1, 1),
            row["role"],
            fill_color=bg,
            text_color=theme["navy"],
            size_pt=18.5,
            bold=is_excluded,
            border_bottom_hex=thex["amber"] if is_excluded else thex["border"],
        )


def build_grid_2x2(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    add_standard_header_footer(slide, spec, theme, footer, idx, total, compact_header=True)

    cards = spec["cards"]
    gap_x = 0.39
    gap_y = 0.32
    cw = (12.03 - gap_x) / 2.0
    ch = (5.16 - gap_y) / 2.0

    positions = [
        (0.65, 1.54),
        (0.65 + cw + gap_x, 1.54),
        (0.65, 1.54 + ch + gap_y),
        (0.65 + cw + gap_x, 1.54 + ch + gap_y),
    ]
    for i_c, card in enumerate(cards[:4]):
        x, y = positions[i_c]
        tone = card.get("tone", "teal")
        bg = theme["tint_amber"] if tone == "amber" else theme["tint"]
        bar = theme["amber"] if tone == "amber" else (theme["navy"] if tone == "navy" else theme["teal"])
        add_rect(slide, x, y, cw, ch, bg, border_color=theme["border"], border_pt=0.6)
        add_rect(slide, x, y, 0.14, ch, bar)
        add_textbox(
            slide,
            x + 0.28,
            y + 0.16,
            cw - 0.44,
            0.54,
            [{"text": card["title"], "size": 21, "bold": True, "color": theme["navy"]}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.02,
        )
        add_textbox(
            slide,
            x + 0.28,
            y + 0.74,
            cw - 0.44,
            ch - 0.88,
            [{"text": card["body"], "size": 20, "color": theme["navy"], "line_spacing": 1.22}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.04,
        )


def build_two_panels(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    add_standard_header_footer(slide, spec, theme, footer, idx, total, compact_header=True)

    gap = 0.39
    pw = (12.03 - gap) / 2.0
    panels = [spec["left"], spec["right"]]
    xs = [0.65, 0.65 + pw + gap]

    for p_i, pan in enumerate(panels):
        x = xs[p_i]
        tone = pan.get("tone")
        is_hi = (tone == "highlight") if tone is not None else (p_i == 1)
        hdr_bg = theme["navy"] if is_hi else theme["teal"]
        hdr_fg = theme["amber"] if is_hi else theme["white"]
        body_bg = theme["tint_amber"] if is_hi else theme["tint"]

        add_rect(slide, x, 1.54, pw, 0.78, hdr_bg)
        add_textbox(
            slide,
            x + 0.20,
            1.58,
            pw - 0.40,
            0.70,
            [{"text": pan["heading"], "size": 21, "bold": True, "color": hdr_fg}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.02,
        )

        add_rect(slide, x, 2.32, pw, 4.38, body_bg, border_color=theme["border"], border_pt=0.75)
        items = pan["items"]
        n = len(items)
        inner_y = 2.52
        slot_h = 3.98 / max(n, 1)
        for it in items:
            if isinstance(it, dict):
                lines = [
                    {
                        "runs": [
                            {"text": it["label"] + ": ", "size": 19, "bold": True, "color": theme["teal"] if not is_hi else theme["navy"]},
                            {"text": it["text"], "size": 19, "bold": False, "color": theme["navy"]},
                        ],
                        "line_spacing": 1.20,
                    }
                ]
            else:
                lines = [{"text": f"•  {it}", "size": 19, "color": theme["navy"], "line_spacing": 1.20}]
            add_textbox(
                slide,
                x + 0.22,
                inner_y,
                pw - 0.44,
                slot_h - 0.08,
                lines,
                anchor=MSO_ANCHOR.MIDDLE,
                margin_lr=0.04,
                margin_tb=0.04,
            )
            inner_y += slot_h


def build_eval_metrics(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    """Three KPI cards + bottom caveat strip; metric numbers live in clean JSON fields."""
    add_standard_header_footer(slide, spec, theme, footer, idx, total)

    cards = spec["metrics"]
    gap = 0.30
    cw = (12.03 - gap * (len(cards) - 1)) / max(len(cards), 1)
    top_y = 2.08
    card_h = 3.64

    for i_c, card in enumerate(cards):
        x = 0.65 + i_c * (cw + gap)
        tone = card.get("tone", "navy")
        if tone == "navy":
            bg, bar, lbl_c, val_c, body_c, bdr = (
                theme["navy"], theme["amber"], theme["amber"], theme["white"], theme["light_text"], None
            )
        elif tone == "teal":
            bg, bar, lbl_c, val_c, body_c, bdr = (
                theme["teal"], theme["amber"], theme["amber"], theme["white"], theme["white"], None
            )
        else:
            bg, bar, lbl_c, val_c, body_c, bdr = (
                theme["tint_amber"], theme["navy"], theme["teal"], theme["navy"], theme["navy"], theme["border"]
            )

        add_rect(slide, x, top_y, cw, card_h, bg, border_color=bdr, border_pt=0.75)
        add_rect(slide, x, top_y, cw, 0.12, bar)

        add_textbox(
            slide,
            x + 0.20,
            top_y + 0.24,
            cw - 0.40,
            0.66,
            [{"text": card["label"], "size": 18.5, "bold": True, "color": lbl_c}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.02,
        )
        add_textbox(
            slide,
            x + 0.20,
            top_y + 0.96,
            cw - 0.40,
            1.10,
            [{"text": card["value"], "size": 42, "bold": True, "color": val_c}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.02,
        )
        add_textbox(
            slide,
            x + 0.20,
            top_y + 2.12,
            cw - 0.40,
            1.38,
            [{"text": card["detail"], "size": 19, "color": body_c, "line_spacing": 1.22}],
            anchor=MSO_ANCHOR.TOP,
            margin_lr=0.04,
            margin_tb=0.04,
        )

    # Bottom caveat strip
    add_rect(slide, 0.65, 5.96, 12.03, 0.78, theme["navy"])
    add_rect(slide, 0.65, 5.96, 0.14, 0.78, theme["amber"])
    add_textbox(
        slide,
        0.96,
        6.02,
        11.55,
        0.66,
        [{"text": spec["caveat"], "size": 19, "bold": True, "color": theme["white"]}],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.04,
        margin_tb=0.02,
    )


def build_layers_stack(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    add_standard_header_footer(slide, spec, theme, footer, idx, total)

    layers = spec["layers"]
    y = 2.04
    row_h = 0.86
    gap = 0.16
    badge_w = 3.55
    desc_w = 12.03 - badge_w

    badge_styles = [
        (theme["navy"], theme["amber"]),
        (theme["teal"], theme["white"]),
        (theme["teal"], theme["white"]),
        (theme["tint_amber"], theme["navy"]),
    ]

    for l_i, lay in enumerate(layers):
        bg, fg = badge_styles[l_i % len(badge_styles)]
        add_rect(slide, 0.65, y, badge_w, row_h, bg)
        add_textbox(
            slide,
            0.80,
            y + 0.06,
            badge_w - 0.28,
            row_h - 0.12,
            [{"text": lay["badge"], "size": 19, "bold": True, "color": fg}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.02,
        )

        add_rect(
            slide,
            0.65 + badge_w,
            y,
            desc_w,
            row_h,
            theme["tint"],
            border_color=theme["border"],
            border_pt=0.6,
        )
        add_textbox(
            slide,
            0.65 + badge_w + 0.22,
            y + 0.06,
            desc_w - 0.40,
            row_h - 0.12,
            [{"text": lay["body"], "size": 19.5, "color": theme["navy"], "line_spacing": 1.15}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.02,
        )
        y += row_h + gap

    # Bottom Round 2 milestone strip
    add_rect(slide, 0.65, 6.14, 12.03, 0.66, theme["navy"])
    add_rect(slide, 0.65, 6.14, 0.14, 0.66, theme["amber"])
    add_textbox(
        slide,
        0.96,
        6.18,
        11.55,
        0.58,
        [{"text": spec["milestone"], "size": 19, "bold": True, "color": theme["white"]}],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.04,
        margin_tb=0.02,
    )


def build_closing_sources(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    add_standard_header_footer(slide, spec, theme, footer, idx, total, dark=True)

    if spec.get("eyebrow"):
        add_textbox(
            slide,
            0.65,
            0.34,
            12.03,
            0.40,
            [{"text": spec["eyebrow"], "size": 18, "bold": True, "color": theme["amber"]}],
            margin_lr=0,
            margin_tb=0,
        )

    tb_cls_title = add_textbox(
        slide,
        0.65,
        0.84,
        12.03,
        1.16,
        [
            {
                "text": spec["title"],
                "size": spec.get("title_size", 28),
                "bold": True,
                "color": theme["white"],
                "line_spacing": 1.15,
            }
        ],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0,
        margin_tb=0,
    )
    tb_cls_title.name = "slide_title"

    # Closing statement card
    add_rect(slide, 0.65, 2.26, 12.03, 1.50, theme["navy_card"])
    add_rect(slide, 0.65, 2.26, 0.14, 1.50, theme["amber"])
    add_textbox(
        slide,
        0.98,
        2.38,
        11.50,
        1.26,
        [
            {
                "text": spec["closing_line"],
                "size": 22,
                "color": theme["white"],
                "line_spacing": 1.24,
            }
        ],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.04,
        margin_tb=0.04,
    )

    # Compact sources panel
    add_rect(slide, 0.65, 4.04, 12.03, 2.66, theme["teal"])
    src_lines: List[Dict[str, Any]] = [
        {
            "text": spec["sources_heading"],
            "size": 19,
            "bold": True,
            "color": theme["amber"],
            "space_after": 10,
        }
    ]
    for sline in spec["sources_lines"]:
        src_lines.append(
            {
                "text": sline,
                "size": 18.5,
                "color": theme["white"],
                "space_after": 7,
                "line_spacing": 1.16,
            }
        )
    add_textbox(
        slide,
        0.92,
        4.18,
        11.50,
        2.38,
        src_lines,
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0.04,
        margin_tb=0.04,
    )

    src_line = spec.get("source_line", "")
    if src_line:
        tb_src = add_textbox(
            slide,
            0.65,
            6.92,
            10.72,
            0.42,
            [{"text": src_line, "size": 10.5, "color": theme["light_text"]}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0,
            margin_tb=0,
        )
        tb_src.name = "source_line"
        add_textbox(
            slide,
            11.45,
            6.92,
            1.23,
            0.40,
            [
                {
                    "text": f"{idx} / {total}",
                    "size": 18,
                    "color": theme["light_text"],
                    "align": PP_ALIGN.RIGHT,
                }
            ],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0,
            margin_tb=0,
        )
    else:
        footer_txt = f"{footer}  ·  {idx} / {total}" if footer else f"{idx} / {total}"
        add_textbox(
            slide,
            0.65,
            6.92,
            12.03,
            0.38,
            [
                {
                    "text": footer_txt,
                    "size": 18,
                    "color": theme["light_text"],
                    "align": PP_ALIGN.RIGHT,
                }
            ],
            margin_lr=0,
            margin_tb=0,
        )


def build_sources_list(slide, spec: dict, theme: Dict[str, RGBColor], _hex: Dict[str, str], footer: str, idx: int, total: int) -> None:
    """Two-column full source list slide (>= 10pt allowed per source-slide rule)."""
    add_standard_header_footer(slide, spec, theme, footer, idx, total, compact_header=True)

    sources: List[Dict[str, str]] = spec["sources"]
    mid = (len(sources) + 1) // 2
    cols = [sources[:mid], sources[mid:]]
    col_w = 6.06
    gap = 0.21
    xs = [0.50, 0.50 + col_w + gap]
    box_y = 1.32
    box_h = 5.12 if spec.get("footnote") else 5.48

    for c_i, chunk in enumerate(cols):
        x = xs[c_i]
        add_rect(slide, x, box_y, col_w, box_h, theme["tint"], border_color=theme["border"], border_pt=0.6)
        lines: List[Dict[str, Any]] = []
        for s_item in chunk:
            lines.append(
                {
                    "runs": [
                        {"text": f"[{s_item['id']}] ", "size": 10.0, "bold": True, "color": theme["teal"]},
                        {"text": s_item["text"] + " ", "size": 10.0, "bold": False, "color": theme["navy"]},
                        {"text": f"({s_item['publisher']})", "size": 10.0, "italic": True, "color": theme["muted"]},
                    ],
                    "space_after": 1.2,
                    "line_spacing": 1.10,
                }
            )
        tb = add_textbox(
            slide,
            x + 0.12,
            box_y + 0.08,
            col_w - 0.24,
            box_h - 0.16,
            lines,
            anchor=MSO_ANCHOR.TOP,
            margin_lr=0.03,
            margin_tb=0.02,
        )
        tb.name = "source_slide"

    if spec.get("footnote"):
        add_rect(slide, 0.50, 6.50, 12.33, 0.36, theme["tint_amber"])
        add_rect(slide, 0.50, 6.50, 0.10, 0.36, theme["amber"])
        tb_fn = add_textbox(
            slide,
            0.70,
            6.52,
            12.03,
            0.32,
            [{"text": spec["footnote"], "size": 10.5, "bold": True, "color": theme["navy"]}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.02,
            margin_tb=0.0,
        )
        tb_fn.name = "source_slide"


LAYOUT_BUILDERS = {
    "cover": build_cover,
    "two_cases_compare": build_two_cases_compare,
    "hero_stat_story": build_hero_stat_story,
    "table_highlight": build_table_highlight,
    "split_compare": build_split_compare,
    "screenshot_hero": build_screenshot_hero,
    "process_flow": build_process_flow,
    "flow_and_shots": build_flow_and_shots,
    "three_columns": build_three_columns,
    "workarounds_and_shot": build_workarounds_and_shot,
    "architecture_split": build_architecture_split,
    "grid_2x2": build_grid_2x2,
    "eval_metrics": build_eval_metrics,
    "chart_and_insights": build_chart_and_insights,
    "market_hero": build_market_hero,
    "two_panels": build_two_panels,
    "layers_stack": build_layers_stack,
    "today_vs_round2": build_today_vs_round2,
    "closing_sources": build_closing_sources,
    "sources_list": build_sources_list,
}


# ---------------------------------------------------------------------------
# Verification: overflow estimation, font size floor, body word counts
# ---------------------------------------------------------------------------

def _load_pil_font(pt: float, bold: bool) -> Optional[ImageFont.FreeTypeFont]:
    px = max(8, int(round(pt * 96.0 / 72.0)))
    candidates = FONT_PATHS_BOLD if bold else FONT_PATHS_REGULAR
    for p in candidates:
        if Path(p).is_file():
            try:
                return ImageFont.truetype(p, px)
            except Exception:
                continue
    return None


def _measure_text_px(text: str, pt: float, bold: bool) -> float:
    font = _load_pil_font(pt, bold)
    if font is not None:
        return float(font.getlength(text))
    # Conservative fallback if system font missing
    return len(text) * pt * (0.62 if bold else 0.56) * (96.0 / 72.0)


def _estimate_tf_height_in(text_frame, avail_w_in: float) -> float:
    avail_w_px = max(avail_w_in * 96.0, 20.0)
    total_px = 0.0
    for p in text_frame.paragraphs:
        runs = list(p.runs)
        full_text = "".join(r.text for r in runs)
        if not full_text.strip():
            continue
        max_pt = max((r.font.size.pt for r in runs if r.font.size), default=18.0)
        any_bold = any(bool(r.font.bold) for r in runs)
        line_mult = p.line_spacing if isinstance(p.line_spacing, (int, float)) else 1.20
        line_h_px = max_pt * (96.0 / 72.0) * max(float(line_mult), 1.15)

        # Simulate word wrap with 1.06 safety width multiplier
        lines_count = 0
        for hard_line in full_text.split("\n"):
            words = hard_line.split()
            if not words:
                lines_count += 1
                continue
            cur = words[0]
            lines_count += 1
            for w in words[1:]:
                cand = cur + " " + w
                if _measure_text_px(cand, max_pt, any_bold) * 1.06 <= avail_w_px:
                    cur = cand
                else:
                    lines_count += 1
                    cur = w
        sb = (p.space_before.pt if p.space_before else 0.0) * (96.0 / 72.0)
        sa = (p.space_after.pt if p.space_after else 0.0) * (96.0 / 72.0)
        total_px += sb + lines_count * line_h_px + sa
    return total_px / 96.0


def count_body_words_in_spec(spec: dict) -> int:
    """Count visible body words in a slide spec (excluding title, eyebrow, meta, notes)."""
    layout = spec["layout"]
    parts: List[str] = []
    if layout == "cover":
        parts.append(spec.get("one_sentence", ""))
    elif layout == "hero_stat_story":
        parts.extend([spec.get("stat_value", ""), spec.get("stat_caption", "")])
        parts.extend(spec.get("points", []))
    elif layout == "table_highlight":
        for row in spec.get("rows", []):
            parts.extend(row)
        if spec.get("note_bar"):
            parts.append(spec["note_bar"])
    elif layout == "split_compare":
        parts.append(spec.get("shared_quote", ""))
        for side in (spec["left"], spec["right"]):
            parts.extend(side.get("bullets", []))
            parts.append(side.get("outcome", ""))
    elif layout == "process_flow":
        for st in spec.get("steps", []):
            parts.append(st.get("body", ""))
        parts.append(spec.get("invariant", ""))
    elif layout == "three_columns":
        for c in spec.get("columns", []):
            parts.extend([c.get("gap", ""), c.get("fix", "")])
    elif layout == "architecture_split":
        rp = spec["rules_panel"]
        parts.extend(rp.get("states", []))
        parts.append(rp.get("footer", ""))
        for r in spec.get("vnpt_rows", []):
            parts.extend([r.get("product", ""), r.get("role", "")])
    elif layout == "grid_2x2":
        for c in spec.get("cards", []):
            parts.append(c.get("body", ""))
    elif layout == "eval_metrics":
        for m in spec.get("metrics", []):
            parts.extend([m.get("value", ""), m.get("detail", "")])
        parts.append(spec.get("caveat", ""))
    elif layout == "two_panels":
        for side in (spec["left"], spec["right"]):
            for it in side.get("items", []):
                if isinstance(it, dict):
                    parts.extend([it.get("label", ""), it.get("text", "")])
                else:
                    parts.append(str(it))
    elif layout == "layers_stack":
        for l in spec.get("layers", []):
            parts.append(l.get("body", ""))
        parts.append(spec.get("milestone", ""))
    elif layout == "closing_sources":
        parts.append(spec.get("closing_line", ""))
        parts.extend(spec.get("sources_lines", []))
    elif layout == "two_cases_compare":
        for side in (spec["left"], spec["right"]):
            parts.extend([side.get("amount", ""), side.get("subhead", ""), side.get("outcome", "")])
            parts.extend(side.get("bullets", []))
        parts.append(spec.get("takeaway", ""))
    elif layout == "screenshot_hero":
        parts.extend([spec.get("caption", ""), spec.get("shot_label", "")])
    elif layout == "flow_and_shots":
        for st in spec.get("steps", []):
            parts.append(st.get("title", ""))
        parts.extend([spec.get("invariant", ""), spec.get("shot_label", "")])
    elif layout == "workarounds_and_shot":
        for it in spec.get("workarounds", []):
            parts.extend([it.get("title", ""), it.get("gap", ""), it.get("watch", "")])
        parts.append(spec.get("shot_label", ""))
    elif layout == "chart_and_insights":
        parts.append(spec.get("chart_note", ""))
        for ins in spec.get("insights", []):
            parts.extend([ins.get("heading", ""), ins.get("body", "")])
        parts.append(spec.get("warning", ""))
    elif layout == "market_hero":
        h = spec["hero"]
        parts.extend([h.get("eyebrow", ""), h.get("big_number", ""), h.get("formula", ""), h.get("note", "")])
        parts.append(spec["market_sizes"].get("heading", ""))
        for t in spec["market_sizes"].get("tiles", []):
            parts.extend([t.get("label", ""), t.get("value", ""), t.get("sub", "")])
        for it in spec["gtm"].get("items", []):
            parts.extend([it.get("label", ""), it.get("text", "")])
    elif layout == "today_vs_round2":
        for side in (spec["today"], spec["round2"]):
            for it in side.get("items", []):
                parts.extend([it.get("label", ""), it.get("text", "")])
        if spec.get("pilot"):
            parts.extend([spec["pilot"].get("heading", ""), spec["pilot"].get("detail", "")])
        parts.append(spec.get("milestone", ""))
    elif layout == "sources_list":
        return 0

    return sum(len(p.split()) for p in parts if p)


BANNED_PHRASES = [
    "thất bại an toàn",
    "tiêm lệnh",
    "lệnh tiêm",
    "tệp vnpt ai",
    "add-on",
    "59/60",
    "mất trắng",
    "từ 01/03/2027",
    "from 01/03/2027",
]

VISIBLE_SHORTHAND_PATTERNS = [
    ("R2", re.compile(r"\bR2\b")),
    ("number+tr", re.compile(r"\d[\d,.]*tr\b", re.I)),
    ("NH", re.compile(r"\bNH\b")),
    ("GD", re.compile(r"\bGD\b")),
    ("TK", re.compile(r"\bTK\b")),
    ("~", re.compile(r"~")),
    (">", re.compile(r">")),
]


def _wrap_lines_for_check(text: str, pt: float, bold: bool, avail_w_px: float, safety: float = 1.0) -> List[str]:
    out: List[str] = []
    for hard in text.split("\n"):
        words = hard.split()
        if not words:
            continue
        cur = words[0]
        for w in words[1:]:
            cand = cur + " " + w
            if _measure_text_px(cand, pt, bold) * safety <= avail_w_px:
                cur = cand
            else:
                out.append(cur)
                cur = w
        out.append(cur)
    return out


def inspect_presentation(prs: Presentation) -> Dict[str, Any]:
    overflows: List[str] = []
    small_fonts: List[str] = []
    missing_notes: List[int] = []
    orphan_titles: List[str] = []
    banned_hits: List[str] = []
    min_body_font = 999.0
    min_source_font = 999.0

    def _check_banned(where: str, text: str, visible: bool = True) -> None:
        low = text.lower()
        for phrase in BANNED_PHRASES:
            if phrase in low:
                banned_hits.append(f"{where}: banned phrase '{phrase}' in '{text[:60]}'")
        if visible:
            for lbl, pat in VISIBLE_SHORTHAND_PATTERNS:
                if pat.search(text):
                    banned_hits.append(f"{where}: disallowed shorthand '{lbl}' in '{text[:70]}'")

    for s_idx, slide in enumerate(prs.slides, start=1):
        notes_txt = ""
        if slide.has_notes_slide:
            notes_txt = slide.notes_slide.notes_text_frame.text.strip()
        if not notes_txt:
            missing_notes.append(s_idx)
        else:
            _check_banned(f"Slide {s_idx} notes", notes_txt, visible=False)

        for shp in slide.shapes:
            is_source_el = shp.name in ("source_line", "source_slide")
            floor_pt = 10.0 if is_source_el else 18.0

            if shp.has_chart:
                chart = shp.chart
                if chart.has_title and chart.chart_title.has_text_frame:
                    for p in chart.chart_title.text_frame.paragraphs:
                        for r in p.runs:
                            if r.text.strip() and r.font.size:
                                pt = r.font.size.pt
                                min_body_font = min(min_body_font, pt)
                                if pt < 18.0:
                                    small_fonts.append(f"Slide {s_idx} chart title: {pt:.1f}pt < 18pt")
                for ax_name, ax in (("value_axis", chart.value_axis), ("category_axis", chart.category_axis)):
                    try:
                        sz = ax.tick_labels.font.size
                        if sz:
                            pt = sz.pt
                            min_body_font = min(min_body_font, pt)
                            if pt < 18.0:
                                small_fonts.append(f"Slide {s_idx} chart {ax_name}: {pt:.1f}pt < 18pt")
                    except Exception:
                        pass
                try:
                    dls = chart.plots[0].data_labels
                    if dls.font.size:
                        pt = dls.font.size.pt
                        min_body_font = min(min_body_font, pt)
                        if pt < 18.0:
                            small_fonts.append(f"Slide {s_idx} chart data_labels: {pt:.1f}pt < 18pt")
                except Exception:
                    pass
                continue

            if shp.has_text_frame:
                tf = shp.text_frame
                raw = tf.text.strip()
                if not raw:
                    continue
                _check_banned(f"Slide {s_idx} ({shp.name or 'text'})", raw)
                for p in tf.paragraphs:
                    for r in p.runs:
                        if r.text.strip() and r.font.size:
                            pt = r.font.size.pt
                            if is_source_el:
                                if pt < min_source_font:
                                    min_source_font = pt
                            else:
                                if pt < min_body_font:
                                    min_body_font = pt
                            if pt < floor_pt:
                                small_fonts.append(
                                    f"Slide {s_idx} ({shp.name or 'text'}): {pt:.1f}pt < {floor_pt:.0f}pt in '{r.text[:40]}'"
                                )
                ml = (tf.margin_left or 0) / 914400.0
                mr = (tf.margin_right or 0) / 914400.0
                mt = (tf.margin_top or 0) / 914400.0
                mb = (tf.margin_bottom or 0) / 914400.0
                avail_w = shp.width / 914400.0 - ml - mr
                avail_h = shp.height / 914400.0 - mt - mb
                est_h = _estimate_tf_height_in(tf, avail_w)
                if est_h > avail_h + 0.03:
                    overflows.append(
                        f"Slide {s_idx} textbox '{raw[:40]}': est {est_h:.2f}in > avail {avail_h:.2f}in"
                    )

                # Check title and takeaway orphan wrapping (at 1.00x and 1.05x width safety)
                if shp.name in ("slide_title", "takeaway_bar"):
                    title_pt = max((r.font.size.pt for p in tf.paragraphs for r in p.runs if r.font.size), default=24.0)
                    for mult in (1.00, 1.05):
                        lines = _wrap_lines_for_check(raw, title_pt, True, avail_w * 96.0, safety=mult)
                        if len(lines) >= 2 and len(lines[-1].split()) <= 2:
                            orphan_titles.append(
                                f"Slide {s_idx} {shp.name} (x{mult:.2f}): last line has {len(lines[-1].split())} word(s): '{lines[-1]}'"
                            )
                            break
                        if len(lines) >= 3:
                            orphan_titles.append(
                                f"Slide {s_idx} {shp.name} (x{mult:.2f}): wraps to {len(lines)} lines"
                            )
                            break

            if shp.has_table:
                tbl = shp.table
                for r_idx, row in enumerate(tbl.rows):
                    row_h_in = row.height / 914400.0
                    for c_idx, cell in enumerate(row.cells):
                        tf = cell.text_frame
                        raw = tf.text.strip()
                        if not raw:
                            continue
                        _check_banned(f"Slide {s_idx} table[{r_idx},{c_idx}]", raw)
                        for p in tf.paragraphs:
                            for r in p.runs:
                                if r.text.strip() and r.font.size:
                                    pt = r.font.size.pt
                                    if pt < min_body_font:
                                        min_body_font = pt
                                    if pt < 18.0:
                                        small_fonts.append(
                                            f"Slide {s_idx} table[{r_idx},{c_idx}]: {pt:.1f}pt < 18pt"
                                        )
                        col_w_in = tbl.columns[c_idx].width / 914400.0
                        ml = (cell.margin_left or 0) / 914400.0
                        mr = (cell.margin_right or 0) / 914400.0
                        mt = (cell.margin_top or 0) / 914400.0
                        mb = (cell.margin_bottom or 0) / 914400.0
                        est_h = _estimate_tf_height_in(tf, col_w_in - ml - mr)
                        avail_h = row_h_in - mt - mb
                        if est_h > avail_h + 0.03:
                            overflows.append(
                                f"Slide {s_idx} table[{r_idx},{c_idx}] '{raw[:30]}': "
                                f"est {est_h:.2f}in > avail {avail_h:.2f}in"
                            )

    return {
        "slides": len(prs.slides),
        "min_font_pt": min_body_font,
        "min_source_font_pt": min_source_font if min_source_font < 999.0 else None,
        "overflows": overflows,
        "small_fonts": small_fonts,
        "missing_notes": missing_notes,
        "orphan_titles": orphan_titles,
        "banned_hits": banned_hits,
    }


def build_deck(in_json: Path, out_pptx: Path) -> Tuple[Dict[str, Any], List[Tuple[int, int]]]:
    deck = json.loads(in_json.read_text(encoding="utf-8"))
    theme = get_theme(deck)
    thex = get_theme_hex(deck)
    footer = deck.get("footer", "")
    slides_spec = deck["slides"]
    total = len(slides_spec)

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank_layout = prs.slide_layouts[6]

    word_counts: List[Tuple[int, int]] = []
    for idx, spec in enumerate(slides_spec, start=1):
        layout_name = spec["layout"]
        if layout_name not in LAYOUT_BUILDERS:
            raise ValueError(f"Slide {idx}: unknown layout '{layout_name}'")
        slide = prs.slides.add_slide(blank_layout)
        LAYOUT_BUILDERS[layout_name](slide, spec, theme, thex, footer, idx, total)
        set_notes(slide, spec.get("notes", ""))
        word_counts.append((idx, count_body_words_in_spec(spec)))

    out_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_pptx))

    # Reopen saved file and inspect
    reopened = Presentation(str(out_pptx))
    report = inspect_presentation(reopened)
    return report, word_counts


def main(argv: List[str]) -> int:
    if len(argv) != 3:
        sys.stderr.write("Usage: python make_pptx.py deck.json out.pptx\n")
        return 2
    in_path = Path(argv[1])
    out_path = Path(argv[2])
    if not in_path.is_file():
        sys.stderr.write(f"Error: input JSON not found: {in_path}\n")
        return 1

    report, word_counts = build_deck(in_path, out_path)
    wc_summary = ", ".join(f"S{s}:{'SRC' if w == 0 else f'{w}w'}" for s, w in word_counts)
    src_pt_str = f"{report['min_source_font_pt']:.1f}pt" if report["min_source_font_pt"] else "n/a"
    print(
        f"Built {out_path} from {in_path} "
        f"(slides={report['slides']}, min_body_font={report['min_font_pt']:.1f}pt, "
        f"min_source_font={src_pt_str}, overflows={len(report['overflows'])}, "
        f"orphans={len(report['orphan_titles'])}, banned={len(report['banned_hits'])}, "
        f"missing_notes={len(report['missing_notes'])})"
    )
    print(f"Body word counts: {wc_summary}")
    failed = False
    if report["overflows"]:
        for ov in report["overflows"]:
            sys.stderr.write(f"OVERFLOW: {ov}\n")
        failed = True
    if report["small_fonts"]:
        for sf in report["small_fonts"]:
            sys.stderr.write(f"SMALL FONT: {sf}\n")
        failed = True
    if report["orphan_titles"]:
        for ot in report["orphan_titles"]:
            sys.stderr.write(f"ORPHAN TITLE: {ot}\n")
        failed = True
    if report["banned_hits"]:
        for bh in report["banned_hits"]:
            sys.stderr.write(f"BANNED PHRASE: {bh}\n")
        failed = True
    if report["missing_notes"]:
        sys.stderr.write(f"MISSING NOTES: slides {report['missing_notes']}\n")
        failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
