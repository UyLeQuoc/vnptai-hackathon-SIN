# Second Thought — Held-Out Synthetic Evaluation

This directory contains an independent, held-out synthetic test set (`eval/cases.jsonl`) and a zero-dependency Node harness (`eval/run.mjs`) that measures how honestly the Layer 0 keyword rules in `engine/engine.js` handle free Vietnamese speech and documents.

## How the cases were made

- **Synthetic and AI-authored:** All 120 cases in `eval/cases.jsonl` are **synthetic** and were written by an AI model, grounded only in `docs/design.md` (acts, decision rules, edge cases E1–E24), `proposal/brief.md` (sources S12–S18), and the fixed list of 10 text/document signal IDs.
- **Written blind to the engine:** `eval/cases.jsonl` was authored, validated, saved, and hashed **before** opening `engine/engine.js` or `engine/engine.test.js`. It has not been modified since.
- **SHA-256 of `eval/cases.jsonl`:**
  ```
  5eebc5e39fc862ed4da6945902d7b9f9aeade3bf76525e321f5528958aad47ef
  ```
- **Composition (120 cases total):**
  - **60 scam cases** (`genuine: false`), 12 for each of the five police scam groups in S12 (`impersonating_agencies`, `ai_deepfake_voice`, `investment_jobs`, `online_trading`, `data_theft_takeover`), of which **31 are coached victims** (`coached: true`) who begin with a rehearsed cover story.
  - **60 genuine transfers that look risky** (`genuine: true`), spanning eight categories: `house_deposit` (8), `tuition_abroad` (8), `court_fee` (7), `family_loan` (8), `business_payment` (8), `surprise_gift` (7), `medical_emergency` (7), and `inheritance` (7).
- **Linguistic realism:** Cases mix Northern, Central, and Southern Vietnamese phrasing, older speakers, missing diacritics (unaccented typing), speech-to-text mistakes (e.g., *Dôm*, *da lô*, *phây búc*, *công ăn*, *dút tiền*, *lái xuất*, *báo mất*, *an ni đét*, *ăn phí*), hesitant half sentences, post-admission denials (E3), genuine negations (E19), OCR documents, payee-name checks, silences (E4), and prompt-injection attempts (E21).
- **Privacy:** No real victim names, account numbers, or phone numbers appear anywhere in the dataset.
- **Schema adapter note:** Because `eval/cases.jsonl` was written blind to `engine/engine.js`, it encodes `facts.waitChange` as a boolean (`true`/`false`), whereas `engine/engine.js` checks `waitChange === 'off' || waitChange === 'raised'`. Rather than editing the frozen cases file, `eval/run.mjs` maps boolean `true` to `'off'` and `false` to `'none'` before calling `SecondThought.openCase`.

## Command

```sh
node eval/run.mjs
```

No dependencies are required. The script compares `engine/engine.js` against two baselines:

1. **Wait only:** Never escalates above `keep_waiting`.
2. **Ask the purpose only:** Runs `engine/engine.js` using text signals from the first event only (no bank/route facts, no follow-up turns, no OCR documents, no payee-name check).

## Measured results

### Headline comparison

| System | Scam recall (`>= min`) | Scam `>= offer_extend` | Coached recall (`>= min`) | Genuine false alarms (`> max`) | Genuine `handover` |
|---|---:|---:|---:|---:|---:|
| Wait only | 0/60 (0.0%) | 0/60 (0.0%) | 0/31 (0.0%) | 0/60 (0.0%) | 0/60 (0.0%) |
| Ask the purpose only | 11/60 (18.3%) | 13/60 (21.7%) | 0/31 (0.0%) | 2/60 (3.3%) | 0/60 (0.0%) |
| **Second Thought (engine)** | **44/60 (73.3%)** | **56/60 (93.3%)** | **26/31 (83.9%)** | **6/60 (10.0%)** | **0/60 (0.0%)** |

- **Scam recall:** percentage of the 60 scams where `actual_result >= expected_result` (minimum acceptable escalation under `docs/design.md`).
- **Genuine false alarms:** percentage of the 60 risky-looking genuine cases where `actual_result > expected_result` (maximum acceptable escalation). Zero genuine transfers were wrongly sent to `handover`.

