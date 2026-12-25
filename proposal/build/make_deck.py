"""Build the Track 1 slides in Vietnamese or English.

    python proposal/build/make_deck.py vi proposal/dist/SecondThought_Slides_VI
writes <out>.pptx, <out>.pdf and <out>-review.png, and prints every text that does not fit.
Needs the icons (proposal/icons/make_icons.py --png) and screenshots (proposal/build/shots.mjs) in proposal/dist.
"""
import pathlib, re, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "proposal/icons"))
from make_icons import chrome  # noqa: E402
from deckkit import AMBER, INK, LINE, MUTED, NAVY, RED, ROSE, SAND, TEAL, TINT, WHITE, Deck  # noqa: E402

LANG, OUT = sys.argv[1], pathlib.Path(sys.argv[2]).resolve()
VI = LANG == "vi"
SHOT = ROOT / "proposal/dist/shots"
D = Deck(ROOT / "proposal/dist/icons", "Second Thought" + (" (Khoan đã!)" if VI else " (Hold on!)"), LANG)


def t(vi, en):
    return vi if VI else en


def slide(title, source="", notes=""):
    s = D.slide()
    s.text(64, 48, 1152, 84, title, 35, NAVY, True, title=True, lead=1.02)
    if source:
        s.text(64, 688, 1060, 18, source, 13, MUTED)
    s.text(1156, 688, 60, 18, str(len(D.slides)), 13, MUTED, align="r")
    s.notes(notes)
    return s


# 1. Cover -------------------------------------------------------------------
s = D.slide(NAVY)
s.icon("logo", 64, 92, 92, "white")
s.text(64, 212, 660, 92, "Second Thought", 78, WHITE, True, title=True, lead=1)
s.text(64, 312, 660, 56, t("“Khoan đã!”", "“Khoan đã!” means “Hold on!”"), t(46, 34), AMBER, True)
s.text(64, 396, 610, 110, t("Hội thoại giúp ngân hàng nhận ra khách đang bị kẻ gian mớm lời, ngay trong 24 giờ chờ chuyển tiền.",
                            "A conversation that helps banks notice when a scammer is coaching the customer, during the 24-hour wait on a transfer."), 25, "DCE7EE", lead=1.15)
s.text(64, 612, 640, 48, t("VNPT AI Hackathon 2026, Vòng 1. Bảng 1, Chủ đề 01: Tài chính – Ngân hàng\nĐội Second Thought (một thành viên), 25/12/2026",
                           "VNPT AI Hackathon 2026, Round 1. Track 1, Topic 01: Banking and finance\nTeam Second Thought (one member), 25 December 2026"), 16, "A9BECB", gap=4)
s.pic(SHOT / "phone-script.png", 790, 40, 416, 640, alt=t("Ảnh chụp nguyên mẫu: thẻ kịch bản Khoan đã", "Prototype screenshot: the Hold on script card"), r=26)
s.notes(t("Kẻ gian không chỉ lừa nạn nhân chuyển tiền. Chúng dặn sẵn cả câu trả lời dành cho ngân hàng. Second Thought dùng thời gian chờ để nói ra câu đó trước.",
          "Scammers do more than make people send money. They also prepare the answer for the bank. Second Thought uses the wait to say that line first."))

# 2. Two real cases ----------------------------------------------------------
s = slide(t("Hai nạn nhân của “công an giả”, hai kết cục khác nhau", "Two victims of fake police, two different endings"),
          t("Nguồn: [S3] Bộ Công an, 12/2025. [S13] CafeF, 11/2026. [S24] Luật sư Việt Nam, 10/2026; bài báo không nêu kênh chuyển tiền.",
            "Sources: [S3] Ministry of Public Security, Dec 2025. [S13] CafeF, Nov 2026. [S24] Luật sư Việt Nam, Oct 2026; the article does not name the channel."),
          t("Vụ Hà Tĩnh có người nhận ra điều bất thường. Lời dặn rất cụ thể: nói là chuyển cho con làm nhà.",
            "In Hà Tĩnh a person noticed something was wrong. The coaching was precise: say it is for your child's house."))
for x, fill, col, ic, head, amount, sub, body in [
    (64, TINT, TEAL, "counter", t("Hà Tĩnh, 02/11/2026", "Hà Tĩnh, 2 November 2026"), t("921 triệu", "VND 921 million"), t("đồng, giữ lại được", "kept"),
     t("Khách sinh năm 1962 được dặn giữ bí mật, và nói với ngân hàng là **chuyển cho con làm nhà**.\nNhân viên Agribank Nầm sinh nghi và báo công an.",
       "Born in 1962, told to keep it secret and to tell the bank it was **for a child's house**.\nStaff at Agribank Nầm noticed and called the police.")),
    (656, ROSE, RED, "route", t("Dĩ An, 21/10/2026", "Dĩ An, 21 October 2026"), t("Hơn 1,98 tỷ", "VND 1.98 billion"), t("đồng, mất trong một ngày", "and more, lost in one day"),
     t("Nạn nhân sinh năm 2008 bị “công an” gọi lúc khoảng 9 giờ sáng, rồi bán tài sản của gia đình.\nTiền đi qua **nhiều lần chuyển** tới các tài khoản được chỉ định.",
       "Born in 2008, called by “police” at about 9 a.m., then sold family valuables.\nThe money left in **many transfers** to accounts they were given."))]:
    s.box(x, 150, 560, 410, fill, 20)
    s.icon(ic, x + 32, 180, 60, "red" if col == RED else "teal", tile=WHITE)
    s.text(x + 110, 180, 420, 60, head, 21, MUTED, True, v="m")
    s.text(x + 32, 258, 500, 72, amount, t(62, 50), col, True, v="m", lead=1)
    s.text(x + 32, 334, 500, 32, sub, 23, col, True)
    s.text(x + 32, 392, 496, 150, body, 20, INK, gap=10, lead=1.12)
s.text(64, 574, 1152, 44, t("Ở quầy còn có người nhận ra điều bất thường. **Trong ứng dụng thì không có ai.**",
                            "At a counter, someone can notice. **Inside an app, no one can.**"), 25, NAVY, align="c", v="m")
s.text(64, 622, 1152, 32, t("Cả nước mất hơn 6.000 tỷ đồng vì lừa đảo trực tuyến trong 11 tháng đầu năm 2025 [S3].",
                            "Online scams cost the country over VND 6,000 billion in the first 11 months of 2025 [S3]."), 18, MUTED, align="c", v="m")

