#!/usr/bin/env python3
"""Convert a Second Thought proposal Markdown file to a styled A4 Word (.docx).

Usage:
    python make_docx.py in.md out.docx [options]

Options:
    --lang {vi,en}           Document language (auto-detected from path/content)
    --diagrams-dir DIR       Directory with flow.{lang}.png & architecture.{lang}.png
    --append FILE            Append an appendix Markdown file after a page break (repeatable)
    --font NAME              Body font: "Arial" (default) or "Times New Roman"
    --title TEXT             Override cover title
    --subtitle TEXT          Override cover subtitle
    --team TEXT              Override cover product/team line
    --track TEXT             Override cover track line
    --topic TEXT             Override cover topic line
    --date TEXT              Override cover date
    --no-toc                 Omit the Table of Contents
    --no-verify              Skip reopening and verifying the saved .docx

Supported Markdown elements:
    - Optional YAML frontmatter (title, subtitle, eyebrow, team, track, topic, date, lang)
    - Executive cover block (title, Second Thought, track, topic, date)
    - Table of Contents (native Word TOC field + clickable internal bookmarks)
    - Headings (# through ######) with keep-with-next and bookmarks
    - Paragraphs with bold, italic, bold-italic, inline code, clickable links, autolinks
    - Bullet and numbered lists (nesting, wrapped continuations, clean numbering restarts)
    - Pipe tables with alignment, repeated header rows, cantSplit, strict A4 width fit
    - Standalone images scaled proportionally to fit A4 (diagrams at 16 cm wide)
    - Mermaid blocks #1 and #2 replaced by flow.{lang}.png and architecture.{lang}.png
      with localized captions (falls back to diagram-N.png or a styled code box)
    - Source / reference sections automatically rendered in compact small type (8.2 pt)
    - Optional appendix Markdown files appended after a page break and included in TOC
"""
from __future__ import annotations

import argparse
import copy
import datetime
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Mm, Pt, RGBColor
from PIL import Image, ImageFont

# Brand palette (matches slides & diagrams: navy 0B2236, teal 0F4F6E, amber E6A517)
HEX_NAVY = "0B2236"
HEX_TEAL = "0F4F6E"
HEX_AMBER = "E6A517"
HEX_WHITE = "FFFFFF"
HEX_BODY = "1F2933"
HEX_MUTED = "4A6073"
HEX_LIGHT_TEXT = "D6E2EC"
HEX_TINT = "F4F7FA"
HEX_TINT_TEAL = "EAF3F7"
HEX_TINT_AMBER = "FDF6E4"
HEX_CODE_BG = "F1F5F9"
HEX_BORDER = "CBD5E1"
HEX_CELL_GRID = "E2E8F0"

RGB_NAVY = RGBColor(0x0B, 0x22, 0x36)
RGB_TEAL = RGBColor(0x0F, 0x4F, 0x6E)
RGB_AMBER = RGBColor(0xE6, 0xA5, 0x17)
RGB_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RGB_BODY = RGBColor(0x1F, 0x29, 0x33)
RGB_MUTED = RGBColor(0x4A, 0x60, 0x73)
RGB_LIGHT_TEXT = RGBColor(0xD6, 0xE2, 0xEC)

DEFAULT_FONT_BODY = "Arial"
FONT_MONO = "Courier New"

# A4 geometry: 210 mm x 297 mm, 22 mm margins -> 166 mm usable width, 253 mm height
A4_WIDTH_MM = 210.0
A4_HEIGHT_MM = 297.0
MARGIN_MM = 22.0
USABLE_WIDTH_MM = A4_WIDTH_MM - 2 * MARGIN_MM  # 166.0 mm
USABLE_HEIGHT_MM = A4_HEIGHT_MM - 2 * MARGIN_MM  # 253.0 mm
USABLE_WIDTH_TWIPS = int(round(USABLE_WIDTH_MM / 25.4 * 1440))  # 9411 dxa
DIAGRAM_WIDTH_MM = 160.0  # 16 cm printed width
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

REFERENCE_HEADING_RE = re.compile(
    r"^(?:tài\s+liệu\s+tham\s+khảo|nguồn\s+tham\s+khảo|nguồn\s+trích\s+dẫn|"
    r"danh\s+mục\s+tài\s+liệu|references|sources|bibliography|verified\s+facts)\b",
    re.IGNORECASE,
)
TOC_SCORE_RE = re.compile(
    r"\s*\(\s*\d+(?:[.,]\d+)?\s*(?:điểm|points?|pts?)\s*\)\s*$",
    re.IGNORECASE,
)
DATE_RE = re.compile(r"\b(\d{2}/\d{2}/\d{4})\b")

ICON_DIR = Path(__file__).resolve().parents[1] / "dist" / "icons"
HEADING_ICONS = [
    (r"(tóm tắt|executive summary)", "logo"), (r"1\. ", "match"), (r"2\. ", "money"), (r"3\. ", "signal"),
    (r"4\. ", "voice"), (r"5\. ", "route"), (r"6\. ", "privacy"), (r"(tài liệu tham khảo|references)", "script"),
    (r"(phụ lục|appendix) a", "evidence"), (r"(phụ lục|appendix) b", "bot"), (r"(phụ lục|appendix) c", "rules"),
    (r"(phụ lục|appendix) d", "money"), (r"(phụ lục|appendix) e", "check"), (r"(phụ lục|appendix) f", "plug"),
]

LOCALE_STRINGS: Dict[str, Dict[str, str]] = {
    "vi": {
        "eyebrow": "VNPT AI HACKATHON 2026  ·  SOVEREIGN INTELLIGENCE, NOW!",
        "subtitle": "Hội thoại giúp ngân hàng nhận ra khách đang bị kẻ gian mớm lời, ngay trong 24 giờ chờ chuyển tiền",
        "header_label": "Đề xuất Vòng 1 — VNPT AI Hackathon 2026",
        "lbl_team": "Đội thi và sản phẩm",
        "val_team": 'Second Thought (một thành viên)',
        "lbl_track": "Bảng thi",
        "val_track": "Bảng 1: The Dreamer",
        "lbl_topic": "Chủ đề",
        "val_topic": "Chủ đề 01: Tài chính – Ngân hàng",
        "lbl_date": "Ngày lập",
        "val_date": "25/12/2026",
        "toc_title": "MỤC LỤC",
        "page_word": "Trang",
        "caption_flow": (
            "Hình 1. Luồng hoạt động của Second Thought "
            "(nét liền xanh: chạy hôm nay; nét đứt vàng: Vòng 2)."
        ),
        "caption_arch": (
            "Hình 2. Kiến trúc hệ thống và luồng dữ liệu giữa ngân hàng, Second Thought và VNPT AI "
            "(nét liền xanh: chạy hôm nay; nét đứt vàng: Vòng 2)."
        ),
        "caption_other": "Hình {n}. Sơ đồ minh họa {n}",
        "appendix_label": "PHỤ LỤC",
    },
    "en": {
        "eyebrow": "VNPT AI HACKATHON 2026  ·  SOVEREIGN INTELLIGENCE, NOW!",
        "subtitle": "A conversation that helps banks notice when a scammer is coaching the customer, during the 24-hour wait on a transfer",
        "header_label": "Round 1 Proposal — VNPT AI Hackathon 2026",
        "lbl_team": "Team and product",
        "val_team": 'Second Thought (one member)',
        "lbl_track": "Track",
        "val_track": "Track 1: The Dreamer",
        "lbl_topic": "Topic",
        "val_topic": "Topic 01: Banking and finance",
        "lbl_date": "Date",
        "val_date": "25/12/2026",
        "toc_title": "TABLE OF CONTENTS",
        "page_word": "Page",
        "caption_flow": (
            "Figure 1. How Second Thought works "
            "(solid teal: runs today; dashed amber: Round 2)."
        ),
        "caption_arch": (
            "Figure 2. System architecture and data flow across the bank, Second Thought, and VNPT AI "
            "(solid teal: runs today; dashed amber: Round 2)."
        ),
        "caption_other": "Figure {n}. Diagram {n}",
        "appendix_label": "APPENDIX",
    },
}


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


@dataclass
class TocEntry:
    level: int
    title: str
    bookmark: str


# ---------------------------------------------------------------------------
# Language detection & diagram lookup
# ---------------------------------------------------------------------------

def detect_language(in_path: Path, meta: dict, raw_text: str) -> str:
    meta_lang = str(meta.get("lang", meta.get("language", ""))).strip().lower()
    if meta_lang in ("vi", "en"):
        return meta_lang
    parts = [p.lower() for p in in_path.parts]
    stem = in_path.stem.lower()
    if "en" in parts or stem.endswith(".en") or stem.endswith("_en") or stem.endswith("-en"):
        return "en"
    if "vi" in parts or stem.endswith(".vi") or stem.endswith("_vi") or stem.endswith("-vi"):
        return "vi"
    # Lightweight content check: Vietnamese diacritics count
    vi_chars = len(re.findall(r"[ăâđêôơưĂÂĐÊÔƠƯáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]", raw_text[:4000]))
    return "vi" if vi_chars >= 12 else "en"


