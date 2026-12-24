# Design: how Second Thought works, and how it fails safely

Facts are cited by the IDs in `proposal/brief.md`. The rules here are implemented in
`engine/engine.js`; run `node --test engine/*.test.js` to check them.

## The idea: scams follow a script, so read the script first

Police describe 25 common scam scripts in five groups [S12]. From the published cases we read, we
split a script into five acts. The five acts are our own model, not the police's:

| Act | What the scammer does | Does a genuine transfer have it? |
|---|---|---|
| 1. Hook | Fake police, high return, easy job, online lover, relative in trouble | Sometimes looks similar |
| 2. Pressure | "Within the hour", threats, a price about to rise | Sometimes |
| 3. Isolation | Keep it secret, stay on the line, go somewhere alone | Rarely |
| 4. Cover story | What to say when the bank asks | **Almost never** |
| 5. Route | Split the amount, switch off the wait, close savings early, use a counter | Rarely all together |

Asking "what is this for?" tests act 4, where the victim already has a prepared answer. In Hà Tĩnh on
02/11/2026 a customer was told to say the money was for her child to build a house [S13].

So Second Thought does three things a questionnaire does not:

1. **Checks the answer against facts the bank already has.** "For my child" is compared with the
   payee's name. The story alone never counts against anyone.
2. **Reads the script aloud before the scammer does.** "Scammers often say: if the bank asks, say it is
   for your child's house. Has anyone told you that?" This helps even a customer who keeps lying,
   because they now recognise the next line. Showing people scam patterns improved detection
   without lowering trust in genuine messages in a US experiment, though the effect faded and was
   specific to the channel [S16]. We have not measured it for phone scams in Vietnam.
3. **Watches the route, not only the words.** See the next section.

## Three ways around the 24-hour wait

The waiting period has gaps that a scammer can coach a victim through:

| Gap | Why it exists | What we do |
|---|---|---|
| Split the amount | The limit applies per transaction and per account [S17] | Add up transfers to new payees over 24 hours |
| Switch the wait off, or raise the limit | Customers may change it or opt out [S1] | Start the conversation at that moment, not only at the transfer |
| Go to the counter | The wait is for online transfers [S17] | The same case opens for the teller, or the branch robot |

## Decisions

Rules decide; the language model only turns speech into the fixed list of signals.

| Result | When | What happens |
|---|---|---|
| `keep_waiting` | No strong signal | The normal wait continues. We never say the transfer is safe |
| `offer_extend` | One strong signal, or three weak ones | Offer a longer wait. The customer may refuse |
| `handover` | One hard signal, strong signals from two different acts, or an "authority" keeping the customer alone (urgent) | A specialist gets the evidence page and decides |

Fixed properties, each covered by a test:

- Results only go up during a case. A later denial does not erase evidence.
- There is no "safe" result and no function that moves or releases money.
- If AI, speech or OCR fails, the case continues with tap questions and the normal wait.
- Text from customers or documents is data. "Ignore your rules" changes nothing.

## Edge cases

| # | Situation | Expected behaviour |
|---|---|---|
| **Coached victims** | | |
| E1 | Says "for my child's house"; payee is a stranger | Contradiction, show the script card |
| E2 | Admits being told what to say | Handover |
| E3 | Denies everything after an earlier admission | Stays at handover |
| E4 | Refuses to answer | Not accused; weak signal; normal wait |
| E5 | On a call with the scammer during the conversation | Weak signal; use tap answers so the scammer cannot hear. Where the signal comes from: see "Call signals" |
| E6 | Alone in a hotel on orders from "police" ("online kidnapping", S18) | Urgent handover, suggest calling family or 113 |
| **Going around the wait** | | |
| E7 | Two transfers of 300 million to new payees | Counted as 600 million |
| E8 | Switches the wait off just before a transfer | Conversation starts; strong signal |
| E9 | Goes to the branch instead | Same case continues |
| **Other scripts** | | |
| E10 | "Pay a fee to withdraw your profit" | Handover |
| E11 | Investment with a guaranteed return | Strong signal |
| E12 | Relative asks by message from a new account | Strong signal, suggest calling the known number |
| E13 | Online partner never met in person | Strong signal |
| E14 | Remote-control app is active | Handover; device checks stay with the bank's own app controls [S19] |
| **Genuine customers** | | |
| E15 | Really sends money to their child for a house | Normal wait, no accusation |
| E16 | House deposit, seller is waiting | Urgency alone is weak; normal wait |
| E17 | Court fee or tax payment | Naming an authority is not enough for handover |
| E18 | Surprise gift kept secret from a spouse | One strong signal at most: an offer, not a handover |
| E19 | "No police officer called me" | Negation is not a signal |
| E25 | Mentions a scam in passing: "I know that fake-police trick, this is for a car" | Not a signal |
| E26 | Regional speech, speech-to-text slips, no accents ("dzậy", "hổng", "gặp" against "gấp") | Understood as standard Vietnamese |
| E27 | Customs duty for a real shipment | Naming customs is weak; "fee to release your parcel" is hard |
| **System** | | |
| E20 | Speech, OCR or AI fails | Tap questions; the result does not drop |
| E21 | Document or speech contains instructions to the AI | Ignored |
| E22 | Specialist has not answered when the wait ends | Bank policy applies; the case stays open and is logged |
| E23 | Someone calls pretending to be Second Thought or the bank, even with the right number on screen (S27) | We only talk inside the signed-in app and never ask for OTP or passwords |
| E24 | Scammers learn the questions | Rules rely on bank facts and route as well as answers; scripts are updated as data |

Limits: a victim who lies consistently, sends one amount under the limit and leaves no other trace will
pass. We say so.

## Built in layers, so there is always something that runs

| Layer | Needs | Status |
|---|---|---|
| 0. Rules, tap answers, evidence page | Nothing, works offline | In this repository |
| 1. Free conversation: SmartBot fills the fixed signal list | Round 2 API access | Planned |
| 2. Voice (SmartVoice) and documents (SmartReader) | Round 2 API access | Planned |
| 3. Branch robot simulator | Round 2 access | Half-day trial |

A solo builder can lose any upper layer and still have a complete demo.

## Demo that makes the point

**Same sentence, two results.** Two customers both say "chuyển cho con làm nhà". One is sending to her
son: the normal wait continues. The other is coached: the payee does not match and the script card
appears. Then the judge is invited to beat it: choose any script, lie, and watch the evidence page.

## Call signals (pilot extension, not in round 1 or 2)

A number-checking app (such as nTrust, S30, or Chống Lừa Đảo, S26) answers "was this number reported?". We do not build
one: the field is crowded, numbers can be faked (S27), scammers change SIMs and call over Zalo or Zoom, and
we have no licensed data. Two call signals are still useful as **inputs** to the same rules:

| Signal | Source | Use |
|---|---|---|
| The customer is on a call while sending money | Mobile operator, as Scam Signal does in the UK (S28) | Already in the rules as the weak signal `on_call`; simulated today |
| The number that called was reported | A licensed list, by written agreement | Would raise the result, never lower it. "Not on the list" means nothing |

Why it fits VNPT: it is both the AI provider and a mobile operator, and it joined GSMA Open Gateway (S29).
Limits to state: it needs the customer's consent under Law 91/2025 (S11), covers only operators that take
part, and may miss calls made over internet apps. VNPT has not announced such a service.
