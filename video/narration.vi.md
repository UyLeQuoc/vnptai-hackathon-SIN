# Kịch bản thu âm thuyết minh (tiếng Việt) — Second Thought ("Khoan đã!")

Tệp này dựng đúng theo từng dòng của [`video/script.md`](script.md) (chỉ gồm các dòng **04 đến 17** để tác giả đọc thuyết minh).  
Các dòng **01 đến 03** lấy trực tiếp lời thoại từ cảnh phim `01.mp4`–`03.mp4` khi có sẵn (nếu chưa có cảnh phim, video hiện ba thẻ chữ trắng trên nền đen).

## Cách dựng video

- **Mặc định** (không cần thu âm, dùng phụ đề Việt–Anh cùng rãnh âm thanh im lặng AAC):
  ```sh
  node video/make_video.mjs
  ```
- **Ghép cảnh phim AI** (`--film-dir`, mặc định `video/film`): nếu có đủ `01.mp4` đến `03.mp4`, chúng thay ba thẻ chữ mở đầu và giữ âm thanh gốc, gắn nhãn **"Cảnh dựng bằng AI, nhân vật hư cấu"** cùng phụ đề Việt–Anh. Nếu có `04.mp4`, clip xuất hiện ở dòng 16 ngay trước thẻ kết thúc.
- **Ghép giọng đọc của tác giả** (`--voice-dir`): đặt từng tệp theo đúng số dòng bên dưới (`04.m4a` đến `17.m4a` — hỗ trợ `.m4a`, `.wav`, `.mp3`). Không dùng giọng hệ thống macOS.
  ```sh
  node video/make_video.mjs --film-dir video/film --voice-dir <thu-muc-ghi-am>
  ```

Nhịp đọc gợi ý: bình tĩnh, rõ ràng, giữ im lặng ít nhất 1 giây sau dòng 04 (**"Khoan đã!"**) và để câu trên thẻ kết thúc (*"Luật quyết định. AI lắng nghe. Con người chịu trách nhiệm."*) đọc trong im lặng.

## CUE 04 | Tệp: 04.m4a | Mục tiêu: ~2.5 giây (sau 0.5 giây nền đen, giữ im lặng trọn 1 giây sau khi đọc)
VI: Khoan đã!
EN: Hold on!

## CUE 05 | Tệp: 05.m4a | Mục tiêu: ~10.4 giây — Thẻ dẫn chứng [S13]
VI: Lời dặn ấy có thật. Tháng 11, một khách ở Hà Tĩnh được dặn nói đúng như vậy. Nhân viên ngân hàng báo công an, nên 921 triệu còn nguyên.
EN: That coaching is real. In November a customer in Hà Tĩnh was told to say exactly this. Bank staff called the police, and VND 921 million was saved.

## CUE 06 | Tệp: 06.m4a | Mục tiêu: ~8.2 giây — Thẻ dẫn chứng [S24]
VI: Trước đó chưa đầy hai tuần, một bạn trẻ ở Dĩ An mất hơn 1,98 tỷ, qua nhiều lần chuyển, chỉ trong một ngày.
EN: Less than two weeks earlier, a young person in Dĩ An lost over VND 1.98 billion through many transfers in a single day.

## CUE 07 | Tệp: 07.m4a | Mục tiêu: ~10.0 giây — Thẻ quy định chờ [S1]
VI: Trước tháng 3 năm 2027, ngân hàng phải có thời gian chờ cho lệnh lớn. Nhưng trong lúc chờ, kẻ gian vẫn đang ở đầu dây bên kia.
EN: By March 2027 banks must offer a waiting period for large transfers. But during the wait, the scammer is still on the line.

## CUE 08 | Tệp: 08.m4a | Mục tiêu: ~11.0 giây — Hai điện thoại: Bác Hòa & Bà Lan
VI: Second Thought dùng thời gian chờ đó để hỏi lại. Bác Hòa và bà Lan nói cùng một câu. Bác Hòa gửi đúng tên con trai, nên cứ chờ bình thường.
EN: Second Thought uses that wait to ask again. Bác Hòa and Bà Lan say the same sentence. His payee is his son, so his wait simply continues.

## CUE 09 | Tệp: 09.m4a | Mục tiêu: ~8.5 giây — Thẻ kịch bản cho Bà Lan
VI: Người nhận của bà Lan là một người lạ. Khoan đã bà ơi, có ai dặn bà nói chuyển cho con làm nhà không?
EN: Bà Lan's payee is a stranger. Hold on: did someone tell you to say it is for your child's house?

## CUE 10 | Tệp: 10.m4a | Mục tiêu: ~7.8 giây — Tờ lệnh bắt giả mạo
VI: Bà đưa ra tờ lệnh bắt họ gửi. Công an không bắt ai chuyển tiền để chứng minh mình vô tội.
EN: She shows the arrest warrant they sent. Police never make anyone transfer money to prove innocence.

## CUE 11 | Tệp: 11.m4a | Mục tiêu: ~8.5 giây — Trang bằng chứng Chuyên viên Minh
VI: Chuyên viên Minh nhận đủ bằng chứng trên một trang. Người quyết định là anh, không phải AI.
EN: Specialist Minh gets all the evidence on one page. He decides, not the AI.

## CUE 12 | Tệp: 12.m4a | Mục tiêu: ~9.6 giây — Thử qua mặt (gõ & bấm trực tiếp)
VI: Giờ mời bạn thử qua mặt nó. Nói dối. Chối. Tắt thời gian chờ. Chia nhỏ tiền.
EN: Now try to beat it. Lie. Deny. Switch off the wait. Split the money.

## CUE 13 | Tệp: 13.m4a | Mục tiêu: ~8.4 giây — Trang bằng chứng dày lên
VI: Lời chối không xóa được dấu vết. Còn mỗi cách né lại thành thêm một bằng chứng.
EN: Denying erases nothing. And every way round it becomes one more piece of evidence.

## CUE 14 | Tệp: 14.m4a | Mục tiêu: ~10.4 giây — Biểu đồ 5/29 và 21/29 (dữ liệu giả lập)
VI: Trên bộ tình huống giả lập chưa từng thấy, chỉ hỏi mục đích thì bắt được 5 trong 29 nạn nhân bị dặn lời. Second Thought bắt được 21.
EN: On simulated cases it had never seen, asking the purpose caught 5 of 29 coached victims. Second Thought caught 21.

## CUE 15 | Tệp: 15.m4a | Mục tiêu: ~9.5 giây — Hôm nay và vòng hai
VI: Số còn lại lọt vì máy chưa nghe hiểu hết lời khách. Đó là việc của SmartBot và SmartVoice ở vòng hai.
EN: The rest slipped through because keywords do not understand everything people say. That is the job of SmartBot and SmartVoice in round two.

## CUE 16 | Tệp: 16.m4a | Mục tiêu: ~6.0 giây — Cảnh kết (F04 hoặc thẻ chữ)
VI: Bà Lan không thiếu lời cảnh báo. Bà cần một câu hỏi đúng lúc.
EN: Bà Lan had enough warnings. She needed one question at the right time.

## CUE 17 | Tệp: 17.m4a | Mục tiêu: ~6.5 giây — Thẻ kết thúc (câu "Luật quyết định. AI lắng nghe. Con người chịu trách nhiệm." hiện im lặng)
VI: Second Thought. Khoan đã!
EN: Second Thought. Hold on!