def find_diagram_png(
    mermaid_index: int,
    lang: str,
    md_dir: Path,
    diagrams_dir: Optional[Path],
) -> Optional[Path]:
    """Locate rendered PNG for the N-th Mermaid block by language."""
    names: List[str] = []
    if mermaid_index == 1:
        names = [f"flow.{lang}.png", "flow.png", "diagram-1.png"]
    elif mermaid_index == 2:
        names = [f"architecture.{lang}.png", "architecture.png", "diagram-2.png"]
    else:
        names = [f"diagram-{mermaid_index}.{lang}.png", f"diagram-{mermaid_index}.png"]

    search_dirs: List[Path] = []
    if diagrams_dir is not None:
        search_dirs.append(diagrams_dir)
    search_dirs.extend(
        [
            md_dir / "diagrams",
            md_dir.parent / "diagrams",
            md_dir,
            Path(__file__).resolve().parent.parent / "diagrams",
        ]
    )

    seen = set()
    for d in search_dirs:
        try:
            rd = d.resolve()
        except Exception:
            continue
        if rd in seen or not rd.is_dir():
            continue
        seen.add(rd)
        for name in names:
            cand = rd / name
            if cand.is_file():
                return cand
    return None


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


def parse_markdown(text: str, mermaid_start: int = 0) -> Tuple[dict, List[Block], int]:
    raw_lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    meta, lines = parse_frontmatter(raw_lines)
    blocks: List[Block] = []
    i = 0
    n = len(lines)
    mermaid_counter = mermaid_start

    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue

        if PAGE_BREAK_RE.match(line):
            blocks.append(Block("pagebreak"))
            i += 1
            continue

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
                if len(end_check) >= fence_len and set(end_check) == {fence_char}:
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

        if HR_RE.match(line):
            blocks.append(Block("hr"))
            i += 1
            continue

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
                Block("table", {"header": header, "aligns": aligns, "rows": rows})
            )
            continue

        if line.strip().startswith("|") and line.strip().endswith("|") and line.count("|") >= 2:
            raw_rows: List[List[str]] = []
            while i < n and lines[i].strip().startswith("|"):
                raw_rows.append(split_pipe_row(lines[i]))
                i += 1
            if raw_rows:
                ncols = max(len(r) for r in raw_rows)
                norm_rows = [r + [""] * (ncols - len(r)) for r in raw_rows]
                blocks.append(
                    Block(
                        "table",
                        {"header": None, "aligns": ["left"] * ncols, "rows": norm_rows},
                    )
                )
                continue

        if QUOTE_RE.match(line):
            q_lines: List[str] = []
            while i < n and QUOTE_RE.match(lines[i]):
                q_lines.append(QUOTE_RE.match(lines[i]).group(1).strip())
                i += 1
            blocks.append(Block("blockquote", "\n".join(q_lines)))
            continue

        if BULLET_RE.match(line) or ORDERED_RE.match(line):
            list_kind = "bullet" if BULLET_RE.match(line) else "ordered"
            items: List[Tuple[int, str, str]] = []
            while i < n:
                cur = lines[i]
                if not cur.strip():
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
                    lvl, knd, prev_txt = items[-1]
                    items[-1] = (lvl, knd, prev_txt + " " + cur.strip())
                    i += 1
                else:
                    break
            blocks.append(Block("list", {"kind": list_kind, "items": items}))
            continue

        para_parts: List[str] = [line.rstrip()]
        i += 1
        while i < n and not is_block_start(lines, i):
            para_parts.append(lines[i].strip())
            i += 1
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

    return meta, blocks, mermaid_counter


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
    r"|(?<![(\"'`])(https?://[^\s<>\)\]]+)"  # 12: bare URL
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
        elif m.group(12) is not None:
            raw_url = m.group(12)
            stripped = raw_url.rstrip(".,;:")
            trail = raw_url[len(stripped) :]
            tokens.append(InlineToken("link", text=stripped, url=stripped, bold=bold, italic=italic))
            if trail:
                tokens.append(InlineToken("text", text=trail, bold=bold, italic=italic))
        pos = m.end()
    if pos < len(text):
        plain = unescape_md(text[pos:])
        if plain:
            tokens.append(InlineToken("text", text=plain, bold=bold, italic=italic))
    return tokens


def unescape_md(s: str) -> str:
    return re.sub(r"\\([\\`*_{}\[\]()#+\-.!|])", r"\1", s)


def strip_markdown_visible(text: str) -> str:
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
    # Remove Word theme font overrides so Word never falls back to Calibri/Cambria
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        key = qn(attr)
        if key in rFonts.attrib:
            del rFonts.attrib[key]
    rFonts.set(qn("w:ascii"), font_name)
    rFonts.set(qn("w:hAnsi"), font_name)
    rFonts.set(qn("w:cs"), font_name)
    rFonts.set(qn("w:eastAsia"), font_name)


def style_run(
    run,
    font_name: str,
    size_pt: Optional[float] = None,
    bold: Optional[bool] = None,
    italic: Optional[bool] = None,
    color_rgb: Optional[RGBColor] = None,
    shading_hex: Optional[str] = None,
) -> None:
    run.font.name = font_name
    if size_pt is not None:
        run.font.size = Pt(size_pt)
    # Only emit <w:b/> / <w:i/> when True; omitting false flags keeps OOXML clean
    # and prevents macOS Cocoa/textutil from misreading <w:b w:val="0"/> as bold.
    if bold is True:
        run.bold = True
    if italic is True:
        run.italic = True
    if color_rgb is not None:
        run.font.color.rgb = color_rgb
    rPr = run._r.get_or_add_rPr()
    set_element_fonts(rPr, font_name)
    if size_pt is not None:
        sz_cs = rPr.find(qn("w:szCs"))
        if sz_cs is None:
            sz_cs = OxmlElement("w:szCs")
            rPr.append(sz_cs)
        sz_cs.set(qn("w:val"), str(int(round(size_pt * 2))))
    if shading_hex:
        shd = parse_xml(
            f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{shading_hex}"/>'
        )
        rPr.append(shd)


def set_paragraph_border(
    paragraph,
    top_hex: Optional[str] = None,
    top_sz: int = 4,
    bottom_hex: Optional[str] = None,
    bottom_sz: int = 6,
    left_hex: Optional[str] = None,
    left_sz: int = 18,
    shading_hex: Optional[str] = None,
) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    if top_hex or bottom_hex or left_hex:
        pBdr = OxmlElement("w:pBdr")
        if top_hex:
            t = OxmlElement("w:top")
            t.set(qn("w:val"), "single")
            t.set(qn("w:sz"), str(top_sz))
            t.set(qn("w:space"), "4")
            t.set(qn("w:color"), top_hex)
            pBdr.append(t)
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
        shd = parse_xml(
            f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{shading_hex}"/>'
        )
        pPr.append(shd)


def set_cell_shading(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(
        f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{hex_color}"/>'
    )
    tcPr.append(shd)


def set_cell_margins(cell, top: int = 75, bottom: int = 75, left: int = 95, right: int = 95) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:tcMar"))
    if old is not None:
        tcPr.remove(old)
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
    old = tcPr.find(qn("w:tcBorders"))
    if old is not None:
        tcPr.remove(old)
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
    for tag in ("w:tblW", "w:tblLayout", "w:tblBorders", "w:tblInd", "w:tblCellSpacing"):
        old = tblPr.find(qn(tag))
        if old is not None:
            tblPr.remove(old)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(total))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)

    tblInd = OxmlElement("w:tblInd")
    tblInd.set(qn("w:w"), "0")
    tblInd.set(qn("w:type"), "dxa")
    tblPr.append(tblInd)

    tblLayout = OxmlElement("w:tblLayout")
    tblLayout.set(qn("w:type"), "fixed")
    tblPr.append(tblLayout)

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
    font_name: str,
    size_pt: float = 10.5,
    bold: bool = False,
    italic: bool = False,
    color_hex: str = HEX_TEAL,
) -> None:
    r_id = paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    hyperlink.set(qn("w:history"), "1")

    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    set_element_fonts(rPr, font_name)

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


def add_internal_hyperlink(
    paragraph,
    text: str,
    anchor: str,
    font_name: str,
    size_pt: float = 9.2,
    bold: bool = False,
    color_hex: str = HEX_NAVY,
    underline: bool = False,
) -> None:
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("w:anchor"), anchor)
    hyperlink.set(qn("w:history"), "1")

    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    set_element_fonts(rPr, font_name)

    c = OxmlElement("w:color")
    c.set(qn("w:val"), color_hex)
    rPr.append(c)

    if underline:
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

    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def add_bookmark(paragraph, bookmark_id: int, bookmark_name: str) -> None:
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(bookmark_id))
    start.set(qn("w:name"), bookmark_name)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(bookmark_id))
    p_el = paragraph._p
    # Insert start right after pPr (if present) and end at paragraph end
    pPr = p_el.find(qn("w:pPr"))
    if pPr is not None:
        pPr.addnext(start)
    else:
        p_el.insert(0, start)
    p_el.append(end)


def add_field(
    paragraph,
    field_instr: str,
    font_name: str,
    size_pt: float = 8.5,
    color_rgb: RGBColor = RGB_MUTED,
    dirty: bool = False,
) -> None:
    for kind, content in (
        ("begin", None),
        ("instr", f" {field_instr} "),
        ("separate", None),
        ("end", None),
    ):
        run = paragraph.add_run()
        style_run(run, font_name, size_pt=size_pt, color_rgb=color_rgb)
        if kind in ("begin", "separate", "end"):
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), kind)
            if kind == "begin" and dirty:
                fc.set(qn("w:dirty"), "true")
            run._r.append(fc)
        else:
            it = OxmlElement("w:instrText")
            it.set(qn("xml:space"), "preserve")
            it.text = content
            run._r.append(it)


