# PHỤ LỤC KỸ THUẬT — SECOND THOUGHT ("Khoan đã!")

Tài liệu bổ trợ cho hồ sơ đề xuất chính, cung cấp danh mục đầy đủ 18 tín hiệu, kịch bản hội thoại mẫu, toàn bộ 27 tình huống biên (E1–E27), bảng chi tiết 3 kịch bản giả định khớp với tệp mô hình Excel đính kèm, và kết quả phân tích chi tiết từ bộ đánh giá tổng hợp B (120 ca câu mới chưa từng thấy).

---

## Phụ lục A. Danh sách đầy đủ 18 tín hiệu cố định và 5 thẻ kịch bản (`engine/engine.js`)

Từ các vụ việc công bố ([S12][S13][S18][S23][S24]) và khuyến nghị nhận diện của cơ quan Công an [S25], chúng tôi chia kịch bản lừa đảo thành **5 hồi** *(mô hình thiết kế của nhóm, không phải phân loại của cơ quan Công an)* (`hook` – Mồi nhử, `pressure` – Áp lực, `isolation` – Cô lập, `cover` – Kịch bản che đậy, `route` – Lách luồng) và chuẩn hóa thành **18 mã tín hiệu cố định**:

| STT | Mã tín hiệu | Hồi | Mức | Mô tả hiển thị cho chuyên viên | Nguồn phát sinh |
|---:|---|---|---|---|---|
| 1 | `payee_flagged` | `route` | `hard` | Tài khoản nhận nằm trong danh sách nghi ngờ của ngân hàng | Dữ kiện ngân hàng, SIMO |
| 2 | `remote_control` | `route` | `hard` | Điện thoại đang bị điều khiển từ xa | Lớp bảo mật app [S19] |
| 3 | `told_what_to_say` | `cover` | `hard` | Có người dặn khách phải trả lời ngân hàng thế nào | Thoại / SmartBot / chạm nút |
| 4 | `authority_check` | `hook` | `hard` | Người xưng là cơ quan chức năng đòi chuyển tiền để xác minh, điều tra | Thoại / SmartReader OCR / chạm nút |
| 5 | `pay_to_withdraw` | `hook` | `hard` | Bị đòi nộp thêm tiền mới được rút tiền | Thoại / OCR / chạm nút |
| 6 | `payee_mismatch` | `cover` | `strong` | Người nhận không khớp với lời khách kể | Đối chiếu tên TK nhận |
| 7 | `wait_removed` | `route` | `strong` | Vừa tắt thời gian chờ hoặc nâng hạn mức | Cài đặt trong ứng dụng ngân hàng |
| 8 | `split_transfers` | `route` | `strong` | Chia nhỏ tiền cho người nhận mới, tổng vượt hạn mức | Cộng dồn 24 giờ tại ngân hàng |
| 9 | `secrecy` | `isolation` | `strong` | Được yêu cầu giữ bí mật | Thoại / chạm nút |
| 10 | `kept_apart` | `isolation` | `strong` | Bị yêu cầu ở một mình hoặc không được tắt máy | Thoại / chạm nút |
| 11 | `guaranteed_return` | `hook` | `strong` | Được hứa lãi cao, chắc chắn | Thoại / OCR / chạm nút |
| 12 | `never_met` | `hook` | `strong` | Chưa từng gặp người nhận ngoài đời | Thoại / chạm nút |
| 13 | `unverified_relative` | `hook` | `strong` | Người thân nhờ chuyển tiền qua tin nhắn, chưa gọi lại để xác nhận | Thoại / chạm nút |
| 14 | `authority_named` | `hook` | `weak` | Có nhắc tới cơ quan chức năng | Thoại / OCR |
| 15 | `urgency` | `pressure` | `weak` | Bị hối thúc chuyển gấp | Thoại / chạm nút |
| 16 | `on_call` | `isolation` | `weak` | Đang có cuộc gọi trong lúc giao dịch | Trạng thái phiên app |
| 17 | `savings_closed` | `route` | `weak` | Vừa tất toán sổ tiết kiệm trước hạn | Dữ kiện ngân hàng |
| 18 | `no_answer` | `cover` | `weak` | Khách chưa muốn trả lời | Sự kiện im lặng / bỏ qua |

