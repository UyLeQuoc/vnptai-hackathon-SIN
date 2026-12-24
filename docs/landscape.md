# What wins AI competitions in Vietnam

Checked 2026-12-25. "Read" means the source page was opened; "search only" means the claim comes from
a search summary and still needs checking before it goes into a proposal.

## Results

| Competition | Winner | What they built | Status |
|---|---|---|---|
| VNPT AI Hackathon 2025, The Dreamer | Quarter Zip | Pine AI: voice agent for customer-care centres, with upsell suggestions | [Read](https://diendandoanhnghiep.vn/tim-ra-quan-quan-duong-dua-ai-ty-dong-vnpt-ai-hackathon-2025-10168573.html) |
| Same, 2nd and 3rd | Gordon RAM-CPU; SAVINAI | Empathos: conversational replacement for telecom IVR. MeetMate: meeting assistant | Read, same page |
| VNPT AI Hackathon 2025, The Builder | VNBrain2 | Ranked by public then private test | Read, same page |
| Zalo AI Challenge 2026, LifeMate | TrustedAI | Two speech recognisers feeding one 4B agent | [Read](https://github.com/UnternAI/ZAIC2026-LifeMate) |
| Zalo AI Challenge 2026, DataMate | Fuho (one person) | Agent with a persistent Python kernel and voting across attempts | [Read](https://github.com/zaic-fuho/zaic2026-datamate) |
| Vietnam AI Innovation Challenge 2026 | L-GPT 6.7 (VNU-UET) | Lawgic: legal analysis with LLMs and a knowledge graph; 340 teams | [Read](https://en.vnu.edu.vn/vnu-university-of-engineering-and-technology-wins-the-vietnam-innovation-challenge-2026-post36887.html) |
| AI Hackathon at Smart Banking 2026 | TPBank; **VietinBank came 2nd** | Bank engineering teams; solutions not described | [Read](https://vjst.vn/vinh-danh-nhung-doi-thi-xuat-sac-tai-ai-hackathon-va-df-cyber-defense-2026-103678.html) |
| Vietnamese Student HackAIthon 2026 (Vietcombank) | AI-mant (group B) | PhyLab: personalised virtual physics lab | Search only |

No hackathon run by VietinBank itself turned up in two searches. The closest match is the Smart
Banking event above.

## Lessons for Track 1

1. **All three 2025 podium places were conversation products**, and the top two served call centres
   and telecom, which is VNPT's own business. The report credits the winner with good use of
   ready-made VNPT AI technology and clear application thinking.
2. **The 2025 winners were first-year students with limited technical experience.** A sharp problem
   and a clear story beat technical depth in this track.
3. Judges at VAIC 2026 weighed commercial potential alongside innovation. Here go-to-market is
   25 of 100 points in round 2.

## Lessons for Track 2

Taken from the two Zalo winners' public write-ups. Learn the principles; do not copy code.

| Principle | Evidence |
|---|---|
| Let code do arithmetic, dates and checks; let the model decide | LifeMate moved calendar arithmetic into Python |
| Measure the real pipeline, not a cached one | LifeMate scored 80.20 on cached transcripts and 78.19 live in Docker |
| Keep a valid answer on disk at all times | DataMate rewrote its output after every finished attempt |
| Spend extra attempts only where answers disagree | DataMate stopped early once one answer led by two votes |
| Cap tool output by tokens | DataMate added token-counted tool-output budgets to its agent loop |
| Record what each change gained | LifeMate's README lists every step from 62.15 to 82.76 |

## What makes the LifeMate repository good

A one-paragraph idea anyone can follow, a score table showing what moved the result, tests that run
on CPU with no model or key, honest notes on failures, credited teammates, an architecture page that
links to code, and a clear statement of what is excluded. We hold our repository to the same standard.

## Public entries in this competition

Seen on GitHub, listed only to judge how crowded each topic is. The rules forbid using others' ideas
or code without written permission.

- Topic 06, tendering: at least one public entry already covers document parsing, go/no-go scoring
  and compliance matrices. DauThau.info also sells an AI chatbot and smart tender filter (search only).
- Topics 03 and 04: at least one public entry turns regulations into guided administrative procedures.
- Track 2: several harness repositories are public.