def enable_update_fields_on_open(doc: Document) -> None:
    """Set w:updateFields=true in word/settings.xml so Word refreshes TOC/page numbers."""
    settings = doc.settings.element
    existing = settings.find(qn("w:updateFields"))
    if existing is not None:
        existing.set(qn("w:val"), "true")
    else:
        uf = OxmlElement("w:updateFields")
        uf.set(qn("w:val"), "true")
        settings.append(uf)


def make_restarted_num_id(doc: Document) -> Optional[int]:
    """Create a fresh w:num referencing the List Number abstractNum with start=1."""
    try:
        numbering = doc.part.numbering_part.element
    except Exception:
        return None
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

    # A new w:num on the same abstractNum continues the count in some readers (Quick Look,
    # Google Docs), so every list gets its own copy of the abstract definition.
    abstracts = numbering.findall(qn("w:abstractNum"))
    source = next(a for a in abstracts if a.get(qn("w:abstractNumId")) == str(abstract_id))
    new_abs_id = max(int(a.get(qn("w:abstractNumId"))) for a in abstracts) + 1
    clone = copy.deepcopy(source)
    clone.set(qn("w:abstractNumId"), str(new_abs_id))
    for tag in ("w:nsid", "w:tmpl", "w:styleLink", "w:numStyleLink"):
        for el in clone.findall(qn(tag)):
            clone.remove(el)
    for el in clone.findall(".//" + qn("w:pStyle")):
        el.getparent().remove(el)
    abstracts[-1].addnext(clone)

    new_id = max_num_id + 1
    new_num = OxmlElement("w:num")
    new_num.set(qn("w:numId"), str(new_id))
    abs_ref = OxmlElement("w:abstractNumId")
    abs_ref.set(qn("w:val"), str(new_abs_id))
    new_num.append(abs_ref)
    ovr = OxmlElement("w:lvlOverride")
    ovr.set(qn("w:ilvl"), "0")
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
    font_name: str,
    size_pt: float = 10.2,
    base_color: RGBColor = RGB_BODY,
    link_color_hex: str = HEX_TEAL,
    base_bold: bool = False,
) -> int:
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
                        font_name,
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
                size_pt=max(size_pt - 1.0, 7.5),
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
                font_name=font_name,
                size_pt=size_pt,
                bold=tok.bold,
                italic=tok.italic,
                color_hex=link_color_hex,
            )
            link_count += 1
        elif tok.kind == "image":
            img_path = resolve_path(md_dir, tok.url)
            if img_path.suffix == ".svg" and img_path.parent.name == "icons":
                add_icon(paragraph, img_path.stem, 7.5)
            elif img_path.exists():
                w_mm, _ = fit_image_mm(img_path, max_w_mm=USABLE_WIDTH_MM * 0.6, max_h_mm=90.0)
                paragraph.add_run().add_picture(str(img_path), width=Mm(w_mm))
            else:
                run = paragraph.add_run(f"[Image: {tok.text or tok.url}]")
                style_run(run, font_name, size_pt=size_pt, italic=True, color_rgb=RGB_MUTED)
    return link_count


def icon_png(name: str, way: str = "teal") -> Path:
    """PNG of one of our own icons (built by proposal/icons/make_icons.py --png)."""
    return ICON_DIR / f"{name}-{way}.png"


def add_icon(paragraph, name: str, size_mm: float, way: str = "teal", lower_pt: float = 0.0) -> bool:
    path = icon_png(name, way)
    if not path.exists():
        return False
    run = paragraph.add_run()
    run.add_picture(str(path), height=Mm(size_mm))
    doc_pr = run._r.find(".//" + qn("wp:docPr"))
    if doc_pr is not None:
        doc_pr.set("descr", "")
    if lower_pt:
        pos = OxmlElement("w:position")
        pos.set(qn("w:val"), str(int(-2 * lower_pt)))
        run._r.get_or_add_rPr().append(pos)
    return True


def heading_icon(text: str) -> Optional[str]:
    low = text.lower()
    for pattern, name in HEADING_ICONS:
        if re.match(pattern, low):
            return name
    return None


SCHEMA_ORDER = {
    "w:tblPr": "tblStyle tblpPr tblOverlap bidiVisual tblStyleRowBandSize tblStyleColBandSize tblW jc "
               "tblCellSpacing tblInd tblBorders shd tblLayout tblCellMar tblLook tblCaption tblDescription",
    "w:tcPr": "cnfStyle tcW gridSpan hMerge vMerge tcBorders shd noWrap tcMar textDirection tcFitText vAlign hideMark",
    "w:trPr": "cnfStyle divId gridBefore gridAfter wBefore wAfter cantSplit trHeight tblHeader tblCellSpacing jc hidden",
    "w:pPr": "pStyle keepNext keepLines pageBreakBefore framePr widowControl numPr suppressLineNumbers pBdr shd tabs "
             "suppressAutoHyphens kinsoku wordWrap overflowPunct topLinePunct autoSpaceDE autoSpaceDN bidi "
             "adjustRightInd snapToGrid spacing ind contextualSpacing mirrorIndents suppressOverlap jc textDirection "
             "textAlignment textboxTightWrap outlineLvl divId cnfStyle rPr sectPr pPrChange",
    "w:rPr": "rStyle rFonts b bCs i iCs caps smallCaps strike dstrike outline shadow emboss imprint noProof snapToGrid "
             "vanish webHidden color spacing w kern position sz szCs highlight u effect bdr shd fitText vertAlign rtl "
             "cs em lang eastAsianLayout specVanish oMath",
    "w:tcBorders": "top start left bottom end right insideH insideV tl2br tr2bl",
    "w:tcMar": "top start left bottom end right",
    "w:pBdr": "top left bottom right between bar",
}


def sort_schema_children(root) -> None:
    """Word expects property elements in schema order; put them there before saving."""
    for tag, names in SCHEMA_ORDER.items():
        order = {qn("w:" + n): i for i, n in enumerate(names.split())}
        for el in root.iter(qn(tag)):
            kids = list(el)
            ranked = sorted(kids, key=lambda k: order.get(k.tag, 999))
            if ranked != kids:
                for k in kids:
                    el.remove(k)
                el.extend(ranked)


def resolve_path(md_dir: Path, raw_src: str) -> Path:
    p = Path(raw_src)
    if p.is_absolute():
        return p
    return (md_dir / p).resolve()


def fit_image_mm(
    img_path: Path,
    max_w_mm: float = USABLE_WIDTH_MM,
    max_h_mm: float = MAX_IMAGE_HEIGHT_MM,
    target_w_mm: Optional[float] = None,
) -> Tuple[float, float]:
    with Image.open(img_path) as im:
        w_px, h_px = im.size
        dpi = im.info.get("dpi", (96, 96))
        dpi_x = float(dpi[0]) if dpi and dpi[0] and dpi[0] >= 36 else 96.0
        dpi_y = float(dpi[1]) if dpi and len(dpi) > 1 and dpi[1] and dpi[1] >= 36 else dpi_x
    if target_w_mm is not None and w_px > 0 and h_px > 0:
        w_mm = min(target_w_mm, max_w_mm)
        h_mm = w_mm * (h_px / w_px)
        if h_mm > max_h_mm:
            scale = max_h_mm / h_mm
            w_mm *= scale
            h_mm *= scale
        return w_mm, h_mm

    w_mm = w_px / dpi_x * 25.4
    h_mm = h_px / dpi_y * 25.4
    if w_px >= 900 and w_mm < max_w_mm * 0.75:
        scale = (max_w_mm * 0.92) / w_mm
        w_mm *= scale
        h_mm *= scale
    scale = min(1.0, max_w_mm / max(w_mm, 1.0), max_h_mm / max(h_mm, 1.0))
    return w_mm * scale, h_mm * scale


ICON_COL_TWIPS = int(round(12.5 / 25.4 * 1440))
ICON_CELL_RE = re.compile(r"^!\[[^\]]*\]\([^)]*icons/[\w-]+\.svg\)$")
_FONT_CACHE: Dict[bool, Any] = {}


def text_twips(text: str, size_pt: float, bold: bool = False) -> float:
    """Printed width of a string, measured with Arial."""
    if bold not in _FONT_CACHE:
        name = "Arial Bold.ttf" if bold else "Arial.ttf"
        path = Path("/System/Library/Fonts/Supplemental") / name
        _FONT_CACHE[bold] = ImageFont.truetype(str(path), 100) if path.exists() else None
    font = _FONT_CACHE[bold]
    width = font.getlength(text) / 100.0 if font else len(text) * 0.56
    return width * size_pt * 20.0