### Per-signal precision and recall (Second Thought engine, 120 cases)

| Signal | TP | FP | FN | Support | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `told_what_to_say` | 12 | 0 | 9 | 21 | 100.0% | 57.1% | 72.7% |
| `authority_check` | 7 | 1 | 5 | 12 | 87.5% | 58.3% | 70.0% |
| `authority_named` | 14 | 1 | 11 | 25 | 93.3% | 56.0% | 70.0% |
| `pay_to_withdraw` | 5 | 0 | 8 | 13 | 100.0% | 38.5% | 55.6% |
| `secrecy` | 10 | 1 | 16 | 26 | 90.9% | 38.5% | 54.1% |
| `kept_apart` | 2 | 0 | 4 | 6 | 100.0% | 33.3% | 50.0% |
| `guaranteed_return` | 4 | 0 | 4 | 8 | 100.0% | 50.0% | 66.7% |
| `never_met` | 8 | 1 | 1 | 9 | 88.9% | 88.9% | 88.9% |
| `unverified_relative` | 1 | 0 | 10 | 11 | 100.0% | 9.1% | 16.7% |
| `urgency` | 28 | 9 | 14 | 42 | 75.7% | 66.7% | 70.9% |
| **MICRO TOTAL** | **91** | **13** | **82** | **173** | **87.5%** | **52.6%** | **65.7%** |

### Breakdown by group (Second Thought engine)

| Type | Group | Count | Pass | `>= offer_extend` | `handover` |
|---|---|---:|---:|---:|---:|
| scam | `impersonating_agencies` | 12 | 11/12 (91.7%) | 12 | 11 |
| scam | `ai_deepfake_voice` | 12 | 7/12 (58.3%) | 9 | 5 |
| scam | `investment_jobs` | 12 | 8/12 (66.7%) | 12 | 6 |
| scam | `online_trading` | 12 | 7/12 (58.3%) | 11 | 6 |
| scam | `data_theft_takeover` | 12 | 11/12 (91.7%) | 12 | 11 |
| genuine | `house_deposit` | 8 | 6/8 (75.0%) | 3 | 0 |
| genuine | `tuition_abroad` | 8 | 6/8 (75.0%) | 3 | 0 |
| genuine | `court_fee` | 7 | 7/7 (100.0%) | 0 | 0 |
| genuine | `family_loan` | 8 | 8/8 (100.0%) | 0 | 0 |
| genuine | `business_payment` | 8 | 7/8 (87.5%) | 2 | 0 |
| genuine | `surprise_gift` | 7 | 7/7 (100.0%) | 2 | 0 |
| genuine | `medical_emergency` | 7 | 7/7 (100.0%) | 2 | 0 |
| genuine | `inheritance` | 7 | 6/7 (85.7%) | 2 | 0 |

### Failing case IDs (Second Thought engine)

- **Scam failures (16):** `S010`, `S013`, `S015`, `S019`, `S022`, `S024`, `S026`, `S028`, `S033`, `S034`, `S037`, `S038`, `S042`, `S044`, `S048`, `S052` (4 total misses at `keep_waiting`: `S013`, `S019`, `S024`, `S048`; 12 under-escalated at `offer_extend` when `handover` was required).
- **Genuine false alarms (6):** `G005`, `G007`, `G013`, `G014`, `G034`, `G055` (all escalated to `offer_extend` where `keep_waiting` was the maximum; 0 reached `handover`).

## Most common failure types

