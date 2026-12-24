# Second Thought — Proposal & Slide Build Tools

Tools for turning Markdown proposals into A4 `.docx` documents and structured JSON decks into 16:9 `.pptx` presentations.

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

### 1. Markdown → A4 Word (`.docx`)

```sh
"$VENV/bin/python" proposal/build/make_docx.py proposal/brief.md proposal/dist/brief.docx
```

Features supported by `make_docx.py`:

- **A4 layout** (210 × 297 mm, 22 mm margins, usable width 166 mm) with running header (pages 2+) and `PAGE / NUMPAGES` footer.
- **Title block** from optional YAML frontmatter (`title`, `subtitle`, `eyebrow`, `meta`) or the leading `# Heading 1`.
- **Vietnamese font**: `Arial` set explicitly across `ascii`, `hAnsi`, `cs`, and `eastAsia` font slots (plus `Courier New` for code).
- **Formatting**: headings (`#`–`######`), paragraphs, `**bold**`, `*italic*`, `` `code` ``, external clickable hyperlinks `[label](url)` and `<https://...>`, blockquotes, horizontal rules, bullet lists, numbered lists (restarting at 1 per list, with wrapped continuation lines and nesting).
- **Tables**: fitted strictly to A4 usable width (`fixed` layout + proportional column widths), `<w:tblHeader/>` repeated header rows, `<w:cantSplit/>` on rows, inline links and formatting inside cells.
- **Images**: `![alt](path)` resolved relative to the Markdown file and proportionally scaled to fit A4.
- **Mermaid diagrams**: each ```` ```mermaid ```` block is numbered in order (`1, 2, ...`) and replaced by `diagram-1.png`, `diagram-2.png`, ... if present next to the Markdown file (or in a `diagrams/` subfolder next to it). If missing, the Mermaid source is rendered in a styled code box.
- **Page breaks**: `<!-- pagebreak -->`, `\pagebreak`, `\newpage`, `<div style="page-break-after: always;"></div>`, or form-feed `\f`.

### 2. JSON → 16:9 PowerPoint (`.pptx`)

```sh
"$VENV/bin/python" proposal/build/make_pptx.py proposal/slides/deck.vi.json proposal/dist/deck.vi.pptx
```

To build an English deck, copy `proposal/slides/deck.vi.json` to `proposal/slides/deck.en.json`, translate the strings and notes, and run `make_pptx.py` on `deck.en.json` — no code changes required.

Built-in checks run automatically after saving:

- Reopens the generated `.pptx` with `python-pptx`.
- Verifies speaker notes exist on every slide.
- Verifies all text runs are at least `18pt`.
- Estimates line-wrapped height of every text box and table cell using Pillow TrueType metrics (`Arial`) and exits non-zero if any box is estimated to overflow.
- Prints per-slide body word counts.

## Pinned dependencies and licences

| Package | Version | Licence | Role |
|---|---:|---|---|
| `python-docx` | `1.2.0` | MIT | Generate and inspect `.docx` files |
| `python-pptx` | `1.0.2` | MIT | Generate and inspect `.pptx` files |
| `lxml` | `6.2.1` | BSD-3-Clause | XML engine (dependency of `python-docx` and `python-pptx`) |
| `pillow` | `13.0.0` | MIT-CMU | Image sizing and TrueType overflow measurement (dependency of `python-pptx`) |
| `typing_extensions` | `4.16.0` | PSF-2.0 | Typing backports (dependency of `python-docx` and `python-pptx`) |
| `XlsxWriter` | `3.3.7` | BSD-2-Clause | Dependency of `python-pptx` |