def compute_table_col_widths(
    header: Optional[List[str]],
    rows: List[List[str]],
    usable_twips: int = USABLE_WIDTH_TWIPS,
    size_pt: float = 9.0,
    pad_lr: int = 95,
) -> List[int]:
    """Give each column its longest word first, then share the rest by the amount of text."""
    all_rows = ([header] if header else []) + rows
    ncols = max((len(r) for r in all_rows), default=1)
    if ncols == 1:
        return [usable_twips]
    minimum: List[float] = []
    wanted: List[float] = []
    for c in range(ncols):
        cells = [r[c].strip() if c < len(r) else "" for r in all_rows]
        body = cells[1:] if header else cells
        if any(body) and all(ICON_CELL_RE.match(x) for x in body if x):
            minimum.append(ICON_COL_TWIPS)
            wanted.append(ICON_COL_TWIPS)
            continue
        word, full = 0.0, []
        for r_idx, cell in enumerate(cells):
            bold = (header is not None and r_idx == 0) or cell.startswith("**")
            mono = 1.35 if "`" in cell else 1.0
            vis = strip_markdown_visible(cell)
            for tok in re.split(r"[\s/]+|(?<=\])", vis):
                word = max(word, text_twips(tok, size_pt, bold) * mono)
            full.append(text_twips(vis, size_pt, bold) * mono)
        pad = 2 * pad_lr + 50
        minimum.append(word + pad)
        full.sort()
        wanted.append(max(word, full[int(0.9 * (len(full) - 1))]) + pad)
    if sum(minimum) >= usable_twips:
        raw = [int(m * usable_twips / sum(minimum)) for m in minimum]
    elif sum(wanted) <= usable_twips:
        extra = usable_twips - sum(wanted)
        text_total = sum(w for w in wanted if w != ICON_COL_TWIPS)
        raw = [int(w if w == ICON_COL_TWIPS else w + extra * w / text_total) for w in wanted]
    else:
        spare = usable_twips - sum(minimum)
        need = [max(w - m, 0.0) ** 0.75 for w, m in zip(wanted, minimum)]
        raw = [int(m + spare * n / (sum(need) or 1.0)) for m, n in zip(minimum, need)]
    raw[raw.index(max(raw))] += usable_twips - sum(raw)
    return raw


def configure_styles(doc: Document, font_name: str) -> None:
    # Set document-wide default font in styles.xml docDefaults so nothing inherits Calibri
    styles_el = doc.styles.element
    doc_defaults = styles_el.find(qn("w:docDefaults"))
    if doc_defaults is not None:
        rPrDefault = doc_defaults.find(qn("w:rPrDefault"))
        if rPrDefault is not None:
            rPr = rPrDefault.find(qn("w:rPr"))
            if rPr is None:
                rPr = OxmlElement("w:rPr")
                rPrDefault.append(rPr)
            set_element_fonts(rPr, font_name)

    normal = doc.styles["Normal"]
    normal.font.name = font_name
    normal.font.size = Pt(10.2)
    normal.font.color.rgb = RGB_BODY
    set_element_fonts(normal.element.get_or_add_rPr(), font_name)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(5.5)
    normal.paragraph_format.line_spacing = 1.18

    for style_name in (
        "Heading 1",
        "Heading 2",
        "Heading 3",
        "Heading 4",
        "Heading 5",
        "Heading 6",
        "List Bullet",
        "List Number",
        "Header",
        "Footer",
    ):
        if style_name in doc.styles:
            st = doc.styles[style_name]
            st.font.name = font_name
            set_element_fonts(st.element.get_or_add_rPr(), font_name)


def setup_page_and_chrome(
    doc: Document,
    doc_title: str,
    lang: str,
    font_name: str,
) -> None:
    loc = LOCALE_STRINGS[lang]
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

    short_title = doc_title if len(doc_title) <= 68 else doc_title[:65] + "..."

    # Running header (pages 2+)
    hdr = section.header
    hp = hdr.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    hp.paragraph_format.space_after = Pt(4)
    hp.paragraph_format.tab_stops.add_tab_stop(Mm(USABLE_WIDTH_MM), WD_TAB_ALIGNMENT.RIGHT)
    hrun_l = hp.add_run(short_title)
    style_run(hrun_l, font_name, size_pt=8.2, bold=True, color_rgb=RGB_NAVY)
    hrun_r = hp.add_run(f"\t{loc['header_label']}")
    style_run(hrun_r, font_name, size_pt=8.2, color_rgb=RGB_MUTED)
    set_paragraph_border(hp, bottom_hex=HEX_BORDER, bottom_sz=4)

    # Running footer on both Page 1 and Pages 2+
    for ftr in (section.first_page_footer, section.footer):
        fp = ftr.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.LEFT
        fp.paragraph_format.space_before = Pt(4)
        fp.paragraph_format.space_after = Pt(0)
        fp.paragraph_format.tab_stops.add_tab_stop(Mm(USABLE_WIDTH_MM), WD_TAB_ALIGNMENT.RIGHT)
        set_paragraph_border(fp, top_hex=HEX_BORDER, top_sz=4)
        r_left = fp.add_run('Second Thought ("Khoan đã!")  ·  VNPT AI Hackathon 2026\t')
        style_run(r_left, font_name, size_pt=8.2, color_rgb=RGB_MUTED)
        r_pg = fp.add_run(f"{loc['page_word']} ")
        style_run(r_pg, font_name, size_pt=8.2, color_rgb=RGB_MUTED)
        add_field(fp, "PAGE", font_name, size_pt=8.2, color_rgb=RGB_NAVY)
        r_sep = fp.add_run(" / ")
        style_run(r_sep, font_name, size_pt=8.2, color_rgb=RGB_MUTED)
        add_field(fp, "NUMPAGES", font_name, size_pt=8.2, color_rgb=RGB_NAVY)


def render_cover_block(
    doc: Document,
    cover_info: Dict[str, str],
    md_dir: Path,
    lang: str,
    font_name: str,
) -> int:
    """Render an executive cover banner + structured metadata block as one unified
    full-width table so the title bar and metadata rows always share exact edges."""
    loc = LOCALE_STRINGS[lang]
    link_count = 0

    meta_rows = [
        (loc["lbl_team"], cover_info["team"]),
        (loc["lbl_track"], cover_info["track"]),
        (loc["lbl_topic"], cover_info["topic"]),
        (loc["lbl_date"], cover_info["date"]),
    ]
    col1 = int(round(USABLE_WIDTH_TWIPS * 0.27))
    col2 = USABLE_WIDTH_TWIPS - col1

    tbl = doc.add_table(rows=1 + len(meta_rows), cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed_width(tbl, [col1, col2])

    # Row 0: merged full-width navy title banner
    banner_row = tbl.rows[0]
    banner_row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    bcell = tbl.cell(0, 0).merge(tbl.cell(0, 1))
    set_cell_width_twips(bcell, USABLE_WIDTH_TWIPS)
    set_cell_shading(bcell, HEX_NAVY)
    set_cell_margins(bcell, top=340, bottom=340, left=340, right=340)
    set_cell_borders(
        bcell,
        top=(HEX_NAVY, 8),
        bottom=(HEX_NAVY, 8),
        left=(HEX_NAVY, 8),
        right=(HEX_NAVY, 8),
    )

    p_logo = bcell.paragraphs[0]
    p_logo.paragraph_format.space_before = Pt(0)
    p_logo.paragraph_format.space_after = Pt(8)
    has_logo = add_icon(p_logo, "logo", 17.0, "white")
    p_eye = bcell.add_paragraph() if has_logo else p_logo
    p_eye.paragraph_format.space_before = Pt(0)
    p_eye.paragraph_format.space_after = Pt(6)
    r_eye = p_eye.add_run(cover_info["eyebrow"])
    style_run(r_eye, font_name, size_pt=8.8, bold=True, color_rgb=RGB_AMBER)

    p_title = bcell.add_paragraph()
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(6)
    p_title.paragraph_format.line_spacing = 1.12
    link_count += render_inline(
        p_title,
        cover_info["title"],
        md_dir,
        font_name=font_name,
        size_pt=25.0,
        base_color=RGB_WHITE,
        link_color_hex=HEX_WHITE,
        base_bold=True,
    )

    p_sub = bcell.add_paragraph()
    p_sub.paragraph_format.space_before = Pt(0)
    p_sub.paragraph_format.space_after = Pt(0)
    link_count += render_inline(
        p_sub,
        cover_info["subtitle"],
        md_dir,
        font_name=font_name,
        size_pt=12.0,
        base_color=RGB_LIGHT_TEXT,
        link_color_hex=HEX_WHITE,
    )

    # Rows 1..4: structured metadata rows (Second Thought, Track, Topic, Date)
    for r_idx, (lbl, val) in enumerate(meta_rows):
        row = tbl.rows[r_idx + 1]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        c0, c1 = row.cells[0], row.cells[1]
        set_cell_width_twips(c0, col1)
        set_cell_width_twips(c1, col2)
        bg = HEX_TINT if r_idx % 2 == 0 else HEX_WHITE
        set_cell_shading(c0, HEX_TINT_TEAL)
        set_cell_shading(c1, bg)
        set_cell_margins(c0, top=75, bottom=75, left=160, right=100)
        set_cell_margins(c1, top=75, bottom=75, left=140, right=160)
        b_top = None
        b_bottom = (HEX_BORDER, 4)
        set_cell_borders(c0, top=b_top, bottom=b_bottom, left=(HEX_BORDER, 4), right=(HEX_BORDER, 4))
        set_cell_borders(c1, top=b_top, bottom=b_bottom, left=None, right=(HEX_BORDER, 4))

        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_before = Pt(0)
        p0.paragraph_format.space_after = Pt(0)
        r0 = p0.add_run(lbl)
        style_run(r0, font_name, size_pt=9.2, bold=True, color_rgb=RGB_TEAL)

        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_before = Pt(0)
        p1.paragraph_format.space_after = Pt(0)
        r1 = p1.add_run(val)
        style_run(r1, font_name, size_pt=9.4, bold=(r_idx == 0), color_rgb=RGB_NAVY)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(8)
    return link_count


def render_toc_block(
    doc: Document,
    toc_entries: List[TocEntry],
    lang: str,
    font_name: str,
) -> None:
    """Render a clean, clickable Table of Contents without fake page numbers or reader notes."""
    loc = LOCALE_STRINGS[lang]

    p_hdr = doc.add_paragraph()
    p_hdr.paragraph_format.space_before = Pt(4)
    p_hdr.paragraph_format.space_after = Pt(6)
    p_hdr.paragraph_format.keep_with_next = True
    rh = p_hdr.add_run(loc["toc_title"])
    style_run(rh, font_name, size_pt=11.5, bold=True, color_rgb=RGB_NAVY)

    for entry in toc_entries:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(1.8 if entry.level <= 2 else 0.6)
        p.paragraph_format.space_after = Pt(2.2 if entry.level <= 2 else 1.2)
        p.paragraph_format.line_spacing = 1.08

        if entry.level == 1:
            p.paragraph_format.left_indent = Mm(0)
            size_pt = 9.5
            is_bold = True
            color_hex = HEX_NAVY
        elif entry.level == 2:
            p.paragraph_format.left_indent = Mm(2)
            size_pt = 9.3
            is_bold = True
            color_hex = HEX_NAVY
        else:
            p.paragraph_format.left_indent = Mm(8)
            size_pt = 8.8
            is_bold = False
            color_hex = HEX_TEAL

        prefix = "▪  " if entry.level <= 2 else "–  "
        r_pre = p.add_run(prefix)
        style_run(
            r_pre,
            font_name,
            size_pt=size_pt,
            color_rgb=RGB_AMBER if entry.level <= 2 else RGB_MUTED,
        )
        add_internal_hyperlink(
            p,
            entry.title,
            anchor=entry.bookmark,
            font_name=font_name,
            size_pt=size_pt,
            bold=is_bold,
            color_hex=color_hex,
            underline=False,
        )


def render_image_block(
    doc: Document,
    img_path: Path,
    font_name: str,
    caption: str = "",
    target_w_mm: Optional[float] = None,
) -> Tuple[bool, float]:
    if not img_path.exists():
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(6)
        set_paragraph_border(p, left_hex=HEX_AMBER, left_sz=18, shading_hex=HEX_TINT)
        r = p.add_run(f"[Missing image: {img_path.name}]")
        style_run(r, font_name, size_pt=9.2, italic=True, color_rgb=RGB_MUTED)
        return False, 10.0

    w_mm, h_mm = fit_image_mm(img_path, max_w_mm=USABLE_WIDTH_MM, target_w_mm=target_w_mm)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3 if caption else 8)
    p.paragraph_format.keep_with_next = bool(caption)
    pic_run = p.add_run()
    style_run(pic_run, font_name, size_pt=9.0)
    pic_run.add_picture(str(img_path), width=Mm(w_mm))

    if caption:
        pc = doc.add_paragraph()
        pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pc.paragraph_format.space_before = Pt(0)
        pc.paragraph_format.space_after = Pt(9)
        pc.paragraph_format.line_spacing = 1.12
        rc = pc.add_run(caption)
        style_run(rc, font_name, size_pt=8.8, italic=True, color_rgb=RGB_MUTED)
    return True, h_mm + (12.0 if caption else 6.0)


