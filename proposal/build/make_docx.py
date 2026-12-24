#!/usr/bin/env python3
"""Convert a proposal Markdown file to a styled A4 Word (.docx) document.

Usage:
    python make_docx.py in.md out.docx

Supported Markdown elements:
    - Optional YAML frontmatter (title, subtitle, eyebrow, meta)
    - Headings (# through ######); leading H1 becomes a styled title block
    - Paragraphs with bold, italic, bold-italic, inline code, links, autolinks
    - Bullet lists (-, *, +) and numbered lists (1., 2.), including nesting and
      multi-line wrapped items; each numbered list restarts cleanly at 1
    - Pipe tables with alignment, repeated header rows, smart A4 column widths
    - Standalone images (![alt](path)) scaled proportionally to fit A4
    - Mermaid fenced blocks replaced by diagram-N.png if present next to in.md
    - Fenced code blocks, blockquotes, horizontal rules
    - Explicit page breaks: <!-- pagebreak -->, \\pagebreak, \\newpage,
      <div style="page-break-after: always;"></div>, or form feed (\\f)
"""
from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, List, Optional, Sequence, Tuple

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Mm, Pt, RGBColor
from PIL import Image

# Brand palette (Second Thought)
HEX_NAVY = "0B2235"
HEX_TEAL = "0D4F6C"
HEX_AMBER = "E8A317"
HEX_WHITE = "FFFFFF"
HEX_BODY = "1F2933"
HEX_MUTED = "4A6073"
HEX_TINT = "F4F7FA"
HEX_TINT_TEAL = "EEF5F8"
HEX_CODE_BG = "F1F5F9"
HEX_BORDER = "CBD5E1"

RGB_NAVY = RGBColor(0x0B, 0x22, 0x35)
RGB_TEAL = RGBColor(0x0D, 0x4F, 0x6C)
RGB_AMBER = RGBColor(0xE8, 0xA3, 0x17)
RGB_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RGB_BODY = RGBColor(0x1F, 0x29, 0x33)
RGB_MUTED = RGBColor(0x4A, 0x60, 0x73)

FONT_BODY = "Arial"
FONT_MONO = "Courier New"

# A4 geometry: 210 mm x 297 mm, 22 mm margins -> 166 mm usable width
A4_WIDTH_MM = 210.0
A4_HEIGHT_MM = 297.0
MARGIN_MM = 22.0
USABLE_WIDTH_MM = A4_WIDTH_MM - 2 * MARGIN_MM  # 166.0 mm
USABLE_WIDTH_TWIPS = int(round(USABLE_WIDTH_MM / 25.4 * 1440))  # 9411 dxa
MAX_IMAGE_HEIGHT_MM = 175.0

PAGE_BREAK_RE = re.compile(
    r"^\s*(?:"
    r"<!--\s*page[- ]?break\s*-->"
    r"|\\(?:pagebreak|newpage)"
    r"|\[\[\s*page[- ]?break\s*\]\]"
    r"|<div[^>]*page-break-(?:after|before)\s*:\s*always[^>]*>\s*(?:</div>)?"
    r"|\f"
    r")\s*$",
    re.IGNORECASE,
)
HR_RE = re.compile(r"^\s*(?:[-*_]\s*){3,}$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)(?:\s+#+\s*)?$")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})\s*([A-Za-z0-9_+-]*)\s*$")
IMAGE_LINE_RE = re.compile(r'^\s*!\[([^\]]*)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)\s*$')
BULLET_RE = re.compile(r"^(\s*)[-*+]\s+(.*)$")
ORDERED_RE = re.compile(r"^(\s*)\d+[.)]\s+(.*)$")
QUOTE_RE = re.compile(r"^\s*>\s?(.*)$")
TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)+\|?\s*$")


@dataclass
class InlineToken:
    kind: str  # text | code | link | image
    text: str = ""
    url: str = ""
    bold: bool = False
    italic: bool = False


@dataclass
class Block:
    kind: str
    data: Any = None


# ---------------------------------------------------------------------------
# Markdown parsing
# ---------------------------------------------------------------------------

def parse_frontmatter(lines: List[str]) -> Tuple[dict, List[str]]:
    if not lines or lines[0].strip() != "---":
        return {}, lines
    meta: dict = {}
    for idx in range(1, min(len(lines), 40)):
        line = lines[idx].strip()
        if line in ("---", "..."):
            return meta, lines[idx + 1 :]
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip().strip('"').strip("'")
    return {}, lines


