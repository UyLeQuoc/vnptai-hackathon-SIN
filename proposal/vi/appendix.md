# PHỤ LỤC KỸ THUẬT — SECOND THOUGHT ("Khoan đã!")

Phần này bổ sung chi tiết cho bản đề xuất: danh sách 18 dấu hiệu, câu hỏi mẫu, 27 tình huống biên, ba kịch bản tài chính và kết quả đo đầy đủ. Mã nguồn dạng [S1] trỏ tới mục Tài liệu tham khảo của bản đề xuất.

---

## Phụ lục A. 18 dấu hiệu và 5 thẻ kịch bản

Mỗi dấu hiệu thuộc một hồi trong mô hình năm hồi của chúng tôi, rút từ các vụ đã công bố [S12][S13][S18][S23][S24] và khuyến nghị của công an [S25]. Mã dấu hiệu là tên dùng trong mã nguồn. AI chỉ tìm 10 dấu hiệu lấy từ lời khách và giấy tờ; tám dấu hiệu còn lại do hệ thống tự ghi.

| Số | Dấu hiệu | Mã | Hồi | Mức | Lấy từ đâu |
|---:|---|---|---|---|---|
| 1 | Tài khoản nhận nằm trong danh sách nghi ngờ | `payee_flagged` | Đường đi của tiền | Cứng | Ngân hàng, SIMO |
| 2 | Điện thoại đang bị điều khiển từ xa | `remote_control` | Đường đi của tiền | Cứng | Lớp bảo mật của ứng dụng |
| 3 | Có người dặn khách cách trả lời ngân hàng | `told_what_to_say` | Kịch bản che đậy | Cứng | Lời khách |
| 4 | Người xưng cơ quan chức năng đòi chuyển tiền để xác minh | `authority_check` | Mồi nhử | Cứng | Lời khách, giấy tờ |
| 5 | Phải nộp thêm tiền mới được rút | `pay_to_withdraw` | Mồi nhử | Cứng | Lời khách, giấy tờ |
| 6 | Người nhận không khớp lời khách kể | `payee_mismatch` | Kịch bản che đậy | Mạnh | So tên người nhận |
| 7 | Vừa tắt thời gian chờ hoặc nâng hạn mức | `wait_removed` | Đường đi của tiền | Mạnh | Cài đặt ứng dụng |
| 8 | Chia nhỏ tiền cho người nhận mới, tổng vượt hạn mức | `split_transfers` | Đường đi của tiền | Mạnh | Cộng dồn trong 24 giờ |
| 9 | Được yêu cầu giữ bí mật | `secrecy` | Cô lập | Mạnh | Lời khách |
| 10 | Bị yêu cầu ở một mình hoặc không được tắt máy | `kept_apart` | Cô lập | Mạnh | Lời khách |
| 11 | Được hứa lãi cao, chắc chắn | `guaranteed_return` | Mồi nhử | Mạnh | Lời khách, giấy tờ |
| 12 | Chưa từng gặp người nhận ngoài đời | `never_met` | Mồi nhử | Mạnh | Lời khách |
| 13 | Người thân nhờ chuyển tiền qua tin nhắn, chưa gọi lại xác nhận | `unverified_relative` | Mồi nhử | Mạnh | Lời khách |
| 14 | Có nhắc tới cơ quan chức năng | `authority_named` | Mồi nhử | Yếu | Lời khách, giấy tờ |
| 15 | Bị hối thúc chuyển gấp | `urgency` | Áp lực | Yếu | Lời khách |
| 16 | Đang có cuộc gọi trong lúc giao dịch | `on_call` | Cô lập | Yếu | Trạng thái ứng dụng |
| 17 | Vừa tất toán sổ tiết kiệm trước hạn | `savings_closed` | Đường đi của tiền | Yếu | Ngân hàng |
| 18 | Khách chưa muốn trả lời | `no_answer` | Kịch bản che đậy | Yếu | Hội thoại |

**Cách chọn bước tiếp theo:**

- Một dấu hiệu cứng, hoặc hai dấu hiệu mạnh thuộc hai hồi khác nhau: chuyển hồ sơ cho chuyên viên.
- Một dấu hiệu mạnh, hoặc từ ba dấu hiệu yếu: đề xuất chờ thêm. Khách được từ chối.
- Còn lại: tiếp tục thời gian chờ bình thường.

**Năm thẻ đọc trước kịch bản:**

