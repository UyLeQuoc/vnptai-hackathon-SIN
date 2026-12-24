# Strategy: how we go for first place

Written 2026-12-25, revised the same day after a sceptical-judge review by a worker agent.

## Decision

1. **Register for both tracks in one go.** The form allows it, and tracks cannot be changed later.
2. **Track 1 comes first** (decided 25/12). It closes 26/12 with no stated hour, so have the package
   ready on the evening of 25/12.
3. **Track 2 waits until Track 1 is submitted.** It closes 30/12 and needs the kit from the portal. The
   plan is below, so nothing is lost by waiting a day.

First place cannot be promised. This plan aims to remove the avoidable ways of losing it.

## Track 1 idea: Second Thought ("Khoan đã!")

The product and the one-person team share the name. Facts and wording: `proposal/brief.md`. How it
works, decisions and edge cases: `docs/design.md`.

**From 01/03/2027 banks must be able to hold large first-time transfers for at least 24 hours.
Second Thought uses that wait: an AI agent inside the banking app talks to the customer, looks for signs
that a scammer is directing them, and hands a clear case to a human specialist.**

Topic 01, BFSI: risk management and customer experience.

### Why this problem, and why now

- **The wait is becoming mandatory.** State Bank document 6190/NHNN-TT (20/07/2026) requires banks to
  offer transfer limits and waiting periods, in place before 01/03/2027. Without a customer choice
  the default is 400 million đồng and at least 24 hours, for payees who have not received that much
  from the customer in the past year. Customers may change the limit or opt out
  ([State Bank interview](https://sbv.gov.vn/en/w/-kh%C3%A1ch-h%C3%A0ng-ch%E1%BB%A7-%C4%91%E1%BB%99ng-l%E1%BB%B1a-ch%E1%BB%8Dn-h%E1%BA%A1n-m%E1%BB%A9c-giao-d%E1%BB%8Bch-v%C3%A0-th%E1%BB%9Di-gian-ch%E1%BB%9D-ph%C3%B9-h%E1%BB%A3p-)).
  The State Bank says the wait should break the scammer's psychological hold. **Waiting alone does
  not do that if the scammer stays on the phone.** That gap is our product.
- **Warnings alone leave most transfers untouched.** SIMO, the State Bank's fraud-warning system, sent
  5.8 million warnings in a year; nearly 1.9 million led to a paused or cancelled transaction, worth
  nearly 7,200 tỷ đồng ([source](https://www.sggp.org.vn/ngan-lua-dao-thoi-ai-them-la-chan-tang-canh-giac-post880459.html)).
  Do not claim the remainder were scams: many were probably legitimate, and no split is published.
- **The damage is large.** Over 6,000 tỷ đồng in the first 11 months of 2025, with police
  impersonation the most common form ([source](https://www.sggp.org.vn/nam-2025-thiet-hai-do-lua-dao-truc-tuyen-o-viet-nam-uoc-tinh-tren-6000-ty-dong-post832336.html)).
- **AI rules for banks are in force.** Circular 53/2026 (from 15/11/2026) keeps responsibility with
  people, and a human must review any disputed automated decision
  ([source](https://cafef.vn/ai-trong-ngan-hang-phai-tuan-thu-nhung-quy-dinh-gi-188261116174446259.chn)).

### How it works

1. **Trigger, kept narrow:** a transfer in the waiting period, a payee with a fraud flag, or an attempt
   to go around the wait: splitting the amount, raising the limit, switching it off. Not every SIMO
   warning.
2. **Conversation by voice or tap.** Questions cross-check facts instead of asking "are you being
   scammed?", because coached victims say no. Example: the stated purpose against payee type, amount,
   urgency and any document received.
3. **Document red flags.** OCR text from a "warrant" or "contract" goes through fixed rules, such as an
   authority's name together with a demand to transfer money. This is not image forensics.
4. **Fixed rules choose the step, never the language model:** continue the normal wait, extend it with
   the customer's agreement, or hand over to a specialist. A hard red flag cannot be talked away.
5. **The specialist gets one page:** summary, contradictions, evidence. A trusted contact chosen in
   advance can be alerted, with consent.

**The AI never says a transfer is safe and never moves money.** Otherwise the bank would hold a
transcript in which its own AI cleared a scam. It runs only inside the signed-in app, so it does not
create a phone channel for scammers to imitate.

### VNPT products, limited to what they are documented to do

| Product | Role | In MVP |
|---|---|---|
| SmartVoice | Speech both ways; conversation summary for the specialist | Yes |
| SmartBot | Dialogue and answers from approved scam-pattern documents | Yes |
| SmartReader | OCR of documents the customer received | Yes |
| GenAI Robot (simulator) | At the branch: greets the customer, continues the same case, leads them to a specialist. Scam victims do come to the counter ([example](https://vnba.org.vn/vi/lpbank-lien-tiep-ngan-chan-cac-vu-lua-dao-chiem-doat-tai-san-19719.htm)) | Half-day trial, dropped if it does not work |
| SmartUX | SDK that adapts the interface, such as larger text for older users | If time allows |
| vnSocial | Trending topics for an analyst, who approves new scam patterns | Later |
| eKYC | Not in the core: the real account holder makes these transfers, so liveness does not stop them | No |

### Difference from what exists

| | Bank or SIMO warning | Plain 24-hour wait | Starling Bank (UK) | FALKIN (UK) | Second Thought |
|---|---|---|---|---|---|
| Talks with the customer | No | No | Yes, voice or text | Not stated | Yes, voice or tap |
| **Who starts it** | Bank | Bank | **Customer describes a payment** | Bank embeds it | **Bank, on a held transfer** |
| Uses the Vietnamese waiting period | No | Yes | No | No | Yes |
| Cross-checks answers for coached victims | No | No | Not stated | Not stated | Yes |
| Reads images or documents | No | No | Yes: listings, messages | Messages, listings, payment requests | Yes: fake official papers |
| Evidence page for a specialist | No | No | Not stated; suggests calling support | Not stated | Yes |
| Same case continues at the branch | No | No | Not stated | Not stated | Yes, extension |
| AI hosted in Vietnam | n/a | n/a | No: Google Gemini | Not stated | Yes, VNPT AI |

**Chống Lừa Đảo** (chongluadao.vn, brief S26) is the closest Vietnamese service, and it complements ours.
It checks the other side: is this link, number or account already reported? Second Thought checks the
customer's side: is someone coaching them right now? A new account may not be on any list yet. Its terms
allow personal, non-commercial use only, so its blocklist can become an input only under a written
agreement. Do not scrape it, and do not present it as a partner.

**Truecaller direction (asked and decided on 25/12):** not the core. Caller-ID apps check the number; we
check the conversation. Call signals enter as optional inputs for a bank pilot, through VNPT as a mobile
operator. See "Call signals" in `docs/design.md`.

Sources: Starling's [agent](https://securitybrief.co.uk/story/starling-launches-ai-scam-checker-for-five-million)
and [image checks](https://techround.co.uk/news/starling-bank-ai-scams-spot-how);
[FALKIN](https://tech.eu/2025/11/11/falkin-raises-2m-to-protect-bank-customers-from-ai-powered-scams/).
"Not stated" means the articles do not say.

**The core difference: a victim coached to lie does not ask an assistant for help.** Second Thought starts from
the held transfer. Say plainly that conversational scam checks are proven abroad. Kakao Bank (Korea)
reportedly uses an AI callbot for flagged transfers, but
[the article](https://mbiz.heraldcorp.com/article/10926876) blocked us; verify before citing. Two
searches found no Vietnamese bank doing this. That is weak evidence, so ask bank contacts.

### Business model, first draft

- **Buyer:** the bank's fraud or digital-banking head. **Channel:** VNPT AI's existing bank customers,
  as an add-on to its voice and chatbot products.
- **Price logic:** a platform fee plus a fee per conversation. Numbers are assumptions until a bank pilot.
- **Pilot:** shadow mode first. The agent advises, staff decide, no write access to core banking.
- **Why buy now:** the 01/03/2027 deadline creates a waiting screen that every bank must design.

### Compliance and security

Law 91/2025/QH15 and Decree 356/2025 on personal data; Circular 53/2026 on AI in banking. Explicit
consent to voice processing, personal data removed before model calls, hosting in Vietnam, short
retention, full audit log. Text from documents and speech is untrusted input: the model only extracts
signals, so instructions hidden in a fake warrant cannot change a decision.

### Where the idea stands

The reviewer scored the evidence in this repository at **38 of 100** against a 70-point cut-off. That
measured the earlier version of this page, not a finished proposal. It replaces my earlier estimate of
85, which had no support. This revision closes some gaps; these stay open, largest first:

| Gap | Points at stake | Owner |
|---|---:|---|
| Problem evidence. No interviews (decided 25/12): use published cases, official data and research, and say so | 10 | Claude |
| AI method in detail: dialogue design, limits, outside-AI comparison | 15 | Claude |
| Market size (TAM-SAM-SOM) from sourced figures | 5 | Claude |
| Impact estimate with stated assumptions | 5 | Claude |
| Architecture diagram, data flow, delay budget | 5 | Claude |
| MVP scope: what is live, what is simulated | 5 | Claude |
| Test plan: sample sizes, labels, coached-victim cases, non-AI baseline | 5 | Claude |

Quality measures: recall on scam scenarios including victims coached to lie, false alarms on genuine
transfers, delay per turn, conversation length, hand-over rate. Data is synthetic and labelled so,
built from published scam warnings. Set targets after the first baseline.

### Alternatives considered

| Idea | Topic | Verdict |
|---|---|---|
| **Second Thought** | 01 | First choice: demonstrable with standard APIs, clear deadline-driven buyer |
| Branch coordinator: camera metadata spots queues, a robot serves by voice | 05 | **Stronger on originality** and on VNPT fit, given its [GRGBanking agreement](https://daibieunhandan.vn/vnpt-ai-va-grgbanking-hop-tac-cung-cap-phygital-banking-tai-viet-nam-10418435.html) on robots and kiosks. Second because the simulator is unseen and time is short. Choose it if the team knows robotics |
| Tender copilot | 06 | Paying customers and a separate prize, but crowded |
| Voice-first dossier check at the commune one-stop desk | 04 | Useful, but common and slow to sell |

## Track 1 submission package

| File | Why |
|---|---|
| Proposal, Vietnamese and English (docx) | Required content |
| Slides, Vietnamese and English (pptx) | Required content |
| Market and impact model (xlsx) | Judges can change an assumption and see the result |
| Demo video of 2 to 3 minutes (link) | Optional, but shows the rules really running |

## Track 2 plan

Start from the official kit, not from guesses.

1. **Write a valid output early, then improve it**, for files. At 10 minutes the grader scores what
   exists. For web apps with irreversible actions, check first and act once.
2. **Check the end state with code before finishing.** Never touch the grader.
3. **Prefer stable behaviour to clever behaviour.** Stability is worth twice as much as tokens.
4. **Build general skills per kind of environment** (files, spreadsheets, PDFs and images, web, GUI),
   never per task. Handle Vietnamese text, file names and scans as the normal case.
5. **Choose models by measurement**, then keep the routing simple. Ask the organisers whether local
   OCR libraries count as "other models" before using any.
6. **Cap tool output and prune context by tokens** from the start.
7. **Measure inside the real container**, three runs per task, with the network limits on.
8. **Log every run**: score, time, tokens, failure cause. Change one thing at a time.
9. **Submit the final package early.** Ties go to the earlier one, and only 3 submissions exist.

**Competition check, 25/12:** 294 teams, 14 already at 100.0 on the public tasks. A perfect public score is
the entry ticket, not an advantage. The private test is decided by stability and tokens, so measure
those from the first run.

## Schedule

No closing hours are published, so each deadline is treated as the start of that day.

| Date | Track 1 | Track 2 |
|---|---|---|
| 25/12 | Register both tracks. Draft, translate, review. **Ready by evening** | Waits for Track 1 |
| 26/12 | Submit at the latest, first thing | Then: get the kit and key, run the samples, build a baseline |
| 27–28/12 | Demo screens and synthetic test set; no VNPT API until round 2 unless confirmed | Fix failures by category; repeat runs for stability |
| 29/12 | Top 20 announced. Get APIs, measure voice delay the same day | **Final package and 5-page report ready** |
| 30/12 | MVP core flow | Buffer; round 1 documents are due within 24 hours of closing |
| 31/12–01/01 | Full flow, evaluation, security. **Submit by the evening of 01/01** | Docker hand-over and private test |
| 02/01 | Buffer only | |
| 05–06/01 | Rehearse pitch and Q&A if in the top 5 | Prepare talk if in the top 3; confirm the final's date |

### Design limit for round 2

The core must run on VNPT AI products alone. Outside AI needs the organisers' permission in round 2, so
every outside component in the proposal is optional and has a VNPT or rule-based substitute.

## Needed from the owner

This is a one-person entry, so the round 2 scope is built in layers that each work without the next
(`docs/design.md`).

- Registration, which needs personal ID details, and the portal login.
- The Track 2 kit and API key, kept outside git.
