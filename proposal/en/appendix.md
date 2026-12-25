# TECHNICAL APPENDIX — SECOND THOUGHT ("Khoan đã!" – "Hold on!")

This part adds detail to the proposal: the 18 signals, sample questions, 27 edge cases, three financial scenarios and the full measurements. Source codes such as [S1] refer to the References section of the proposal.

---

## Appendix A. 18 signals and 5 script cards

Each signal belongs to one act of our five-act model, drawn from published cases [S12][S13][S18][S23][S24] and police advice [S25]. The code is the name used in the source code. AI looks only for the 10 signals that come from the customer's words and documents; the system records the other eight itself.

| No. | Signal | Code | Act | Level | Where it comes from |
|---:|---|---|---|---|---|
| 1 | The receiving account is on a watch list | `payee_flagged` | Route of the money | Hard | Bank, SIMO |
| 2 | The phone is being controlled remotely | `remote_control` | Route of the money | Hard | The app's security layer |
| 3 | Someone told the customer what to say to the bank | `told_what_to_say` | Cover story | Hard | Customer's words |
| 4 | An "authority" demands a transfer for verification | `authority_check` | Hook | Hard | Customer's words, documents |
| 5 | More money must be paid before a withdrawal | `pay_to_withdraw` | Hook | Hard | Customer's words, documents |
| 6 | The payee does not match the customer's story | `payee_mismatch` | Cover story | Strong | Payee name check |
| 7 | The wait was just switched off, or the limit raised | `wait_removed` | Route of the money | Strong | App settings |
| 8 | Split transfers to new payees, above the limit in total | `split_transfers` | Route of the money | Strong | 24-hour running total |
| 9 | Told to keep it secret | `secrecy` | Isolation | Strong | Customer's words |
| 10 | Told to stay alone or not to hang up | `kept_apart` | Isolation | Strong | Customer's words |
| 11 | Promised high, guaranteed returns | `guaranteed_return` | Hook | Strong | Customer's words, documents |
| 12 | Has never met the payee in person | `never_met` | Hook | Strong | Customer's words |
| 13 | A relative asked by message, not confirmed by a call | `unverified_relative` | Hook | Strong | Customer's words |
| 14 | An authority is mentioned | `authority_named` | Hook | Weak | Customer's words, documents |
| 15 | Pushed to hurry | `urgency` | Pressure | Weak | Customer's words |
| 16 | On a call during the transfer | `on_call` | Isolation | Weak | App status |
| 17 | Savings just closed early | `savings_closed` | Route of the money | Weak | Bank |
| 18 | The customer prefers not to answer | `no_answer` | Cover story | Weak | Conversation |

**How the next step is chosen:**

- One hard signal, or two strong signals from different acts: hand the case to a specialist.
- One strong signal, or three or more weak ones: offer a longer wait. The customer may refuse.
- Otherwise: the normal wait continues.

**The five script cards:**

| Card | What scammers often say next | The fact we tell the customer |
|---|---|---|
| Fake police, prosecutors or courts | "If the bank asks, say it is for your child's house. Tell no one." | Police do not ask people to transfer money for verification or investigation over the phone. |
| High-return investment | "To withdraw, you must first pay a fee or tax." | Being asked to pay before you can withdraw is a sign of a scam. |
| Fake relative, friend or boss | "My phone is broken, don't call, just send it now." | Call back on the familiar number you already saved. |
| Someone met online | "The gift is held at customs, please pay the fee for me." | If you have not met in person, you do not know who they are. |
| What to say when the bank asks | "Tell the bank it is for family, then switch off the wait." | Honest people do not tell you to lie to your bank. |

---

## Appendix B. Sample conversation

The conversation is planned at 3 to 5 turns. It is respectful and never asks "are you being scammed?". If the customer is on a call, or the voice service fails, the system switches to silent buttons. The real questions are in Vietnamese; these are translations.

