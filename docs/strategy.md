# Strategy: how we go for first place

Written 2026-12-25. Scores marked "estimate" are our own judgement, not data.

## Decision

1. **Register for both tracks in one go.** The form allows it, and tracks cannot be changed later.
2. **Today and tomorrow: the Track 1 proposal.** It closes 26/12.
3. **From the moment the kit is available: the Track 2 harness.** It closes 30/12.
4. **If only one track is possible, choose Track 2.** Its ranking is fully measured (70 accuracy,
   20 stability, 10 tokens), so engineering effort turns directly into rank. Track 1 depends on
   judges, and round 2 leaves about four days to build an MVP.

First place cannot be promised. This plan aims to remove the avoidable ways of losing it.

## Track 1 idea: "Khoan Đã" (working name)

**When a bank flags a risky transfer, an AI voice agent talks to the customer inside the banking app,
works out whether a scammer is directing them, and brings in a human before the money leaves.**

Topic 01, BFSI: risk management and customer experience.

### Why this problem

- SIMO, the State Bank's fraud-warning system, sent 5.8 million warnings in its first year. Nearly
  1.9 million led to a paused or cancelled transaction, worth nearly 7,200 tỷ đồng
  ([source](https://www.sggp.org.vn/ngan-lua-dao-thoi-ai-them-la-chan-tang-canh-giac-post880459.html)).
  **Our reading: roughly two in three warnings did not stop the transfer.** Some of those transfers
  were legitimate; the split is not published, and we must say so.
- Online fraud cost over 6,000 tỷ đồng in the first 11 months of 2025, and impersonating the police
  was the most common form ([source](https://www.sggp.org.vn/nam-2025-thiet-hai-do-lua-dao-truc-tuyen-o-viet-nam-uoc-tinh-tren-6000-ty-dong-post832336.html)).
- A static warning is weak when the scammer has already coached the victim to ignore it.

### Why it can win

| Factor | Reason |
|---|---|
| Judges | MoMo's AI Lab head works on speech and reliability; one judge led AI at VPBank; two G-AsiaPacific judges serve banks |
| Track record | Conversation products took every 2025 podium place |
| Demo | A live call in which the "victim" repeats the scammer's script and the AI catches it |
| VNPT products | Six, each with a real job (below) |
| Timing | Circular 53/2026 on AI risk in banking took effect 15/11/2026 and requires human responsibility ([source](https://cafef.vn/ai-trong-ngan-hang-phai-tuan-thu-nhung-quy-dinh-gi-188261116174446259.chn)) |

### How it works

1. The bank's risk engine or a SIMO match flags a transfer. The bank holds it.
2. **SmartVoice** and **SmartBot** hold a short call inside the app. The questions probe for coaching:
   who asked for this, were you told to keep it secret, is someone on another line now?
3. **SmartReader** reads any "arrest warrant" or "contract" the customer was sent and checks it
   against known forgery patterns.
4. **vnSocial** surfaces new scam scripts. A person approves each one before the agent uses it.
5. **eKYC** face liveness confirms the account holder if the transfer goes ahead.
6. Fixed rules, not the language model, choose the next step: release, cooling-off period, or human
   specialist. The specialist sees a summary and the evidence.
7. **SmartUX** measures where customers abandon or misunderstand the flow.

The AI never moves money. Calls happen only inside the authenticated app, so the product does not
create a new phone channel for scammers to imitate.

### Weak points to face openly

- **It is not new worldwide.** Starling Bank (UK) launched an in-app agent that questions customers
  before risky payments ([source](https://thepaypers.com/fraud-and-fincrime/news/starling-bank-adds-ai-agent-to-detect-romance-and-investment-fraud)).
  Kakao Bank (Korea) reportedly uses an AI callbot for flagged transfers; the
  [article](https://mbiz.heraldcorp.com/article/10926876) blocked us, so verify it first. We found no
  Vietnamese bank doing this, from one search. Differentiate on Vietnamese scam scripts, detecting
  coaching, document checks and Circular 53 controls, and use both banks as proof of demand.
- **No real call data.** Use synthetic dialogues based on published scam warnings, and label them so.
- **Voice delay** may break the experience. Measure it on the first day of API access; text chat is
  the fallback.

### Measures for the proposal

Recall on scam scenarios, false-hold rate on genuine transfers, response delay per turn, call length,
and human-escalation rate, on a held-out set of synthetic Vietnamese dialogues covering the five most
common scam types and three regional accents. Set targets after the first baseline, not before.

### Alternatives considered

| Idea | Topic | Round 1 estimate | Why not first |
|---|---|---:|---|
| **Khoan Đã** | 01 | **85** | |
| Branch coordinator: camera metadata spots queues, sends a robot, robot serves by voice | 05 | 79 | Best strategic fit: VNPT AI signed an MoU with GRGBanking covering Robot AI and Kiosk AI ([source](https://daibieunhandan.vn/vnpt-ai-va-grgbanking-hop-tac-cung-cap-phygital-banking-tai-viet-nam-10418435.html)). But the simulator and metadata are unseen, and there are four days to integrate them |
| Voice-first dossier check at the commune one-stop desk | 04 | 75 | Clear buyer, but a common idea and hard to prove 30% difference |
| Tender copilot | 06 | 70 | Extra prize, but crowded and existing products are close |

Switch to the branch coordinator if the team has robotics experience.

## Track 2 plan

Start from the official kit, not from guesses. Design principles that follow from the rules:

1. **Write a valid output early, then improve it.** At 10 minutes the grader scores what exists.
2. **Check the end state with code before finishing.** The grader ignores what the agent says.
3. **Prefer stable behaviour to clever behaviour.** Stability is worth twice as much as tokens.
4. **Build general skills per kind of environment** (files, spreadsheets, PDFs and images, web, GUI),
   never per task. Per-task solutions mean disqualification, and the private set has new task types.
5. **Choose models by measurement.** Test all three on the same tasks before routing.
6. **Log every run**: score, time, tokens, failure cause. Change one thing at a time.

## Schedule

| Date | Track 1 | Track 2 |
|---|---|---|
| 25/12 | Register both tracks. Confirm the idea. Draft the Vietnamese proposal | Get the kit and key. Run the samples end to end |
| 26/12 | English version, slides, review against the rubric, **submit early** | Baseline harness, first full batch |
| 27–28/12 | Risk spikes: voice delay, SmartBot behaviour | Fix failures by category; repeat runs for stability |
| 29/12 | Top 20 announced; start the MVP | Freeze features; token reduction |
| 30/12 | MVP core flow | **Final package and report** |
| 31/12–01/01 | Full flow, evaluation, security | Docker hand-over and private test |
| 02/01 | **Submit MVP, documents, demo** | |
| 05–06/01 | Rehearse pitch and Q&A if in the top 5 | Prepare talk if in the top 3 |

## Needed from the team

- Registration, which needs personal ID details, and the portal login.
- Team members and their skills. The list is locked after confirmation.
- The Track 2 kit and API key, kept outside git.
- Two or three short interviews with bank staff or people who met a scam. Problem validation is
  worth 10 points and cannot be invented.
