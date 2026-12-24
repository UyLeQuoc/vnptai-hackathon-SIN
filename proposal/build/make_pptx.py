#!/usr/bin/env python3
"""Build a 16:9 PowerPoint (.pptx) presentation from a structured JSON deck file.

Usage:
    python make_pptx.py deck.vi.json out.pptx

All text, labels, footer strings, tables, and speaker notes come from the JSON
input so another language version only requires a translated JSON file.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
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
        add_textbox(
            slide,
            0.65,
            0.54 if compact_header else 0.62,
            12.03,
            0.62 if compact_header else 1.10,
            [
                {
                    "text": spec["title"],
                    "size": spec.get("title_size", 23 if compact_header else 25),
                    "bold": True,
                    "color": theme["navy"],
                    "line_spacing": 1.12,
                }
            ],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0,
            margin_tb=0,
        )

        # Crisp rule under title
        rule_y = 1.22 if compact_header else 1.78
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

    add_textbox(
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
    add_standard_header_footer(slide, spec, theme, footer, idx, total)

    headers: List[str] = spec["headers"]
    rows: List[List[str]] = spec["rows"]
    col_fracs: List[float] = spec.get("col_widths") or [1.0 / len(headers)] * len(headers)
    hi_row: Optional[int] = spec.get("highlight_row")  # 1-indexed data row
    hi_col: Optional[int] = spec.get("highlight_col")  # 0-indexed column
    font_size = float(spec.get("table_font_size", 18.5))

    note_bar = spec.get("note_bar", "")
    long_note = len(note_bar) > 95
    table_top = 1.98 if long_note else 2.04
    table_h = 3.44 if long_note else (3.92 if note_bar else 4.66)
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
            add_rect(slide, 0.65, 6.12, 12.03, 0.62, theme["navy"])
            add_rect(slide, 0.65, 6.12, 0.12, 0.62, theme["amber"])
            add_textbox(
                slide,
                0.92,
                6.16,
                11.60,
                0.54,
                [{"text": note_bar, "size": 19, "bold": True, "color": theme["white"]}],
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
    add_standard_header_footer(slide, spec, theme, footer, idx, total)

    # Left panel: Deterministic rules
    left = spec["rules_panel"]
    add_rect(slide, 0.65, 2.05, 4.65, 4.65, theme["navy"])
    add_rect(slide, 0.65, 2.05, 4.65, 0.11, theme["amber"])
    add_textbox(
        slide,
        0.88,
        2.28,
        4.20,
        0.54,
        [{"text": left["heading"], "size": 21, "bold": True, "color": theme["amber"]}],
        margin_lr=0.02,
        margin_tb=0.02,
    )

    # 3 state chips
    chips = left["states"]
    chip_styles = [
        (theme["teal"], theme["white"]),
        (theme["amber"], theme["navy"]),
        (theme["white"], theme["navy"]),
    ]
    cy = 2.94
    for i_c, st_txt in enumerate(chips):
        bg, fg = chip_styles[i_c % len(chip_styles)]
        add_rect(slide, 0.88, cy, 4.20, 0.64, bg, rounded=True)
        add_textbox(
            slide,
            0.96,
            cy + 0.04,
            4.04,
            0.56,
            [{"text": st_txt, "size": 18.5, "bold": True, "color": fg, "align": PP_ALIGN.CENTER}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.02,
        )
        cy += 0.76

    add_textbox(
        slide,
        0.88,
        5.30,
        4.20,
        1.24,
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
        nrows, 2, Inches(5.54), Inches(2.05), Inches(7.14), Inches(4.65)
    )
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(2.65)
    tbl.columns[1].width = Inches(4.49)

    hdr_h = 0.72
    row_h = (4.65 - hdr_h) / max(len(rows), 1)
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
    add_standard_header_footer(slide, spec, theme, footer, idx, total)

    cards = spec["cards"]
    gap_x = 0.39
    gap_y = 0.30
    cw = (12.03 - gap_x) / 2.0
    ch = (4.64 - gap_y) / 2.0

    positions = [
        (0.65, 2.06),
        (0.65 + cw + gap_x, 2.06),
        (0.65, 2.06 + ch + gap_y),
        (0.65 + cw + gap_x, 2.06 + ch + gap_y),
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
    add_standard_header_footer(slide, spec, theme, footer, idx, total)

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

        add_rect(slide, x, 2.06, pw, 0.78, hdr_bg)
        add_textbox(
            slide,
            x + 0.20,
            2.10,
            pw - 0.40,
            0.70,
            [{"text": pan["heading"], "size": 21, "bold": True, "color": hdr_fg}],
            anchor=MSO_ANCHOR.MIDDLE,
            margin_lr=0.04,
            margin_tb=0.02,
        )

        add_rect(slide, x, 2.84, pw, 3.86, body_bg, border_color=theme["border"], border_pt=0.75)
        items = pan["items"]
        n = len(items)
        inner_y = 3.04
        slot_h = 3.46 / max(n, 1)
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

    add_textbox(
        slide,
        0.65,
        0.84,
        12.03,
        1.25,
        [
            {
                "text": spec["title"],
                "size": 31,
                "bold": True,
                "color": theme["white"],
                "line_spacing": 1.15,
            }
        ],
        anchor=MSO_ANCHOR.MIDDLE,
        margin_lr=0,
        margin_tb=0,
    )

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
                    "space_after": 1.8,
                    "line_spacing": 1.12,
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
    "hero_stat_story": build_hero_stat_story,
    "table_highlight": build_table_highlight,
    "split_compare": build_split_compare,
    "process_flow": build_process_flow,
    "three_columns": build_three_columns,
    "architecture_split": build_architecture_split,
    "grid_2x2": build_grid_2x2,
    "eval_metrics": build_eval_metrics,
    "two_panels": build_two_panels,
    "layers_stack": build_layers_stack,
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
    elif layout == "sources_list":
        return 0

    return sum(len(p.split()) for p in parts if p)


def inspect_presentation(prs: Presentation) -> Dict[str, Any]:
    overflows: List[str] = []
    small_fonts: List[str] = []
    missing_notes: List[int] = []
    min_body_font = 999.0
    min_source_font = 999.0

    for s_idx, slide in enumerate(prs.slides, start=1):
        notes_txt = ""
        if slide.has_notes_slide:
            notes_txt = slide.notes_slide.notes_text_frame.text.strip()
        if not notes_txt:
            missing_notes.append(s_idx)

        for shp in slide.shapes:
            is_source_el = shp.name in ("source_line", "source_slide")
            floor_pt = 10.0 if is_source_el else 18.0

            if shp.has_text_frame:
                tf = shp.text_frame
                raw = tf.text.strip()
                if not raw:
                    continue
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

            if shp.has_table:
                tbl = shp.table
                for r_idx, row in enumerate(tbl.rows):
                    row_h_in = row.height / 914400.0
                    for c_idx, cell in enumerate(row.cells):
                        tf = cell.text_frame
                        raw = tf.text.strip()
                        if not raw:
                            continue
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
        f"missing_notes={len(report['missing_notes'])})"
    )
    print(f"Body word counts: {wc_summary}")
    if report["overflows"]:
        for ov in report["overflows"]:
            sys.stderr.write(f"OVERFLOW: {ov}\n")
        return 1
    if report["small_fonts"]:
        for sf in report["small_fonts"]:
            sys.stderr.write(f"SMALL FONT: {sf}\n")
        return 1
    if report["missing_notes"]:
        sys.stderr.write(f"MISSING NOTES: slides {report['missing_notes']}\n")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