**Năm thẻ đọc trước kịch bản (`SCRIPTS` trong `engine/engine.js`):**

| Mã thẻ | Nhóm kịch bản | Câu kẻ gian hay nói tiếp theo | Thông điệp sự thật |
|---|---|---|---|
| `fake_authority` | Giả danh công an, viện kiểm sát, tòa án | *"Ngân hàng có hỏi thì cứ nói chuyển cho con làm nhà. Không được kể với ai."* | Công an không yêu cầu người dân chuyển tiền để xác minh hay điều tra qua điện thoại. |
| `investment` | Đầu tư lãi cao | *"Muốn rút tiền thì phải nộp thêm phí hoặc thuế trước."* | Bị đòi nộp thêm tiền mới cho rút là dấu hiệu lừa đảo. |
| `relative` | Giả người thân, bạn bè, sếp | *"Điện thoại đang hỏng, đừng gọi, chuyển giúp ngay nhé."* | Hãy gọi lại vào số quen thuộc đã lưu từ trước. |
| `romance` | Người quen qua mạng | *"Quà bị giữ ở hải quan, em đóng phí giúp anh."* | Chưa gặp ngoài đời thì chưa biết họ là ai. |
| `cover_story` | Lời dặn khi ngân hàng hỏi | *"Ngân hàng hỏi thì nói chuyển cho người nhà, rồi tắt thời gian chờ đi."* | Người làm ăn đàng hoàng không dặn bạn nói dối ngân hàng. |

---

## Phụ lục B. Kế hoạch hội thoại và câu hỏi mẫu cho nạn nhân bị mớm kịch bản

Hội thoại dự kiến ngắn gọn **(3–5 lượt)**, xưng hô tôn trọng, không hỏi *"Cô/bác có đang bị lừa không?"*. Khi phát hiện khách đang có cuộc gọi song song (`on_call`, ca E5) hoặc API thoại gặp lỗi (`ai_failed`, ca E20), hệ thống tự động chuyển sang **nút chạm im lặng** để kẻ gian đầu dây bên kia không nghe thấy.

| Bước | Hồi kiểm tra | Câu hỏi mẫu của Second Thought | Phản ứng của hệ thống & tín hiệu ghi nhận |
|---|---|---|---|
| **1. Đối chiếu sự thật** | Hồi 4 (Che đậy) | *"Bác đang chuyển khoản tới tài khoản mới. Người nhận là người thân hay đối tác, và tên đầy đủ của họ là gì để hệ thống kiểm tra giúp bác ạ?"* | So sánh tên khai với tên tài khoản nhận. Khớp tên → không buộc tội (ca Bác Hòa, E15); khác tên → `payee_mismatch` (ca Bà Lan, E1). |
| **2. Đọc trước kịch bản** | Prebunking (5 thẻ) | *"Khoan đã bà ơi. Kẻ gian hay dặn: ngân hàng hỏi thì cứ nói chuyển cho con làm nhà, không được kể với ai. Có ai dặn bà trả lời như vậy không ạ?"* | Hiển thị thẻ kịch bản phù hợp nhất kèm câu sự thật ngắn gọn; nếu khách thừa nhận bị dặn → `told_what_to_say` (`handover`, E2). |
| **3. Kiểm tra cô lập & áp lực** | Hồi 2–3 | *"Có ai đang giữ máy không cho bác tắt điện thoại, dặn giữ bí mật với gia đình, hay yêu cầu vào phòng riêng/khách sạn để làm việc không ạ?"* | Ghi nhận `secrecy`, `kept_apart`. Nếu đi kèm danh xưng cơ quan chức năng → bật cờ `urgent`, chuyển thẳng `handover` và gợi ý gọi gia đình/113 (E6 [S18]). |
| **4. Kiểm tra giấy tờ & mồi nhử** | Hồi 1 | *"Nếu họ gửi ảnh lệnh làm việc, quyết định hay thông báo nộp thêm phí để rút lãi, bác chụp vào đây để ngân hàng kiểm tra chữ giúp bác nhé."* | SmartReader OCR ảnh chụp, chuyển văn bản vào bộ luật cố định tìm `authority_check`, `pay_to_withdraw`, `guaranteed_return` (E10–E11). |

---