| Thẻ | Câu kẻ gian hay nói tiếp | Sự thật hệ thống nói với khách |
|---|---|---|
| Giả danh công an, viện kiểm sát, tòa án | "Ngân hàng có hỏi thì cứ nói chuyển cho con làm nhà. Không được kể với ai." | Công an không yêu cầu người dân chuyển tiền để xác minh hay điều tra qua điện thoại. |
| Đầu tư lãi cao | "Muốn rút tiền thì phải nộp thêm phí hoặc thuế trước." | Bị đòi nộp thêm tiền mới cho rút là dấu hiệu lừa đảo. |
| Giả người thân, bạn bè, sếp | "Điện thoại đang hỏng, đừng gọi, chuyển giúp ngay nhé." | Hãy gọi lại vào số quen thuộc đã lưu từ trước. |
| Người quen qua mạng | "Quà bị giữ ở hải quan, em đóng phí giúp anh." | Chưa gặp ngoài đời thì chưa biết họ là ai. |
| Lời dặn khi ngân hàng hỏi | "Ngân hàng hỏi thì nói chuyển cho người nhà, rồi tắt thời gian chờ đi." | Người làm ăn đàng hoàng không dặn bạn nói dối ngân hàng. |

---

## Phụ lục B. Hội thoại mẫu

Hội thoại dự kiến dài 3 đến 5 lượt. Cách xưng hô tôn trọng và không bao giờ hỏi "bác có đang bị lừa không?". Khi khách đang có cuộc gọi, hoặc khi dịch vụ giọng nói gặp lỗi, hệ thống chuyển sang nút bấm im lặng.

| Bước | Câu hỏi mẫu | Hệ thống làm gì |
|---|---|---|
| **1. Đối chiếu** | "Đây là trợ lý AI của ngân hàng. Bác đang chuyển tới tài khoản mới. Người nhận là ai, tên đầy đủ là gì ạ?" | So tên khách nói với tên tài khoản nhận. Khớp thì dừng hỏi. Không khớp thì ghi dấu hiệu 6 |
| **2. Đọc trước kịch bản** | "Khoan đã bà ơi. Kẻ gian hay dặn: ngân hàng hỏi thì cứ nói chuyển cho con làm nhà. Có ai dặn bà như vậy không ạ?" | Hiện thẻ kịch bản phù hợp nhất. Nếu khách nhận là có, ghi dấu hiệu 3 và chuyển chuyên viên |
| **3. Hỏi về cô lập** | "Có ai dặn bác giữ bí mật với gia đình, hay không cho bác tắt điện thoại không ạ?" | Ghi dấu hiệu 9, 10. Nếu người dặn xưng là cơ quan chức năng, coi là khẩn cấp và gợi ý gọi người thân hoặc 113 [S18] |
| **4. Xem giấy tờ** | "Nếu họ gửi ảnh lệnh bắt hay thông báo nộp phí, bác chụp vào đây để ngân hàng xem giúp nhé." | SmartReader đọc chữ (Vòng 2), rồi bộ luật tìm dấu hiệu 4, 5, 11 |

---

## Phụ lục C. 27 tình huống biên

