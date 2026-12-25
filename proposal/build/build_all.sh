#!/bin/bash
# Build every deliverable except the video. Run from the repository root.
#   PYTHON=/path/to/venv/bin/python proposal/build/build_all.sh
set -e
PY="${PYTHON:-${TMPDIR:-/tmp/}second-thought-venv/bin/python}"
OUT=proposal/dist; mkdir -p "$OUT"
"$PY" proposal/icons/make_icons.py --png "$OUT/icons" >/dev/null
"$PY" proposal/art/art.py "$OUT/art"
"$PY" proposal/diagrams/render.py >/dev/null
node proposal/build/shots.mjs >/dev/null
"$PY" proposal/build/screens.py
"$PY" proposal/build/make_docx.py proposal/vi/proposal.md "$OUT/SecondThought_DeXuat_VI.docx" --lang vi &
"$PY" proposal/build/make_docx.py proposal/en/proposal.md "$OUT/SecondThought_Proposal_EN.docx" --lang en &
"$PY" proposal/build/make_docx.py proposal/vi/appendix.md "$OUT/SecondThought_PhuLuc_VI.docx" --lang vi &
"$PY" proposal/build/make_docx.py proposal/en/appendix.md "$OUT/SecondThought_Appendix_EN.docx" --lang en &
"$PY" proposal/build/make_deck.py vi "$OUT/SecondThought_Slides_VI" &
"$PY" proposal/build/make_deck.py en "$OUT/SecondThought_Slides_EN" &
wait
"$PY" proposal/build/repack.py "$OUT"/SecondThought_*.docx "$OUT"/SecondThought_*.pptx
ls -la "$OUT" | awk '{print $5, $9}'