def split_pipe_row(line: str) -> List[str]:
    """Split a Markdown table row into cell strings, respecting \\| and `code`."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith(r"\|"):
        s = s[:-1]
    cells: List[str] = []
    buf: List[str] = []
    in_code = False
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            buf.append("|")
            i += 2
            continue
        if ch == "`":
            in_code = not in_code
            buf.append(ch)
            i += 1
            continue
        if ch == "|" and not in_code:
            cells.append("".join(buf).strip())
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    cells.append("".join(buf).strip())
    return cells


def parse_alignments(sep_line: str, expected_cols: int) -> List[str]:
    parts = split_pipe_row(sep_line)
    aligns: List[str] = []
    for p in parts:
        p = p.strip()
        if p.startswith(":") and p.endswith(":"):
            aligns.append("center")
        elif p.endswith(":"):
            aligns.append("right")
        else:
            aligns.append("left")
    while len(aligns) < expected_cols:
        aligns.append("left")
    return aligns[:expected_cols]


def looks_like_pipe_row(line: str) -> bool:
    s = line.strip()
    return "|" in s and (s.startswith("|") or s.count("|") >= 2)


def is_block_start(lines: List[str], idx: int) -> bool:
    line = lines[idx]
    if not line.strip():
        return True
    if PAGE_BREAK_RE.match(line):
        return True
    if FENCE_RE.match(line):
        return True
    if HEADING_RE.match(line):
        return True
    if HR_RE.match(line):
        return True
    if IMAGE_LINE_RE.match(line):
        return True
    if QUOTE_RE.match(line):
        return True
    if BULLET_RE.match(line) or ORDERED_RE.match(line):
        return True
    if looks_like_pipe_row(line):
        if idx + 1 < len(lines) and TABLE_SEP_RE.match(lines[idx + 1]):
            return True
    return False


def parse_markdown(text: str) -> Tuple[dict, List[Block]]:
    raw_lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    meta, lines = parse_frontmatter(raw_lines)
    blocks: List[Block] = []
    i = 0
    n = len(lines)
    mermaid_counter = 0

    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue

        # Page break
        if PAGE_BREAK_RE.match(line):
            blocks.append(Block("pagebreak"))
            i += 1
            continue

        # Fenced code / mermaid block
        m_fence = FENCE_RE.match(line)
        if m_fence:
            fence_str = m_fence.group(1)
            fence_char = fence_str[0]
            fence_len = len(fence_str)
            lang = m_fence.group(2).strip().lower()
            code_lines: List[str] = []
            i += 1
            while i < n:
                end_check = lines[i].strip()
                if (
                    len(end_check) >= fence_len
                    and set(end_check) == {fence_char}
                ):
                    i += 1
                    break
                code_lines.append(lines[i])
                i += 1
            if lang == "mermaid":
                mermaid_counter += 1
                blocks.append(
                    Block(
                        "mermaid",
                        {"index": mermaid_counter, "code": "\n".join(code_lines)},
                    )
                )
            else:
                blocks.append(
                    Block("code", {"lang": lang, "code": "\n".join(code_lines)})
                )
            continue

        # Heading
        m_head = HEADING_RE.match(line)
        if m_head:
            blocks.append(
                Block(
                    "heading",
                    {"level": len(m_head.group(1)), "text": m_head.group(2).strip()},
                )
            )
            i += 1
            continue

        # Horizontal rule
        if HR_RE.match(line):
            blocks.append(Block("hr"))
            i += 1
            continue

        # Standalone image
        m_img = IMAGE_LINE_RE.match(line)
        if m_img:
            blocks.append(
                Block(
                    "image",
                    {
                        "alt": m_img.group(1).strip(),
                        "src": m_img.group(2).strip(),
                        "title": (m_img.group(3) or "").strip(),
                    },
                )
            )
            i += 1
            continue

        # Table (with header + separator row)
        if (
            looks_like_pipe_row(line)
            and i + 1 < n
            and TABLE_SEP_RE.match(lines[i + 1])
        ):
            header = split_pipe_row(line)
            ncols = len(header)
            aligns = parse_alignments(lines[i + 1], ncols)
            rows: List[List[str]] = []
            i += 2
            while i < n:
                if looks_like_pipe_row(lines[i]) and not TABLE_SEP_RE.match(lines[i]):
                    row = split_pipe_row(lines[i])
                    if len(row) < ncols:
                        row.extend([""] * (ncols - len(row)))
                    rows.append(row[:ncols])
                    i += 1
                    continue
                # Tolerate a single blank line splitting a table into continuation rows
                if (
                    not lines[i].strip()
                    and i + 1 < n
                    and looks_like_pipe_row(lines[i + 1])
                    and not (i + 2 < n and TABLE_SEP_RE.match(lines[i + 2]))
                ):
                    peek = split_pipe_row(lines[i + 1])
                    if len(peek) == ncols:
                        i += 1
                        continue
                break
            blocks.append(
                Block(
                    "table",
                    {
                        "header": header,
                        "aligns": aligns,
                        "rows": rows,
                    },
                )
            )
            continue

        # Headerless pipe table fallback
        if line.strip().startswith("|") and line.strip().endswith("|") and line.count("|") >= 2:
            raw_rows: List[List[str]] = []
            while i < n and line.strip().startswith("|") and lines[i].strip().startswith("|"):
                raw_rows.append(split_pipe_row(lines[i]))
                i += 1
            if raw_rows:
                ncols = max(len(r) for r in raw_rows)
                norm_rows = [r + [""] * (ncols - len(r)) for r in raw_rows]
                blocks.append(
                    Block(
                        "table",
                        {
                            "header": None,
                            "aligns": ["left"] * ncols,
                            "rows": norm_rows,
                        },
                    )
                )
                continue

        # Blockquote
        if QUOTE_RE.match(line):
            q_lines: List[str] = []
            while i < n and QUOTE_RE.match(lines[i]):
                q_lines.append(QUOTE_RE.match(lines[i]).group(1).strip())
                i += 1
            blocks.append(Block("blockquote", "\n".join(q_lines)))
            continue

        # Lists (bullet or ordered, supporting nested and wrapped continuation lines)
        if BULLET_RE.match(line) or ORDERED_RE.match(line):
            list_kind = "bullet" if BULLET_RE.match(line) else "ordered"
            items: List[Tuple[int, str, str]] = []  # (level, kind, text)
            while i < n:
                cur = lines[i]
                if not cur.strip():
                    # Check if list continues right after a single blank line
                    if i + 1 < n and (
                        (list_kind == "bullet" and BULLET_RE.match(lines[i + 1]))
                        or (list_kind == "ordered" and ORDERED_RE.match(lines[i + 1]))
                    ):
                        i += 1
                        continue
                    break
                mb = BULLET_RE.match(cur)
                mo = ORDERED_RE.match(cur)
                if mb:
                    indent = len(mb.group(1).expandtabs(4))
                    level = min(indent // 2, 3)
                    if level == 0 and list_kind != "bullet":
                        break
                    items.append((level, "bullet", mb.group(2).strip()))
                    i += 1
                elif mo:
                    indent = len(mo.group(1).expandtabs(4))
                    level = min(indent // 2, 3)
                    if level == 0 and list_kind != "ordered":
                        break
                    items.append((level, "ordered", mo.group(2).strip()))
                    i += 1
                elif items and (cur.startswith(" ") or cur.startswith("\t")):
                    # Wrapped continuation line belonging to previous list item
                    lvl, knd, prev_txt = items[-1]
                    items[-1] = (lvl, knd, prev_txt + " " + cur.strip())
                    i += 1
                else:
                    break
            blocks.append(Block("list", {"kind": list_kind, "items": items}))
            continue

        # Paragraph (join wrapped lines until blank line or next block element)
        para_parts: List[str] = [line.rstrip()]
        i += 1
        while i < n and not is_block_start(lines, i):
            para_parts.append(lines[i].strip())
            i += 1
        # Join lines with space unless hard line break ("  " or "\")
        joined: List[str] = []
        for idx_p, part in enumerate(para_parts):
            if idx_p == 0:
                joined.append(part.strip())
                continue
            prev = para_parts[idx_p - 1]
            if prev.endswith("  ") or prev.endswith("\\"):
                if joined[-1].endswith("\\"):
                    joined[-1] = joined[-1][:-1]
                joined.append("\n" + part)
            else:
                joined.append(" " + part)
        blocks.append(Block("paragraph", "".join(joined)))

    return meta, blocks


# ---------------------------------------------------------------------------
# Inline Markdown parser
# ---------------------------------------------------------------------------

INLINE_PATTERN = re.compile(
    r"`([^`]+)`"  # 1: inline code
    r"|!\[([^\]]*)\]\(([^)\s]+)\)"  # 2,3: inline image
    r"|\[([^\]]+)\]\(([^)\s]+)\)"  # 4,5: link
    r"|<(https?://[^>]+)>"  # 6: autolink
    r"|\*\*\*(.+?)\*\*\*"  # 7: bold italic
    r"|\*\*(.+?)\*\*"  # 8: bold
    r"|__(.+?)__"  # 9: bold alt
    r"|\*([^*]+?)\*"  # 10: italic
    r"|(?<!\w)_([^_]+?)_(?!\w)"  # 11: italic alt
)


def tokenize_inline(text: str, bold: bool = False, italic: bool = False) -> List[InlineToken]:
    tokens: List[InlineToken] = []
    pos = 0
    for m in INLINE_PATTERN.finditer(text):
        if m.start() > pos:
            plain = unescape_md(text[pos : m.start()])
            if plain:
                tokens.append(InlineToken("text", text=plain, bold=bold, italic=italic))
        if m.group(1) is not None:
            tokens.append(InlineToken("code", text=m.group(1), bold=bold, italic=italic))
        elif m.group(2) is not None:
            tokens.append(InlineToken("image", text=m.group(2), url=m.group(3)))
        elif m.group(4) is not None:
            label = m.group(4)
            url = m.group(5)
            # Support bold/italic inside link label
            sub_bold = bold
            sub_italic = italic
            if label.startswith("**") and label.endswith("**") and len(label) > 4:
                label = label[2:-2]
                sub_bold = True
            elif label.startswith("*") and label.endswith("*") and len(label) > 2:
                label = label[1:-1]
                sub_italic = True
            tokens.append(
                InlineToken(
                    "link",
                    text=unescape_md(label),
                    url=url,
                    bold=sub_bold,
                    italic=sub_italic,
                )
            )
        elif m.group(6) is not None:
            url = m.group(6)
            tokens.append(InlineToken("link", text=url, url=url, bold=bold, italic=italic))
        elif m.group(7) is not None:
            tokens.extend(tokenize_inline(m.group(7), bold=True, italic=True))
        elif m.group(8) is not None:
            tokens.extend(tokenize_inline(m.group(8), bold=True, italic=italic))
        elif m.group(9) is not None:
            tokens.extend(tokenize_inline(m.group(9), bold=True, italic=italic))
        elif m.group(10) is not None:
            tokens.extend(tokenize_inline(m.group(10), bold=bold, italic=True))
        elif m.group(11) is not None:
            tokens.extend(tokenize_inline(m.group(11), bold=bold, italic=True))
        pos = m.end()
    if pos < len(text):
        plain = unescape_md(text[pos:])
        if plain:
            tokens.append(InlineToken("text", text=plain, bold=bold, italic=italic))
    return tokens


def unescape_md(s: str) -> str:
    return re.sub(r"\\([\\`*_{}\[\]()#+\-.!|])", r"\1", s)


def strip_markdown_visible(text: str) -> str:
    """Return plain visible text length estimate (strips URLs and formatting)."""
    toks = tokenize_inline(text)
    return "".join(t.text for t in toks)


# ---------------------------------------------------------------------------
# OOXML helpers
# ---------------------------------------------------------------------------

def set_element_fonts(rPr: OxmlElement, font_name: str) -> None:
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), font_name)
    rFonts.set(qn("w:hAnsi"), font_name)
    rFonts.set(qn("w:cs"), font_name)
    rFonts.set(qn("w:eastAsia"), font_name)


def style_run(
    run,
    font_name: str = FONT_BODY,
    size_pt: Optional[float] = None,
    bold: Optional[bool] = None,
    italic: Optional[bool] = None,
    color_rgb: Optional[RGBColor] = None,
    shading_hex: Optional[str] = None,
) -> None:
    run.font.name = font_name
    if size_pt is not None:
        run.font.size = Pt(size_pt)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color_rgb is not None:
        run.font.color.rgb = color_rgb
    rPr = run._r.get_or_add_rPr()
    set_element_fonts(rPr, font_name)
    if shading_hex:
        shd = parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{shading_hex}"/>')
        rPr.append(shd)


def set_paragraph_border(
    paragraph,
    bottom_hex: Optional[str] = None,
    bottom_sz: int = 6,
    left_hex: Optional[str] = None,
    left_sz: int = 18,
    shading_hex: Optional[str] = None,
) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    if bottom_hex or left_hex:
        pBdr = OxmlElement("w:pBdr")
        if bottom_hex:
            b = OxmlElement("w:bottom")
            b.set(qn("w:val"), "single")
            b.set(qn("w:sz"), str(bottom_sz))
            b.set(qn("w:space"), "4")
            b.set(qn("w:color"), bottom_hex)
            pBdr.append(b)
        if left_hex:
            lf = OxmlElement("w:left")
            lf.set(qn("w:val"), "single")
            lf.set(qn("w:sz"), str(left_sz))
            lf.set(qn("w:space"), "8")
            lf.set(qn("w:color"), left_hex)
            pBdr.append(lf)
        pPr.append(pBdr)
    if shading_hex:
        shd = parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{shading_hex}"/>')
        pPr.append(shd)


def set_cell_shading(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{hex_color}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top: int = 80, bottom: int = 80, left: int = 110, right: int = 110) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        tcMar.append(el)
    tcPr.append(tcMar)


def set_cell_borders(
    cell,
    top: Optional[Tuple[str, int]] = None,
    bottom: Optional[Tuple[str, int]] = None,
    left: Optional[Tuple[str, int]] = None,
    right: Optional[Tuple[str, int]] = None,
) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for side, spec in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{side}")
        if spec is None:
            el.set(qn("w:val"), "nil")
        else:
            color_hex, sz = spec
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), color_hex)
        tcBorders.append(el)
    tcPr.append(tcBorders)


def set_cell_width_twips(cell, width_twips: int) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    existing = tcPr.find(qn("w:tcW"))
    if existing is not None:
        tcPr.remove(existing)
    tcW = OxmlElement("w:tcW")
    tcW.set(qn("w:w"), str(width_twips))
    tcW.set(qn("w:type"), "dxa")
    tcPr.append(tcW)


def set_table_fixed_width(table, col_widths_twips: Sequence[int]) -> None:
    total = sum(col_widths_twips)
    tblPr = table._tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout", "w:tblBorders"):
        old = tblPr.find(qn(tag))
        if old is not None:
            tblPr.remove(old)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(total))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)

    tblLayout = OxmlElement("w:tblLayout")
    tblLayout.set(qn("w:type"), "fixed")
    tblPr.append(tblLayout)

    # Set clean tblGrid
    old_grid = table._tbl.find(qn("w:tblGrid"))
    if old_grid is not None:
        table._tbl.remove(old_grid)
    tblGrid = OxmlElement("w:tblGrid")
    for w in col_widths_twips:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(w))
        tblGrid.append(gc)
    tblPr.addnext(tblGrid)


def add_hyperlink(
    paragraph,
    text: str,
    url: str,
    size_pt: float = 10.5,
    bold: bool = False,
    italic: bool = False,
    color_hex: str = HEX_TEAL,
) -> None:
    r_id = paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)

    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    set_element_fonts(rPr, FONT_BODY)

    c = OxmlElement("w:color")
    c.set(qn("w:val"), color_hex)
    rPr.append(c)

    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)

    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(round(size_pt * 2))))
    rPr.append(sz)
    szCs = OxmlElement("w:szCs")
    szCs.set(qn("w:val"), str(int(round(size_pt * 2))))
    rPr.append(szCs)

    if bold:
        rPr.append(OxmlElement("w:b"))
    if italic:
        rPr.append(OxmlElement("w:i"))

    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def add_field(paragraph, field_name: str, size_pt: float = 8.5, color_rgb: RGBColor = RGB_MUTED) -> None:
    for kind, content in (
        ("begin", None),
        ("instr", f" {field_name} "),
        ("separate", None),
        ("end", None),
    ):
        run = paragraph.add_run()
        style_run(run, FONT_BODY, size_pt=size_pt, color_rgb=color_rgb)
        if kind in ("begin", "separate", "end"):
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), kind)
            run._r.append(fc)
        else:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = content
            run._r.append(it)


def make_restarted_num_id(doc: Document) -> Optional[int]:
    """Create a fresh w:num referencing the List Number abstractNum with start=1."""
    try:
        numbering = doc.part.numbering_part.element
    except Exception:
        return None
    # Locate the abstractNumId used by List Number style
    style = doc.styles["List Number"]
    numPr = style.element.find(f".//{qn('w:numPr')}")
    if numPr is None:
        return None
    numId_el = numPr.find(qn("w:numId"))
    if numId_el is None:
        return None
    base_num_id = numId_el.get(qn("w:val"))
    abstract_id = None
    max_num_id = 0
    for num_el in numbering.findall(qn("w:num")):
        nid = int(num_el.get(qn("w:numId")))
        if nid > max_num_id:
            max_num_id = nid
        if str(nid) == str(base_num_id):
            abs_el = num_el.find(qn("w:abstractNumId"))
            if abs_el is not None:
                abstract_id = abs_el.get(qn("w:val"))
    if abstract_id is None:
        return None

    new_id = max_num_id + 1
    new_num = OxmlElement("w:num")
    new_num.set(qn("w:numId"), str(new_id))
    abs_ref = OxmlElement("w:abstractNumId")
    abs_ref.set(qn("w:val"), str(abstract_id))
    new_num.append(abs_ref)
    for lvl in range(4):
        ovr = OxmlElement("w:lvlOverride")
        ovr.set(qn("w:ilvl"), str(lvl))
        so = OxmlElement("w:startOverride")
        so.set(qn("w:val"), "1")
        ovr.append(so)
        new_num.append(ovr)
    numbering.append(new_num)
    return new_id


def apply_num_pr(paragraph, num_id: int, level: int = 0) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    old = pPr.find(qn("w:numPr"))
    if old is not None:
        pPr.remove(old)
    numPr = OxmlElement("w:numPr")
    ilvl = OxmlElement("w:ilvl")
    ilvl.set(qn("w:val"), str(level))
    nid = OxmlElement("w:numId")
    nid.set(qn("w:val"), str(num_id))
    numPr.append(ilvl)
    numPr.append(nid)
    pPr.append(numPr)


# ---------------------------------------------------------------------------
# Rendering to python-docx
# ---------------------------------------------------------------------------

def render_inline(
    paragraph,
    text: str,
    md_dir: Path,
    size_pt: float = 10.5,
    base_color: RGBColor = RGB_BODY,
    link_color_hex: str = HEX_TEAL,
    base_bold: bool = False,
) -> int:
    """Append inline Markdown runs to a paragraph. Returns hyperlink count."""
    link_count = 0
    for tok in tokenize_inline(text, bold=base_bold):
        if tok.kind == "text":
            parts = tok.text.split("\n")
            for idx, part in enumerate(parts):
                if idx > 0:
                    paragraph.add_run().add_break()
                if part:
                    run = paragraph.add_run(part)
                    style_run(
                        run,
                        FONT_BODY,
                        size_pt=size_pt,
                        bold=tok.bold,
                        italic=tok.italic,
                        color_rgb=base_color,
                    )
        elif tok.kind == "code":
            run = paragraph.add_run(f" {tok.text} ")
            style_run(
                run,
                FONT_MONO,
                size_pt=max(size_pt - 1.0, 8.5),
                bold=tok.bold,
                italic=tok.italic,
                color_rgb=RGB_NAVY,
                shading_hex=HEX_CODE_BG,
            )
        elif tok.kind == "link":
            add_hyperlink(
                paragraph,
                tok.text,
                tok.url,
                size_pt=size_pt,
                bold=tok.bold,
                italic=tok.italic,
                color_hex=link_color_hex,
            )
            link_count += 1
        elif tok.kind == "image":
            img_path = resolve_path(md_dir, tok.url)
            if img_path.exists():
                w_mm, _ = fit_image_mm(img_path, max_w_mm=USABLE_WIDTH_MM * 0.6, max_h_mm=90.0)
                paragraph.add_run().add_picture(str(img_path), width=Mm(w_mm))
            else:
                run = paragraph.add_run(f"[Image: {tok.text or tok.url}]")
                style_run(run, FONT_BODY, size_pt=size_pt, italic=True, color_rgb=RGB_MUTED)
    return link_count


def resolve_path(md_dir: Path, raw_src: str) -> Path:
    p = Path(raw_src)
    if p.is_absolute():
        return p
    return (md_dir / p).resolve()


def fit_image_mm(img_path: Path, max_w_mm: float = USABLE_WIDTH_MM, max_h_mm: float = MAX_IMAGE_HEIGHT_MM) -> Tuple[float, float]:
    with Image.open(img_path) as im:
        w_px, h_px = im.size
        dpi = im.info.get("dpi", (96, 96))
        dpi_x = float(dpi[0]) if dpi and dpi[0] and dpi[0] >= 36 else 96.0
        dpi_y = float(dpi[1]) if dpi and len(dpi) > 1 and dpi[1] and dpi[1] >= 36 else dpi_x
    w_mm = w_px / dpi_x * 25.4
    h_mm = h_px / dpi_y * 25.4
    # Scale up tiny screenshots moderately? No — only scale down to fit cleanly,
    # except if DPI metadata was abnormally high (>200) and image is wide in px.
    if w_px >= 900 and w_mm < max_w_mm * 0.75:
        scale = (max_w_mm * 0.92) / w_mm
        w_mm *= scale
        h_mm *= scale
    scale = min(1.0, max_w_mm / max(w_mm, 1.0), max_h_mm / max(h_mm, 1.0))
    return w_mm * scale, h_mm * scale


def compute_table_col_widths(
    header: Optional[List[str]],
    rows: List[List[str]],
    usable_twips: int = USABLE_WIDTH_TWIPS,
) -> List[int]:
    all_rows = ([header] if header else []) + rows
    ncols = max((len(r) for r in all_rows), default=1)
    if ncols == 1:
        return [usable_twips]

    weights: List[float] = []
    for c in range(ncols):
        lengths: List[int] = []
        longest_word = 3
        for r in all_rows:
            vis = strip_markdown_visible(r[c]) if c < len(r) else ""
            lengths.append(len(vis))
            for tok in vis.split():
                if len(tok) > longest_word:
                    longest_word = min(len(tok), 22)
        lengths.sort()
        p85 = lengths[int(0.85 * (len(lengths) - 1))] if lengths else 4
        hdr_len = len(strip_markdown_visible(header[c])) if header and c < len(header) else 4
        score = max(hdr_len * 0.9, longest_word * 0.85, (max(p85, 2) ** 0.72) * 2.2)
        weights.append(score)

    min_twips = min(int(round(14 / 25.4 * 1440)), usable_twips // ncols)  # 14 mm min
    total_w = sum(weights) or 1.0
    raw = [max(min_twips, int(round(usable_twips * (w / total_w)))) for w in weights]

    # Re-normalize strictly to usable_twips
    diff = usable_twips - sum(raw)
    if diff != 0:
        # Adjust the widest columns first so narrow columns stay intact
        order = sorted(range(ncols), key=lambda idx: raw[idx], reverse=True)
        while diff != 0:
            changed = False
            for idx in order:
                if diff == 0:
                    break
                if diff > 0:
                    raw[idx] += 1
                    diff -= 1
                    changed = True
                elif raw[idx] > min_twips:
                    raw[idx] -= 1
                    diff += 1
                    changed = True
            if not changed:
                raw[order[0]] += diff
                diff = 0
    return raw


def configure_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = FONT_BODY
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGB_BODY
    set_element_fonts(normal.element.get_or_add_rPr(), FONT_BODY)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.18

    for style_name in ("Heading 1", "Heading 2", "Heading 3", "Heading 4", "List Bullet", "List Number"):
        if style_name in doc.styles:
            st = doc.styles[style_name]
            st.font.name = FONT_BODY
            set_element_fonts(st.element.get_or_add_rPr(), FONT_BODY)


def setup_page_and_chrome(doc: Document, doc_title: str) -> None:
    section = doc.sections[0]
    section.page_width = Mm(A4_WIDTH_MM)
    section.page_height = Mm(A4_HEIGHT_MM)
    section.top_margin = Mm(MARGIN_MM)
    section.bottom_margin = Mm(MARGIN_MM)
    section.left_margin = Mm(MARGIN_MM)
    section.right_margin = Mm(MARGIN_MM)
    section.header_distance = Mm(11)
    section.footer_distance = Mm(11)
    section.different_first_page_header_footer = True

    short_title = doc_title if len(doc_title) <= 72 else doc_title[:69] + "..."

    # Running header (pages 2+)
    hdr = section.header
    hp = hdr.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hp.paragraph_format.space_after = Pt(4)
    hrun = hp.add_run(short_title)
    style_run(hrun, FONT_BODY, size_pt=8.5, color_rgb=RGB_MUTED)
    set_paragraph_border(hp, bottom_hex=HEX_BORDER, bottom_sz=4)

    # Running footer (both first page and pages 2+)
    for ftr in (section.first_page_footer, section.footer):
        fp = ftr.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        fp.paragraph_format.space_before = Pt(4)
        fp.paragraph_format.space_after = Pt(0)
        # Left brand label + tab stop at right edge? Simpler & universal: single clean line
        r_left = fp.add_run("Second Thought  ·  ")
        style_run(r_left, FONT_BODY, size_pt=8.5, color_rgb=RGB_MUTED)
        add_field(fp, "PAGE", size_pt=8.5, color_rgb=RGB_MUTED)
        r_sep = fp.add_run(" / ")
        style_run(r_sep, FONT_BODY, size_pt=8.5, color_rgb=RGB_MUTED)
        add_field(fp, "NUMPAGES", size_pt=8.5, color_rgb=RGB_MUTED)


def render_title_block(
    doc: Document,
    title: str,
    meta: dict,
    md_dir: Path,
) -> int:
    """Render a clean executive title block at the top of page 1."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed_width(tbl, [USABLE_WIDTH_TWIPS])
    cell = tbl.cell(0, 0)
    set_cell_width_twips(cell, USABLE_WIDTH_TWIPS)
    set_cell_shading(cell, HEX_TINT)
    set_cell_margins(cell, top=180, bottom=180, left=220, right=220)
    set_cell_borders(
        cell,
        top=(HEX_NAVY, 24),
        bottom=(HEX_AMBER, 12),
        left=None,
        right=None,
    )

    link_count = 0
    eyebrow = meta.get("eyebrow", "SECOND THOUGHT  ·  VNPT AI HACKATHON 2026")
    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(4)
    r_eye = p0.add_run(eyebrow)
    style_run(r_eye, FONT_BODY, size_pt=8.5, bold=True, color_rgb=RGB_TEAL)

    p1 = cell.add_paragraph()
    p1.paragraph_format.space_before = Pt(0)
    p1.paragraph_format.space_after = Pt(4 if meta.get("subtitle") or meta.get("meta") else 0)
    p1.paragraph_format.line_spacing = 1.15
    link_count += render_inline(
        p1, title, md_dir, size_pt=19.0, base_color=RGB_NAVY, base_bold=True
    )

    if meta.get("subtitle"):
        ps = cell.add_paragraph()
        ps.paragraph_format.space_before = Pt(2)
        ps.paragraph_format.space_after = Pt(2 if meta.get("meta") else 0)
        link_count += render_inline(
            ps, meta["subtitle"], md_dir, size_pt=11.0, base_color=RGB_TEAL
        )

    if meta.get("meta"):
        pm = cell.add_paragraph()
        pm.paragraph_format.space_before = Pt(2)
        pm.paragraph_format.space_after = Pt(0)
        r_m = pm.add_run(meta["meta"])
        style_run(r_m, FONT_BODY, size_pt=9.0, color_rgb=RGB_MUTED)

    # Small spacer paragraph after title block
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(6)
    return link_count