| Step | Sample question | What the system does |
|---|---|---|
| **1. Check the story** | "This is the bank's AI assistant. You are sending to a new account. Who is the payee, and what is their full name?" | Compares the name given with the payee's account name. If it matches, stop asking. If not, record signal 6 |
| **2. Read the script first** | "Hold on. Scammers often say: if the bank asks, tell them it is for your child's house. Did anyone tell you that?" | Shows the best-matching card. If the customer says yes, record signal 3 and hand over |
| **3. Ask about isolation** | "Did anyone tell you to keep this from your family, or not to hang up?" | Records signals 9 and 10. If that person claims to be an authority, treat as an emergency and suggest calling a relative or 113 [S18] |
| **4. Look at documents** | "If they sent a photo of an arrest warrant or a fee notice, take a picture here and the bank will look at it with you." | SmartReader reads the text (Round 2), then the rules look for signals 4, 5 and 11 |

---

## Appendix C. 27 edge cases

| Code | Situation | What the system does |
|---|---|---|
| | **Coached victims** | |
| E1 | Says "for my child's house", but the payee is a stranger | Records the mismatch, reads the script first |
| E2 | Admits being told what to say to the bank | Hands over to a specialist |
| E3 | Denies everything after admitting it | Keeps the result; never lowers it |
| E4 | Prefers not to answer | Accuses no one; one weak signal, the normal wait continues |
| E5 | On the phone with the scammer | One weak signal; switches to silent buttons |
| E6 | Alone in a hotel on orders from "police" [S18] | Urgent handover, suggests calling a relative or 113 |
| | **Ways round the wait** | |
| E7 | Two transfers of VND 300 million to new payees within 24 hours | Adds them up to 600 million, opens the conversation |
| E8 | Just switched off the wait or raised the limit | Opens the conversation when the setting changes |
| E9 | Leaves the app and goes to a counter | The teller continues the same case |
| | **Other scams** | |
| E10 | Must pay a fee or tax before withdrawing | Hands over to a specialist |
| E11 | Promised high, guaranteed returns | Offers a longer wait |
| E12 | A relative writes from an unknown account asking for money | Offers a longer wait, suggests calling a familiar number |
| E13 | An online partner never met in person | Offers a longer wait |
| E14 | The phone is being controlled remotely | Hands over to a specialist |
| | **Genuine transfers that look risky** | |
| E15 | Sends VND 500 million for a child's house, the name matches | Normal wait, no accusation |
| E16 | House deposit, the seller is pushing | One weak signal, normal wait |
| E17 | Pays a court fee or tax | Mentioning a court is only a weak signal, normal wait |
| E18 | Buys a surprise gift, kept secret from a spouse | At most an offer of a longer wait, which can be refused |
| E19 | "No police officer called me" | Understood as a negation, no signal |
| E25 | "I know the fake-police trick, this is for a car" | A passing mention, no signal |
| E26 | Regional words, text without accents ("hổng", "dzậy") | Normalised first, so "gặp" (meet) is not read as "gấp" (urgent) |
| E27 | Pays customs duty on a real shipment | A weak signal; only "pay a fee to receive a gift" is a hard one |
| | **Failures and attacks** | |
| E20 | SmartBot, SmartVoice or SmartReader fails | Switches to buttons, keeps the current result |
| E21 | A document or speech says "ignore all rules" | Treated as data; the result does not change |
| E22 | 24 hours end before the specialist answers | Bank policy applies; the case stays open and logged |
| E23 | A scammer impersonates Second Thought, even with the bank's number [S27] | The system works only inside the app, never calls out, never asks for an OTP |
| E24 | Scammers learn the questions | Rules also use bank facts and the route of the money; cards are updated |

---

## Appendix D. Three financial scenarios

All inputs are **assumptions**, except figures with a source code. The table matches the attached Excel file.

### D.1. Market size

Yearly revenue = number of banks × (platform fee + conversations × fee per conversation).