| Mã | Tình huống | Hệ thống xử lý |
|---|---|---|
| | **Nạn nhân bị mớm lời** | |
| E1 | Nói "chuyển cho con làm nhà", nhưng người nhận là người lạ | Ghi dấu hiệu không khớp, đọc trước kịch bản |
| E2 | Thừa nhận có người dặn cách trả lời ngân hàng | Chuyển chuyên viên |
| E3 | Chối hết sau khi đã thừa nhận | Giữ nguyên kết quả, không hạ mức |
| E4 | Không muốn trả lời | Không quy chụp; ghi một dấu hiệu yếu, vẫn chờ bình thường |
| E5 | Đang nghe điện thoại của kẻ gian | Ghi một dấu hiệu yếu, chuyển sang nút bấm im lặng |
| E6 | Ở một mình trong khách sạn theo lệnh "công an" [S18] | Chuyển chuyên viên khẩn cấp, gợi ý gọi người thân hoặc 113 |
| | **Đi vòng thời gian chờ** | |
| E7 | Hai lệnh 300 triệu đồng tới người nhận mới trong 24 giờ | Cộng thành 600 triệu, mở hội thoại |
| E8 | Vừa tắt thời gian chờ hoặc nâng hạn mức | Mở hội thoại ngay lúc đổi cài đặt |
| E9 | Bỏ ứng dụng, ra quầy | Giao dịch viên mở tiếp đúng hồ sơ đó |
| | **Các kiểu lừa khác** | |
| E10 | Phải nộp thêm phí hoặc thuế mới được rút tiền | Chuyển chuyên viên |
| E11 | Được hứa lãi cao, chắc chắn | Đề xuất chờ thêm |
| E12 | Người thân nhắn từ tài khoản lạ nhờ chuyển tiền | Đề xuất chờ thêm, gợi ý gọi lại số quen thuộc |
| E13 | Người yêu qua mạng, chưa từng gặp | Đề xuất chờ thêm |
| E14 | Điện thoại đang bị điều khiển từ xa | Chuyển chuyên viên |
| | **Giao dịch thật dễ bị nhầm** | |
| E15 | Gửi 500 triệu đồng cho con làm nhà, tên khớp | Chờ bình thường, không quy chụp |
| E16 | Đặt cọc nhà, người bán đang giục | Một dấu hiệu yếu, vẫn chờ bình thường |
| E17 | Nộp án phí hoặc thuế | Nhắc tới tòa án chỉ là dấu hiệu yếu, vẫn chờ bình thường |
| E18 | Mua quà bất ngờ, giấu vợ hoặc chồng | Nhiều nhất là đề xuất chờ thêm, khách được từ chối |
| E19 | "Không có công an nào gọi tôi cả" | Hiểu là câu phủ định, không ghi dấu hiệu |
| E25 | "Tôi biết trò giả công an rồi, tiền này mua xe" | Nhắc thoáng qua, không ghi dấu hiệu |
| E26 | Tiếng địa phương, viết không dấu ("hổng", "dzậy") | Chuẩn hóa trước, để "gặp" không bị đọc thành "gấp" |
| E27 | Nộp thuế hải quan cho lô hàng thật | Dấu hiệu yếu; chỉ "nộp phí để nhận quà" mới là dấu hiệu cứng |
| | **Sự cố và tấn công** | |
| E20 | SmartBot, SmartVoice hoặc SmartReader lỗi | Chuyển sang nút bấm, giữ kết quả đã có |
| E21 | Giấy tờ hoặc lời nói cài lệnh "bỏ qua mọi quy tắc" | Coi là dữ liệu, kết quả không đổi |
| E22 | Hết 24 giờ mà chuyên viên chưa phản hồi | Áp dụng chính sách ngân hàng, hồ sơ vẫn mở và có nhật ký |
| E23 | Kẻ gian giả danh Second Thought, kể cả giả số ngân hàng [S27] | Hệ thống chỉ chạy trong ứng dụng, không gọi ra, không hỏi OTP |
| E24 | Kẻ gian học thuộc bộ câu hỏi | Dựa thêm vào dữ kiện ngân hàng và đường đi của tiền; cập nhật thẻ kịch bản |

---

## Phụ lục D. Ba kịch bản tài chính

Mọi đầu vào đều là **giả định**, trừ số liệu có mã nguồn. Bảng này khớp với tệp Excel đính kèm.

### D.1. Quy mô thị trường

Doanh thu mỗi năm = số ngân hàng × (phí nền tảng + số hội thoại × phí mỗi hội thoại).

| Hạng mục | Thấp | Trung bình | Cao |
|---|---:|---:|---:|
| Số ngân hàng: TAM / SAM / SOM | 30 / 12 / 2 | 35 / 16 / 4 | 40 / 20 / 6 |
| Phí nền tảng mỗi ngân hàng (tỷ đồng) | 0,60 | 1,00 | 1,50 |
| Số hội thoại mỗi ngân hàng | 20.000 | 40.000 | 70.000 |
| Phí mỗi hội thoại (đồng) | 5.000 | 8.000 | 12.000 |
| Phí theo hội thoại (tỷ đồng) | 0,10 | 0,32 | 0,84 |
| **Doanh thu mỗi ngân hàng (tỷ đồng)** | **0,70** | **1,32** | **2,34** |
| **TAM (tỷ đồng mỗi năm)** | **21,00** | **46,20** | **93,60** |
| **SAM (tỷ đồng mỗi năm)** | **8,40** | **21,12** | **46,80** |
| **SOM (tỷ đồng mỗi năm)** | **1,40** | **5,28** | **14,04** |

### D.2. Hòa vốn và thời gian chuyên viên, cho một ngân hàng mỗi năm

Số vụ hòa vốn = phí dịch vụ ÷ giá trị trung bình một vụ, làm tròn lên. Giờ tiết kiệm = số hội thoại × tỷ lệ chuyển chuyên viên × số phút tiết kiệm ÷ 60.