# 3. Five acts ---------------------------------------------------------------
s = slide(t("Hỏi “chuyển tiền để làm gì?” là hỏi đúng câu kẻ gian đã chuẩn bị", "Scammers prepare an answer to “What is this payment for?”"),
          t("Mô hình năm hồi của chúng tôi, rút từ các vụ đã công bố [S12][S13][S18][S24][S25]; không phải phân loại của công an.",
            "Our own five-act model, drawn from published cases [S12][S13][S18][S24][S25]; not a police classification."),
          t("Hồi 4 gần như không xuất hiện ở giao dịch thật. Không ai làm ăn đàng hoàng lại dặn bạn nói dối ngân hàng.",
            "Act 4 almost never appears in a genuine transfer. No honest party tells you to lie to your bank."))
acts = [("hook", t("1. Mồi nhử", "1. Hook"), t("Giả công an, hứa lãi cao, yêu qua mạng", "Fake police, big returns, romance"), t("Đôi khi", "Sometimes")),
        ("pressure", t("2. Áp lực", "2. Pressure"), t("“Trong một giờ”, dọa bắt, sợ mất cơ hội", "“Within the hour”, threats, fear of missing out"), t("Đôi khi", "Sometimes")),
        ("isolate", t("3. Cô lập", "3. Isolation"), t("Giữ bí mật, không tắt máy, ở một mình", "Keep it secret, stay on the line, be alone"), t("Hiếm", "Rarely")),
        ("cover", t("4. Che đậy", "4. Cover story"), t("Dặn sẵn cách trả lời khi ngân hàng hỏi", "What to say when the bank asks"), t("Hầu như không", "Almost never")),
        ("route", t("5. Đường tiền", "5. Route"), t("Chia nhỏ, tắt thời gian chờ, ra quầy", "Split it, switch off the wait, use a counter"), t("Hiếm khi cả ba", "Rarely together"))]
for i, (ic, head, body, gen) in enumerate(acts):
    x, hot = 64 + i * 234, i == 3
    s.box(x, 144, 216, 392, NAVY if hot else TINT, 20)
    s.icon(ic, x + 24, 170, 76, "white" if hot else "teal", tile=TEAL if hot else WHITE)
    s.text(x + 24, 264, 180, 32, head, 22, WHITE if hot else NAVY, True)
    s.text(x + 24, 304, 176, 110, body, 19, "DCE7EE" if hot else INK, lead=1.12)
    s.text(x + 24, 424, 176, 22, t("Ở giao dịch thật?", "In genuine transfers?"), 15, "A9BECB" if hot else MUTED)
    s.text(x + 24, 450, 176, 62, gen, 22, AMBER if hot else NAVY, True, lead=1.05)
s.text(64, 566, 1152, 80, t("Second Thought kiểm tra **cả năm hồi**, không chỉ câu trả lời.", "Second Thought checks **all five acts**, not only the answer."), 24, NAVY, align="c", v="m")

# Users ----------------------------------------------------------------------
s = slide(t("Bốn nhóm người dùng, rút từ vụ việc và quy định có thật", "Four user groups, each drawn from real cases or rules"),
          t("Nguồn: [S1][S2][S5][S7][S8][S13][S18][S24]. Vòng 1 không có phỏng vấn; thử với người dùng là bước đầu tiên của thí điểm.", "Sources: [S1][S2][S5][S7][S8][S13][S18][S24]. No interviews in Round 1; user testing is the first step of the pilot."),
          t("Bên mua là khối quản trị gian lận và khối ngân hàng số.", "The buyers are the fraud risk and digital banking divisions."))
for i, (ic, head, ev, need) in enumerate([
    ("elder", t("Khách lớn tuổi bị mớm lời", "Older customers being coached"), t("Ba vụ giả danh công an, từ 260 đến 921 triệu đồng [S7][S8] [S13]", "Three fake-police cases, from VND 260 to 921 million [S7][S8] [S13]"), t("Nghe đúng câu kẻ gian đã dặn. Nút to, ít bước.", "Hear the scammer's own line. Big buttons.")),
    ("isolate", t("Người trẻ bị cô lập", "Isolated young people"), t("Nạn nhân sinh năm 2008, ở một mình trong khách sạn, bị giữ qua Zoom [S18]", "Born in 2008, alone in a hotel, kept on Zoom [S18]"), t("Trả lời bằng nút bấm, để kẻ gian không nghe thấy.", "Answer by tapping. The scammer cannot hear.")),
    ("match", t("Khách chuyển tiền thật", "Genuine customers"), t("Gửi từ 400 triệu đồng cho người nhận mới cũng có thể phải chờ [S1]", "Sending VND 400 million to a new payee may also mean waiting [S1]"), t("Một câu hỏi rồi xong. Không bị đối xử như nghi phạm.", "One question and done. Not treated as a suspect.")),
    ("specialist", t("Chuyên viên, giao dịch viên", "Specialists and tellers"), t("5,8 triệu cảnh báo một năm [S2]; phải xem lại quyết định của máy [S5]", "5.8 million warnings a year [S2]; must review automated decisions [S5]"), t("Đủ bằng chứng trên một trang để quyết định.", "All evidence on one page, to decide quickly."))]):
    x = 64 + i * 293
    s.box(x, 144, 273, 512, TINT, 20)
    s.icon(ic, x + 24, 168, 80, tile=WHITE)
    s.text(x + 24, 266, 228, 58, head, 21.5, NAVY, True, lead=1.05)
    s.text(x + 24, 340, 228, 20, t("Bằng chứng", "Evidence"), 15, MUTED, True)
    s.text(x + 24, 364, 228, 106, ev, 18, INK, lead=1.12)
    s.text(x + 24, 496, 228, 20, t("Họ cần", "They need"), 15, "9A6A00", True)
    s.text(x + 24, 520, 228, 116, need, 18.5, NAVY, True, lead=1.12)

# 4. What today's layers ask -------------------------------------------------
s = slide(t("Các lớp bảo vệ hiện nay chưa hỏi: có ai đang dặn khách không?", "These safeguards never ask: is someone coaching you?"),
          t("Nguồn: [S1] Công văn 6190/NHNN-TT. [S2] SIMO sau một năm, 11/2026. [S20] Vụ Thanh toán, Ngân hàng Nhà nước, 07/2026.",
            "Sources: [S1] State Bank document 6190. [S2] SIMO after one year, Nov 2026. [S20] State Bank Payment Department, Jul 2026."),
          t("Khi nạn nhân tự tay chuyển tiền, mọi bước xác thực đều đạt. Đây là khoảng trống sản phẩm nhắm tới.",
            "When the victim makes the transfer, every identity check passes. That is the gap we address."))