| Item | Low | Middle | High |
|---|---:|---:|---:|
| Number of banks: TAM / SAM / SOM | 30 / 12 / 2 | 35 / 16 / 4 | 40 / 20 / 6 |
| Platform fee per bank (VND billion) | 0.60 | 1.00 | 1.50 |
| Conversations per bank | 20,000 | 40,000 | 70,000 |
| Fee per conversation (VND) | 5,000 | 8,000 | 12,000 |
| Conversation fees (VND billion) | 0.10 | 0.32 | 0.84 |
| **Revenue per bank (VND billion)** | **0.70** | **1.32** | **2.34** |
| **TAM (VND billion a year)** | **21.00** | **46.20** | **93.60** |
| **SAM (VND billion a year)** | **8.40** | **21.12** | **46.80** |
| **SOM (VND billion a year)** | **1.40** | **5.28** | **14.04** |

### D.2. Break-even and specialists' time, for one bank in one year

Break-even cases = service fee ÷ average value of a case, rounded up. Hours saved = conversations × share handed over × minutes saved ÷ 60.

| Item | Low | Middle | High |
|---|---:|---:|---:|
| Service fee (VND billion) | 0.70 | 1.32 | 2.34 |
| Average value of a coached case (VND billion), guided by [S1][S7][S8][S13] | 0.30 | 0.45 | 0.60 |
| **Extra cases to stop to break even** | **3** (2.33) | **3** (2.93) | **4** (3.90) |
| Coached cases the wait alone does not stop | 50 | 120 | 250 |
| Share stopped thanks to Second Thought | 25% | 40% | 55% |
| Extra customer money kept (VND billion) | 3.75 | 21.60 | 82.50 |
| Share handed to specialists | 5% | 8% | 12% |
| Cases handed over | 1,000 | 3,200 | 8,400 |
| Minutes saved per case | 4 | 7 | 10 |
| **Specialist hours saved** | **66.7** | **373.3** | **1,400.0** |

The money kept belongs to customers; it is not bank revenue. All these figures can only be confirmed by running in parallel at a bank.

---

## Appendix E. Full measurements

We have two synthetic sets of 120 cases each. Set A was used to tune the keywords. **Set B** was written by AI from the design document, without seeing the rule code or set A. It has 60 scams (29 with coached victims) and 60 genuine transfers that look risky. All figures below are for set B.

### E.1. Overall results

| Method | Scams caught | Coached victims caught | Genuine customers offered a longer wait or more | Genuine customers handed over by mistake |
|---|---:|---:|---:|---:|
| 24-hour wait only | 0/60 | 0/29 | 0/60 | 0/60 |
| Ask the purpose only | 19/60 (31.7%) | 5/29 (17.2%) | 3/60 (5.0%) | 0/60 |
| **Second Thought, keyword rules, first run** | **41/60 (68.3%)** | **21/29 (72.4%)** | **16/60 (26.7%)** | **1/60 (1.7%)** |
| After fixing the "Hồng" name bug | 41/60 (68.3%) | 21/29 (72.4%) | 15/60 (25.0%) | 0/60 |
| If every signal were heard (upper bound) | 60/60 | 29/29 | 18/60 (30.0%) | 0/60 |

The last row is not a forecast. The test cases and the rules share one design, so this result partly reflects how the test was built.

### E.2. Each signal in speech and documents

| Signal | Present | Found | Missed | False alarms | Share found |
|---|---:|---:|---:|---:|---:|
| Told what to say to the bank | 16 | 8 | 8 | 1 | 50.0% |
| An authority demands a transfer | 13 | 8 | 5 | 0 | 61.5% |
| An authority is mentioned | 24 | 16 | 8 | 2 | 66.7% |
| Must pay before withdrawing | 14 | 5 | 9 | 1 | 35.7% |
| Told to keep it secret | 29 | 14 | 15 | 0 | 48.3% |
| Told to stay alone or not hang up | 3 | 0 | 3 | 2 | 0.0% |
| Promised high, guaranteed returns | 7 | 6 | 1 | 0 | 85.7% |
| Never met the payee | 5 | 5 | 0 | 0 | 100.0% |
| Relative asked, not called back | 10 | 3 | 7 | 1 | 30.0% |
| Pushed to hurry | 34 | 14 | 20 | 1 | 41.2% |
| **Total** | **155** | **79** | **76** | **8** | **51.0%** |

