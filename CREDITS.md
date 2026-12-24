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
| FFmpeg | 9.0.2 | GPL-3.0 build | Encoding the demo video; not distributed |

The rule engine (`engine/`) and the prototype (`prototype/`) use no third-party library.

## Icons, logo and diagrams

Drawn for this project (`proposal/icons/make_icons.py`, `proposal/diagrams/`). No icon library is used.

## Data

- All customers, conversations and test cases are synthetic and written with AI. No real personal data.
- Published fraud cases are cited from news reports, without full names.
- No data from Chống Lừa Đảo or any other blocklist is used.

## AI tools used in development

- Claude (Anthropic), through Claude Code: planning, research, rules, proposal text, slides, diagrams,
  icons and logo, review.
- Gemini (Google), through Antigravity: early drafts, prototype code, test cases, file and video builders.

## VNPT AI

SmartBot, SmartVoice, SmartReader and GenAI Robot are products of VNPT AI. Round 1 describes how they
would be used. The prototype does not call them yet.

## Not used, and why

- macOS system voices: the macOS licence allows personal, non-commercial use only.
- Other teams' code or ideas.
- Scam-Shield (GitHub, MIT) is compared with ours in the proposal [S32]; none of its code is used.