def render_code_box(doc: Document, code: str, font_name: str, label: str = "") -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed_width(tbl, [USABLE_WIDTH_TWIPS])
    cell = tbl.cell(0, 0)
    set_cell_width_twips(cell, USABLE_WIDTH_TWIPS)
    set_cell_shading(cell, HEX_CODE_BG)
    set_cell_margins(cell, top=90, bottom=90, left=130, right=130)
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
        style_run(rl, font_name, size_pt=8.5, bold=True, color_rgb=RGB_TEAL)
        first_para = False

    p = cell.paragraphs[0] if first_para else cell.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.12
    for idx, line in enumerate(code.split("\n")):
        if idx > 0:
            p.add_run().add_break()
        r = p.add_run(line)
        style_run(r, FONT_MONO, size_pt=8.2, color_rgb=RGB_NAVY)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(5)


def render_table(
    doc: Document,
    header: Optional[List[str]],
    aligns: List[str],
    rows: List[List[str]],
    md_dir: Path,
    font_name: str,
    small_type: bool = False,
) -> Tuple[int, float]:
    all_rows = ([header] if header else []) + rows
    if not all_rows:
        return 0, 0.0
    ncols = max(len(r) for r in all_rows)
    if small_type:
        hdr_pt, body_pt, pad_lr, pad_tb = 8.0, 7.8, 65, 55
    elif ncols >= 7:
        hdr_pt, body_pt, pad_lr, pad_tb = 7.9, 7.7, 52, 60
    elif ncols >= 5:
        hdr_pt, body_pt, pad_lr, pad_tb = 8.5, 8.3, 70, 65
    else:
        hdr_pt, body_pt, pad_lr, pad_tb = 9.2, 9.0, 95, 72

    col_widths = compute_table_col_widths(header, rows, size_pt=hdr_pt, pad_lr=pad_lr)

    tbl = doc.add_table(rows=len(all_rows), cols=ncols)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_fixed_width(tbl, col_widths)

    align_map = {
        "left": WD_ALIGN_PARAGRAPH.LEFT,
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "right": WD_ALIGN_PARAGRAPH.RIGHT,
    }

    link_count = 0
    est_height_mm = 6.0
    use_vgrid = ncols >= 6

    for r_idx, row_data in enumerate(all_rows):
        is_header = header is not None and r_idx == 0
        row_obj = tbl.rows[r_idx]
        trPr = row_obj._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        if is_header:
            trPr.append(OxmlElement("w:tblHeader"))

        bg_hex = HEX_NAVY if is_header else (HEX_TINT if (r_idx % 2 == 0) else HEX_WHITE)
        max_lines_in_row = 1
        cur_pt = hdr_pt if is_header else body_pt

        for c_idx in range(ncols):
            cell = row_obj.cells[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_width_twips(cell, col_widths[c_idx])
            set_cell_shading(cell, bg_hex)
            set_cell_margins(cell, top=pad_tb, bottom=pad_tb, left=pad_lr, right=pad_lr)

            v_border = (HEX_CELL_GRID, 2) if (use_vgrid and not is_header and c_idx < ncols - 1) else None
            if is_header:
                set_cell_borders(
                    cell,
                    top=(HEX_NAVY, 8),
                    bottom=(HEX_NAVY, 8),
                    left=None,
                    right=None,
                )
            else:
                set_cell_borders(
                    cell,
                    top=None,
                    bottom=(HEX_BORDER, 4),
                    left=None,
                    right=v_border,
                )

            p = cell.paragraphs[0]
            p.alignment = align_map.get(
                aligns[c_idx] if c_idx < len(aligns) else "left",
                WD_ALIGN_PARAGRAPH.LEFT,
            )
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.10

            cell_text = row_data[c_idx] if c_idx < len(row_data) else ""
            vis_len = len(strip_markdown_visible(cell_text))
            col_mm = max((col_widths[c_idx] - 2 * pad_lr) / 1440.0 * 25.4, 5.0)
            chars_per_line = max(col_mm / (cur_pt * 0.195), 4.0)
            max_lines_in_row = max(max_lines_in_row, math.ceil(max(vis_len, 1) / chars_per_line))

            if is_header:
                link_count += render_inline(
                    p,
                    cell_text,
                    md_dir,
                    font_name=font_name,
                    size_pt=hdr_pt,
                    base_color=RGB_WHITE,
                    link_color_hex=HEX_WHITE,
                    base_bold=True,
                )
            else:
                link_count += render_inline(
                    p,
                    cell_text,
                    md_dir,
                    font_name=font_name,
                    size_pt=body_pt,
                    base_color=RGB_BODY,
                    link_color_hex=HEX_TEAL,
                    base_bold=False,
                )

        row_line_mm = cur_pt * 0.3528 * 1.15
        est_height_mm += max_lines_in_row * row_line_mm + (2 * pad_tb / 1440.0 * 25.4)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(5)
    return link_count, est_height_mm


# ---------------------------------------------------------------------------
# Document assembly & heading/TOC extraction
# ---------------------------------------------------------------------------

def looks_like_cover_meta_banner(blk: Block) -> bool:
    """Detect a short single-line pipe-separated metadata banner right below H1."""
    if blk.kind != "paragraph":
        return False
    vis = strip_markdown_visible(blk.data).strip()
    if len(vis) > 280 or "\n" in vis:
        return False
    if vis.count("|") < 2:
        return False
    low = vis.lower()
    keywords = ("vnpt", "hackathon", "bảng 1", "track 1", "bfsi", "second thought", "25/12/2026")
    return sum(1 for kw in keywords if kw in low) >= 2


def render_blocks_stream(
    doc: Document,
    blocks: List[Block],
    md_dir: Path,
    lang: str,
    font_name: str,
    diagrams_dir: Optional[Path],
    bookmark_map: Dict[Tuple[int, int], Tuple[int, str]],
    stream_id: int,
    stats: dict,
    est_pages_cursor: List[float],
    start_with_page_break: bool = False,
) -> None:
    """Render a list of parsed Markdown blocks into the Word document."""
    loc = LOCALE_STRINGS[lang]
    in_references = False
    pending_page_break = start_with_page_break

    def consume_page_break(paragraph) -> None:
        nonlocal pending_page_break
        if pending_page_break:
            paragraph.paragraph_format.page_break_before = True
            pending_page_break = False

    def add_height(mm: float) -> None:
        if est_pages_cursor[0] + mm > USABLE_HEIGHT_MM:
            est_pages_cursor[1] += 1
            est_pages_cursor[0] = mm
        else:
            est_pages_cursor[0] += mm

    for b_idx, blk in enumerate(blocks):
        if blk.kind == "heading":
            lvl = blk.data["level"]
            txt = blk.data["text"]
            vis_txt = strip_markdown_visible(txt).strip()

            if lvl <= 2:
                in_references = bool(REFERENCE_HEADING_RE.match(vis_txt))

            p = doc.add_paragraph()
            consume_page_break(p)
            p.paragraph_format.keep_with_next = True
            if lvl == 1:
                p.style = doc.styles["Heading 1"]
                p.paragraph_format.space_before = Pt(12)
                p.paragraph_format.space_after = Pt(6)
                stats["hyperlinks"] += render_inline(
                    p, txt, md_dir, font_name=font_name, size_pt=15.0, base_color=RGB_NAVY, base_bold=True
                )
                add_height(13.0)
            elif lvl == 2:
                p.style = doc.styles["Heading 2"]
                p.paragraph_format.space_before = Pt(17)
                p.paragraph_format.space_after = Pt(6)
                icon = heading_icon(vis_txt)
                if icon and add_icon(p, icon, 8.0, lower_pt=5.0):
                    style_run(p.add_run("  "), font_name, size_pt=15.0)
                stats["hyperlinks"] += render_inline(
                    p, txt, md_dir, font_name=font_name, size_pt=15.0, base_color=RGB_NAVY, base_bold=True
                )
                add_height(11.5)
            elif lvl == 3:
                p.style = doc.styles["Heading 3"]
                p.paragraph_format.space_before = Pt(9.5)
                p.paragraph_format.space_after = Pt(3)
                stats["hyperlinks"] += render_inline(
                    p, txt, md_dir, font_name=font_name, size_pt=11.0, base_color=RGB_TEAL, base_bold=True
                )
                add_height(8.5)
            else:
                p.style = doc.styles["Heading 4"]
                p.paragraph_format.space_before = Pt(7.5)
                p.paragraph_format.space_after = Pt(2)
                stats["hyperlinks"] += render_inline(
                    p, txt, md_dir, font_name=font_name, size_pt=10.2, base_color=RGB_NAVY, base_bold=True
                )
                add_height(7.0)

            bm = bookmark_map.get((stream_id, b_idx))
            if bm is not None:
                add_bookmark(p, bm[0], bm[1])

        elif blk.kind == "paragraph":
            p = doc.add_paragraph()
            consume_page_break(p)
            if in_references:
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(2.0)
                p.paragraph_format.line_spacing = 1.10
                p.paragraph_format.left_indent = Mm(5)
                p.paragraph_format.first_line_indent = Mm(-5)
                stats["hyperlinks"] += render_inline(
                    p, blk.data, md_dir, font_name=font_name, size_pt=8.2, base_color=RGB_MUTED
                )
                stats["reference_items"] += 1
                lines_est = max(1, math.ceil(len(strip_markdown_visible(blk.data)) / 108.0))
                add_height(lines_est * 3.4 + 0.8)
            else:
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(5.5)
                p.paragraph_format.line_spacing = 1.18
                stats["hyperlinks"] += render_inline(
                    p, blk.data, md_dir, font_name=font_name, size_pt=10.2
                )
                lines_est = max(1, math.ceil(len(strip_markdown_visible(blk.data)) / 88.0))
                add_height(lines_est * 4.3 + 2.0)

        elif blk.kind == "list":
            items = blk.data["items"]
            list_kind = blk.data["kind"]
            restarted_num_id: Optional[int] = None
            if list_kind == "ordered" and not in_references:
                restarted_num_id = make_restarted_num_id(doc)

            for idx_item, (lvl, item_kind, item_txt) in enumerate(items):
                if in_references:
                    # Compact bibliography formatting in small type (8.2 pt)
                    p = doc.add_paragraph()
                    consume_page_break(p)
                    p.paragraph_format.left_indent = Mm(6.0)
                    p.paragraph_format.first_line_indent = Mm(-6.0)
                    p.paragraph_format.space_before = Pt(0)
                    p.paragraph_format.space_after = Pt(1.8 if idx_item < len(items) - 1 else 4.0)
                    p.paragraph_format.line_spacing = 1.10
                    stats["hyperlinks"] += render_inline(
                        p, item_txt, md_dir, font_name=font_name, size_pt=8.2, base_color=RGB_BODY
                    )
                    stats["reference_items"] += 1
                    lines_est = max(1, math.ceil(len(strip_markdown_visible(item_txt)) / 108.0))
                    add_height(lines_est * 3.3 + 0.7)
                else:
                    style_name = "List Bullet" if item_kind == "bullet" else "List Number"
                    p = doc.add_paragraph(style=style_name)
                    consume_page_break(p)
                    if item_kind == "ordered" and restarted_num_id is not None:
                        apply_num_pr(p, restarted_num_id, level=lvl)
                    elif lvl > 0:
                        p.paragraph_format.left_indent = Mm(6.5 * (lvl + 1))
                    p.paragraph_format.space_before = Pt(0)
                    p.paragraph_format.space_after = Pt(2.8 if idx_item < len(items) - 1 else 5.5)
                    p.paragraph_format.line_spacing = 1.15
                    stats["hyperlinks"] += render_inline(
                        p, item_txt, md_dir, font_name=font_name, size_pt=10.2
                    )
                    lines_est = max(1, math.ceil(len(strip_markdown_visible(item_txt)) / 82.0))
                    add_height(lines_est * 4.2 + 1.2)

        elif blk.kind == "table":
            if pending_page_break:
                pb_p = doc.add_paragraph()
                pb_p.paragraph_format.space_before = Pt(0)
                pb_p.paragraph_format.space_after = Pt(0)
                consume_page_break(pb_p)
            stats["tables"] += 1
            lc, h_mm = render_table(
                doc,
                blk.data["header"],
                blk.data["aligns"],
                blk.data["rows"],
                md_dir,
                font_name=font_name,
                small_type=in_references,
            )
            stats["hyperlinks"] += lc
            add_height(h_mm + 2.5)

        elif blk.kind == "image":
            if pending_page_break:
                pb_p = doc.add_paragraph()
                pb_p.paragraph_format.space_before = Pt(0)
                pb_p.paragraph_format.space_after = Pt(0)
                consume_page_break(pb_p)
            img_path = resolve_path(md_dir, blk.data["src"])
            caption = blk.data["title"] or blk.data["alt"]
            ok, h_mm = render_image_block(doc, img_path, font_name=font_name, caption=caption)
            if ok:
                stats["images"] += 1
            add_height(h_mm)

        elif blk.kind == "mermaid":
            if pending_page_break:
                pb_p = doc.add_paragraph()
                pb_p.paragraph_format.space_before = Pt(0)
                pb_p.paragraph_format.space_after = Pt(0)
                consume_page_break(pb_p)
            idx_m = blk.data["index"]
            code = blk.data["code"]
            png_path = find_diagram_png(idx_m, lang, md_dir, diagrams_dir)
            m_cap = re.search(r"^\s*%%\s*title\s*:\s*(.+)$", code, re.IGNORECASE | re.MULTILINE)
            if m_cap:
                caption = m_cap.group(1).strip()
            elif idx_m == 1:
                caption = loc["caption_flow"]
            elif idx_m == 2:
                caption = loc["caption_arch"]
            else:
                caption = loc["caption_other"].format(n=idx_m)

            if png_path is not None and png_path.exists():
                ok, h_mm = render_image_block(
                    doc,
                    png_path,
                    font_name=font_name,
                    caption=caption,
                    target_w_mm=DIAGRAM_WIDTH_MM,
                )
                if ok:
                    stats["mermaid_pngs"] += 1
                    stats["mermaid_files"].append(png_path.name)
                add_height(h_mm)
            else:
                render_code_box(
                    doc,
                    code,
                    font_name=font_name,
                    label=f"Mermaid diagram {idx_m} (PNG not found for lang={lang})",
                )
                stats["mermaid_fallbacks"] += 1
                add_height(55.0)

        elif blk.kind == "code":
            if pending_page_break:
                pb_p = doc.add_paragraph()
                pb_p.paragraph_format.space_before = Pt(0)
                pb_p.paragraph_format.space_after = Pt(0)
                consume_page_break(pb_p)
            lbl = blk.data["lang"].upper() if blk.data["lang"] else "CODE"
            render_code_box(doc, blk.data["code"], font_name=font_name, label=lbl)
            add_height(max(18.0, len(blk.data["code"].splitlines()) * 3.8 + 10.0))

        elif blk.kind == "blockquote":
            p = doc.add_paragraph()
            consume_page_break(p)
            p.paragraph_format.left_indent = Mm(6)
            p.paragraph_format.right_indent = Mm(4)
            p.paragraph_format.space_before = Pt(3.5)
            p.paragraph_format.space_after = Pt(5.5)
            p.paragraph_format.line_spacing = 1.15
            set_paragraph_border(p, left_hex=HEX_TEAL, left_sz=18, shading_hex=HEX_TINT_TEAL)
            stats["hyperlinks"] += render_inline(
                p, blk.data, md_dir, font_name=font_name, size_pt=9.8, base_color=RGB_NAVY
            )
            lines_est = max(1, math.ceil(len(strip_markdown_visible(blk.data)) / 80.0))
            add_height(lines_est * 4.2 + 3.5)

        elif blk.kind == "hr":
            p = doc.add_paragraph()
            consume_page_break(p)
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(4)
            set_paragraph_border(p, bottom_hex=HEX_BORDER, bottom_sz=6)
            add_height(4.0)

        elif blk.kind == "pagebreak":
            # Use paragraph page_break_before on the next block instead of <w:br w:type="page"/>
            # so macOS Quick Look never renders a stray form-feed empty box character.
            pending_page_break = True
            stats["pagebreaks"] += 1
            est_pages_cursor[1] += 1
            est_pages_cursor[0] = 0.0


def convert_markdown_to_docx(
    in_path: Path,
    out_path: Path,
    lang: Optional[str] = None,
    diagrams_dir: Optional[Path] = None,
    append_paths: Sequence[Path] = (),
    font_name: str = DEFAULT_FONT_BODY,
    include_toc: bool = True,
    overrides: Optional[Dict[str, Optional[str]]] = None,
) -> dict:
    overrides = overrides or {}
    raw_text = in_path.read_text(encoding="utf-8")
    meta, blocks, mermaid_count = parse_markdown(raw_text, mermaid_start=0)
    md_dir = in_path.parent
    resolved_lang = lang or detect_language(in_path, meta, raw_text)
    loc = LOCALE_STRINGS[resolved_lang]

    # Extract title from overrides / frontmatter / leading H1
    doc_title = overrides.get("title") or meta.get("title") or ""
    start_idx = 0
    if not doc_title and blocks and blocks[0].kind == "heading" and blocks[0].data["level"] == 1:
        doc_title = blocks[0].data["text"]
        start_idx = 1
    elif not doc_title:
        doc_title = in_path.stem

    # Detect & gracefully absorb a short single-line pipe metadata banner right after H1
    extracted_date = None
    if start_idx < len(blocks) and looks_like_cover_meta_banner(blocks[start_idx]):
        m_date = DATE_RE.search(blocks[start_idx].data)
        if m_date:
            extracted_date = m_date.group(1)
        start_idx += 1
        if start_idx < len(blocks) and blocks[start_idx].kind == "hr":
            start_idx += 1

    main_blocks = blocks[start_idx:]

    # Parse any appended appendix files
    appended_streams: List[Tuple[Path, List[Block]]] = []
    cur_mermaid = mermaid_count
    for ap in append_paths:
        ap_text = ap.read_text(encoding="utf-8")
        _, ap_blocks, cur_mermaid = parse_markdown(ap_text, mermaid_start=cur_mermaid)
        appended_streams.append((ap, ap_blocks))

    # Build Table of Contents entries & bookmark map across main + appended streams
    toc_entries: List[TocEntry] = []
    bookmark_map: Dict[Tuple[int, int], Tuple[int, str]] = {}
    bm_id = 1
    all_streams: List[Tuple[int, List[Block]]] = [(0, main_blocks)] + [
        (idx + 1, ap_blks) for idx, (_, ap_blks) in enumerate(appended_streams)
    ]
    for s_id, s_blocks in all_streams:
        for b_idx, blk in enumerate(s_blocks):
            if blk.kind == "heading" and blk.data["level"] <= 3:
                bm_name = f"sec_{bm_id:03d}"
                vis_title = strip_markdown_visible(blk.data["text"]).strip()
                # Drop trailing "(5 điểm)" / "(20 points)" from TOC lines, keeping full headings in body
                toc_title = TOC_SCORE_RE.sub("", vis_title).strip()
                toc_entries.append(TocEntry(level=blk.data["level"], title=toc_title, bookmark=bm_name))
                bookmark_map[(s_id, b_idx)] = (bm_id, bm_name)
                bm_id += 1

    cover_info = {
        "eyebrow": meta.get("eyebrow") or loc["eyebrow"],
        "title": doc_title,
        "subtitle": overrides.get("subtitle") or meta.get("subtitle") or loc["subtitle"],
        "team": overrides.get("team") or meta.get("team") or loc["val_team"],
        "track": overrides.get("track") or meta.get("track") or loc["val_track"],
        "topic": overrides.get("topic") or meta.get("topic") or loc["val_topic"],
        "date": overrides.get("date") or meta.get("date") or extracted_date or loc["val_date"],
    }

    doc = Document()
    doc.core_properties.title = strip_markdown_visible(doc_title)
    doc.core_properties.author = "Second Thought"
    doc.core_properties.subject = cover_info["topic"]
    doc.core_properties.comments = ""
    now_utc = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    doc.core_properties.created = now_utc
    doc.core_properties.modified = now_utc
    configure_styles(doc, font_name=font_name)
    setup_page_and_chrome(doc, strip_markdown_visible(doc_title), lang=resolved_lang, font_name=font_name)

    stats: Dict[str, Any] = {
        "lang": resolved_lang,
        "font": font_name,
        "tables": 0,
        "hyperlinks": 0,
        "toc_entries": len(toc_entries) if include_toc else 0,
        "images": 0,
        "mermaid_pngs": 0,
        "mermaid_files": [],
        "mermaid_fallbacks": 0,
        "pagebreaks": 0,
        "reference_items": 0,
        "appended_files": [str(p) for p in append_paths],
    }

    # Page 1: Cover block + Table of Contents
    stats["hyperlinks"] += render_cover_block(doc, cover_info, md_dir, lang=resolved_lang, font_name=font_name)
    est_pages_cursor = [85.0, 1]  # [current_y_mm, page_count]

    if include_toc:
        render_toc_block(doc, toc_entries, lang=resolved_lang, font_name=font_name)
        toc_height_mm = 16.0 + len(toc_entries) * 4.5
        if est_pages_cursor[0] + toc_height_mm > USABLE_HEIGHT_MM:
            est_pages_cursor[1] += 1
        stats["pagebreaks"] += 1
        est_pages_cursor[1] += 1
        est_pages_cursor[0] = 0.0

    # Render main proposal body (using page_break_before on first block rather than <w:br w:type="page"/>)
    render_blocks_stream(
        doc,
        main_blocks,
        md_dir=md_dir,
        lang=resolved_lang,
        font_name=font_name,
        diagrams_dir=diagrams_dir,
        bookmark_map=bookmark_map,
        stream_id=0,
        stats=stats,
        est_pages_cursor=est_pages_cursor,
        start_with_page_break=include_toc,
    )

    # Render any appended appendix files after a clean page break
    for idx_ap, (ap_path, ap_blocks) in enumerate(appended_streams):
        stats["pagebreaks"] += 1
        est_pages_cursor[1] += 1
        est_pages_cursor[0] = 0.0
        render_blocks_stream(
            doc,
            ap_blocks,
            md_dir=ap_path.parent,
            lang=resolved_lang,
            font_name=font_name,
            diagrams_dir=diagrams_dir,
            bookmark_map=bookmark_map,
            stream_id=idx_ap + 1,
            stats=stats,
            est_pages_cursor=est_pages_cursor,
            start_with_page_break=True,
        )

    stats["estimated_pages"] = int(est_pages_cursor[1])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    for part in [doc.part, doc.part.numbering_part] + [
        s.part for sec in doc.sections for s in (sec.header, sec.footer, sec.first_page_footer)
    ]:
        sort_schema_children(part.element)
    zoom = doc.settings.element.find(qn("w:zoom"))
    if zoom is not None and zoom.get(qn("w:percent")) is None:
        zoom.set(qn("w:percent"), "100")
    doc.save(str(out_path))
    return stats


# ---------------------------------------------------------------------------
# Post-save python-docx verification
# ---------------------------------------------------------------------------

def verify_docx(docx_path: Path, expected_font: str = DEFAULT_FONT_BODY) -> Dict[str, Any]:
    """Reopen the saved .docx via python-docx and verify structural constraints."""
    doc = Document(str(docx_path))
    body = doc.element.body

    # External hyperlinks (verified against package rels) vs internal anchor links
    ext_links = 0
    ext_urls_valid = 0
    int_links = 0
    rels = doc.part.rels
    for hl in body.iter(qn("w:hyperlink")):
        rid = hl.get(qn("r:id"))
        if rid:
            ext_links += 1
            rel = rels.get(rid)
            if rel is not None and rel.is_external and str(rel.target_ref).startswith(("http://", "https://")):
                ext_urls_valid += 1
        elif hl.get(qn("w:anchor")):
            int_links += 1

    bookmarks = sum(1 for _ in body.iter(qn("w:bookmarkStart")))

    # Inline images & dimensions in mm
    inline_images: List[Tuple[float, float]] = []
    for shape in doc.inline_shapes:
        inline_images.append((shape.width / 36000.0, shape.height / 36000.0))

    # Tables: verify width <= USABLE_WIDTH_TWIPS & repeated header rows
    max_tbl_twips = 0
    oversized_tables = 0
    tables_with_repeat_header = 0
    data_tables = 0
    for idx_t, tbl in enumerate(doc.tables):
        tblPr = tbl._tbl.tblPr
        tblW = tblPr.find(qn("w:tblW"))
        w_val = int(tblW.get(qn("w:w"))) if tblW is not None and tblW.get(qn("w:w")) else 0
        grid = tbl._tbl.find(qn("w:tblGrid"))
        grid_sum = sum(int(gc.get(qn("w:w")) or 0) for gc in grid.findall(qn("w:gridCol"))) if grid is not None else 0
        row_max = 0
        has_tbl_header = False
        for row in tbl.rows:
            trPr = row._tr.find(qn("w:trPr"))
            if trPr is not None and trPr.find(qn("w:tblHeader")) is not None:
                has_tbl_header = True
            r_sum = 0
            for tc in row._tr.findall(qn("w:tc")):
                tcPr = tc.find(qn("w:tcPr"))
                tcW = tcPr.find(qn("w:tcW")) if tcPr is not None else None
                if tcW is not None and tcW.get(qn("w:w")):
                    r_sum += int(tcW.get(qn("w:w")))
            row_max = max(row_max, r_sum)

        eff_w = max(w_val, grid_sum, row_max)
        max_tbl_twips = max(max_tbl_twips, eff_w)
        if eff_w > USABLE_WIDTH_TWIPS:
            oversized_tables += 1
        # Exclude the unified cover table (idx 0) from data table header check
        if idx_t >= 1:
            data_tables += 1
            if has_tbl_header:
                tables_with_repeat_header += 1

    # Font audit (body runs + styles)
    fonts_used = set()
    theme_leaks = 0
    for rFonts in doc.element.iter(qn("w:rFonts")):
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            v = rFonts.get(qn(attr))
            if v:
                fonts_used.add(v)
    for st_name in ("Normal", "Heading 1", "Heading 2", "Heading 3", "List Bullet", "List Number"):
        if st_name in doc.styles:
            rPr = doc.styles[st_name].element.find(qn("w:rPr"))
            if rPr is not None:
                rf = rPr.find(qn("w:rFonts"))
                if rf is not None:
                    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
                        if rf.get(qn(attr)):
                            theme_leaks += 1

    # Footer PAGE / NUMPAGES fields
    footer_instrs = [
        (el.text or "").strip()
        for el in doc.sections[0].footer._element.iter(qn("w:instrText"))
    ]
    has_page_fields = ("PAGE" in footer_instrs) and ("NUMPAGES" in footer_instrs)

    # Check no raw <w:br w:type="page"/> breaks exist (which render as empty box in Quick Look)
    raw_page_brs = sum(
        1 for br in body.iter(qn("w:br")) if br.get(qn("w:type")) == "page"
    )
    page_break_befores = sum(1 for _ in body.iter(qn("w:pageBreakBefore")))

    # References small-type check (paragraphs after References heading until next H1/H2)
    in_ref = False
    ref_sizes: List[float] = []
    for p in doc.paragraphs:
        st_name = p.style.name if p.style else ""
        if st_name in ("Heading 1", "Heading 2"):
            in_ref = bool(REFERENCE_HEADING_RE.match(p.text.strip()))
            continue
        if in_ref and p.text.strip():
            for r in p.runs:
                if r.text.strip() and r.font.size is not None:
                    ref_sizes.append(round(r.font.size.pt, 1))
                    break

    report = {
        "file_size_bytes": docx_path.stat().st_size,
        "paragraphs": len(doc.paragraphs),
        "total_tables": len(doc.tables),
        "data_tables": data_tables,
        "tables_with_repeat_header": tables_with_repeat_header,
        "max_table_twips": max_tbl_twips,
        "max_table_mm": round(max_tbl_twips / 1440.0 * 25.4, 2),
        "usable_width_twips": USABLE_WIDTH_TWIPS,
        "oversized_tables": oversized_tables,
        "external_hyperlinks": ext_links,
        "external_urls_valid": ext_urls_valid,
        "internal_toc_links": int_links,
        "bookmarks": bookmarks,
        "inline_images": [(round(w, 1), round(h, 1)) for w, h in inline_images],
        "fonts_used": sorted(fonts_used),
        "expected_font": expected_font,
        "theme_leaks": theme_leaks,
        "has_page_fields": has_page_fields,
        "raw_page_brs": raw_page_brs,
        "page_break_befores": page_break_befores,
        "ref_items_checked": len(ref_sizes),
        "ref_max_pt": max(ref_sizes) if ref_sizes else None,
    }
    return report


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Convert a Second Thought Markdown proposal to a styled A4 .docx document."
    )
    p.add_argument("input_md", type=Path, help="Input proposal Markdown file")
    p.add_argument("output_docx", type=Path, help="Output .docx path")
    p.add_argument("--lang", choices=("vi", "en"), default=None, help="Document language (default: auto-detect)")
    p.add_argument("--diagrams-dir", type=Path, default=None, help="Directory containing flow.{lang}.png and architecture.{lang}.png")
    p.add_argument("--append", type=Path, action="append", default=[], help="Append an appendix Markdown file after a page break")
    p.add_argument("--font", default=DEFAULT_FONT_BODY, help='Body font ("Arial" or "Times New Roman", default: Arial)')
    p.add_argument("--title", default=None, help="Override cover block title")
    p.add_argument("--subtitle", default=None, help="Override cover block subtitle")
    p.add_argument("--team", default=None, help="Override cover block team/product value")
    p.add_argument("--track", default=None, help="Override cover block track value")
    p.add_argument("--topic", default=None, help="Override cover block topic value")
    p.add_argument("--date", default=None, help="Override cover block date value")
    p.add_argument("--no-toc", action="store_true", help="Do not insert a Table of Contents")
    p.add_argument("--no-verify", action="store_true", help="Skip reopening and verifying the output with python-docx")
    return p