def render_image_block(
    doc: Document,
    img_path: Path,
    caption: str = "",
) -> bool:
    if not img_path.exists():
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(6)
        set_paragraph_border(p, left_hex=HEX_AMBER, left_sz=18, shading_hex=HEX_TINT)
        r = p.add_run(f"[Missing image: {img_path.name}]")
        style_run(r, FONT_BODY, size_pt=9.5, italic=True, color_rgb=RGB_MUTED)
        return False

    w_mm, _ = fit_image_mm(img_path)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2 if caption else 8)
    p.paragraph_format.keep_with_next = bool(caption)
    p.add_run().add_picture(str(img_path), width=Mm(w_mm))

    if caption:
        pc = doc.add_paragraph()
        pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pc.paragraph_format.space_before = Pt(0)
        pc.paragraph_format.space_after = Pt(8)
        rc = pc.add_run(caption)
        style_run(rc, FONT_BODY, size_pt=9.0, italic=True, color_rgb=RGB_MUTED)
    return True


def render_code_box(doc: Document, code: str, label: str = "") -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed_width(tbl, [USABLE_WIDTH_TWIPS])
    cell = tbl.cell(0, 0)
    set_cell_width_twips(cell, USABLE_WIDTH_TWIPS)
    set_cell_shading(cell, HEX_CODE_BG)
    set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
    set_cell_borders(
        cell,
        top=(HEX_BORDER, 4),
        bottom=(HEX_BORDER, 4),
        left=(HEX_TEAL, 16),
        right=(HEX_BORDER, 4),
    )
    first_para = True
    if label:
        p_lbl = cell.paragraphs[0]
        p_lbl.paragraph_format.space_before = Pt(0)
        p_lbl.paragraph_format.space_after = Pt(4)
        rl = p_lbl.add_run(label)
        style_run(rl, FONT_BODY, size_pt=8.5, bold=True, color_rgb=RGB_TEAL)
        first_para = False

    p = cell.paragraphs[0] if first_para else cell.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.12
    for idx, line in enumerate(code.split("\n")):
        if idx > 0:
            p.add_run().add_break()
        r = p.add_run(line)
        style_run(r, FONT_MONO, size_pt=8.5, color_rgb=RGB_NAVY)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(6)