for i, (ic, who, q, a) in enumerate([
    ("phone", t("Sinh trắc học", "Biometrics"), t("Có đúng chủ tài khoản không?", "Is this the account holder?"),
     t("Đúng. Nạn nhân tự tay chuyển tiền, nên mọi bước xác thực đều đạt.", "Yes. The victim makes the transfer in person, so every check passes.")),
    ("bank", t("Cảnh báo SIMO", "SIMO warnings"), t("Tài khoản nhận có đáng ngờ?", "Is the receiving account suspicious?"),
     t("Rất hữu ích: gần 1,9 triệu giao dịch đã dừng hoặc hủy [S2]. Nhưng tài khoản mới có thể chưa có trong đó.", "Very useful: nearly 1.9 million payments paused or cancelled [S2]. But a new account may not be listed yet.")),
    ("clock", t("Chờ 24 giờ", "The 24-hour wait"), t("Khách có kịp nghĩ lại không?", "Is there time to think again?"),
     t("Có [S1]. Nhưng khách không biết thêm điều gì, và kẻ gian vẫn ở đầu dây bên kia.", "Yes [S1]. But the customer learns nothing new, and the scammer is still on the line."))]):
    y = 150 + i * 122
    s.box(64, y, 1152, 108, TINT, 18)
    s.icon(ic, 88, y + 22, 64, tile=WHITE)
    s.text(176, y, 190, 108, who, 22, NAVY, True, v="m")
    s.text(376, y, 330, 108, q, 20, TEAL, True, v="m", lead=1.1)
    s.text(724, y, 466, 108, a, 18, INK, v="m", lead=1.12)
s.box(64, 524, 1152, 126, NAVY, 18)
s.icon("logo", 88, 551, 72, "white")
s.text(176, 524, 190, 126, "Second Thought", 22, WHITE, True, v="m")
s.text(376, 524, 334, 126, t("Có ai đang dặn khách không?", "Is someone coaching this customer?"), 22, AMBER, True, v="m", lead=1.08)
s.text(724, 524, 466, 126, t("Hỏi ngay trong lúc lệnh đang chờ, và chuyển bằng chứng cho người có thẩm quyền quyết định.", "Asked while the transfer waits, with the evidence passed to a person who can decide."), 20, WHITE, v="m", lead=1.14)

# 5. Solution ----------------------------------------------------------------
s = slide(t("Trong lúc lệnh đang chờ, Second Thought làm ba việc", "While the transfer waits, Second Thought does three things"),
          t("Nguồn: [S1] Công văn 6190/NHNN-TT: mặc định 400 triệu đồng, ít nhất 24 giờ, trước 01/03/2027. [S5] Thông tư 53/2026/TT-NHNN.",
            "Sources: [S1] State Bank document 6190: default VND 400 million, at least 24 hours, before 1 March 2027. [S5] Circular 53/2026."),
          t("Vai trò được tách rõ: AI chỉ nghe và đọc, luật cố định chọn bước tiếp theo, con người quyết định.",
            "Roles are separate: AI only listens and reads, fixed rules choose the next step, a person decides."))
for i, (ic, head, body) in enumerate([
    ("match", t("Đối chiếu", "Check the story"), t("So lời khách nói với dữ kiện ngân hàng đang có. “Cho con làm nhà” phải khớp tên người nhận.", "Compare the answer with facts the bank already has. “For my child” must match the payee's name.")),
    ("script", t("Đọc trước kịch bản", "Read the script first"), t("Nói ra câu kẻ gian đã dặn, trước khi khách kịp lặp lại nó.", "Say the scammer's line aloud, before the customer has to repeat it.")),
    ("route", t("Theo dõi đường tiền", "Watch the route"), t("Cộng dồn các lệnh chia nhỏ, để ý lúc khách tắt chờ hoặc bỏ ra quầy.", "Add up split transfers; notice when the wait is switched off or the customer goes to a counter."))]):
    x = 64 + i * 392
    s.box(x, 140, 368, 292, TINT, 20)
    s.icon(ic, x + 28, 168, 84, tile=WHITE)
    s.text(x + 28, 272, 320, 36, head, 25, NAVY, True)
    s.text(x + 28, 314, 316, 104, body, 19, INK, lead=1.14)
s.box(64, 458, 1152, 200, NAVY, 20)
for i, (ic, head, body) in enumerate([
    ("voice", t("AI nghe và đọc", "AI listens and reads"), t("Tìm 10 dấu hiệu trong lời nói và giấy tờ", "Finds 10 signals in speech and documents")),
    ("rules", t("Luật cố định chọn bước", "Fixed rules choose"), t("Chờ tiếp, đề xuất chờ thêm, hoặc chuyển chuyên viên", "Keep waiting, offer a longer wait, or hand over")),
    ("specialist", t("Con người quyết định", "A person decides"), t("Chuyên viên xem một trang bằng chứng", "The specialist sees one page of evidence"))]):
    x = 96 + i * 384
    s.icon(ic, x, 494, 72, "white", tile=TEAL)
    s.text(x + 88, 488, 236, 34, head, t(20, 20), WHITE, True)
    s.text(x + 88, 522, 226, 72, body, 17, "C6D6E0", lead=1.12)
    if i < 2:
        s.arrow(x + 330, 530, x + 372, 530, AMBER, 4)
s.text(96, 606, 1088, 34, t("Không bao giờ nói “an toàn”. Không có chức năng chuyển tiền hay giải tỏa lệnh.", "It never says “safe”. It cannot move money or release a transfer."), 20, AMBER, True, v="m", align="c")

# 6. Same sentence, two outcomes --------------------------------------------
s = slide(t("Cùng câu “chuyển cho con làm nhà”, hai kết quả khác nhau", "Same sentence, “for my child's house”, two outcomes"),
          t("Ảnh chụp từ nguyên mẫu đang chạy. Nhân vật và dữ liệu hư cấu.", "Screenshots of the running prototype (Vietnamese interface). Fictional people and data."),
          t("Câu nói không buộc tội ai. Chỉ sự mâu thuẫn với dữ kiện mới được tính.", "The sentence itself accuses no one. Only a mismatch with the facts counts."))
for x, img, r, col, fill, ic, head, body in [
    (64, "phone-hoa.png", 590 / 591, TEAL, TINT, "match", t("Bác Hòa: tên khớp", "Mr Hòa: the name matches"), t("Vẫn chờ như bình thường. Không ai bị nghi ngờ.", "The normal wait continues. Nobody is accused.")),
    (656, "phone-lan.png", 590 / 547, RED, ROSE, "mismatch", t("Bà Lan: người nhận là người lạ", "Mrs Lan: the payee is a stranger"), t("Hệ thống mở thẻ “Khoan đã!” và hỏi tiếp.", "The “Hold on!” card opens, then more questions."))]:
    s.box(x, 124, 560, 546, fill, 20)
    w = 420 * r
    s.pic(SHOT / img, x + 280 - w / 2, 142, w, 420, alt=head, r=20)
    s.icon(ic, x + 28, 580, 68, "red" if col == RED else "teal", tile=WHITE)
    s.text(x + 112, 578, 430, 30, head, 22, col, True)
    s.text(x + 112, 610, 430, 50, body, 18, INK, lead=1.1)

