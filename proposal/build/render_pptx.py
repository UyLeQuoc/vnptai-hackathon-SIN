#!/usr/bin/env python3
"""Render every slide of a .pptx deck to PNG images using Pillow for visual checks.

Usage:
    python render_pptx.py in.pptx out_dir/ [--dpi 120] [--contact-sheet]

Reads geometry, fills, borders, shapes, tables, and per-run text styling directly
from the reopened .pptx via python-pptx so slides can be checked by eye on hosts
without PowerPoint or LibreOffice.
"""
from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path
from typing import List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE, MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn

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
FONT_PATHS_ITALIC = [
    "/System/Library/Fonts/Supplemental/Arial Italic.ttf",
    "/Library/Fonts/Arial Italic.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf",
]

_FONT_CACHE = {}


def load_font(pt: float, bold: bool = False, italic: bool = False, dpi: int = 120) -> ImageFont.FreeTypeFont:
    px = max(8, int(round(pt * dpi / 72.0)))
    key = (px, bold, italic)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    paths = FONT_PATHS_BOLD if bold else (FONT_PATHS_ITALIC if italic else FONT_PATHS_REGULAR)
    for p in paths + FONT_PATHS_REGULAR:
        if Path(p).is_file():
            try:
                fnt = ImageFont.truetype(p, px)
                _FONT_CACHE[key] = fnt
                return fnt
            except Exception:
                continue
    fnt = ImageFont.load_default()
    _FONT_CACHE[key] = fnt
    return fnt


def rgb_tuple(rgb, default=(11, 34, 53)) -> Tuple[int, int, int]:
    if rgb is None:
        return default
    return (int(rgb[0]), int(rgb[1]), int(rgb[2]))