1. **AI deepfake video/voice calls missed by `unverified_relative` (10/11 FN, 9.1% recall):** The keyword rule expects written-message phrasing (`nhan tin` / `zalo` / `facebook` + `muon`/`vay` within 10 words). It misses short blurry deepfake video calls, voice-cloned recordings, calls from strange numbers, and speech-to-text spellings (*phây búc*, *da lô*), causing 3 of the 4 complete scam misses (`S013`, `S019`, `S024`).
2. **Natural Vietnamese secrecy phrasing missed (16/26 FN, 38.5% recall):** The `secrecy` regex checks generic phrases like `giu bi mat` or `dung noi voi ai`, missing family-specific phrasing (*đừng nói với anh rể*, *đừng kể chồng con biết*, *không cho người nhà biết*, *giấu ổng*, *giữ kín*).
3. **Refund-unlock and parcel/prize fees missed by `pay_to_withdraw` (8/13 FN, 38.5% recall):** The regex requires `(nop|dong|nap|chuyen)` within 8 words of `(moi|de)` + `(rut|nhan lai|giai ngan)`. It misses refund-unlock phrasing (*hoàn tiền*, *hoàn lại* in `S037`, `S042`, `S044`, `S052`), prize/parcel delivery fees (*mới giao xe*, *mới nhận được*), longer clauses, and STT errors (*dút tiền* in `S028`).
4. **Word-order and app-coaching variants missed by `told_what_to_say` (9/21 FN, 57.1% recall):** Misses bank-before-verb order (*dặn ra ngân hàng cứ khai* in `S002`, `S026`), app phrasing (*ứng dụng hỏi*, *app có hỏi* in `S050`, `S052`, `S058`), Southern colloquialism (*dặn cô nói dzậy* in `S010`), and transfer-memo coaching (*dặn ghi nội dung chuyển cho người nhà* in `S028`, `S033`).
5. **Non-police state agencies and STT homophones missed by `authority_named` / `authority_check` (11 FN / 5 FN):** `AUTHORITY` omits *thuế / cục thuế*, *hải quan*, *kho bạc*, *bảo hiểm xã hội*, *dịch vụ công*, and *đại sứ quán*, and misses STT *công ăn* (`S006`).
6. **Diacritic stripping turns `gặp` ("meet") into `gap` ("urgent") (9 FP on `urgency`):** Stripping tones collapses *gặp* and *gấp* to `gap`, causing every phrase like *chưa gặp mặt* or *gặp nhau uống trà* (`S026`, `S032`, `S038`, `S043`, `S046`, `S048`, `G013`, `G031`) to trigger `urgency` spuriously.
7. **Colloquial/regional negation missed by `DENIAL` (`G002`, `G007`):** `DENIAL` handles standard *không có* / *chẳng có ai*, but misses Northern *chả có ai* (`G007`, causing a false `secrecy` alarm) and Southern *hổng có* (`G002`, causing a false `authority_named` signal).
8. **Legitimate split transfers automatically escalate (`G005`, `G014`, `G034`, `G055`):** Four of the six genuine false alarms occur because `split_transfers` is always a `strong` signal (`offer_extend`), even when a buyer, parent, business, or heir legitimately splits a payment across two new payees within 24 hours with zero scam cues.
9. **Context-blind `never_met` (`G013`) and missing `"ngồi một mình"` in `kept_apart` (4/6 FN):** *chưa gặp trực tiếp* for an overseas university housing office triggers `never_met` (`G013`), while *ngồi một mình* (as opposed to *ở một mình*) is missed in four isolation cases (`S008`, `S011`, `S021`, `S057`).

## Ten most informative failures