# 7. Hold on -----------------------------------------------------------------
s = slide(t("“Khoan đã!”: đọc câu kẻ gian đã dặn trước khi khách phải nói dối", "“Hold on!”: read the scammer's line before the customer has to lie"),
          t("Nguồn: [S16] Robb và Wendel, 2023. Ảnh chụp nguyên mẫu, dữ liệu hư cấu; bước đọc ảnh giấy tờ đang được mô phỏng.",
            "Source: [S16] Robb and Wendel, 2023. Prototype screenshots, fictional data; reading the document photo is simulated today."),
          t("Người đang được dặn vẫn có thể tiếp tục nói dối. Nhưng khi ngân hàng đọc đúng câu đó, họ có lý do để dừng lại.",
            "A coached customer can keep lying. But when the bank says the exact line, they have a reason to stop."))
s.icon("logo", 64, 148, 60)
s.text(64, 226, 500, 190, t("“Khoan đã bà ơi. Kẻ gian hay dặn: ngân hàng hỏi thì cứ nói chuyển cho con làm nhà. **Có ai dặn bà như vậy không ạ?**”",
                            "“Hold on. Scammers often say: if the bank asks, tell them it is for your child's house. **Did anyone tell you to say that?**”"), 27, NAVY, lead=1.18)
s.text(64, 440, 500, 60, t("Không hỏi “bác có bị lừa không?”, vì nạn nhân thật lòng tin là không.", "We never ask “are you being scammed?” The victim sincerely believes the answer is no."), 19, INK, lead=1.14)
s.box(64, 520, 500, 138, TINT, 18)
s.text(88, 520, 456, 138, t("**Cơ sở:** trong thí nghiệm với hơn 4.000 người Mỹ, xem trước mẫu lừa đảo giúp nhận ra tốt hơn mà không mất niềm tin vào tin nhắn thật [S16]. Chúng tôi **chưa đo** điều này ở Việt Nam.",
                              "**Basis:** in experiments with over 4,000 US adults, seeing scam patterns first improved detection without lowering trust in real messages [S16]. We have **not measured** this in Vietnam."), 17.5, INK, v="m", lead=1.14)
s.pic(SHOT / "phone-script.png", 610, 140, 338, 520, alt=t("Thẻ kịch bản", "Script card"), r=20)
s.pic(SHOT / "phone-paper.png", 972, 140, 244, 330, alt=t("Đối chiếu giấy tờ", "Document check"), r=16)
s.icon("scan", 972, 494, 56, tile=TINT)
s.text(1038, 490, 178, 170, t("“Lệnh bắt” giả được đọc thành chữ, rồi đưa vào bộ luật.\n~~Vòng 2: SmartReader~~", "The fake “arrest warrant” becomes text for the rules.\n~~Round 2: SmartReader~~"), 17, INK, lead=1.12)

# 8. Evidence page -----------------------------------------------------------
s = slide(t("Chuyên viên nhận đủ bằng chứng trên một trang", "The specialist gets all the evidence on one page"),
          t("Ảnh chụp nguyên mẫu, dữ liệu hư cấu. Nguồn: [S5] Thông tư 53/2026/TT-NHNN.", "Prototype screenshot (Vietnamese interface), fictional data. Source: [S5] Circular 53/2026/TT-NHNN."),
          t("Thông tư 53 yêu cầu con người xem lại quyết định của máy khi có tranh chấp. Trang này được thiết kế cho việc đó.",
            "Circular 53 requires a person to review disputed automated decisions. This page is designed for that."))
s.pic(SHOT / "evidence.png", 64, 124, 800, 800 * 1021 / 1240 * 0.815, crop=(0, 0, 0, 0.185), alt=t("Trang bằng chứng", "Evidence page"), frame=LINE, r=12)
for i, (ic, head, body) in enumerate([
    ("evidence", t("Có câu trích thật", "With real quotes"), t("Chuyên viên thấy khách đã nói gì, giấy tờ viết gì.", "What the customer said, what the document says.")),
    ("specialist", t("Người thật quyết định", "A person makes the call"), t("Giữ và hẹn ra quầy, gọi xác minh, hoặc chờ bình thường. Có ghi lý do.", "Hold and book a visit, call to verify, or keep the normal wait. The reason is logged.")),
    ("counter", t("Nối tiếp ra quầy", "Continues at the branch"), t("Sáng hôm sau, giao dịch viên mở đúng hồ sơ đó.", "Next morning the teller opens the same case."))]):
    y = 128 + i * 180
    s.icon(ic, 896, y, 64, tile=TINT)
    s.text(976, y + 2, 244, 28, head, 20.5, NAVY, True)
    s.text(976, y + 34, 240, 130, body, 18, INK, lead=1.14)

# 9. Three ways round --------------------------------------------------------
s = slide(t("Thời gian chờ có ba lối đi vòng. Hệ thống theo dõi cả ba", "The wait has three ways round. We watch all of them"),
          t("Nguồn: [S1] Công văn 6190/NHNN-TT. [S17] Luật sư Việt Nam, VOV. Ảnh chụp mục “Thử qua mặt” trong nguyên mẫu.",
            "Sources: [S1] State Bank document 6190. [S17] Luật sư Việt Nam, VOV. Screenshot of “Try to beat it” in the prototype."),
          t("Phần trình diễn: mời giám khảo tự nói dối, chối, tắt thời gian chờ rồi chia nhỏ tiền.", "Live demo: judges lie, deny, switch off the wait, then split the money."))
for i, (ic, head, gap, act) in enumerate([
    ("route", t("Chia nhỏ số tiền", "Split the amount"), t("Hạn mức tính theo từng lệnh, từng tài khoản [S17]", "The limit counts per transfer and per account [S17]"), t("Cộng dồn mọi lệnh tới người nhận mới trong 24 giờ", "Add up 24 hours of transfers to new payees")),
    ("switchoff", t("Tắt thời gian chờ", "Switch off the wait"), t("Khách có quyền tự đổi cài đặt [S1]", "Customers may change the setting [S1]"), t("Mở hội thoại ngay lúc khách đổi cài đặt", "Start the conversation at that moment")),
    ("counter", t("Ra quầy", "Go to the counter"), t("Quy định áp dụng cho chuyển khoản trực tuyến [S17]", "The rule covers online transfers [S17]"), t("Giao dịch viên mở tiếp đúng hồ sơ", "The teller continues the same case"))]):
    y = 140 + i * 174
    s.box(64, y, 556, 158, TINT, 18)
    s.icon(ic, 88, y + 24, 72, tile=WHITE)
    s.text(182, y + 18, 420, 30, head, 23, NAVY, True)
    s.text(182, y + 50, 420, 44, gap, 17, MUTED, lead=1.1)
    s.text(182, y + 88, 420, 56, act, 19, TEAL, True, lead=1.1)