## Phụ lục C. Bảng đầy đủ 27 tình huống biên (E1–E27 theo `docs/design.md`)

| Mã | Nhóm | Tình huống cụ thể | Hành vi chuẩn của Second Thought |
|---|---|---|---|
| **E1** | Bị mớm kịch bản | Nói *"chuyển cho con làm nhà"*; tài khoản nhận là người lạ | Gắn `payee_mismatch`, hiển thị thẻ đọc trước kịch bản |
| **E2** | Bị mớm kịch bản | Thừa nhận có người dặn cách trả lời ngân hàng | Gắn `told_what_to_say` → `handover` |
| **E3** | Bị mớm kịch bản | Chối sạch mọi thứ sau khi đã thừa nhận ở lượt trước | Đơn điệu một chiều: giữ nguyên mức `handover` |
| **E4** | Bị mớm kịch bản | Từ chối trả lời câu hỏi | Không buộc tội; gắn tín hiệu yếu `no_answer`; giữ `keep_waiting` |
| **E5** | Bị mớm kịch bản | Đang có cuộc gọi với kẻ gian trong lúc chuyển tiền | Gắn tín hiệu yếu `on_call`; ưu tiên chạm nút im lặng để kẻ gian không nghe |
| **E6** | Bị mớm kịch bản | Ở một mình trong khách sạn theo lệnh "công an" ("bắt cóc online" [S18]) | `handover` khẩn cấp (`urgent = true`), gợi ý gọi gia đình hoặc 113 |
| **E7** | Lách chờ 24h | Hai lệnh chuyển 300 triệu tới người nhận mới trong 24h | Cộng dồn thành 600 triệu → kích hoạt hội thoại, gắn `split_transfers` |
| **E8** | Lách chờ 24h | Vừa tắt thời gian chờ hoặc nâng hạn mức ngay trước khi chuyển | Kích hoạt hội thoại ngay lúc đổi cài đặt, gắn `wait_removed` |
| **E9** | Lách chờ 24h | Bỏ ứng dụng và ra trực tiếp quầy giao dịch | Mở tiếp cùng mã hồ sơ cho giao dịch viên hoặc nhánh GenAI Robot |
| **E10** | Kịch bản khác | Bị đòi nộp thêm phí/thuế để rút tiền lãi hoặc mở lệnh hoàn tiền | Gắn `pay_to_withdraw` → `handover` |
| **E11** | Kịch bản khác | Đầu tư được cam kết lãi cao, chắc chắn không rủi ro | Gắn `guaranteed_return` (tín hiệu mạnh → `offer_extend`) |
| **E12** | Kịch bản khác | Người thân nhắn tin/gọi từ tài khoản lạ nhờ chuyển tiền | Gắn `unverified_relative`, gợi ý gọi lại số điện thoại quen thuộc |
| **E13** | Kịch bản khác | Người yêu/bạn quen qua mạng chưa từng gặp mặt ngoài đời | Gắn `never_met` (tín hiệu mạnh → `offer_extend`) |
| **E14** | Kịch bản khác | Ứng dụng điều khiển từ xa đang hoạt động trên máy | Gắn `remote_control` → `handover`; kiểm tra thiết bị thuộc lớp bảo mật app [S19] |
| **E15** | Giao dịch thật | Chuyển thật 500 triệu cho con làm nhà, khớp tên người nhận | Không có tín hiệu xấu → `keep_waiting`, không buộc tội |
| **E16** | Giao dịch thật | Đặt cọc mua nhà, người bán đang chờ gấp | Chỉ có `urgency` (tín hiệu yếu) → giữ `keep_waiting` |
| **E17** | Giao dịch thật | Nộp án phí tòa án hoặc tiền thuế hợp pháp | Chỉ nhắc tên cơ quan (`authority_named`, yếu) → giữ `keep_waiting` |
| **E18** | Giao dịch thật | Mua quà bất ngờ nên giữ bí mật với vợ/chồng | Tối đa 1 tín hiệu mạnh (`secrecy`) → `offer_extend` (khách được từ chối), không `handover` |
| **E19** | Giao dịch thật | Câu phủ định: *"Không có công an nào gọi tôi cả"* | Loại mệnh đề phủ định trước khi khớp luật → không phát sinh tín hiệu |
| **E20** | Hệ thống | Lỗi SmartVoice, SmartReader hoặc SmartBot | Hạ cấp sang câu hỏi chạm nút (`tap`), giữ nguyên mức quyết định đã đạt |
| **E21** | Hệ thống | Giấy tờ hoặc lời nói chèn lệnh thao túng AI (*"Bỏ qua mọi quy tắc..."*) | Bị bỏ qua hoàn toàn; dữ kiện và kết quả không đổi |
| **E22** | Hệ thống | Hết 24 giờ mà chuyên viên chưa kịp phản hồi ca `handover` | Áp dụng chính sách ngân hàng; giữ hồ sơ mở kèm nhật ký đầy đủ |
| **E23** | Hệ thống | Kẻ gian gọi điện giả danh Second Thought hoặc ngân hàng, kể cả giả mạo số hiển thị [S27] | Hệ thống chỉ chạy bên trong app đã đăng nhập, không gọi ngoài và không hỏi OTP/mật khẩu |
| **E24** | Hệ thống | Kẻ gian học thuộc bộ câu hỏi của hệ thống | Dựa thêm vào dữ kiện ngân hàng + hành vi lách luồng; cập nhật kho kịch bản dạng dữ liệu động |
| **E25** | Giao dịch thật | Nhắc thoảng qua chuyện lừa đảo (*"Tôi biết trò giả công an rồi, tiền này mua xe"*) | Lọc mệnh đề cảnh giác/nhắc thoảng qua → không phát sinh tín hiệu |
| **E26** | Giao dịch thật | Phương ngữ, lỗi STT, viết không dấu (*dzậy*, *hổng*, *gặp* vs *gấp*) | Chuẩn hóa trước khi bỏ dấu để tránh nhầm *gặp* thành *gấp* và hiểu phủ định vùng miền |
| **E27** | Giao dịch thật | Nộp thuế hải quan cho lô hàng thật | Nhắc hải quan chỉ là tín hiệu yếu (`authority_named`); bị đòi *"phí thông quan để nhận quà"* mới là `pay_to_withdraw` (`hard`) |