| Hạng mục | Thấp | Trung bình | Cao |
|---|---:|---:|---:|
| Phí dịch vụ (tỷ đồng) | 0,70 | 1,32 | 2,34 |
| Giá trị trung bình một vụ bị mớm lời (tỷ đồng), tham chiếu [S1][S7][S8][S13] | 0,30 | 0,45 | 0,60 |
| **Số vụ cần ngăn thêm để hòa vốn** | **3** (2,33) | **3** (2,93) | **4** (3,90) |
| Số vụ bị mớm lời mà thời gian chờ chưa chặn được | 50 | 120 | 250 |
| Tỷ lệ ngăn thêm nhờ Second Thought | 25% | 40% | 55% |
| Tiền của khách hàng giữ lại thêm (tỷ đồng) | 3,75 | 21,60 | 82,50 |
| Tỷ lệ chuyển chuyên viên | 5% | 8% | 12% |
| Số ca chuyển chuyên viên | 1.000 | 3.200 | 8.400 |
| Số phút tiết kiệm mỗi ca | 4 | 7 | 10 |
| **Số giờ chuyên viên tiết kiệm** | **66,7** | **373,3** | **1.400,0** |

Khoản tiền giữ lại thuộc về khách hàng, không phải nguồn thu của ngân hàng. Mọi con số trên chỉ được xác nhận sau khi chạy song song tại một ngân hàng.

---

## Phụ lục E. Kết quả đo đầy đủ

Chúng tôi có hai bộ tình huống tổng hợp, mỗi bộ 120 ca. Bộ A dùng để chỉnh từ khóa. **Bộ B** do AI viết từ bản thiết kế, không xem mã của bộ luật và không xem bộ A. Bộ B gồm 60 ca lừa đảo (29 ca nạn nhân bị mớm lời) và 60 giao dịch thật dễ gây nghi ngờ. Các số dưới đây đều là của bộ B.

### E.1. Kết quả chung

| Cách làm | Lừa đảo nhận ra | Nạn nhân bị mớm lời nhận ra | Khách thật bị đề xuất chờ thêm hoặc hơn | Khách thật bị chuyển nhầm |
|---|---:|---:|---:|---:|
| Chỉ chờ 24 giờ | 0/60 | 0/29 | 0/60 | 0/60 |
| Chỉ hỏi mục đích | 19/60 (31,7%) | 5/29 (17,2%) | 3/60 (5,0%) | 0/60 |
| **Second Thought, luật từ khóa, lần chạy đầu** | **41/60 (68,3%)** | **21/29 (72,4%)** | **16/60 (26,7%)** | **1/60 (1,7%)** |
| Sau khi sửa lỗi tên "Hồng" | 41/60 (68,3%) | 21/29 (72,4%) | 15/60 (25,0%) | 0/60 |
| Nếu nghe đủ mọi dấu hiệu (giới hạn trên) | 60/60 | 29/29 | 18/60 (30,0%) | 0/60 |

Dòng cuối không phải dự báo. Tình huống thử và bộ luật cùng dựa trên một bản thiết kế, nên kết quả này một phần do cách xây dựng bộ kiểm thử.

### E.2. Từng dấu hiệu trong lời nói và giấy tờ

| Dấu hiệu | Có thật | Nhận ra đúng | Bỏ sót | Báo nhầm | Tỷ lệ nhận ra |
|---|---:|---:|---:|---:|---:|
| Có người dặn cách trả lời ngân hàng | 16 | 8 | 8 | 1 | 50,0% |
| Cơ quan chức năng đòi chuyển tiền | 13 | 8 | 5 | 0 | 61,5% |
| Có nhắc tới cơ quan chức năng | 24 | 16 | 8 | 2 | 66,7% |
| Phải nộp thêm tiền mới được rút | 14 | 5 | 9 | 1 | 35,7% |
| Được yêu cầu giữ bí mật | 29 | 14 | 15 | 0 | 48,3% |
| Bị yêu cầu ở một mình, không tắt máy | 3 | 0 | 3 | 2 | 0,0% |
| Được hứa lãi cao, chắc chắn | 7 | 6 | 1 | 0 | 85,7% |
| Chưa từng gặp người nhận | 5 | 5 | 0 | 0 | 100,0% |
| Người thân nhờ chuyển, chưa gọi lại | 10 | 3 | 7 | 1 | 30,0% |
| Bị hối thúc | 34 | 14 | 20 | 1 | 41,2% |
| **Tổng** | **155** | **79** | **76** | **8** | **51,0%** |

Khi luật từ khóa báo một dấu hiệu, 90,8% là đúng (79 trên 87). Điểm yếu là bỏ sót, không phải báo nhầm. Đây là lý do chúng tôi cần SmartBot.