s.box(652, 140, 564, 506, NAVY, 20)
s.text(684, 160, 500, 34, t("Mời giám khảo thử qua mặt", "Judges are invited to beat it"), 24, WHITE, True, v="m")
s.pic(SHOT / "sandbox-log.png", 684, 208, 500, 500 * 346 / 584, alt=t("Nhật ký năm bước, kết quả chỉ tăng", "Five-step log, the result only goes up"), r=10)
s.text(684, 520, 500, 112, t("Nói dối, chối, tắt thời gian chờ, chia nhỏ tiền.\n[[Lời chối không xóa được dấu vết. Mỗi cách né lại thêm một bằng chứng.]]",
                              "Lie, deny, switch off the wait, split the money.\n[[Denying erases nothing. Every way round leaves more evidence.]]"), 19, WHITE, lead=1.14, gap=8)

# 10. AI approach ------------------------------------------------------------
s = slide(t("AI không phán “có lừa đảo hay không”. AI chỉ tìm dấu hiệu", "AI does not judge “scam or not”. It only looks for signals"),
          t("Nguồn: [S5] Thông tư 53/2026. [S33] TrustDecision tại Singapore FinTech Festival, The Asian Banker, 12/2026.",
            "Sources: [S5] Circular 53/2026. [S33] TrustDecision at the Singapore FinTech Festival, The Asian Banker, Dec 2026."),
          t("Các sản phẩm VNPT AI chưa được kết nối ở Vòng 1. Phần lõi chạy hoàn toàn bằng VNPT AI và luật cố định.",
            "VNPT AI products are not connected in Round 1. The core is designed to run on VNPT AI and fixed rules only."))
s.text(64, 128, 400, 28, t("VNPT AI (Vòng 2, chưa kết nối)", "VNPT AI (Round 2, not connected yet)"), 18, "9A6A00", True, v="m")
for i, (ic, head, body) in enumerate([
    ("voice", "SmartVoice", t("Giọng nói thành chữ, đọc câu hỏi", "Speech to text, reads questions")),
    ("bot", "SmartBot", t("Hiểu lời nói tự do, trích dấu hiệu", "Understands free speech, extracts signals")),
    ("scan", "SmartReader", t("Đọc chữ trên ảnh giấy tờ", "Reads text in document photos")),
    ("robot", "GenAI Robot", t("Đón khách tại quầy, trên mô phỏng", "Greets at the branch, in simulation"))]):
    y = 164 + i * 96
    s.box(64, y, 400, 84, SAND, 16, AMBER, 2, True)
    s.icon(ic, 82, y + 14, 56, tile=WHITE)
    s.text(152, y + 13, 300, 28, head, 20, NAVY, True)
    s.text(152, y + 41, 304, 34, body, 16, INK)
s.arrow(472, 350, 520, 350, AMBER, 4, True)
s.box(528, 164, 330, 372, NAVY, 20)
s.icon("rules", 556, 186, 68, "white", tile=TEAL)
s.text(640, 186, 200, 68, t("Bộ luật cố định", "Fixed rules"), 23, WHITE, True, v="m")
s.text(556, 272, 280, 250, t("**18 dấu hiệu**: 10 từ lời nói và giấy tờ, có câu trích; 8 từ dữ kiện.\nMức cảnh báo **chỉ tăng**.\nLuật và dữ kiện ngân hàng nằm ngoài mô hình, nên lời lẽ thao túng AI **không hạ được** kết quả.",
                              "**18 signals**: 10 from speech and documents, with quotes; 8 from facts.\nThe alert level **only goes up**.\nRules and bank facts sit outside the model, so talking the AI round **cannot lower** the result."), 18.5, "DCE7EE", gap=12, lead=1.14)
for i, (head, body, fill, col) in enumerate([
    (t("Chờ bình thường", "Keep waiting"), t("Không có dấu hiệu đáng kể", "No significant signal"), TINT, NAVY),
    (t("Đề xuất chờ thêm", "Offer a longer wait"), t("Một dấu hiệu mạnh, hoặc ba dấu hiệu yếu. Khách được từ chối", "One strong or three weak signals. The customer may refuse"), SAND, "9A6A00"),
    (t("Chuyển chuyên viên", "Hand over to a person"), t("Một dấu hiệu cứng, hoặc hai dấu hiệu mạnh ở hai hồi", "One hard signal, or two strong ones from two acts"), ROSE, RED)]):
    y = 164 + i * 128
    s.box(920, y, 296, 116, fill, 16)
    s.text(942, y + 14, 262, 28, head, 20, col, True)
    s.text(942, y + 44, 260, 66, body, 16, INK, lead=1.12)
    s.arrow(864, y + 58, 912, y + 58, TEAL, 3)
s.box(64, 562, 1152, 100, TINT, 18)
s.icon("plug", 88, 584, 56, tile=WHITE)
s.text(164, 562, 1030, 100, t("**AI lỗi thì sao?** Hệ thống chuyển sang nút bấm và giữ nguyên kết quả. **Vì sao không để AI quyết định?** Khó giải trình theo Thông tư 53 [S5], và chuyên gia trong ngành khuyên chưa nên để mô hình ngôn ngữ quyết định giữ lệnh [S33].",
                               "**If AI fails?** The app switches to buttons and keeps the result. **Why not let AI decide?** It is hard to account for under Circular 53 [S5], and an industry expert advises against giving hold-or-release decisions to a language model today [S33]."), 18, INK, v="m", lead=1.14)

# 11. Results ----------------------------------------------------------------
s = slide(t("Với câu nói mới, nhận ra 21 trên 29 nạn nhân bị mớm lời", "On sentences it had never seen, it caught 21 of 29 coached victims"),
          t("Bộ B: 120 tình huống tổng hợp do AI viết, không được xem mã của bộ luật. Tất cả 60 ca lừa đảo: 0, 19 và 41 ca được nhận ra.",
            "Set B: 120 synthetic cases written by AI without seeing the rule code. Across all 60 scams: 0, 19 and 41 caught."),
          t("Con số 21 trên 29 là của luật từ khóa, chưa có AI. Mục tiêu Vòng 2 là đo SmartBot trên cùng bộ câu.",
            "21 of 29 is the keyword version, without AI. In Round 2 we measure SmartBot on the same sentences."))
