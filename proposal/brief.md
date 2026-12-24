# HoldOn: brief for every round 1 deliverable

Single source of truth for the proposal, slides and prototype. If something is not here or in
`docs/`, do not state it as fact. Read `docs/competition.md` section 4 for the scoring rubric and
`docs/strategy.md` for the reasoning.

## Names

- Product: **HoldOn**. Vietnamese catchphrase: **"Khoan đã!"**
- Team: **Second Thought**
- Track 1, topic 01 (BFSI: risk management and customer experience)

## One sentence

HoldOn turns the 24-hour transfer hold that banks must offer from 01/03/2027 into a conversation that
finds out whether a scammer is directing the customer, and gives a human specialist the evidence.

## The insight

Bank tellers already stop these scams, by talking. At LPBank Lục Nam a 65-year-old customer asked to
withdraw 400 million đồng early while anxious and constantly on the phone. The teller asked
questions, delayed the transaction and called the local police; the money was saved [S7]. In an app
there is no teller. HoldOn gives every large first-time transfer the attention of that teller.

## Two places, one case

1. **In the banking app (core, must work).** Voice or tap conversation during the hold.
2. **At the branch (extension).** The organisers' GenAI Robot simulator greets the customer, continues
   the same case without asking everything again, and walks them to a specialist. Time-boxed to half a
   day in round 2; the demo is complete without it.

## Flow

1. Trigger: a transfer in the waiting period, or a large first-time payee with a fraud flag.
2. Conversation. Questions cross-check facts (purpose, payee, urgency, secrecy, documents) and never
   ask only "are you being scammed?".
3. SmartReader OCRs a document the customer received; fixed rules look for red flags, such as an
   authority's name together with a demand to transfer money.
4. Fixed rules choose: continue the normal wait, extend it with the customer's agreement, or hand over
   to a specialist. The language model never chooses. A hard red flag cannot be talked away.
5. The specialist sees one page: summary, contradictions, evidence. The specialist decides.
6. A trusted contact chosen in advance can be alerted, with consent.

HoldOn never says a transfer is safe and never moves money.

## VNPT products

SmartVoice (speech both ways, conversation summary), SmartBot (dialogue, approved scam-pattern
documents), SmartReader (OCR), GenAI Robot (branch extension), SmartUX (SDK: larger text and fewer
buttons for older users). Later: vnSocial (analyst feed for new scam patterns). Not used: eKYC, vnFace,
SmartVision, Camera AI, because the real account holder makes the transfer, so identity checks do not
reveal manipulation. The core must run without any outside AI; outside parts need permission in round 2.

## Demo story (fictional, label it as simulated)

Bà Lan, 67, starts a 500 million đồng transfer to a new account. A fake police officer has told her
to say it is for buying land. HoldOn asks what the money is for, then who sent the paper she
photographed. She says land; the paper is an "arrest warrant" demanding a transfer. HoldOn says:
"Khoan đã bà ơi. Bà nói mua đất, nhưng giấy này lại là lệnh bắt." The case goes to specialist Minh,
who sees the contradiction and decides. The next morning the branch robot greets her and continues.

## Verified facts, with sources