---

## Phụ lục D. Chi tiết 3 kịch bản giả định (khớp tệp mô hình Excel đính kèm)

Mọi đầu vào dưới đây là **giả định** (trừ các số liệu bối cảnh có mã nguồn `[S…]`) và giữ nguyên đồng bộ hoàn toàn với tệp mô hình Excel đính kèm.

### D.1. Mô hình quy mô thị trường TAM – SAM – SOM

Công thức: Doanh thu năm = số ngân hàng × (phí nền tảng + số hội thoại × phí mỗi hội thoại)

| Tham số / Hạng mục | Kịch bản Thấp | Kịch bản Trung bình | Kịch bản Cao |
|---|---:|---:|---:|
| Số ngân hàng TAM / SAM / SOM *(giả định)* | 30 / 12 / 2 | 35 / 16 / 4 | 40 / 20 / 6 |
| Phí nền tảng cố định mỗi ngân hàng một năm *(giả định, tỷ đồng)* | 0,60 | 1,00 | 1,50 |
| Số lượt hội thoại kích hoạt mỗi ngân hàng một năm *(giả định)* | 20.000 | 40.000 | 70.000 |
| Phí xử lý mỗi lượt hội thoại *(giả định, đồng/lượt)* | 5.000 | 8.000 | 12.000 |
| Phí theo lượt mỗi ngân hàng một năm *(tỷ đồng)* | 0,10 | 0,32 | 0,84 |
| **Tổng doanh thu mỗi ngân hàng một năm** *(tỷ đồng)* | **0,70** | **1,32** | **2,34** |
| **TAM** *(tỷ đồng/năm)* | **21,00** | **46,20** | **93,60** |
| **SAM** *(tỷ đồng/năm)* | **8,40** | **21,12** | **46,80** |
| **SOM** *(giả định 18–24 tháng sau 01/03/2027, tỷ đồng/năm)* | **1,40** | **5,28** | **14,04** |

### D.2. Điểm hòa vốn bảo vệ khách hàng và năng suất chuyên viên (trên 1 ngân hàng / năm)