def render_table(
    doc: Document,
    header: Optional[List[str]],
    aligns: List[str],
    rows: List[List[str]],
    md_dir: Path,
) -> int:
    all_rows = ([header] if header else []) + rows
    if not all_rows:
        return 0
    ncols = max(len(r) for r in all_rows)
    col_widths = compute_table_col_widths(header, rows)

    tbl = doc.add_table(rows=len(all_rows), cols=ncols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed_width(tbl, col_widths)

    align_map = {
        "left": WD_ALIGN_PARAGRAPH.LEFT,
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "right": WD_ALIGN_PARAGRAPH.RIGHT,
    }

    link_count = 0
    for r_idx, row_data in enumerate(all_rows):
        is_header = header is not None and r_idx == 0
        row_obj = tbl.rows[r_idx]
        trPr = row_obj._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        if is_header:
            trPr.append(OxmlElement("w:tblHeader"))

        bg_hex = HEX_NAVY if is_header else (HEX_TINT if (r_idx % 2 == 0) else HEX_WHITE)
        for c_idx in range(ncols):
            cell = row_obj.cells[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_width_twips(cell, col_widths[c_idx])
            set_cell_shading(cell, bg_hex)
            set_cell_margins(cell, top=80, bottom=80, left=100, right=100)
            if is_header:
                set_cell_borders(
                    cell,
                    top=(HEX_NAVY, 8),
                    bottom=(HEX_AMBER, 12),
                    left=None,
                    right=None,
                )
            else:
                set_cell_borders(
                    cell,
                    top=None,
                    bottom=(HEX_BORDER, 4),
                    left=None,
                    right=None,
                )

            p = cell.paragraphs[0]
            p.alignment = align_map.get(
                aligns[c_idx] if c_idx < len(aligns) else "left",
                WD_ALIGN_PARAGRAPH.LEFT,
            )
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12

            cell_text = row_data[c_idx] if c_idx < len(row_data) else ""
            if is_header:
                link_count += render_inline(
                    p,
                    cell_text,
                    md_dir,
                    size_pt=9.5,
                    base_color=RGB_WHITE,
                    link_color_hex=HEX_WHITE,
                    base_bold=True,
                )
            else:
                link_count += render_inline(
                    p,
                    cell_text,
                    md_dir,
                    size_pt=9.2,
                    base_color=RGB_BODY,
                    link_color_hex=HEX_TEAL,
                    base_bold=False,
                )

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(6)
    return link_count


def convert_markdown_to_docx(in_path: Path, out_path: Path) -> dict:
    raw_text = in_path.read_text(encoding="utf-8")
    meta, blocks = parse_markdown(raw_text)
    md_dir = in_path.parent

    # Determine document title from frontmatter or first H1
    doc_title = meta.get("title", "")
    start_idx = 0
    if not doc_title and blocks and blocks[0].kind == "heading" and blocks[0].data["level"] == 1:
        doc_title = blocks[0].data["text"]
        start_idx = 1
    elif not doc_title:
        doc_title = in_path.stem

    doc = Document()
    doc.core_properties.title = strip_markdown_visible(doc_title)
    doc.core_properties.author = "Second Thought"
    configure_styles(doc)
    setup_page_and_chrome(doc, strip_markdown_visible(doc_title))

    stats = {
        "tables": 0,
        "hyperlinks": 0,
        "images": 0,
        "mermaid_pngs": 0,
        "mermaid_fallbacks": 0,
        "pagebreaks": 0,
    }

    stats["hyperlinks"] += render_title_block(doc, doc_title, meta, md_dir)

    # Touch List Number once lazily? No, create restarted numId on demand after verifying part exists.
    for blk in blocks[start_idx:]:
        if blk.kind == "heading":
            lvl = blk.data["level"]
            txt = blk.data["text"]
            p = doc.add_paragraph()
            p.paragraph_format.keep_with_next = True
            if lvl == 1:
                p.style = doc.styles["Heading 1"]
                p.paragraph_format.space_before = Pt(16)
                p.paragraph_format.space_after = Pt(6)
                set_paragraph_border(p, bottom_hex=HEX_NAVY, bottom_sz=8)
                stats["hyperlinks"] += render_inline(
                    p, txt, md_dir, size_pt=16.0, base_color=RGB_NAVY, base_bold=True
                )
            elif lvl == 2:
                p.style = doc.styles["Heading 2"]
                p.paragraph_format.space_before = Pt(14)
                p.paragraph_format.space_after = Pt(5)
                set_paragraph_border(p, bottom_hex=HEX_BORDER, bottom_sz=6)
                stats["hyperlinks"] += render_inline(
                    p, txt, md_dir, size_pt=13.5, base_color=RGB_NAVY, base_bold=True
                )
            elif lvl == 3:
                p.style = doc.styles["Heading 3"]
                p.paragraph_format.space_before = Pt(10)
                p.paragraph_format.space_after = Pt(3)
                stats["hyperlinks"] += render_inline(
                    p, txt, md_dir, size_pt=11.5, base_color=RGB_TEAL, base_bold=True
                )
            else:
                p.style = doc.styles["Heading 4"]
                p.paragraph_format.space_before = Pt(8)
                p.paragraph_format.space_after = Pt(2)
                stats["hyperlinks"] += render_inline(
                    p, txt, md_dir, size_pt=10.5, base_color=RGB_BODY, base_bold=True
                )

        elif blk.kind == "paragraph":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.18
            stats["hyperlinks"] += render_inline(p, blk.data, md_dir, size_pt=10.5)

        elif blk.kind == "list":
            items = blk.data["items"]
            list_kind = blk.data["kind"]
            restarted_num_id: Optional[int] = None
            if list_kind == "ordered":
                restarted_num_id = make_restarted_num_id(doc)
            for idx_item, (lvl, item_kind, item_txt) in enumerate(items):
                style_name = "List Bullet" if item_kind == "bullet" else "List Number"
                p = doc.add_paragraph(style=style_name)
                if item_kind == "ordered" and restarted_num_id is not None:
                    apply_num_pr(p, restarted_num_id, level=lvl)
                elif lvl > 0:
                    p.paragraph_format.left_indent = Mm(6.5 * (lvl + 1))
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(3 if idx_item < len(items) - 1 else 6)
                p.paragraph_format.line_spacing = 1.16
                stats["hyperlinks"] += render_inline(p, item_txt, md_dir, size_pt=10.5)

        elif blk.kind == "table":
            stats["tables"] += 1
            stats["hyperlinks"] += render_table(
                doc,
                blk.data["header"],
                blk.data["aligns"],
                blk.data["rows"],
                md_dir,
            )

        elif blk.kind == "image":
            img_path = resolve_path(md_dir, blk.data["src"])
            caption = blk.data["title"] or blk.data["alt"]
            if render_image_block(doc, img_path, caption=caption):
                stats["images"] += 1

        elif blk.kind == "mermaid":
            idx_m = blk.data["index"]
            code = blk.data["code"]
            candidate_direct = md_dir / f"diagram-{idx_m}.png"
            candidate_sub = md_dir / "diagrams" / f"diagram-{idx_m}.png"
            png_path = candidate_direct if candidate_direct.exists() else candidate_sub
            # Optional caption via "%% title: ..." comment inside Mermaid block
            m_cap = re.search(r"^\s*%%\s*title\s*:\s*(.+)$", code, re.IGNORECASE | re.MULTILINE)
            caption = m_cap.group(1).strip() if m_cap else f"Diagram {idx_m}"
            if png_path.exists():
                render_image_block(doc, png_path, caption=caption)
                stats["mermaid_pngs"] += 1
            else:
                render_code_box(
                    doc,
                    code,
                    label=f"Mermaid diagram {idx_m} (diagram-{idx_m}.png not found)",
                )
                stats["mermaid_fallbacks"] += 1

        elif blk.kind == "code":
            lbl = blk.data["lang"].upper() if blk.data["lang"] else "CODE"
            render_code_box(doc, blk.data["code"], label=lbl)

        elif blk.kind == "blockquote":
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Mm(6)
            p.paragraph_format.right_indent = Mm(4)
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.16
            set_paragraph_border(
                p, left_hex=HEX_TEAL, left_sz=18, shading_hex=HEX_TINT_TEAL
            )
            stats["hyperlinks"] += render_inline(
                p, blk.data, md_dir, size_pt=10.0, base_color=RGB_NAVY
            )

        elif blk.kind == "hr":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            set_paragraph_border(p, bottom_hex=HEX_BORDER, bottom_sz=6)

        elif blk.kind == "pagebreak":
            doc.add_page_break()
            stats["pagebreaks"] += 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    return stats


def main(argv: List[str]) -> int:
    if len(argv) != 3:
        sys.stderr.write("Usage: python make_docx.py in.md out.docx\n")
        return 2
    in_path = Path(argv[1])
    out_path = Path(argv[2])
    if not in_path.is_file():
        sys.stderr.write(f"Error: input file not found: {in_path}\n")
        return 1
    stats = convert_markdown_to_docx(in_path, out_path)
    print(
        f"Built {out_path} from {in_path} "
        f"(tables={stats['tables']}, hyperlinks={stats['hyperlinks']}, "
        f"images={stats['images']}, mermaid_pngs={stats['mermaid_pngs']}, "
        f"pagebreaks={stats['pagebreaks']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