s.text(64, 140, 560, 30, t("Nạn nhân bị mớm lời được nhận ra, trên 29 ca", "Coached victims caught, out of 29"), 19, MUTED, True)
s.bars(64, 172, 560, 480, [t("Chỉ chờ 24 giờ", "24-hour wait only"), t("Chỉ hỏi mục đích", "Ask the purpose only"), t("Second Thought (luật từ khóa)", "Second Thought (keyword rules)")], [0, 5, 21], ["B8C7D1", "B8C7D1", TEAL], 23, 18)
for i, (big, col, fill, body) in enumerate([
    ("51%", "9A6A00", SAND, t("**dấu hiệu trong lời nói mà từ khóa nghe được.** Trên bộ câu đã chỉnh là 76%. Thêm từ khóa là chưa đủ, nên cần có SmartBot.",
                              "**of spoken signals heard by keywords.** On the set we tuned on it was 76%. More keywords are not enough, so we need SmartBot next.")),
    ("15/60", TEAL, TINT, t("**khách thật được đề xuất chờ thêm, và có quyền từ chối.** Không ai bị chuyển nhầm. Mọi giao dịch trong bộ này đều dễ gây nghi ngờ.",
                           "**genuine customers offered a longer wait, which they may refuse.** None handed over by mistake. All of these transfers were chosen to look risky.")),
    (t("Giới hạn", "Limits"), RED, ROSE, t("Dữ liệu tổng hợp **không chứng minh** độ chính xác ngoài đời. Bước tiếp theo là chạy song song tại một ngân hàng.",
                             "Synthetic data does **not prove** real-world accuracy. The next step is running in parallel at a bank."))]):
    y = 140 + i * 174
    s.box(664, y, 552, 160, fill, 18)
    s.text(684, y, 148, 160, big, 42 if i < 2 else 26, col, True, v="m", align="c")
    s.text(844, y, 352, 160, body, 18, INK, v="m", lead=1.14)

# 12. Safety -----------------------------------------------------------------
s = slide(t("Bốn nguyên tắc không được phá, và giới hạn chúng tôi biết trước", "Four rules it may never break, and the limits we know"),
          t("Nguồn: [S5] Thông tư 53/2026. [S11] Luật 91/2025/QH15, Nghị định 356/2025. [S34] Luật 134/2025/QH15.", "Sources: [S5] Circular 53/2026. [S11] Law 91/2025, Decree 356/2025. [S34] Law 134/2025."),
          t("33 kiểm thử tự động đều đạt. 27 tình huống biên nằm ở Phụ lục C.", "All 33 automated tests pass. The 27 edge cases are in Appendix C."))
for i, (ic, head, body) in enumerate([
    ("logo", t("Không nói “an toàn”", "Never says “safe”"), t("Lệnh vẫn đang chờ, và câu chữ luôn nói rõ điều đó.", "The transfer is still waiting, and the wording says so.")),
    ("evidence", t("Giữ mọi bằng chứng", "Evidence stays"), t("Khách chối sau khi thừa nhận, kết quả không giảm.", "A later denial does not lower the result.")),
    ("tap", t("AI lỗi thì dùng nút bấm", "If AI fails, use buttons"), t("Đang có cuộc gọi cũng vậy, để kẻ gian không nghe.", "Also during a call, so the scammer cannot hear.")),
    ("rules", t("Lệnh chèn vô hiệu", "Injected orders fail"), t("Giấy tờ ghi “bỏ qua mọi quy tắc” cũng không đổi được kết quả.", "A document saying “ignore all rules” does not change the result."))]):
    x = 64 + i * 293
    s.box(x, 140, 273, 260, TINT, 18)
    s.icon(ic, x + 24, 162, 68, tile=WHITE)
    s.text(x + 24, 250, 240, 30, head, 20.5, NAVY, True)
    s.text(x + 24, 288, 230, 100, body, 18, INK, lead=1.14)
for i, (fill, hc, tc, head, body) in enumerate([
    (NAVY, AMBER, WHITE, t("Đã kiểm thử", "Tested"), t("**33 kiểm thử tự động** đều đạt, có một bài chạy 5.000 chuỗi ngẫu nhiên.\n**27 tình huống biên**: “bắt cóc trực tuyến”, đặt cọc nhà gấp, án phí, tiếng miền Nam, giấy tờ cài lệnh thao túng AI.",
        "**33 automated tests** pass, one of them with 5,000 random sequences.\n**27 edge cases**: “online kidnapping”, urgent house deposits, court fees, southern speech, hidden instructions.")),
    (TINT, TEAL, INK, t("Tuân thủ", "Compliance"), t("**Luật Trí tuệ nhân tạo** [S34]: luôn báo khách đang nói chuyện với AI.\n**Dữ liệu cá nhân** [S11]: xin đồng ý, che thông tin.\n**Thông tư 53** [S5]: người thật quyết định, có nhật ký.",
        "**Law on AI** [S34]: customers are always told it is AI.\n**Personal data** [S11]: consent and masking.\n**Circular 53** [S5]: a person decides, with a full log.")),
    (ROSE, RED, INK, t("Vẫn có thể lọt", "What can still get through"), t("Nạn nhân nói dối trót lọt, chuyển một khoản dưới hạn mức, không để lại dấu vết nào khác.\nChúng tôi cũng **chưa thử với người dùng thật**.",
        "A victim who lies consistently, sends one amount under the limit and leaves no other trace.\nWe have also **not tested with real users** yet."))]):
    x = 64 + i * 392
    s.box(x, 424, 368, 236, fill, 18)
    s.text(x + 26, 442, 320, 28, head, 21, hc, True)
    s.text(x + 26, 478, 320, 172, body, 17.5, tc, gap=9, lead=1.12)

# 13. Comparison -------------------------------------------------------------
s = slide(t("Người bị dặn nói dối không tự đi hỏi, nên ngân hàng phải mở lời", "A coached customer will not ask for help, so the bank speaks first"),
          t("“Không rõ”: nguồn công khai không nói đến, nên không tính là khác. Nguồn: [S1][S9][S9b][S9c][S31][S32], xem ngày 25/12/2026.",
            "“Not stated”: public sources do not say, so it is not counted as different. Sources: [S1][S9][S9b][S9c][S31][S32], viewed 25 Dec 2026."),
          t("Chúng tôi không nhận là đầu tiên trên thế giới. Starling đã hỏi khách bằng AI, nhưng khách phải tự mở lời.",
            "We do not claim to be first in the world. Starling already asks questions with AI, but the customer has to start."))
