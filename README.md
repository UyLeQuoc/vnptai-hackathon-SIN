<p align="center"><img src="proposal/icons/logo.svg" width="96" alt="Second Thought logo: a speech bubble with a pause sign"></p>
<h1 align="center">Second Thought</h1>
<p align="center"><b>"Khoan đã!"</b> means "Hold on!"<br>
An AI assistant that helps banks notice when a scammer is coaching the customer, during the 24-hour wait on a transfer.</p>
<p align="center">VNPT AI Hackathon 2026 · Track 1 · Topic 01, Banking and finance · one-person team</p>

---

On 2 November 2026 a customer in Hà Tĩnh tried to withdraw VND 921 million for people posing as police.
They had told the customer what to say if the bank asked: *the money is for my child's house*
([S13](proposal/brief.md)). Asking "what is this payment for?" brings back exactly the answer the scammer prepared.

Vietnamese banks must offer a waiting period of at least 24 hours for large transfers to new payees before
1 March 2027 ([S1](proposal/brief.md)). Second Thought uses that wait to do three things:

1. **Check the story** against facts the bank already has, starting with the payee's name.
2. **Read the scammer's script first:** "Hold on. Scammers often say: if the bank asks, tell them it is for
   your child's house. Did anyone tell you to say that?"
3. **Watch the route of the money:** split transfers, the wait switched off, a move to the counter.

| Same sentence, name matches | Same sentence, payee is a stranger | "Khoan đã!" |
|---|---|---|
| ![Bác Hòa: the normal wait continues](docs/images/phone-hoa.png) | ![Bà Lan: a longer wait is offered](docs/images/phone-lan.png) | ![The script card](docs/images/phone-script.png) |

A specialist then decides, with every signal and its quote on one page:

![Evidence page for the bank specialist](docs/images/evidence.png)

And anyone can try to beat it, by lying, denying it, switching off the wait or splitting the money:

![Try to beat it](docs/images/sandbox.png)

*Prototype screenshots, Vietnamese interface. All people and data are fictional.*

## What runs today, and what does not

| | Status |
|---|---|
| Decision rules: 18 signals, 5 script cards, 3 outcomes | Runs, no dependencies |
| Prototype: buttons, typing, evidence page, "try to beat it" | Runs in a browser, offline |
| 240 synthetic test cases and the measuring script | Runs |
| SmartBot, SmartVoice, SmartReader, GenAI Robot (VNPT AI) | **Not connected.** Planned for Round 2 |
| Bank core, SIMO, call status, messages to relatives | Simulated, and labelled so |
| Interviews or tests with real users | **None yet.** First step of a pilot |

## What Round 2 adds from VNPT AI

| | Product | What we use it for | Connected on | If it fails |
|---|---|---|---|---|
| <img src="proposal/icons/voice.svg" width="32" alt=""> | **SmartVoice** | Hears the customer, reads our questions aloud | 30 Dec | Switch to buttons |
| <img src="proposal/icons/bot.svg" width="32" alt=""> | **SmartBot** | Understands what people say, finds 10 signals and quotes them | 29 Dec | Go back to keywords |
| <img src="proposal/icons/scan.svg" width="32" alt=""> | **SmartReader** | Reads text in photos of "arrest warrants" and fee notices | 31 Dec | Retake the photo, or skip |
| <img src="proposal/icons/robot.svg" width="32" alt=""> | **GenAI Robot** | Greets customers at the branch and opens the same case, in the simulator | 1 Jan | The teller opens the case |

*This is a plan: none of these is connected yet. The icons are our own drawings, not VNPT logos.*

## Try it

Online, with no sign-in: **<https://second-thought-vn.vercel.app>**. Film: **<https://youtu.be/uCkspYqLQYo>**.

```sh
open prototype/index.html          # or open the file in any browser
node --test engine/*.test.js       # 33 tests of the decision rules
node eval/run.mjs cases-b.jsonl    # measure the rules on set B
sh prototype/publish.sh            # put the prototype online again (needs the Vercel login)
```

The prototype is a guided story: you hold Mrs Lan's phone, press the lit button on each screen, then decide
as the bank's specialist. Next, "Thử qua mặt" lets you try four tricks against the rules: lie, deny it, switch
off the wait, split the money. The result can only go up. "27 tình huống" checks every edge case in the browser.

## Measured results

Set B has 120 synthetic cases written by AI from the design document, without seeing the rule code. The
numbers below are for the keyword rules, before any VNPT AI product is connected.

| Method | Scams caught | Coached victims caught | Genuine customers handed over by mistake |
|---|---:|---:|---:|
| 24-hour wait only | 0/60 | 0/29 | 0/60 |
| Ask the purpose only | 19/60 | 5/29 | 0/60 |
| **Second Thought, keyword rules** | **41/60** | **21/29** | 1/60 on the first run, 0/60 after a bug fix |

- The cost: 15 of 60 genuine customers are offered a longer wait, which they may refuse (16 on the first run).
  Set B holds only genuine transfers that look risky, so this is not the rate among ordinary customers.
- Keywords hear only **51%** of the signals in new sentences (76% on the set we tuned on). That gap is the
  reason to add SmartBot.
- Synthetic data does not prove real-world accuracy.

Details and earlier runs: [`eval/README.md`](eval/README.md).

## Safety principles, written as tests

- There is no "safe" result, and no function moves or releases money.
- Within a case, the alert level only goes up.
- If AI fails, the app switches to buttons and keeps the current result.
- Instructions hidden in speech or documents do not change the result.

AI listens and reads. Fixed rules choose the next step. A person decides.

![Architecture and data flow](proposal/diagrams/architecture.en.png)

## Repository

| Path | Contents |
|---|---|
| [`proposal/`](proposal) | Proposal and appendix ([Vietnamese](proposal/vi/proposal.md), [English](proposal/en/proposal.md)), drawings, diagrams, icons, build scripts |
| [`proposal/brief.md`](proposal/brief.md) | Every outside fact we use, with its source and link |
| [`engine/`](engine) | Decision rules and their tests |
| [`prototype/`](prototype) | Clickable prototype, plain HTML, CSS and JavaScript with no build step |
| [`eval/`](eval) | Synthetic cases and the measuring script |
| [`video/pitch/`](video/pitch) | The 100-second pitch film: voices, scenes, music and renderer |
| [`video/film3d/`](video/film3d) | The first cut, in 3D. Its scenes supply the pictures on the slides |
| [`docs/`](docs) | [Competition rules](docs/competition.md), [design](docs/design.md), [strategy](docs/strategy.md), [landscape](docs/landscape.md) |

Build the Word files, slides and diagrams: see [`proposal/build/README.md`](proposal/build/README.md).

## Licence and credits

Released under the [MIT licence](LICENSE). The Inter font in `prototype/fonts/` keeps its own licence,
[SIL OFL 1.1](prototype/fonts/OFL.txt).

Software licences, data and AI tools are listed in [`CREDITS.md`](CREDITS.md).
