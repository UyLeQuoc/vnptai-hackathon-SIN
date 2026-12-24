# Second Thought — Proposal, Diagram & Slide Build Tools

Tools for rendering hand-crafted HTML/SVG architecture and flow diagrams at 2x, turning Markdown proposals into styled A4 `.docx` documents, building 16:9 `.pptx` decks from JSON, and rendering `.pptx` slides into PNG previews for visual inspection.

Generated outputs belong in `proposal/dist/` (kept out of git via `.gitignore`). Keep the Python virtual environment **outside** the repository (for example under `$TMPDIR`).

## Setup (outside the repository)

```sh
VENV="${TMPDIR:-/tmp}/second-thought-venv"
python3 -m venv "$VENV"
"$VENV/bin/pip" install \
  python-docx==1.2.0 \
  python-pptx==1.0.2 \
  lxml==6.2.1 \
  pillow==13.0.0 \
  typing_extensions==4.16.0 \
  XlsxWriter==3.3.7
```

> Note: On macOS where `/usr/bin/python3` is older or `/opt/homebrew/bin/python3` points to a very new release without wheels, use `python3.12 -m venv "$VENV"`.

## Usage

### 1. Hand-crafted Diagrams → 2x PNG (`proposal/diagrams/`)

The two proposal diagrams (business & decision flow; four-layer independent architecture & Vietnam data flow) are authored as self-contained HTML/SVG files using only local system `Arial` (no web fonts or network downloads) in the slide palette (`#0B2236` navy, `#0F4F6E` teal, `#E6A517` amber), explicitly marking what runs today (Layer 0) against planned Round 2 VNPT AI APIs and optional extensions:

- `proposal/diagrams/flow.vi.html` → `proposal/diagrams/flow.vi.png` (`1760×1380` px at 2x, printed 16 cm wide; smallest text `9.3 pt`)
- `proposal/diagrams/flow.en.html` → `proposal/diagrams/flow.en.png` (`1760×1380` px at 2x, printed 16 cm wide; smallest text `9.3 pt`)
- `proposal/diagrams/architecture.vi.html` → `proposal/diagrams/architecture.vi.png` (`1760×1220` px at 2x, printed 16 cm wide; smallest text `9.3 pt`)
- `proposal/diagrams/architecture.en.html` → `proposal/diagrams/architecture.en.png` (`1760×1220` px at 2x, printed 16 cm wide; smallest text `9.3 pt`)

Re-render all four PNGs and run the Chrome `getBoundingClientRect()` containment, overlap, font-size, and terminology verifier:

```sh
python3 proposal/diagrams/render.py
```

Set `CHROME_BIN=/path/to/chrome` if Chrome is installed in a non-standard location.

### 2. Markdown → A4 Word (`.docx`)

Build the Vietnamese proposal:

```sh
"$VENV/bin/python" proposal/build/make_docx.py \
  proposal/vi/proposal.md \
  proposal/dist/SecondThought_DeXuat_VI.docx
```

Build with the technical appendix appended after a page break (and included in the Table of Contents):

```sh
"$VENV/bin/python" proposal/build/make_docx.py \
  proposal/vi/proposal.md \
  proposal/dist/SecondThought_DeXuat_VI_Full.docx \
  --append proposal/vi/appendix.md
```

Build an English version (uses `flow.en.png` / `architecture.en.png` and English cover/TOC/captions):

```sh
"$VENV/bin/python" proposal/build/make_docx.py \
  proposal/en/proposal.md \
  proposal/dist/SecondThought_Proposal_EN.docx \
  --lang en
```

CLI options:

- `--lang {vi,en}`: Override automatic language detection (path/frontmatter/diacritics).
- `--diagrams-dir DIR`: Explicit folder for `flow.{lang}.png` and `architecture.{lang}.png` (auto-discovers `proposal/diagrams/`).
- `--append FILE`: Append one or more appendix Markdown files after a page break, including their headings in the TOC.
- `--font NAME`: Body font (`"Arial"` default, or `"Times New Roman"`). Theme font overrides (`asciiTheme`, `hAnsiTheme`, etc.) are stripped so Word does not revert to Calibri/Cambria.
- `--title`, `--subtitle`, `--team`, `--track`, `--topic`, `--date`: Override cover block metadata (also readable from optional YAML frontmatter).
- `--no-toc`: Omit the Table of Contents.
- `--no-verify`: Skip the automatic post-save `python-docx` verification pass.

Layout and formatting features:

