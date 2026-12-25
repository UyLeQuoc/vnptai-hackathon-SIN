# Second Thought: brief for every round 1 deliverable

Single source of truth for the proposal, slides and prototype. If something is not here or in
`docs/`, do not state it as fact. Read `docs/competition.md` section 4 for the scoring rubric and
`docs/strategy.md` for the reasoning, and `docs/design.md` for how it works, decisions and edge cases.

## Names

- Product and team: **Second Thought** (one person). Vietnamese catchphrase: **"Khoan đã!"**
- Track 1, topic 01 (BFSI: risk management and customer experience)

## One sentence

Second Thought turns the 24-hour transfer hold that banks must offer from 01/03/2027 into a conversation that
finds out whether a scammer is directing the customer, and gives a human specialist the evidence.

## The insight

Scammers rehearse victims for the bank's questions. In Hà Tĩnh on 02/11/2026 a customer born in 1962
was told by a fake official to withdraw 921 million đồng and, if the bank asked, to say it was for her
child to build a house. Staff at Agribank Nầm called the local police and the money was saved [S13].
Victims who send transfers themselves have nobody to stop them: in Dĩ An on 21/10/2026 a victim born in
2008 lost over 1.98 tỷ đồng through many transfers, on the day of the call [S24].
In an app there is no teller, and asking "what is this for?" only collects the rehearsed answer.

Second Thought gives that attention to transfers in the app: it checks the answer against facts the
bank already has, reads the scammer's script aloud before the scammer does, and watches for ways
around the wait. Details and edge cases: `docs/design.md`.

## Two places, one case

1. **In the banking app (core, must work).** Voice or tap conversation during the hold.
2. **At the branch (extension).** The organisers' GenAI Robot simulator greets the customer, continues
   the same case without asking everything again, and walks them to a specialist. Time-boxed to half a
   day in round 2; the demo is complete without it.

## Flow

1. Trigger: a transfer in the waiting period, a payee with a fraud flag, several smaller transfers to
   new payees that add up past the limit, or the customer switching the wait off or raising the limit.
2. Conversation. Questions cross-check facts (purpose, payee, urgency, secrecy, documents) and never
   ask only "are you being scammed?".
3. SmartReader OCRs a document the customer received; fixed rules look for red flags, such as an
   authority's name together with a demand to transfer money.
4. Fixed rules choose: continue the normal wait, offer a longer wait, or hand over to a specialist. The
   language model never chooses. Evidence cannot be talked away. The rules run today in `engine/`.
5. The specialist sees one page: summary, contradictions, evidence. The specialist decides.
6. A trusted contact chosen in advance can be alerted, with consent.

Second Thought never says a transfer is safe and never moves money.

## VNPT products

SmartVoice (speech both ways, conversation summary), SmartBot (dialogue, approved scam-pattern
documents), SmartReader (OCR), GenAI Robot (branch extension), SmartUX (SDK: larger text and fewer
buttons for older users). Later: vnSocial (analyst feed for new scam patterns). Not used: eKYC, vnFace,
SmartVision, Camera AI, because the real account holder makes the transfer, so identity checks do not
reveal manipulation. The core must run without any outside AI; outside parts need permission in round 2.

## Demo story (fictional, label it as simulated)

**Same sentence, two results.** Two customers both say "chuyển cho con làm nhà".

- **Bác Hòa** really is sending 500 million đồng to his son. The payee's name matches; the normal wait
  continues and nobody is accused.
- **Bà Lan, 64,** has been told by a fake police officer to say it. The payee is a stranger. Second
  Thought says: "Khoan đã bà ơi. Kẻ gian hay dặn: ngân hàng hỏi thì cứ nói chuyển cho con làm nhà. Có ai
  dặn bà như vậy không ạ?" She photographs the "arrest warrant" they sent; it demands a transfer.
  Specialist Minh sees the evidence page and decides. If she goes to the branch the next morning, the
  robot continues the same case.