| ID | Fact | Source |
|---|---|---|
| S1 | State Bank document 6190/NHNN-TT, 20/07/2026: banks must offer limits and waiting periods before 01/03/2027. Default 400 million đồng and at least 24 hours, for payees who have not received that much from the customer in the past year. Customers may change the limit or opt out | [State Bank](https://sbv.gov.vn/en/w/-kh%C3%A1ch-h%C3%A0ng-ch%E1%BB%A7-%C4%91%E1%BB%99ng-l%E1%BB%B1a-ch%E1%BB%8Dn-h%E1%BA%A1n-m%E1%BB%A9c-giao-d%E1%BB%8Bch-v%C3%A0-th%E1%BB%9Di-gian-ch%E1%BB%9D-ph%C3%B9-h%E1%BB%A3p-) |
| S2 | SIMO, one year: 5.8 million warnings; nearly 1.9 million paused or cancelled; nearly 7,200 tỷ đồng (reported 06/11/2026) | [SGGP](https://www.sggp.org.vn/ngan-lua-dao-thoi-ai-them-la-chan-tang-canh-giac-post880459.html) |
| S3 | Over 6,000 tỷ đồng lost to online fraud in the first 11 months of 2025 (Ministry of Public Security); police impersonation the most common form | [SGGP](https://www.sggp.org.vn/nam-2025-thiet-hai-do-lua-dao-truc-tuyen-o-viet-nam-uoc-tinh-tren-6000-ty-dong-post832336.html) |
| S4 | National Cybersecurity Association survey, 60,300 users, December 2025: victims fell from 0.45% to 0.18%; only 32.12% of victims reported to the authorities. **State the fall openly** | [VietNamNet](https://vietnamnet.vn/chi-32-12-nan-nhan-bi-lua-dao-truc-tuyen-co-bao-co-quan-chuc-nang-2479618.html) |
| S5 | Circular 53/2026/TT-NHNN, in force 15/11/2026: AI does not replace human responsibility; people must review disputed automated decisions; high-risk systems need logging, incident handling and emergency intervention | [CafeF](https://cafef.vn/ai-trong-ngan-hang-phai-tuan-thu-nhung-quy-dinh-gi-188261116174446259.chn) |
| S6 | Over 15 billion cashless transactions in the first half of 2026, up 34.28% in number | [Thị trường Tài chính Tiền tệ](https://thitruongtaichinhtiente.vn/gia-tri-thanh-toan-khong-dung-tien-mat-va-chuyen-doi-so-thuoc-do-hieu-qua-ky-nguyen-kinh-te-so-85043.html) |
| S7 | LPBank Lục Nam: teller stopped a 400 million đồng withdrawal by a 65-year-old customer directed by fake police | [VNBA](https://vnba.org.vn/vi/lpbank-lien-tiep-ngan-chan-cac-vu-lua-dao-chiem-doat-tai-san-19719.htm) |
| S8 | Agribank Cầu Ràm: customer born in 1953 came to withdraw 260 million đồng, all his savings, for fake police; staff noticed and told the police | [Thị trường Tài chính Tiền tệ](https://thitruongtaichinhtiente.vn/nhan-dien-duoc-dau-hieu-gia-mao-lua-dao-de-ho-tro-khach-hang-cua-nhan-vien-ngan-hang-hanh-dong-nho-mang-y-nghia-lon-69337.html) |
| S9 | Starling Bank (UK): in-app agent asks targeted questions before risky payments; over ten fraud types, five million customers | [The Paypers](https://thepaypers.com/fraud-and-fincrime/news/starling-bank-adds-ai-agent-to-detect-romance-and-investment-fraud) |
| S9b | Starling's image check runs on Google Gemini; the customer starts the check | [SecurityBrief](https://securitybrief.co.uk/story/starling-launches-ai-scam-checker-for-five-million), [TechRound](https://techround.co.uk/news/starling-bank-ai-scams-spot-how) |
| S9c | FALKIN (UK) sells banks an embedded layer that looks for manipulation in messages, listings and payment requests | [Tech.eu](https://tech.eu/2025/11/11/falkin-raises-2m-to-protect-bank-customers-from-ai-powered-scams/) |
| S10 | VNPT AI and GRGBanking agreement (26/05) on AI Teller, Kiosk AI, Robot AI for banks | [Đại biểu Nhân dân](https://daibieunhandan.vn/vnpt-ai-va-grgbanking-hop-tac-cung-cap-phygital-banking-tai-viet-nam-10418435.html) |
| S11 | Law 91/2025/QH15 and Decree 356/2025 on personal data replaced Decree 13/2023 from 01/01/2026 | [LuatVietnam](https://luatvietnam.vn/legal-updates/the-latest-law-on-personal-data-protection-and-the-guiding-documents-892-106778-article.html) |

## Main difference

A victim coached to lie does not ask an assistant for help. Starling waits for the customer to ask;
HoldOn starts from the held transfer, inside the Vietnamese waiting period, on AI hosted in Vietnam,
and ends with a human who has the evidence. The full comparison table is in `docs/strategy.md`.

## Never claim

- That SIMO warnings which did not stop a transfer were scams, or any accuracy, delay or saving we have
  not measured. Write targets as "to be set after the first baseline".
- That the idea is new worldwide, or that no Vietnamese bank does it. Say "we found none in public
  sources as of 25/12/2026".
- Interviews that have not happened. Leave `[PHỎNG VẤN: chờ đội bổ sung]` where they belong.
- Market numbers without a source. Where one is missing, give the formula and mark the input
  `[CẦN NGUỒN]`.
- That VNPT products do more than `docs/competition.md` section 6 says.
