# Credits and licences

Everything used to make Second Thought that we did not write ourselves. Keep this file up to date.

## Facts

Every outside fact in the proposal and slides carries a source number (S1, S2, ...). The numbers, links
and exact claims are in [`proposal/brief.md`](proposal/brief.md). Our own assumptions are marked
"giả định" (assumption).

## Software

| Name | Version | Licence | Used for |
|---|---|---|---|
| python-docx | 1.2.0 | MIT | Building the proposal |
| python-pptx | 1.0.2 | MIT | Building the slides |
| lxml | 6.2.1 | BSD-3-Clause | Used by both builders |
| Pillow | 13.0.0 | MIT-CMU | Images and slide previews |
| XlsxWriter | 3.3.7 | BSD-2-Clause | Building the market model |
| three.js | 0.188.0 | MIT | The 3D phone in the pitch film and the 3D pictures on the slides |
| VieNeu-TTS v3 Turbo (`vieneu`) | 3.9.1 | Apache-2.0, copyright 2025-2026 Pham Nguyen Ngoc Bao | The AI voices in the film |
| Inter | 4 | SIL OFL 1.1 | Letters in the prototype and the film |
| fontTools | 4.69.1 | MIT | Turning letters into outlines for the 3D pictures |
| NumPy, SciPy | 2.5.5, 1.18.1 | BSD-3-Clause | Music, sound effects and mixing |
| soundfile | 0.14.0 | BSD-3-Clause | Reading and writing sound |
| whisper.cpp and the Whisper small model | 1.9.5 | MIT | Checking that each spoken line is clear |
| FFmpeg | 9.0.2 | GPL-3.0 build | Encoding the film; not distributed |

whisper.cpp only checks the voices and leaves nothing in the film.

The rule engine (`engine/`) and the prototype (`prototype/`) use no third-party library.

## Pictures, icons, music

Drawn or written for this project: icons and logo (`proposal/icons/`), slide drawings (`proposal/art/art.py`),
diagrams (`proposal/diagrams/`), the pitch film with its music and sound effects (`video/pitch/`),
and the 3D pictures on the slides (`video/film3d/`).
No icon, stock picture, sample or music library is used. The voices in the film are AI voices, and the film says so.

## Data

- All customers, conversations and test cases are synthetic and written with AI. No real personal data.
- Published fraud cases are cited from news reports, without full names.
- No data from Chống Lừa Đảo or any other blocklist is used.

## AI tools used in development

- Claude (Anthropic), through Claude Code: planning, research, rules, proposal text, slides, drawings,
  diagrams, icons and logo, the prototype's interface, the film and its music, review.
- Gemini (Google), through Antigravity: early drafts, the first prototype, test cases and the first file builders.

## VNPT AI

SmartBot, SmartVoice, SmartReader and GenAI Robot are products of VNPT AI. Round 1 describes how they
would be used. The prototype does not call them yet.

## Not used, and why

- macOS system voices: the macOS licence allows personal, non-commercial use only.
- Other teams' code or ideas.
- Scam-Shield (GitHub, MIT) is compared with ours in the proposal [S32]; none of its code is used.