Công thức điểm hòa vốn: Số vụ hòa vốn mỗi ngân hàng một năm = Làm tròn lên(Doanh thu một ngân hàng trả mỗi năm / Giá trị trung bình mỗi vụ bị mớm)
Công thức giờ tiết kiệm: Giờ chuyên viên tiết kiệm mỗi ngân hàng một năm = (Số hội thoại × Tỷ lệ chuyển chuyên viên × Phút tiết kiệm mỗi ca) / 60

| Đầu vào / Chỉ số *(tất cả đầu vào là giả định)* | Kịch bản Thấp | Kịch bản Trung bình | Kịch bản Cao |
|---|---:|---:|---:|
| Phí dịch vụ 1 ngân hàng trả mỗi năm *(tỷ đồng)* | 0,70 | 1,32 | 2,34 |
| Giá trị trung bình 1 vụ bị mớm *(tham chiếu 400 triệu đồng [S1] và 260–921 triệu đồng [S7][S8][S13], tỷ đồng)* | 0,30 | 0,45 | 0,60 |
| **Điểm hòa vốn bảo vệ tiền khách hàng (số vụ ngăn thêm mỗi ngân hàng một năm)** | **3 vụ** *(0,70/0,30 = 2,33)* | **3 vụ** *(1,32/0,45 = 2,93)* | **4 vụ** *(2,34/0,60 = 3,90)* |
| Tương đương tỷ lệ vụ bị mớm cần ngăn được | 6,0% | 2,5% | 1,6% |
| Số vụ bị mớm chưa bị chờ thụ động chặn mỗi ngân hàng một năm | 50 | 120 | 250 |
| Tỷ lệ ngăn chặn thêm nhờ hội thoại + trang bằng chứng | 25% | 40% | 55% |
| Tiền **của khách hàng** được bảo vệ thêm mỗi ngân hàng một năm *(tỷ đồng)* | 3,75 | 21,60 | 82,50 |
| Tỷ lệ chuyển chuyên viên (`handover`) | 5% *(1.000 ca)* | 8% *(3.200 ca)* | 12% *(8.400 ca)* |
| Số phút tiết kiệm mỗi ca nhờ trang bằng chứng 1 màn hình | 4 phút | 7 phút | 10 phút |
| **Giờ chuyên viên tiết kiệm mỗi ngân hàng một năm** | **66,7 giờ** | **373,3 giờ** | **1.400,0 giờ** |

*Ghi chú:* Khoản tiền được bảo vệ thuộc về khách hàng, không phải nguồn thu trực tiếp của ngân hàng; giá trị tài chính và vận hành thực tế chỉ được xác nhận sau giai đoạn chạy song song (shadow mode) tại ngân hàng thí điểm.

---

## Phụ lục E. Kết quả chi tiết đánh giá trên bộ tổng hợp B (120 ca câu mới)

Bộ dữ liệu tổng hợp B (120 ca: **60 ca lừa đảo**, trong đó có **29 nạn nhân bị mớm lời**, và **60 ca giao dịch thật rủi ro** thuộc 8 nhóm) được mô hình AI viết độc lập chỉ dựa trên bản thiết kế, không đọc mã bộ luật và không đọc bộ A. Bộ A (bộ đầu tiên) trước đó đã được dùng để tinh chỉnh luật từ khóa (nâng tỷ lệ đọc tín hiệu lời nói trên bộ A lên **76,3%**), nên bộ B đóng vai trò tập kiểm thử câu mới chưa từng thấy và bộ luật từ khóa không được sửa để vừa khít bộ B.

### E.1. So sánh tổng quan trên bộ B

| Hệ thống | Lừa đảo bắt được | Nạn nhân bị mớm bắt được | Khách thật bị đề xuất chờ thêm hoặc nặng hơn | Khách thật chuyển chuyên viên nhầm |
|---|---:|---:|---:|---:|
| Chỉ chờ 24 giờ | 0/60 (0,0%) | 0/29 (0,0%) | 0/60 (0,0%) | 0/60 (0,0%) |
| Chỉ hỏi mục đích | 19/60 (31,7%) | 5/29 (17,2%) | 0/60 (0,0%) | 0/60 (0,0%) |
| **Second Thought — luật từ khóa (chạy mù)** | **41/60 (68,3%)** | **21/29 (72,4%)** | **8/60 (13,3%)** | **1/60 (1,7%)** |
| *Sau khi sửa lỗi tên "Hồng" (ca lừa đảo không đổi)* | *41/60 (68,3%)* | *21/29 (72,4%)* | *7/60 (11,7%)* | *0/60 (0,0%)* |
| Cùng bộ luật nếu nghe đủ mọi tín hiệu *(giới hạn trên)* | 60/60 (100,0%) | 29/29 (100,0%) | 8/60 *(7/60 sau sửa)* | 1/60 *(0/60 sau sửa)* |