Then the judge is invited to beat it: pick a script, lie, and watch the evidence page.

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
| S10 | VNPT AI and GRGBanking agreement (26/05/2026) on AI Teller, Kiosk AI, Robot AI for banks | [Đại biểu Nhân dân](https://daibieunhandan.vn/vnpt-ai-va-grgbanking-hop-tac-cung-cap-phygital-banking-tai-viet-nam-10418435.html) |
| S11 | Law 91/2025/QH15 and Decree 356/2025 on personal data replaced Decree 13/2023 from 01/01/2026 | [LuatVietnam](https://luatvietnam.vn/legal-updates/the-latest-law-on-personal-data-protection-and-the-guiding-documents-892-106778-article.html) |

| S12 | Police warn of 25 common online scam scripts in five groups: impersonating agencies; AI, deepfake and voice cloning; investment and jobs; online trading; data theft and device takeover (09/2026) | [CafeF](https://cafef.vn/nhan-dien-25-kich-ban-lua-dao-tren-khong-gian-mang-nam-2026-188260912081234057.chn) |
| S13 | Hà Tĩnh, 02/11/2026: customer born 1962, 921 million đồng, told to keep it secret and to tell the bank it was for her child to build a house; stopped by Agribank Nầm staff and Tứ Mỹ police | [CafeF](https://cafef.vn/cong-an-xac-minh-ngan-chan-giao-dich-chuyen-tien-nhu-sau-188261104055012807.chn) |
| S14 | ANZ (Australia, 08/2026) warns of rising "scam-coaching": scripts, cover stories and instructions for answering bank staff | [ANZ](https://www.anz.com.au/newsroom/media/2026/august/anz-warns-of-troubling-scam-coaching-trend/) |
| S15 | Which? (UK) research: the two main tactics are extreme urgency, and coaching victims past the bank's warnings | [Which?](https://www.which.co.uk/policy-and-insight/article/the-psychology-of-scams-aizJj8F0E4rY) |
| S16 | Randomised experiments with over 4,000 US adults: showing people scam patterns improved detection without lowering trust in genuine messages; the effect was specific to the channel and faded over time | [Robb and Wendel, 2023](https://ideas.repec.org/a/kap/jcopol/v46y2023i1d10.1007_s10603-022-09531-6.html) |
| S17 | The limit is counted per transaction and per payment account; the wait can be changed; stopping a waiting transfer also needs the bank to verify the customer | [Luật sư Việt Nam](https://lsvn.vn/tu-400-trieu-dong-giao-dich-chuyen-tien-co-the-phai-cho-24-gio-a176001.html), [VOV](https://vov.vn/kinh-te/chuyen-tien-tren-400-trieu-phai-cho-24-gio-ngan-hang-nha-nuoc-noi-gi-post1318391.vov) |
| S18 | "Online kidnapping", 23/10/2026, Ho Chi Minh City: a victim born in 2008 was found alone in a hotel, kept on Zoom by the scammers | [Luật sư Việt Nam](https://lsvn.vn/canh-bao-thu-doan-lua-dao-bat-coc-online-nham-vao-nguoi-tre-a181921.html) |
| S19 | Circular 77/2025: banking apps must stop on rooted phones, debuggers or emulators, from 01/03/2026 | [Hà Tĩnh portal](https://hatinh.gov.vn/vi/bai-viet/tu-13-cac-loai-dien-thoai-nay-se-khong-chay-duoc-ung-dung-ngan-hang) |
| S20 | Head of the State Bank's Payment Department names two main risk groups in online fraud: customers manipulated into making the transfer themselves, and account takeover; in both, the loss is usually found only after the transfer completes. An expert in the same article suggests alerting a person the customer has authorised in advance (07/2026) | [CafeF](https://cafef.vn/ngan-hang-gia-co-la-chan-bao-ve-khach-hang-trong-thanh-toan-so-188260728233536936.chn) |
| S21 | Nearly 256.7 million personal payment accounts at the end of June 2026; one person may hold several | [VnBusiness](https://vnbusiness.vn/tai-khoan-lap-ky-luc-nhung-tien-gui-thanh-toan-sut-giam-nguoi-dan-chuyen-huong-tim-kiem-lai-suat.html) |
| S22 | Over 154.5 million personal customer records checked against biometrics by 24/04/2026; nearly 89% of people aged 15 and over have a bank account | [Thanh tra](https://thanhtra.com.vn/tai-chinh-701717FFD/ty-le-nguoi-dan-co-tai-khoan-ngan-hang-dat-gan-89-thanh-toan-so-ngan-hang-but-pha-manh-49ad318e5.html) |
| S23 | Ho Chi Minh City, 01/06/2026: a caller posing as social insurance staff guided a woman through **many transfers** to "complete a public service"; nearly 600 million đồng lost within a short time. Lai Châu police later arrested 40 suspects. The article does not name the channel | [VTC News](https://vtcnews.vn/la-thu-cam-on-cua-nan-nhan-bi-lua-dao-gan-600-trieu-dong-gui-cong-an-lai-chau-ar1032958.html) |
| S24 | Dĩ An, 21/10/2026: a victim born in 2008, called at about 09:00 by fake police, sold family valuables and made **many transfers** to accounts they named; over 1.98 tỷ đồng lost, reported the same day. The article does not name the channel | [Luật sư Việt Nam](https://lsvn.vn/canh-bao-thu-doan-lua-dao-bat-coc-online-nham-vao-nguoi-tre-a181921.html) |
| S25 | Minh Hòa police, Phú Thọ (2026), asked banks to watch for five transfer reasons ("verify the account", "prove assets", "investigation fee", "safe account", "serve the investigation") and for customers who are anxious, constantly on the phone or following someone's instructions, in a hurry, or withdrawing most of their savings for an unfamiliar account. These match our signals | [Người Quan Sát](https://nguoiquansat.vn/cong-an-yeu-cau-ngan-hang-trinh-bao-neu-nguoi-dan-chuyen-khoan-5-noi-dung-sau-315597.html) |
| S26 | Chống Lừa Đảo (founded 27/12/2020, social enterprise): free checks of links, phone numbers, bank accounts, emails and crypto wallets; browser extension; community reports verified by experts. Its dashboard showed 23,280,647 malicious sites on 25/12/2026. **Its terms allow personal, non-commercial use only**, so we use none of its data | [About](https://chongluadao.vn/about), [how it works](https://chongluadao.vn/posts/mechanism), [dashboard](https://chongluadao.vn/database/dashboard), [terms](https://chongluadao.vn/posts/termsofuse) |
| S27 | Chống Lừa Đảo, 04/2026: many reports of apps that fake the displayed phone number; seeing the bank's number does not mean the bank is calling | [Chống Lừa Đảo](https://chongluadao.vn/blog/2026/04/canh-giac-voi-ky-thuat-gia-mao-so-dien-thoai-hien-thi-caller-id-spoofing/) |
| S28 | Scam Signal (UK, GSMA case study, 12/2025): mobile operators give banks a real-time network signal during a transfer. Live at Vodafone, EE and Virgin Media O2, covering 85% of mobile users; "improved detection rates of up to 40%" according to FICO, a partner in the project. In the UK, scams that start by phone are 16% of cases but 36% of losses | [GSMA](https://www.gsma.com/solutions-and-impact/industries/connected-fintech/wp-content/uploads/2026/01/Final-GSMA-Scam-Signal-Case-Study-UK.pdf) |
| S29 | VNPT, Viettel and MobiFone joined the GSMA Open Gateway initiative against online fraud on 15/04/2025. **No source says VNPT offers Scam Signal** | [GSMA](https://www.gsma.com/newsroom/press-release/vietnams-leading-mobile-operators-mobifone-viettel-and-vnpt-collaborate-to-drive-innovation-through-gsma-open-gateway/) |
| S30 | nTrust, free app of the National Cybersecurity Association (2024): checks phone numbers, bank accounts, links and QR codes against a database; users can report | [Hà Tĩnh portal](https://hatinh.gov.vn/vi/bai-viet/ra-mat-phan-mem-phat-hien-so-dien-thoai-tai-khoan-ngan-hang-lua-dao) |
| S31 | ACB (28/05/2026): before a transfer, the app checks the receiving account against SIMO, the police cybersecurity department (A05), NAPAS and ACB's own monitoring. Levels 1 and 2 warn and let the customer continue; level 3 blocks. The article does not mention questions to the customer or an evidence page | [VNBA](https://vnba.org.vn/vi/acb-cung-ngan-hang-nha-nuoc--bo-cong-an-va-napas-cap-nhat-tinh-nang-canh-bao-truoc-khi-giao-dich-21953.htm) |
| S32 | Closest open-source project found on GitHub on 25/12/2026, after nine search phrases: Scam-Shield (MIT, created 07/2026) scores authorised transfers and answers approve, stop-and-ask (a warning by scam type and a short pause) or reject. Its README describes no conversation, no document reading, no counter case. We use none of its code or ideas | [GitHub](https://github.com/sayhakilic61/scam-shield) |
| S33 | Simon Liu of TrustDecision, Singapore FinTech Festival (reported 03/12/2026): a large language model should not make the release-or-block decision today; he favours deterministic models | [The Asian Banker](https://www.theasianbanker.com/updates-and-articles/when-should-banks-intervene-in-a-payment-the-customer-has-authorised) |
| S34 | Law on Artificial Intelligence 134/2025/QH15, passed 10/12/2025, in force 01/03/2026. Article 11(1): providers must make sure users know they are interacting with an AI system. Article 9: high, medium and low risk levels. Article 35: 18 months of transition for finance, only for systems already running before that date | [LuatVietnam, English text](https://static3.luatvietnam.vn/uploaded/vietlawfile/2026/1/law_134_2025_qh15_090126160152.pdf) |

## Main difference

A victim coached to lie does not ask an assistant for help. Starling waits for the customer to ask;
Second Thought starts from the held transfer, inside the Vietnamese waiting period, on AI hosted in Vietnam,
and ends with a human who has the evidence. The full comparison table is in `docs/strategy.md`.

## Never claim

- That SIMO warnings which did not stop a transfer were scams, or any accuracy, delay or saving we have
  not measured. Write targets as "to be set after the first baseline".
- That the idea is new worldwide, or that no Vietnamese bank does it. Say "we found none in public
  sources as of 25/12/2026".
- Interviews or user tests. There were none; the problem is supported by published cases, official data
  and research. Say so, and list user testing with a bank as the first step of round 2.
- That synthetic test results show real-world accuracy.
- Market numbers without a source. Where one is missing, give the formula and mark the input
  `[CẦN NGUỒN]`.
- That VNPT offers Scam Signal, or that we have it. It is a proposed extension for the pilot.
- That VNPT products do more than `docs/competition.md` section 6 says.