- **A4 geometry**: 210 × 297 mm, 22 mm margins (166 mm / 9,411 twips usable width), running header on pages 2+, and `PAGE / NUMPAGES` footer.
- **Executive cover block**: Unified full-width table (`166 mm`) combining the navy (`#0B2236`) title banner with amber (`#E6A517`) accent rule and structured metadata rows showing product/team (**Second Thought**), track, topic, and date.
- **Table of Contents**: Clean clickable internal bookmark links (`w:hyperlink w:anchor="sec_..."`) to every H1–H3 heading, omitting rubric point suffixes like `(5 điểm)` in the TOC while preserving them in headings, and omitting fake page numbers (and never showing reader notes about updating fields).
- **Page breaks**: Uses paragraph `<w:pageBreakBefore/>` instead of `<w:br w:type="page"/>` so macOS Quick Look never draws a stray empty box character.
- **Language-aware Mermaid replacement**: Replaces the 1st and 2nd ```` ```mermaid ```` blocks with `flow.{lang}.png` and `architecture.{lang}.png` at 16 cm printed width, paired with localized captions (or `%% title: ...` inside the block). Falls back to `diagram-N.png` or a styled code box if absent.
- **Tables**: Strictly fitted to A4 usable width (`w:tblLayout="fixed"`, `sum(gridCol) <= 9411 twips`), repeated header rows (`<w:tblHeader/>`), row split protection (`<w:cantSplit/>`), compact column sizing for dense 6–8 column tables, and clickable links inside cells.
- **Small-type source list**: Headings matching References / *Tài liệu tham khảo* automatically switch list items and entries to compact `8.2 pt` hanging-indent typography, resetting to normal body size if an appendix follows.
- **Clickable links**: Markdown links `[label](url)`, `<https://...>`, and bare URLs become external `RT.HYPERLINK` relationships.

#### Verification without Microsoft Word or LibreOffice

`make_docx.py` automatically reopens the saved `.docx` with `python-docx` and checks:

- All data tables have `<w:tblHeader/>` and total width `<= 166.0 mm` (`oversized=0`).
- All external hyperlinks resolve to valid `http(s)://` package relationships.
- Embedded diagram dimensions (`160.0 mm` wide) and zero missing Mermaid fallbacks.
- `PAGE`/`NUMPAGES` footer fields, zero raw `<w:br w:type="page"/>` breaks (`pageBreakBefore` used), TOC links and bookmarks, small-type reference font size, and zero style theme-font leaks.

For visual checks on macOS without Word or LibreOffice, use **both** Quick Look (`qlmanage`) and `textutil`:

```sh
CHK="${TMPDIR:-/tmp}/st-docx-check"
mkdir -p "$CHK"
# 1. macOS Quick Look (renders shading, borders, images, links via Apple's Office importer)
qlmanage -t -s 1400 -o "$CHK" proposal/dist/SecondThought_DeXuat_VI.docx
qlmanage -p -o "$CHK" proposal/dist/SecondThought_DeXuat_VI.docx

# 2. textutil HTML + headless Chrome
textutil -convert html -output "$CHK/proposal.html" proposal/dist/SecondThought_DeXuat_VI.docx
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --headless=new --disable-gpu --window-size=900,1400 \
  --screenshot="$CHK/preview.png" "file://$CHK/proposal.html"
```

> **Important limitation — not a real Word check:** Neither `qlmanage` nor `textutil` uses Microsoft Word's layout engine. Quick Look renders shading, embedded PNGs, and clickable links accurately enough to spot layout bugs, while `textutil` strips `<w:shd>` shading, `<w:drawing>` images, `<a href>` targets, headers/footers, and pagination. Open the `.docx` once in Microsoft Word before final submission to verify true pagination and page breaks.

### 3. JSON → 16:9 PowerPoint (`.pptx`)

```sh
"$VENV/bin/python" proposal/build/make_pptx.py proposal/slides/deck.vi.json proposal/dist/deck.vi.pptx
"$VENV/bin/python" proposal/build/make_pptx.py proposal/slides/deck.en.json proposal/dist/deck.en.pptx
```

All text, labels, tables, and speaker notes live in the JSON files (`deck.vi.json` and `deck.en.json`), using the same `make_pptx.py` builder.

Built-in checks run automatically after saving:

- Reopens the generated `.pptx` with `python-pptx`.
- Verifies speaker notes exist on every slide.
- Verifies all body/title/table text runs are at least `18pt`, and bottom source lines / the full source slide are at least `10pt`.
- Estimates line-wrapped height of every text box and table cell using Pillow TrueType metrics (`Arial`) and exits non-zero if any box is estimated to overflow.
- Prints per-slide body word counts.

### 4. Visual check: `.pptx` → PNGs

```sh
"$VENV/bin/python" proposal/build/render_pptx.py proposal/dist/deck.vi.pptx proposal/dist/slides-vi/ --contact-sheet
"$VENV/bin/python" proposal/build/render_pptx.py proposal/dist/deck.en.pptx proposal/dist/slides-en/ --contact-sheet
```

Draws every slide (`slide-01.png` .. `slide-NN.png`, plus optional `contact-sheet.png`) directly from the reopened `.pptx` with Pillow for eye checks on hosts without PowerPoint or LibreOffice.

## Pinned dependencies and licences

| Package | Version | Licence | Role |
|---|---:|---|---|
| `python-docx` | `1.2.0` | MIT | Generate and inspect `.docx` files |
| `python-pptx` | `1.0.2` | MIT | Generate and inspect `.pptx` files |
| `lxml` | `6.2.1` | BSD-3-Clause | XML engine (dependency of `python-docx` and `python-pptx`) |
| `pillow` | `13.0.0` | MIT-CMU | Image sizing, TrueType overflow checks, and `.pptx` PNG rendering |
| `typing_extensions` | `4.16.0` | PSF-2.0 | Typing backports (dependency of `python-docx` and `python-pptx`) |
| `XlsxWriter` | `3.3.7` | BSD-2-Clause | Building the market model and dependency of `python-pptx` |