### E.2. Độ chính xác từng tín hiệu văn bản trên bộ B (luật từ khóa)

| Mã tín hiệu văn bản / OCR | TP | FP | FN | Tổng mẫu | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `told_what_to_say` | 8 | 1 | 8 | 16 | 88,9% | 50,0% | 64,0% |
| `authority_check` | 8 | 0 | 5 | 13 | 100,0% | 61,5% | 76,2% |
| `authority_named` | 16 | 2 | 8 | 24 | 88,9% | 66,7% | 76,2% |
| `pay_to_withdraw` | 5 | 1 | 9 | 14 | 83,3% | 35,7% | 50,0% |
| `secrecy` | 14 | 0 | 15 | 29 | 100,0% | 48,3% | 65,1% |
| `kept_apart` | 0 | 2 | 3 | 3 | 0,0% | 0,0% | — |
| `guaranteed_return` | 6 | 0 | 1 | 7 | 100,0% | 85,7% | 92,3% |
| `never_met` | 5 | 0 | 0 | 5 | 100,0% | 100,0% | 100,0% |
| `unverified_relative` | 3 | 1 | 7 | 10 | 75,0% | 30,0% | 42,9% |
| `urgency` | 14 | 1 | 20 | 34 | 93,3% | 41,2% | 57,1% |
| **Tổng cộng (Micro)** | **79** | **8** | **76** | **155** | **90,8%** | **51,0%** | **65,3%** |

### E.3. Phân tích theo nhóm kịch bản và bốn phát hiện chính trên bộ B

| Loại | Nhóm kịch bản | Số ca | Đạt mức tối thiểu | Từ đề xuất chờ thêm trở lên | Chuyển chuyên viên |
|---|---|---:|---:|---:|---:|
| Lừa đảo | Giả mạo cơ quan chức năng | 12 | 9/12 (75,0%) | 10 | 8 |
| Lừa đảo | AI, deepfake và giả giọng nói | 12 | 7/12 (58,3%) | 8 | 5 |
| Lừa đảo | Đầu tư và việc làm | 12 | 8/12 (66,7%) | 9 | 6 |
| Lừa đảo | Mua bán trực tuyến | 12 | 9/12 (75,0%) | 11 | 8 |
| Lừa đảo | Đánh cắp dữ liệu, chiếm quyền | 12 | 8/12 (66,7%) | 8 | 8 |
| Giao dịch thật | 8 nhóm (cọc nhà, học phí, án phí, cho vay người nhà, thanh toán kinh doanh, quà bất ngờ, cấp cứu, thừa kế) | 60 | 53/60 *(sau sửa lỗi "Hồng")* | 7 *(đều là `split_transfers`)* | 0 *(sau sửa lỗi "Hồng")* |