def main(argv: List[str]) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv[1:])

    if not args.input_md.is_file():
        sys.stderr.write(f"Error: input file not found: {args.input_md}\n")
        return 1
    for ap in args.append:
        if not ap.is_file():
            sys.stderr.write(f"Error: appendix file not found: {ap}\n")
            return 1

    overrides = {
        "title": args.title,
        "subtitle": args.subtitle,
        "team": args.team,
        "track": args.track,
        "topic": args.topic,
        "date": args.date,
    }
    stats = convert_markdown_to_docx(
        in_path=args.input_md,
        out_path=args.output_docx,
        lang=args.lang,
        diagrams_dir=args.diagrams_dir,
        append_paths=args.append,
        font_name=args.font,
        include_toc=not args.no_toc,
        overrides=overrides,
    )

    print(
        f"Built {args.output_docx} from {args.input_md} "
        f"[lang={stats['lang']}, font={stats['font']}, "
        f"tables={stats['tables']}, ext_links={stats['hyperlinks']}, "
        f"toc_entries={stats['toc_entries']}, mermaid_pngs={stats['mermaid_pngs']} ({','.join(stats['mermaid_files'])}), "
        f"mermaid_fallbacks={stats['mermaid_fallbacks']}, ref_items={stats['reference_items']}, "
        f"appended={len(stats['appended_files'])}, est_pages~{stats['estimated_pages']}]"
    )

    if not args.no_verify:
        rep = verify_docx(args.output_docx, expected_font=args.font)
        size_kb = rep["file_size_bytes"] / 1024.0
        print(
            "Verify (python-docx reopen — NOT real Word pagination): "
            f"size={size_kb:.1f} KB, paragraphs={rep['paragraphs']}, "
            f"data_tables={rep['data_tables']} (repeat_header={rep['tables_with_repeat_header']}), "
            f"max_table={rep['max_table_mm']} mm / {USABLE_WIDTH_MM:.1f} mm (oversized={rep['oversized_tables']}), "
            f"ext_links={rep['external_hyperlinks']} (valid_http={rep['external_urls_valid']}), toc_links={rep['internal_toc_links']}, "
            f"bookmarks={rep['bookmarks']}, images_mm={rep['inline_images']}, "
            f"page_fields={rep['has_page_fields']}, raw_page_brs={rep['raw_page_brs']}, "
            f"page_break_befores={rep['page_break_befores']}, ref_small_pt={rep['ref_max_pt']} ({rep['ref_items_checked']} items), "
            f"fonts={rep['fonts_used']}, theme_leaks={rep['theme_leaks']}"
        )
        if rep["oversized_tables"] > 0:
            sys.stderr.write("FAIL: one or more tables exceed A4 usable width!\n")
            return 1
        if rep["theme_leaks"] > 0:
            sys.stderr.write("FAIL: style theme font leaks detected!\n")
            return 1
        if not rep["has_page_fields"]:
            sys.stderr.write("FAIL: footer PAGE / NUMPAGES fields missing!\n")
            return 1
        if rep["raw_page_brs"] > 0:
            sys.stderr.write("FAIL: raw <w:br w:type='page'/> found (use pageBreakBefore)!\n")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