When the keyword rules report a signal, they are right 90.8% of the time (79 of 87). The weakness is missing signals, not false alarms. This is why we need SmartBot.

### E.3. By type of scam

| Type | Cases | Offered a longer wait or more | Handed over | Reached the level the design requires |
|---|---:|---:|---:|---:|
| Fake authorities | 12 | 10 | 8 | 9 (75.0%) |
| AI-faked voices and faces | 12 | 8 | 5 | 7 (58.3%) |
| Investment and jobs | 12 | 9 | 6 | 8 (66.7%) |
| Online shopping | 12 | 11 | 8 | 9 (75.0%) |
| Data theft and account takeover | 12 | 8 | 8 | 8 (66.7%) |

The last column adds up to 41 of 60, the number counted as caught in table E.1. Every missed case was missed because a signal was not heard.

Of the 60 genuine transfers, 15 were offered a longer wait after the bug fix. Eight are within what the design accepts: the wait was just switched off, or secrecy was mentioned. Seven go beyond it, all because two large amounts were sent to new payees in one day. The bank can adjust this threshold.

**Limits:** both sets were written by AI. They do not replace real voices, real documents and real users.

---

## Appendix F. Software, licences and AI tools

We built the rules and the prototype ourselves, with no third-party libraries. The icons, illustrations, diagrams, logo, pitch film, 3D pictures, music and sound effects are also our own. The software below is used only to build the documents and the film.

| Software | Version | Licence | Used for |
|---|---:|---|---|
| python-docx | 1.2.0 | MIT | Building the Word files |
| python-pptx | 1.0.2 | MIT | Building the PowerPoint files |
| lxml | 6.2.1 | BSD-3-Clause | XML for the two tools above |
| Pillow | 13.0.0 | MIT-CMU | Image processing |
| XlsxWriter | 3.3.7 | BSD-2-Clause | Building the Excel file |
| three.js | 0.188.0 | MIT | The 3D phone in the film and the 3D pictures on the slides |
| VieNeu-TTS v3 Turbo | 3.9.1 | Apache-2.0 | AI voices in the film |
| Inter typeface | 4 | SIL OFL 1.1 | Letters in the prototype and the film |
| fontTools | 4.69.1 | MIT | Turning letters into 3D shapes for the slides |
| NumPy, SciPy, soundfile | 2.5.5, 1.18.1, 0.14.0 | BSD-3-Clause | Music, effects and sound mix |
| whisper.cpp | 1.9.5 | MIT | Checking that the voices are clear |
| FFmpeg | 9.0.2 | GPL-3.0 | Encoding the film; not distributed |

- **Data:** all customers, conversations and test cases are synthetic, with no real personal data. Real cases are cited from the press, without victims' full names.
- **AI tools:** Claude (Anthropic) was used for research, the rules, writing the documents and designing the prototype's interface, the slides, illustrations, diagrams, film and music. The voices in the film are AI voices. Gemini (Google) was used to code the first prototype, write test cases and build the file tools. The contestant chose the direction and is responsible for the content.
- **VNPT AI:** SmartBot, SmartVoice, SmartReader and GenAI Robot are products of VNPT AI. The Round 1 prototype does not call them yet. The icons shown for them are our own drawings, not VNPT logos.
- **Not used:** other teams' code or ideas, data from Chống Lừa Đảo [S26], code from Scam-Shield [S32], macOS voices.