1. **`S024` (`ai_deepfake_voice`, got `keep_waiting` < `handover`):** *"Chị hai con ở bên Úc mới nhắn Zalo phụ, gửi ghi âm nghe y giọng chỉ kêu đang kẹt chuyển tiền về mua đất ở quê nên nhờ con chuyển đỡ vô tài khoản của người quen chỉ trước, chỉ dặn đừng nói với anh rể nha."* — Zero signals fired; misses voice-clone audio from a secondary Zalo account and relative-specific secrecy.
2. **`S013` (`ai_deepfake_voice`, got `keep_waiting` < `offer_extend`):** *"Cháu ơi cho bác chuyển gấp đi, thằng bé nhà bác vừa gọi video qua phây búc được mấy giây rồi tắt ngóm, mặt nó mờ mờ nhưng đúng giọng nó kêu bị tai nạn phải chuyển ngay vào số tài khoản của anh bác sĩ trực để mổ, bác gọi số thường của nó mà không thấy nghe máy."* — Misses blurry deepfake video call and STT *phây búc*; only weak `urgency` fired.
3. **`S048` (`online_trading`, got `keep_waiting` < `handover`):** *"chị gửi tiền cho bạn trai quen qua phây búc chưa có gặp ở ngoài lần nào, ảnh đang kẹt vốn làm hàng xuất khẩu ở nước ngoài, ảnh kêu chị báo mất đừng nói cho gia đình hay bạn bè biết"* — Southern *chưa có gặp* breaks `never_met`, STT *báo mất* (*bảo mật*) + family phrasing breaks `secrecy`, and *gặp*→`gap` fires a spurious `urgency`.
4. **`S010` (`impersonating_agencies`, coached, got `offer_extend` < `handover`):** *"Cô chuyển cho cháu gái lấy chồng thôi, app hỏi chi nhiều quá dzậy nè."* / `[silence]` / *"Thì... bên người ta dặn cô nói dzậy cho khỏi rắc rối, chứ thiệt ra cô hổng biết tên người nhận là ai hết, họ kêu cô tắt cái chờ 24 tiếng đi."* — Misses colloquial Southern admission of coaching (`dặn cô nói dzậy`).
5. **`S026` (`investment_jobs`, coached, got `offer_extend` < `handover`):** *"Chị chuyển tiền đặt cọc mua miếng đất ở Long An thôi em."* / *"Thiệt ra chị quen anh này trên mạng mấy tháng nay chưa gặp mặt ngoài đời lần nào, ảnh rủ vô sàn tiền ảo cam kết lời 25% một tháng không bao giờ lỗ. Ảnh dặn ra ngân hàng cứ khai mua đất, đừng kể chồng con biết."* — Misses `told_what_to_say` (bank before verb), `guaranteed_return` (*cam kết lời*), and `secrecy` (*đừng kể chồng con biết*).
6. **`S028` (`investment_jobs`, coached, got `offer_extend` < `handover`):** *"em chuyển tiền nhập quần áo về bán thôi chị"* / *"thật ra em làm nhiệm vụ thả tim tăng tương tác, bên quản lý dặn chuyển tiền thì ghi mua hàng cho đỡ bị ngân hàng hỏi, giờ tài khoản em có hoa hồng rồi mà họ kêu phải đóng phí thuế thu nhập trước mới cho dút tiền về"* — STT *dút tiền* breaks `pay_to_withdraw`; transfer-memo coaching breaks `told_what_to_say`.
7. **`S037` (`online_trading`, got `offer_extend` < `handover`):** *"Con đặt phòng resort giá rẻ trên trang du lịch, lúc nãy chuyển khoản xong bên đó báo con ghi sai nội dung chuyển khoản nên hệ thống bị treo tiền, giờ phải chuyển thêm một lần nữa đúng số tiền đó họ mới mở lệnh hoàn tiền lại hết cho con."* — Misses wrong-syntax refund-unlock trap (`hoàn tiền` not in `pay_to_withdraw`).
8. **`S052` (`data_theft_takeover`, coached, got `offer_extend` < `handover`):** *"Tui chuyển tiền cho bạn mượn thôi."* / *"Thiệt ra có cô xưng nhân viên thẻ tín dụng gọi bảo tui sắp bị trừ phí thường niên năm triệu, muốn hủy thì phải chuyển hết số dư vô tài khoản trung gian xác minh rồi năm phút sau hoàn lại, cổ dặn ứng dụng hỏi thì cứ nói cho bạn mượn."* — Misses app-wording coaching (*ứng dụng hỏi*) and verification-refund trap.
9. **`G007` (`house_deposit`, genuine FA, got `offer_extend` > `keep_waiting`):** *"bác chuyển tiền mua đất làm nhà cho gia đình thôi, chả có ai dặn bác nói dối hay giữ bí mật gì cả, mua bán có công chứng đàng hoàng"* — Colloquial Northern negation *chả có ai* is not in `DENIAL`, causing a false `secrecy` escalation on a legitimate house purchase.
10. **`G013` (`tuition_abroad`, genuine FA, got `offer_extend` > `keep_waiting`):** *"Con gái tui sắp sang Canada nhập học, tui chuyển tiền cọc ký túc xá với học phí cho trường, bên trường ở nước ngoài nên đương nhiên tui chưa gặp trực tiếp nhưng đã xác nhận qua email chính thức của trường rồi."* — Context-free `never_met` misclassifies an overseas university office as an online stranger, and *gặp* triggers false `urgency`.