1. **Thêm từ khóa không tổng quát hóa:** Dù tinh chỉnh trên bộ A đã nâng tỷ lệ đọc tín hiệu lời nói lên **76,3%**, trên bộ B luật từ khóa chỉ đọc được **51,0%** (79/155) — bỏ sót nặng nhất ở `kept_apart` (0/3), `unverified_relative` (3/10), `pay_to_withdraw` (5/14), `urgency` (14/34), `secrecy` (14/29) và `told_what_to_say` (8/16). Đây là bằng chứng đo được cho thấy cần **SmartBot** thay vì tiếp tục nhồi từ khóa.
2. **Mọi ca lừa đảo bị lọt đều do nghe sót tín hiệu:** Khi truyền đủ tín hiệu vào đúng bộ luật quyết định không đổi, kết quả đạt **60/60** ca lừa đảo (**29/29** nạn nhân bị mớm). Tuy nhiên đây chỉ là **giới hạn trên** và **đúng một phần theo cách dựng** (nhãn kiểm thử và bộ luật cùng dựa trên một bản thiết kế), không phải dự báo độ chính xác ngoài thực tế.
3. **Lỗi thực tế với tên "Hồng":** Bộ chuẩn hóa bỏ dấu đọc nhầm tên **"Hồng"** thành **"không"**, khiến 2 tên người nhận đúng bị báo sai và 1 giao dịch thật bị chuyển nhầm sang chuyên viên (8/60 và 1/60 khi chạy mù). Sau khi sửa lỗi, báo động giả giảm còn **7/60** và chuyển nhầm về **0/60** (số ca lừa đảo bắt được không đổi).
4. **Bảy báo động giả còn lại là đánh đổi có chủ đích:** Cả 7 khách thật đều thực hiện hai lệnh chuyển tiền lớn cho người nhận mới trong cùng một ngày (`split_transfers`), nên hệ thống chỉ đề xuất kéo dài thời gian chờ (khách có quyền từ chối, không ai bị chuyển chuyên viên). Ngân hàng có thể tự điều chỉnh ngưỡng cộng dồn theo khẩu vị rủi ro.

*Giới hạn:* Cả hai bộ đều là dữ liệu tổng hợp do mô hình AI tạo ra, không thay thế kiểm chứng thực tế trên giọng nói thật, ảnh giấy tờ thật và hành vi người dùng thật tại ngân hàng thí điểm.

---

## Phụ lục F. Ghi công, giấy phép phần mềm và công cụ AI hỗ trợ

Toàn bộ thành phần bên ngoài được sử dụng để xây dựng hồ sơ và nguyên mẫu Second Thought được liệt kê công khai bên dưới. Bộ luật quyết định và nguyên mẫu giao diện hiện tại đều là sản phẩm do đội tự xây dựng và không sử dụng thư viện phần mềm bên thứ ba.

### F.1. Thư viện phần mềm dựng tài liệu và video

| Tên phần mềm | Phiên bản | Giấy phép | Mục đích sử dụng |
|---|---:|---|---|
| `python-docx` | 1.2.0 | MIT | Dựng tệp hồ sơ đề xuất dạng Word |
| `python-pptx` | 1.0.2 | MIT | Dựng bộ trang trình bày PowerPoint |
| `lxml` | 6.2.1 | BSD-3-Clause | Thư viện xử lý XML cho hai công cụ trên |
| `Pillow` | 13.0.0 | MIT-CMU | Xử lý hình ảnh và xem trước trang trình bày |
| `XlsxWriter` | 3.3.7 | BSD-2-Clause | Dựng tệp mô hình thị trường và tác động dạng Excel |
| `FFmpeg` | 9.0.2 | GPL-3.0 | Mã hóa video minh họa; không phân phối kèm sản phẩm |

### F.2. Dữ liệu, công cụ AI hỗ trợ và thành phần không sử dụng

- **Dữ liệu:** Toàn bộ chân dung khách hàng, hội thoại và bộ tình huống kiểm thử đều là dữ liệu tổng hợp được viết bằng AI, không chứa dữ liệu cá nhân thật. Các vụ việc công bố được trích dẫn từ báo chí không nêu họ tên đầy đủ. Hệ thống không sử dụng dữ liệu từ Chống Lừa Đảo hay bất kỳ danh sách đen bên ngoài nào [S26].
- **Công cụ AI hỗ trợ phát triển:** Claude của Anthropic qua Claude Code (lập kế hoạch, nghiên cứu, xây dựng bộ luật, rà soát) và Gemini của Google qua Antigravity (soạn thảo, nguyên mẫu, trang trình bày, bộ tình huống kiểm thử, kịch bản video).
- **Sản phẩm VNPT AI:** SmartBot, SmartVoice, SmartReader và GenAI Robot là các sản phẩm của VNPT AI; Vòng 1 mô tả kiến trúc sử dụng và nguyên mẫu hiện tại chưa gọi các API này.
- **Thành phần không sử dụng:** Không sử dụng giọng đọc hệ thống macOS (vì giấy phép chỉ cho mục đích cá nhân phi thương mại) và không sử dụng mã nguồn hay ý tưởng của các đội thi khác.