def hex_to_tuple(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def get_solid_fill(fill_obj) -> Optional[Tuple[int, int, int]]:
    try:
        if fill_obj.type == 1:  # MSO_FILL.SOLID
            return rgb_tuple(fill_obj.fore_color.rgb)
    except Exception:
        pass
    return None


def get_line_style(line_obj, dpi: int) -> Tuple[Optional[Tuple[int, int, int]], int]:
    try:
        col = get_solid_fill(line_obj.fill)
        if col is None:
            return None, 0
        w_pt = line_obj.width.pt if line_obj.width else 0.75
        return col, max(1, int(round(w_pt * dpi / 72.0)))
    except Exception:
        return None, 0


def get_cell_border_color(cell, side_tag: str) -> Optional[Tuple[int, int, int]]:
    tcPr = cell._tc.find(qn("a:tcPr"))
    if tcPr is None:
        return None
    ln = tcPr.find(qn(side_tag))
    if ln is None or ln.find(qn("a:noFill")) is not None:
        return None
    sf = ln.find(qn("a:solidFill"))
    if sf is None:
        return None
    srgb = sf.find(qn("a:srgbClr"))
    if srgb is not None and srgb.get("val"):
        return hex_to_tuple(srgb.get("val"))
    return None


def wrap_styled_runs(
    runs: List[Tuple[str, float, bool, bool, Tuple[int, int, int]]],
    max_w: float,
    dpi: int,
) -> List[List[Tuple[str, ImageFont.FreeTypeFont, Tuple[int, int, int], float]]]:
    """Wrap a paragraph's styled runs into visual lines preserving per-run styling."""
    # Break runs into (word_or_space, font, color, pt) tokens
    tokens: List[Tuple[str, ImageFont.FreeTypeFont, Tuple[int, int, int], float]] = []
    for txt, pt, bold, italic, col in runs:
        fnt = load_font(pt, bold=bold, italic=italic, dpi=dpi)
        parts = txt.split("\n")
        for p_i, part in enumerate(parts):
            if p_i > 0:
                tokens.append(("\n", fnt, col, pt))
            # Split preserving spaces
            cur = []
            for ch in part:
                if ch == " ":
                    if cur:
                        tokens.append(("".join(cur), fnt, col, pt))
                        cur = []
                    tokens.append((" ", fnt, col, pt))
                else:
                    cur.append(ch)
            if cur:
                tokens.append(("".join(cur), fnt, col, pt))

    lines: List[List[Tuple[str, ImageFont.FreeTypeFont, Tuple[int, int, int], float]]] = [[]]
    line_w = 0.0
    for tok_txt, fnt, col, pt in tokens:
        if tok_txt == "\n":
            lines.append([])
            line_w = 0.0
            continue
        tw = float(fnt.getlength(tok_txt))
        if tok_txt == " " and not lines[-1]:
            continue
        if lines[-1] and tok_txt != " " and line_w + tw > max_w:
            # Trim trailing space on previous line
            while lines[-1] and lines[-1][-1][0] == " ":
                lines[-1].pop()
            lines.append([(tok_txt, fnt, col, pt)])
            line_w = tw
        else:
            lines[-1].append((tok_txt, fnt, col, pt))
            line_w += tw
    # Clean trailing spaces
    for ln in lines:
        while ln and ln[-1][0] == " ":
            ln.pop()
    return lines


def draw_text_frame(
    draw: ImageDraw.ImageDraw,
    tf,
    x0: float,
    y0: float,
    w: float,
    h: float,
    ml: float,
    mr: float,
    mt: float,
    mb: float,
    anchor,
    dpi: int,
) -> None:
    ax, ay = x0 + ml, y0 + mt
    aw, ah = max(w - ml - mr, 10.0), max(h - mt - mb, 10.0)

    rendered_lines = []
    for p in tf.paragraphs:
        runs_in = []
        for r in p.runs:
            if not r.text:
                continue
            pt = r.font.size.pt if r.font.size else 18.0
            bold = bool(r.font.bold)
            italic = bool(r.font.italic)
            col = (11, 34, 53)
            try:
                if r.font.color and r.font.color.type == 1:
                    col = rgb_tuple(r.font.color.rgb)
            except Exception:
                pass
            runs_in.append((r.text, pt, bold, italic, col))
        if not runs_in or not "".join(x[0] for x in runs_in).strip():
            continue

        line_mult = float(p.line_spacing) if isinstance(p.line_spacing, (int, float)) else 1.18
        sb_px = (p.space_before.pt if p.space_before else 0.0) * dpi / 72.0
        sa_px = (p.space_after.pt if p.space_after else 0.0) * dpi / 72.0
        wrapped = wrap_styled_runs(runs_in, aw, dpi)
        for w_i, ln in enumerate(wrapped):
            max_pt = max((seg[3] for seg in ln), default=18.0)
            lh_px = max_pt * (dpi / 72.0) * max(line_mult, 1.12)
            extra_top = sb_px if w_i == 0 else 0.0
            extra_bot = sa_px if w_i == len(wrapped) - 1 else 0.0
            rendered_lines.append((ln, lh_px, extra_top, extra_bot, p.alignment))

    total_h = sum(lh + et + eb for _, lh, et, eb, _ in rendered_lines)
    if anchor == MSO_ANCHOR.MIDDLE:
        cy = ay + max(0.0, (ah - total_h) / 2.0)
    elif anchor == MSO_ANCHOR.BOTTOM:
        cy = ay + max(0.0, ah - total_h)
    else:
        cy = ay

    for ln, lh_px, extra_top, extra_bot, align in rendered_lines:
        cy += extra_top
        line_w = sum(float(seg[1].getlength(seg[0])) for seg in ln)
        if align == PP_ALIGN.CENTER:
            tx = ax + (aw - line_w) / 2.0
        elif align == PP_ALIGN.RIGHT:
            tx = ax + aw - line_w
        else:
            tx = ax
        for seg_txt, fnt, col, _pt in ln:
            draw.text((tx, cy), seg_txt, font=fnt, fill=col)
            tx += float(fnt.getlength(seg_txt))
        cy += lh_px + extra_bot


def draw_chart_shape(
    draw: ImageDraw.ImageDraw,
    chart,
    x: float,
    y: float,
    w: float,
    h: float,
    dpi: int,
) -> None:
    """Render a native PowerPoint column/bar chart directly from its XML & data."""
    navy = (11, 34, 53)
    muted = (74, 96, 115)
    grid_col = (203, 213, 225)
    default_bars = [(148, 163, 184), (13, 79, 108), (232, 163, 23)]

    pad_x = 0.14 * dpi
    pad_top = 0.08 * dpi
    title_h = 0.0

    # Chart title
    if chart.has_title and chart.chart_title.has_text_frame:
        t_txt = chart.chart_title.text_frame.text.strip()
        if t_txt:
            t_pt = 18.0
            try:
                for p in chart.chart_title.text_frame.paragraphs:
                    for r in p.runs:
                        if r.font.size:
                            t_pt = r.font.size.pt
                            break
            except Exception:
                pass
            tfnt = load_font(t_pt, bold=True, dpi=dpi)
            tw = float(tfnt.getlength(t_txt))
            draw.text((x + (w - tw) / 2.0, y + pad_top), t_txt, font=tfnt, fill=navy)
            title_h = t_pt * (dpi / 72.0) * 1.45

    plot = chart.plots[0]
    cats = [str(c) for c in plot.categories]
    series = plot.series[0]
    vals = [float(v) if v is not None else 0.0 for v in series.values]

    # Axis max
    max_val = 30.0
    major_unit = 10.0
    try:
        if chart.value_axis.maximum_scale:
            max_val = float(chart.value_axis.maximum_scale)
        else:
            max_val = max(vals + [1.0]) * 1.2
        if chart.value_axis.major_unit:
            major_unit = float(chart.value_axis.major_unit)
    except Exception:
        max_val = max(vals + [1.0]) * 1.2

    # Per-point bar colors from XML
    bar_cols = []
    for i in range(len(vals)):
        col = default_bars[i % len(default_bars)]
        try:
            pt_fill = series.points[i].format.fill
            c_read = get_solid_fill(pt_fill)
            if c_read is not None:
                col = c_read
        except Exception:
            pass
        bar_cols.append(col)

    axis_fnt = load_font(18.0, bold=False, dpi=dpi)
    cat_fnt = load_font(18.0, bold=True, dpi=dpi)
    lbl_fnt = load_font(18.0, bold=True, dpi=dpi)

    y_lbl_w = max(float(axis_fnt.getlength(str(int(round(max_val))))), 36.0) + 12.0
    plot_l = x + pad_x + y_lbl_w
    plot_r = x + w - pad_x
    plot_t = y + pad_top + title_h + 0.34 * dpi  # headroom for top data labels
    # Bottom headroom for up to 2 wrapped lines of category labels with clean clearance
    cat_lh = 18.0 * (dpi / 72.0) * 1.18
    plot_b = y + h - (cat_lh * 2.55 + 0.14 * dpi)
    plot_w = max(plot_r - plot_l, 40.0)
    plot_h = max(plot_b - plot_t, 40.0)

    # Horizontal gridlines + Y ticks
    v = 0.0
    ticks = []
    while v <= max_val + 1e-6:
        ticks.append(v)
        v += major_unit
    if max_val not in ticks and abs(max_val - ticks[-1]) > 0.01:
        ticks.append(max_val)

    for tv in ticks:
        frac = tv / max(max_val, 1e-6)
        gy = plot_b - frac * plot_h
        is_zero = abs(tv) < 1e-6
        draw.line([(plot_l, gy), (plot_r, gy)], fill=muted if is_zero else grid_col, width=max(1, int(round(dpi / 96.0))))
        t_str = str(int(round(tv)))
        tw = float(axis_fnt.getlength(t_str))
        draw.text((plot_l - tw - 8.0, gy - (18.0 * dpi / 72.0) * 0.55), t_str, font=axis_fnt, fill=muted)

    # Bars, data labels, category labels
    n = max(len(vals), 1)
    slot_w = plot_w / n
    bar_w = slot_w * 0.52

    for i, val in enumerate(vals):
        cx = plot_l + (i + 0.5) * slot_w
        bx0 = cx - bar_w / 2.0
        bx1 = cx + bar_w / 2.0
        bh = (val / max(max_val, 1e-6)) * plot_h
        by0 = plot_b - bh
        if bh >= 2.0:
            draw.rectangle([bx0, by0, bx1, plot_b], fill=bar_cols[i])
        else:
            # Draw crisp baseline indicator for 0 value
            draw.rectangle([bx0, plot_b - 3, bx1, plot_b], fill=bar_cols[i])

        # Data label above bar
        val_str = str(int(round(val))) if abs(val - round(val)) < 1e-6 else f"{val:.1f}"
        vw = float(lbl_fnt.getlength(val_str))
        draw.text((cx - vw / 2.0, by0 - 18.0 * (dpi / 72.0) * 1.25), val_str, font=lbl_fnt, fill=navy)

        # Category label below axis (supporting explicit \n or wrapping)
        cat_txt = cats[i] if i < len(cats) else ""
        lines = []
        for hard in cat_txt.split("\n"):
            words = hard.split()
            if not words:
                continue
            cur = words[0]
            for wd in words[1:]:
                cand = cur + " " + wd
                if float(cat_fnt.getlength(cand)) <= slot_w * 0.96:
                    cur = cand
                else:
                    lines.append(cur)
                    cur = wd
            lines.append(cur)
        cy = plot_b + 0.06 * dpi
        for ln in lines:
            lw = float(cat_fnt.getlength(ln))
            draw.text((cx - lw / 2.0, cy), ln, font=cat_fnt, fill=navy)
            cy += cat_lh


def render_slide(slide, sw_px: int, sh_px: int, dpi: int) -> Image.Image:
    bg = get_solid_fill(slide.background.fill) or (255, 255, 255)
    im = Image.new("RGB", (sw_px, sh_px), bg)
    draw = ImageDraw.Draw(im)

    for shp in slide.shapes:
        x = shp.left / 914400.0 * dpi
        y = shp.top / 914400.0 * dpi
        w = shp.width / 914400.0 * dpi
        h = shp.height / 914400.0 * dpi

        if shp.shape_type == MSO_SHAPE_TYPE.PICTURE:
            try:
                pic_im = Image.open(io.BytesIO(shp.image.blob)).convert("RGBA")
                tw = max(1, int(round(w)))
                th = max(1, int(round(h)))
                pic_resized = pic_im.resize((tw, th), Image.Resampling.LANCZOS)
                im.paste(pic_resized, (int(round(x)), int(round(y))), pic_resized)
            except Exception as exc:
                draw.rectangle([x, y, x + w, y + h], fill=(240, 240, 240), outline=(180, 0, 0), width=2)
                draw.text((x + 8, y + 8), f"IMG ERR: {exc}", fill=(180, 0, 0))
            continue

        if shp.has_chart:
            draw_chart_shape(draw, shp.chart, x, y, w, h, dpi)
            continue

        if shp.has_table:
            tbl = shp.table
            ry = y
            for row in tbl.rows:
                rh = row.height / 914400.0 * dpi
                rx = x
                for c_idx, cell in enumerate(row.cells):
                    cw = tbl.columns[c_idx].width / 914400.0 * dpi
                    cbg = get_solid_fill(cell.fill) or (255, 255, 255)
                    draw.rectangle([rx, ry, rx + cw, ry + rh], fill=cbg)
                    # Draw explicit cell borders
                    b_top = get_cell_border_color(cell, "a:lnT")
                    b_bot = get_cell_border_color(cell, "a:lnB")
                    b_lft = get_cell_border_color(cell, "a:lnL")
                    b_rgt = get_cell_border_color(cell, "a:lnR")
                    bw = max(1, int(round(dpi / 96.0)))
                    if b_top:
                        draw.line([(rx, ry), (rx + cw, ry)], fill=b_top, width=bw)
                    if b_bot:
                        draw.line([(rx, ry + rh), (rx + cw, ry + rh)], fill=b_bot, width=bw)
                    if b_lft:
                        draw.line([(rx, ry), (rx, ry + rh)], fill=b_lft, width=bw)
                    if b_rgt:
                        draw.line([(rx + cw, ry), (rx + cw, ry + rh)], fill=b_rgt, width=bw)

                    draw_text_frame(
                        draw,
                        cell.text_frame,
                        rx,
                        ry,
                        cw,
                        rh,
                        (cell.margin_left or 0) / 914400.0 * dpi,
                        (cell.margin_right or 0) / 914400.0 * dpi,
                        (cell.margin_top or 0) / 914400.0 * dpi,
                        (cell.margin_bottom or 0) / 914400.0 * dpi,
                        cell.vertical_anchor or MSO_ANCHOR.MIDDLE,
                        dpi,
                    )
                    rx += cw
                ry += rh
            continue

        # Geometric shapes
        fill_col = get_solid_fill(shp.fill) if shp.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE else None
        line_col, line_w = (
            get_line_style(shp.line, dpi) if shp.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE else (None, 0)
        )
        if fill_col is not None or line_col is not None:
            auto_type = getattr(shp, "auto_shape_type", None)
            if auto_type == MSO_AUTO_SHAPE_TYPE.CHEVRON:
                tip = min(w * 0.45, h * 0.45)
                pts = [
                    (x, y),
                    (x + w - tip, y),
                    (x + w, y + h / 2.0),
                    (x + w - tip, y + h),
                    (x, y + h),
                    (x + tip, y + h / 2.0),
                ]
                draw.polygon(pts, fill=fill_col, outline=line_col)
            elif auto_type == MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE:
                radius = max(4, int(round(min(w, h) * 0.14)))
                draw.rounded_rectangle(
                    [x, y, x + w, y + h],
                    radius=radius,
                    fill=fill_col,
                    outline=line_col,
                    width=line_w,
                )
            else:
                draw.rectangle(
                    [x, y, x + w, y + h],
                    fill=fill_col,
                    outline=line_col,
                    width=line_w,
                )

        if shp.has_text_frame and shp.text_frame.text.strip():
            tf = shp.text_frame
            draw_text_frame(
                draw,
                tf,
                x,
                y,
                w,
                h,
                (tf.margin_left or 0) / 914400.0 * dpi,
                (tf.margin_right or 0) / 914400.0 * dpi,
                (tf.margin_top or 0) / 914400.0 * dpi,
                (tf.margin_bottom or 0) / 914400.0 * dpi,
                tf.vertical_anchor or MSO_ANCHOR.TOP,
                dpi,
            )
    return im


def render_deck(in_pptx: Path, out_dir: Path, dpi: int = 120, contact_sheet: bool = False) -> List[Path]:
    prs = Presentation(str(in_pptx))
    sw_px = int(round(prs.slide_width.inches * dpi))
    sh_px = int(round(prs.slide_height.inches * dpi))
    out_dir.mkdir(parents=True, exist_ok=True)

    outputs: List[Path] = []
    images: List[Image.Image] = []
    for idx, slide in enumerate(prs.slides, start=1):
        im = render_slide(slide, sw_px, sh_px, dpi)
        p = out_dir / f"slide-{idx:02d}.png"
        im.save(p)
        outputs.append(p)
        images.append(im)

    if contact_sheet and images:
        thumb_w, thumb_h = 640, int(round(640 * sh_px / sw_px))
        cols = 3
        rows = (len(images) + cols - 1) // cols
        pad = 12
        sheet = Image.new(
            "RGB",
            (cols * thumb_w + (cols + 1) * pad, rows * thumb_h + (rows + 1) * pad),
            (226, 232, 240),
        )
        for i, im in enumerate(images):
            r, c = divmod(i, cols)
            sheet.paste(
                im.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS),
                (pad + c * (thumb_w + pad), pad + r * (thumb_h + pad)),
            )
        cs_path = out_dir / "contact-sheet.png"
        sheet.save(cs_path)
        outputs.append(cs_path)

    return outputs


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser(description="Render every slide of a .pptx file to PNGs.")
    parser.add_argument("in_pptx", type=Path, help="Input .pptx file")
    parser.add_argument("out_dir", type=Path, help="Output directory for slide-NN.png files")
    parser.add_argument("--dpi", type=int, default=120, help="Render resolution in DPI (default: 120 -> 1600x900)")
    parser.add_argument("--contact-sheet", action="store_true", help="Also write contact-sheet.png")
    args = parser.parse_args(argv[1:])

    if not args.in_pptx.is_file():
        sys.stderr.write(f"Error: input file not found: {args.in_pptx}\n")
        return 1

    paths = render_deck(args.in_pptx, args.out_dir, dpi=args.dpi, contact_sheet=args.contact_sheet)
    print(f"Rendered {len(paths)} PNG(s) from {args.in_pptx} to {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