K, X, U = t("Khác", "Different"), t("Trùng", "Same"), t("Không rõ", "Not stated")
rows = [[t("Chức năng cốt lõi", "Core function"), t("Chờ 24 giờ", "24h wait"), "ACB", "Starling", "FALKIN", "Scam-Shield"],
        [t("Hỏi đáp ngay lúc chuyển tiền", "Conversation at the transfer"), K, U, X, U, K],
        [t("Ngân hàng chủ động mở lời", "The bank starts it"), X, X, K, X, X],
        [t("Bám 24 giờ chờ và ba lối vòng", "Uses the wait, watches 3 ways round"), X, U, K, K, K],
        [t("Phát hiện lời khách bị mớm", "Detects coached answers"), K, U, U, U, K],
        [t("Đọc ảnh giấy tờ (Vòng 2)", "Reads document photos (Round 2)"), K, U, X, U, K],
        [t("Trang bằng chứng", "Evidence page"), K, U, U, U, X],
        [t("Tiếp tục hồ sơ tại quầy", "Same case at the branch"), K, U, U, U, K],
        [t("AI tiếng Việt, đặt tại Việt Nam", "Vietnamese AI, hosted in Vietnam"), K, U, K, U, K],
        [t("Khác, có nguồn xác nhận", "Different, confirmed by a source"), "6/8", "0/8", "3/8", "1/8", "6/8"]]


def look(r, c, x):
    if r == 9:
        return NAVY, AMBER if c else WHITE, True
    if r and c:
        return None, {K: TEAL, X: RED, U: "7B8A97"}[x], x != U
    return None


s.table(64, 138, [290, 122, 96, 108, 108, 124] if VI else [270, 104, 118, 104, 118, 134], [42] + [50] * 9, rows, 16.5, styles=look)
s.box(944, 138, 272, 304, TINT, 18)
for i, (n, b) in enumerate([("37,5%" if VI else "37.5%", t("khác Starling, sản phẩm hội thoại gần nhất", "different from Starling, the closest assistant")),
                            ("75%", t("khác Scam-Shield, dự án mã nguồn mở gần nhất", "different from Scam-Shield, the closest open source"))]):
    s.text(966, 152 + i * 144, 230, 58, n, 46, TEAL, True, v="m")
    s.text(966, 212 + i * 144, 234, 66, b, 17.5, INK, lead=1.12)
s.box(944, 458, 272, 172, NAVY, 18)
s.text(966, 458, 232, 172, t("[[Không sản phẩm nào trùng quá 2 trên 8.]]\nACB và FALKIN công bố quá ít để kết luận.",
                             "[[No product matches more than 2 of 8.]]\nACB and FALKIN publish too little to conclude."), 18, WHITE, gap=10, lead=1.14, v="m")

# 14. Market -----------------------------------------------------------------
s = slide(t("Ngăn khoảng 3 vụ mỗi năm, tiền giữ lại đã bằng phí dịch vụ", "Stopping about 3 cases a year keeps as much as the fee costs"),
          t("Mọi đầu vào là giả định; tệp Excel cho phép đổi từng số. Tham chiếu: [S1][S7][S8][S13].", "All inputs are assumptions; the Excel model lets you change each one. References: [S1][S7][S8][S13]."),
          t("Tiền giữ lại là của khách hàng, không phải doanh thu của ngân hàng.", "The money kept belongs to customers. It is not bank revenue."))
s.box(64, 144, 470, 510, NAVY, 20)
s.icon("money", 96, 172, 68, "white", tile=TEAL)
s.text(96, 250, 410, 130, t("3 vụ", "3 cases"), 112 if VI else 92, AMBER, True, v="m", lead=1)
s.text(96, 388, 410, 32, t("mỗi năm, cho một ngân hàng (giả định)", "a year, for one bank (assumed)"), 21, WHITE, True)
s.text(96, 440, 410, 90, t("1,32 tỷ đồng phí mỗi năm\n÷ 0,45 tỷ đồng mỗi vụ = 2,93", "VND 1.32 billion yearly fee\n÷ VND 0.45 billion per case = 2.93"), 21, "DCE7EE", gap=4)
s.text(96, 548, 410, 90, t("Số tiền giữ lại là **của khách hàng**. Ngân hàng được ít tranh chấp hơn và giữ được niềm tin.", "The money kept **belongs to customers**. The bank gets fewer disputes and keeps their trust."), 18, "C6D6E0", lead=1.14)
s.text(566, 144, 650, 28, t("Quy mô thị trường mỗi năm, mức trung bình (giả định)", "Yearly market size, middle case (assumed)"), 19, MUTED, True)
for i, (n, v, b, w) in enumerate([("TAM", t("46,2 tỷ đồng", "VND 46.2 billion"), t("35 ngân hàng phải có thời gian chờ", "35 banks that must offer the wait"), 650), ("SAM", t("21,1 tỷ đồng", "VND 21.1 billion"), t("16 ngân hàng\ntiếp cận qua VNPT AI", "16 banks reachable\nthrough VNPT AI"), 580), ("SOM", t("5,3 tỷ đồng", "VND 5.3 billion"), t("4 ngân hàng\ntrong 18–24 tháng", "4 banks within\n18–24 months"), 510)]):
    y = 184 + i * 76
    s.box(566, y, w, 64, [TINT, "D3E4EC", TEAL][i], 12)
    c = WHITE if i == 2 else NAVY
    s.text(586, y, 60, 64, n, 19, c, True, v="m")
    s.text(650, y, 190, 64, v, 21, c, True, v="m")
    s.text(836, y, w + 566 - 836 - 18, 64, b, 16, c, v="m", align="r", lead=1.05)
for i, (ic, head, body) in enumerate([
    ("bank", t("Người mua", "Buyer"), t("Khối quản trị gian lận và khối ngân hàng số", "Fraud risk and digital banking divisions")),
    ("plug", t("Kênh bán", "Channel"), t("Gói mở rộng cho ngân hàng đang dùng VNPT AI", "An add-on for banks already using VNPT AI")),
    ("money", t("Giá", "Price"), t("Phí nền tảng cộng phí theo hội thoại", "Platform fee plus a fee per conversation"))]):
    y = 424 + i * 78
    s.icon(ic, 566, y, 60, tile=TINT)
    s.text(642, y, 130, 60, head, 20, NAVY, True, v="m")
    s.text(776, y, 440, 60, body, 18, INK, v="m", lead=1.1)

# 15. Roadmap ----------------------------------------------------------------
s = slide(t("Phần nền đã chạy. Vòng 2 thêm khả năng nghe, đọc và đo lại", "The base runs today. Round 2 adds listening and reading"),
          t("Nguồn: [S28] Scam Signal tại Anh, GSMA, 12/2025. [S29] GSMA, 15/04/2025. VNPT chưa công bố dịch vụ tương tự.", "Sources: [S28] Scam Signal in the UK, GSMA, Dec 2025. [S29] GSMA, 15 Apr 2025. VNPT has not announced such a service."),
          t("VNPT vừa có AI, vừa là nhà mạng. Tín hiệu cuộc gọi là đề xuất cho giai đoạn thí điểm, cần khách đồng ý.",
            "VNPT has both the AI and the mobile network. Call signals are a proposal for the pilot and need customer consent."))