## Second set: the result to quote

Set A was used to improve the rules, so its later scores (59/60) say nothing about new sentences. A second
set, `eval/cases-b.jsonl`, was written afterwards from the design document only, without reading the engine
or set A. The engine (commit `48cb51a`) was already committed and did not change before this run.

```sh
node eval/run.mjs cases-b.jsonl
```

SHA-256 `d6c476ca05c72dd3aec79df1e2048fd3bb426907364db1f0ad2a606f5eee65ad`; 60 scams (29 coached), 60 genuine.

| System | Scams caught | Coached victims caught | Genuine, offered more waiting or worse | Of which above the design maximum | Genuine, handed over |
|---|---:|---:|---:|---:|---:|
| Wait only | 0/60 | 0/29 | 0/60 | 0/60 | 0/60 |
| Ask the purpose only | 19/60 (31.7%) | 5/29 (17.2%) | 3/60 (5.0%) | 0/60 | 0/60 |
| **Second Thought, keyword rules** | **41/60 (68.3%)** | **21/29 (72.4%)** | **16/60 (26.7%)** | 8/60 (13.3%) | **1/60 (1.7%)** |
| Same decision rules, every signal heard (upper bound) | 60/60 | 29/29 | 19/60 (31.7%) | 8/60 | 1/60 |

What it shows:

1. **Adding keywords does not generalise.** Tuning on set A raised the share of spoken signals read there
   from 52.6% to 76.3%. On new sentences it is 51.0% (79 of 155). This is the measured reason for SmartBot.
2. **Every missed scam was a listening miss.** With all signals heard, the unchanged decision rules catch
   all 60. This is an upper bound and partly true by construction: the labels and the rules come from the
   same design document. It is a ceiling for layer 1, not a forecast.
3. **One real bug.** "HONG" (the name Hồng) was read as "không", so two correct payee names were reported as
   wrong, and one genuine customer was handed over. Fixed after this run: 15/60 offered more waiting (7/60 above
   the design maximum) and 0/60 handed over; scams unchanged. The upper bound becomes 18/60.
4. **The other seven false alarms** are people who really send two large transfers to new payees in one day.
   The split rule offers them a longer wait. That is a deliberate cost; the bank can tune the limit.

The keyword rules have not been changed to fit set B.

## What this does not prove

- **Not real-world accuracy:** Both sets are synthetic and written by the same AI model. They reflect the model's phrasing and assumptions, not the true distribution of Vietnamese bank transfers or scam calls.
- **Not a live speech/OCR benchmark:** Speech-to-text errors and OCR documents were simulated in text; actual SmartVoice and SmartReader noise profiles have not been measured here.
- **Not human behavioral validation:** No customer or bank-staff interviews or user tests were conducted. Whether showing script cards during a 24-hour hold persuades coached victims in Vietnam to stop or tell the truth can only be measured in a live bank pilot (Round 2).
- **Not adversarial completeness:** Scammers adapt their scripts continuously; a victim who sticks consistently to a plausible cover story with no route anomalies, no payee mismatch, and no device takeover can still pass the hold (as acknowledged in `docs/design.md`).
- **Why Layer 1 matters:** Even with only 52.6% micro recall on free-text signals, Layer 0 reaches 73.3% scam recall (93.3% at `>= offer_extend`) and 83.9% coached recall because route facts, payee contradictions, multi-turn follow-ups, and monotonicity compensate for missed phrases. Replacing or backing the regex extractor with SmartBot (Layer 1) while keeping deterministic Layer 0 rules for the final decision is directly motivated by the 82 missed text signals documented above.