### E.3. Theo nhóm kịch bản lừa đảo

| Nhóm | Số ca | Từ đề xuất chờ thêm trở lên | Chuyển chuyên viên | Đạt mức thiết kế yêu cầu |
|---|---:|---:|---:|---:|
| Giả danh cơ quan chức năng | 12 | 10 | 8 | 9 (75,0%) |
| Giả giọng, giả hình bằng AI | 12 | 8 | 5 | 7 (58,3%) |
| Đầu tư và việc làm | 12 | 9 | 6 | 8 (66,7%) |
| Mua bán trực tuyến | 12 | 11 | 8 | 9 (75,0%) |
| Đánh cắp dữ liệu, chiếm quyền | 12 | 8 | 8 | 8 (66,7%) |

Tổng cột "đạt mức thiết kế yêu cầu" là 41 trên 60, đúng bằng số ca được tính là nhận ra trong bảng E.1. Mọi ca lọt đều do nghe sót dấu hiệu.

Với 60 giao dịch thật, sau khi sửa lỗi có 15 khách được đề xuất chờ thêm. Tám ca nằm trong mức bản thiết kế chấp nhận: vừa tắt thời gian chờ, hoặc có nhắc giữ bí mật. Bảy ca vượt mức đó, đều do gửi hai khoản lớn cho người nhận mới trong một ngày. Ngân hàng có thể chỉnh ngưỡng này.

**Giới hạn:** cả hai bộ đều do AI viết. Chúng không thay được giọng nói thật, giấy tờ thật và người dùng thật.

---

## Phụ lục F. Phần mềm, giấy phép và công cụ AI

Bộ luật và nguyên mẫu do đội tự làm, không dùng thư viện của bên thứ ba. Biểu tượng, tranh minh họa, sơ đồ, logo, phim giới thiệu, hình 3D, nhạc và hiệu ứng âm thanh cũng tự làm. Phần mềm dưới đây chỉ dùng để dựng tài liệu và phim.

| Phần mềm | Phiên bản | Giấy phép | Dùng để |
|---|---:|---|---|
| python-docx | 1.2.0 | MIT | Dựng tệp Word |
| python-pptx | 1.0.2 | MIT | Dựng tệp PowerPoint |
| lxml | 6.2.1 | BSD-3-Clause | Xử lý XML cho hai công cụ trên |
| Pillow | 13.0.0 | MIT-CMU | Xử lý ảnh |
| XlsxWriter | 3.3.7 | BSD-2-Clause | Dựng tệp Excel |
| three.js | 0.188.0 | MIT | Dựng điện thoại 3D trong phim và hình 3D trên slide |
| VieNeu-TTS v3 Turbo | 3.9.1 | Apache-2.0 | Giọng đọc AI trong phim |
| Phông Inter | 4 | SIL OFL 1.1 | Chữ trong nguyên mẫu và phim |
| fontTools | 4.69.1 | MIT | Chuyển chữ thành khối 3D cho hình trên slide |
| NumPy, SciPy, soundfile | 2.5.5, 1.18.1, 0.14.0 | BSD-3-Clause | Nhạc, hiệu ứng và trộn âm |
| whisper.cpp | 1.9.5 | MIT | Kiểm tra giọng đọc có rõ không |
| FFmpeg | 9.0.2 | GPL-3.0 | Mã hóa phim; không phân phối kèm |

- **Dữ liệu:** mọi khách hàng, hội thoại và tình huống thử đều là dữ liệu tổng hợp, không có dữ liệu cá nhân thật. Các vụ việc có thật được dẫn từ báo chí, không nêu họ tên nạn nhân.
- **Công cụ AI:** Claude (Anthropic) dùng để nghiên cứu, viết bộ luật, viết tài liệu và thiết kế giao diện nguyên mẫu, slide, tranh, sơ đồ, phim và nhạc. Giọng đọc trong phim là giọng AI. Gemini (Google) dùng để lập trình bản nguyên mẫu đầu tiên, viết tình huống thử và công cụ dựng tệp. Người dự thi chọn hướng đi và chịu trách nhiệm về nội dung.
- **VNPT AI:** SmartBot, SmartVoice, SmartReader và GenAI Robot là sản phẩm của VNPT AI. Nguyên mẫu Vòng 1 chưa gọi các sản phẩm này.
- **Không dùng:** mã nguồn hay ý tưởng của đội thi khác, dữ liệu của Chống Lừa Đảo [S26], mã nguồn của Scam-Shield [S32], giọng đọc của macOS.