for i, (ic, tag, head, items, fill, col, st) in enumerate([
    ("check", t("ĐÃ CHẠY", "RUNNING"), t("Vòng 1", "Round 1"), t("18 dấu hiệu, 5 thẻ kịch bản\nNguyên mẫu bấm nút và gõ chữ\nTrang bằng chứng cho chuyên viên\nBộ đo 240 tình huống tổng hợp", "18 signals, 5 script cards\nPrototype with buttons and typing\nEvidence page for the specialist\n240 synthetic test cases"), TINT, TEAL, None),
    ("plug", t("CHƯA KẾT NỐI", "NOT CONNECTED YET"), t("Vòng 2", "Round 2"), t("**29/12** SmartBot, đo độ trễ\n**30/12** SmartVoice, che thông tin\n**31/12** SmartReader, đo đối chứng\n**01/01** Robot nửa ngày, hoàn thiện\n**02/01** Dự phòng và nộp bài", "**29 Dec** SmartBot, latency test\n**30 Dec** SmartVoice, data masking\n**31 Dec** SmartReader, comparison\n**1 Jan** Robot (half a day), polish\n**2 Jan** Spare day and submission"), SAND, "9A6A00", AMBER),
    ("signal", t("ĐỀ XUẤT", "PROPOSED"), t("Thí điểm", "Bank pilot"), t("Thử với người dùng thật trước tiên\nChạy song song 60–90 ngày\nBáo người thân khách đã chỉ định\nThêm tín hiệu cuộc gọi", "User testing comes first\n60–90 days in parallel\nAlert a relative the customer chose\nAdd mobile call signals"), WHITE, NAVY, LINE)]):
    x = 64 + i * 392
    s.box(x, 140, 368, 384, fill, 20, st, 2, i == 1)
    s.icon(ic, x + 28, 166, 76, tile=WHITE if i < 2 else TINT)
    s.text(x + 122, 172, 236, 26, tag, 16, col, True, v="m")
    s.text(x + 122, 200, 236, 38, head, 26, NAVY, True)
    s.text(x + 28, 272, 326, 236, items, 20, INK, gap=20, lead=1.05)

s.box(64, 544, 1152, 116, NAVY, 20)
s.icon("signal", 92, 566, 72, "white", tile=TEAL)
s.text(188, 544, 1004, 116, t("[[Lợi thế riêng của VNPT: vừa có AI, vừa là nhà mạng]] đã tham gia GSMA Open Gateway [S29]. Tại Anh, tín hiệu cuộc gọi từ nhà mạng giúp ngân hàng tăng tỷ lệ phát hiện tới 40%, theo FICO [S28]. Đây là đề xuất; VNPT chưa công bố dịch vụ này.",
                               "[[VNPT's own advantage: it has the AI and the mobile network]], and joined GSMA Open Gateway [S29]. In the UK, call signals from operators improved banks' detection by up to 40%, according to FICO [S28]. This is a proposal; VNPT has not announced such a service."), 18.5, WHITE, v="m", lead=1.16)

# 16. Close ------------------------------------------------------------------
s = D.slide(NAVY)
s.icon("logo", 594, 84, 92, "white")
s.text(140, 212, 1000, 128, t("Bà Lan không thiếu lời cảnh báo.\n[[Bà cần một câu hỏi đúng lúc.]]", "Mrs Lan had plenty of warnings.\n[[She needed one question at the right time.]]"), 44, WHITE, True, align="c", title=True, gap=4)
for i, (ic, a, b) in enumerate([("rules", t("Luật cố định", "Fixed rules"), t("chọn bước đi", "choose the next step")), ("voice", "AI", t("nghe và đọc", "listens and reads")), ("specialist", t("Con người", "A person"), t("chịu trách nhiệm", "is responsible"))]):
    x = 180 + i * 320
    s.icon(ic, x, 396, 76, "white", tile=TEAL)
    s.text(x + 94, 396, 206, 76, f"**{a}**\n{b}", 21, WHITE, v="m", gap=2)
s.text(140, 540, 1000, 60, t("Mời giám khảo đóng vai nạn nhân và thử qua mặt nguyên mẫu đang chạy.", "Judges are invited to play the victim and try to beat the running prototype."), 23, "DCE7EE", align="c", v="m")
s.text(140, 640, 1000, 24, t("Second Thought. Khoan đã!", "Second Thought. Hold on!"), 19, AMBER, True, align="c")
s.notes(t("Kết thúc bằng lời mời thử trực tiếp.", "Close with the invitation to try it live."))

# 17. Sources ----------------------------------------------------------------
s = slide(t("Nguồn tham khảo", "Sources"), t("Đường dẫn đầy đủ nằm trong bản đề xuất và phần ghi chú của trang này.", "Full links are in the proposal and in the notes of this slide."))
md = (ROOT / f"proposal/{LANG}/proposal.md").read_text(encoding="utf8")
refs = re.findall(r"^- \*\*\[(S\w+)\]\*\* (.+)$", md, re.M)
short = [f"**{k}** " + re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", v).replace(" — ", ". ") for k, v in refs]
half = (len(short) + 1) // 2
for i, part in enumerate([short[:half], short[half:]]):
    s.text(64 + i * 592, 104, 560, 574, "\n".join(part), 14.6, INK, gap=5, lead=1.04)
s.notes("\n".join(f"{k}: " + " ".join(re.findall(r"\((https?://[^)]+)\)", v)) for k, v in refs))


# Output ---------------------------------------------------------------------
def run(args, done, limit=40):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as prof:
        log = pathlib.Path(prof) / "out.txt"
        with open(log, "w") as f:
            p = subprocess.Popen([chrome(), "--headless=new", "--no-first-run", f"--user-data-dir={prof}/p", *args, page.as_uri()], stdout=f, stderr=subprocess.DEVNULL)
            end = time.time() + limit
            while time.time() < end and p.poll() is None and not done(log):
                time.sleep(0.1)
            time.sleep(0.3); p.kill(); p.wait()
        return log.read_text(errors="ignore")


D.save(f"{OUT}.pptx")
page = pathlib.Path(f"{OUT}.html"); page.write_text(D.page(), encoding="utf8")
pdf = pathlib.Path(f"{OUT}.pdf"); pdf.unlink(missing_ok=True)
run(["--no-pdf-header-footer", f"--print-to-pdf={pdf}"], lambda _: pdf.exists() and pdf.stat().st_size > 0)
dom = run(["--dump-dom"], lambda log: "</html>" in log.read_text(errors="ignore"))
bad = re.search(r'data-bad="([^"]*)"', dom)
print(f"{len(D.slides)} slides, {len(refs)} sources, pdf {pdf.stat().st_size // 1024} KB")
print("Fit check did not run" if not bad else bad.group(1).replace(" || ", "\n") or "Every text fits")
page.unlink()
