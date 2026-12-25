"""Build the Track 1 slides in Vietnamese or English.

    python proposal/build/make_deck.py vi proposal/dist/SecondThought_Slides_VI
writes <out>.pptx, <out>.pdf and <out>-review.png, and prints every text that does not fit.
Needs the icons (proposal/icons/make_icons.py --png), the drawings (proposal/art/art.py) and the screenshots
(proposal/build/shots.mjs) in proposal/dist, and the 3D pictures in proposal/art/plates.
"""
import pathlib, re, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "proposal/icons"))
from make_icons import chrome  # noqa: E402
from deckkit import AMBER, INK, LINE, MUTED, NAVY, RED, ROSE, SAND, TEAL, TINT, WHITE, Deck  # noqa: E402

LANG, OUT = sys.argv[1], pathlib.Path(sys.argv[2]).resolve()
VI = LANG == "vi"
SHOT, PLATE = ROOT / "proposal/dist/shots", ROOT / "proposal/art/plates"
PALE, DIM, GOLD = "DCE7EE", "A9BECB", "FFC94A"
SITE, FILM = "https://second-thought-vn.vercel.app", "https://youtu.be/uCkspYqLQYo"
D = Deck(ROOT / "proposal/dist/icons", ROOT / "proposal/dist/art", "Second Thought" + (" (Khoan đã!)" if VI else " (Hold on!)"), LANG)


def t(vi, en):
    return vi if VI else en


def slide(title, source="", notes="", bg=WHITE, x=64, y=44, w=1152, h=88, size=38, art=None, plate=None, foot=None, tc=None, num=None, alt=""):
    """Art or a 3D picture fills the slide; the title, the text and the footer stay editable on top."""
    s = D.slide(bg)
    if art:
        s.art(art, alt=alt)
    if plate:
        s.plate(PLATE / f"{plate}.jpg", alt=alt)
    dark = bg == NAVY
    s.text(x, y, w, h, title, size, tc or (WHITE if dark else NAVY), True, title=True, lead=.98, gap=0)
    foot = foot or (DIM if dark else MUTED)
    if source:
        s.text(64, 690, 1080, 18, source, 13, foot)
    for i in (0, 1):
        s.box(1178 + i * 7, 691, 4, 13, NAVY if bg == "F0B02A" else AMBER, r=1)
    s.text(1192, 690, 28, 18, str(len(D.slides)), 13, num or foot, align="r")
    s.notes(notes)
    return s


# 1. Cover -------------------------------------------------------------------
s = D.slide(NAVY)
s.plate(PLATE / "cover.jpg", alt=t("Câu “Chuyển cho con làm nhà” treo trên dây rối", "The sentence “It is for my child's house” hanging on puppet strings"))
s.icon("logo", 64, 70, 84, "white")
s.text(64, 172, 600, 190, "Second\nThought", 88, WHITE, True, title=True, lead=.9, gap=0)
s.text(64, 372, 560, 62, t("“Khoan đã!”", "“Khoan đã!” means “Hold on!”"), t(48, 32), AMBER, True, v="m")
s.text(64, 446, 490, 120, t("Trợ lý AI giúp ngân hàng nhận ra khách đang bị kẻ gian mớm lời, ngay trong 24 giờ chờ chuyển tiền.",
                            "A conversation that helps banks notice when a scammer is coaching the customer, during the 24-hour wait on a transfer."), t(24, 22), PALE, lead=1.12)
s.text(64, 632, 620, 44, t("VNPT AI Hackathon 2026, Vòng 1. Bảng 1, Chủ đề 01: Tài chính – Ngân hàng\nĐội Second Thought (một thành viên), 25/12/2026",
                           "VNPT AI Hackathon 2026, Round 1. Track 1, Topic 01: Banking and finance\nTeam Second Thought (one member), 25 December 2026"), 15, DIM, gap=4)
s.text(760, 632, 456, 44, t("Câu kẻ gian dặn sẵn để đối phó với ngân hàng [S13]", "“It is for my child's house”: the answer a scammer prepared for the bank [S13]"), 15, DIM, align="r", v="b")
s.notes(t("Kẻ gian không chỉ lừa người ta chuyển tiền, mà còn dặn sẵn câu trả lời khi ngân hàng hỏi. Second Thought dùng thời gian chờ để nói ra câu đó trước. Hình 3D do đội tự dựng.",
          "Scammers do more than make people send money. They also prepare the answer for the bank. Second Thought uses the wait to say that line first. The 3D picture is our own."))

# 2. Two real cases ----------------------------------------------------------
s = slide(t("Hai nạn nhân của “công an giả”, hai kết cục khác nhau", "Two victims of fake police, two different endings"),
          t("Nguồn: [S3] Bộ Công an, 12/2025. [S13] CafeF, 11/2026. [S24] Luật sư Việt Nam, 10/2026; bài báo không nêu kênh chuyển tiền.",
            "Sources: [S3] Ministry of Public Security, Dec 2025. [S13] CafeF, Nov 2026. [S24] Luật sư Việt Nam, Oct 2026; the article does not name the channel."),
          t("Ở Hà Tĩnh, may là có người thấy lạ. Lời dặn cụ thể tới từng câu: cứ nói chuyển cho con làm nhà. Cả nước mất hơn 6.000 tỷ đồng vì lừa đảo trực tuyến trong 11 tháng đầu năm 2025 [S3].",
            "In Hà Tĩnh a person noticed something was wrong. The coaching was precise: say it is for your child's house. Online scams cost the country over VND 6,000 billion in the first 11 months of 2025 [S3]."))
s.plate(PLATE / "kept.jpg", 0, 124, 640, 290, crop=(.06, .22, .33, .2759), alt=t("921 viên gạch vàng xếp thành số 921 cạnh quầy giao dịch", "921 gold tiles forming the number 921 beside a bank counter"))
s.plate(PLATE / "lost.jpg", 640, 124, 640, 290, crop=(0, .1944, 0, 0), alt=t("Dòng gạch vàng chảy xuống miệng hố", "Gold tiles pouring into a hole"))
s.box(0, 414, 640, 200, TEAL, 0); s.box(640, 414, 640, 200, RED, 0)
for x, dx, head, amount, sub, body in [
    (64, t(238, 366), t("Hà Tĩnh, 02/11/2026", "Hà Tĩnh, 2 November 2026"), t("921 triệu", "VND 921 million"), t("đồng, giữ lại được", "kept"),
     t("Bị dặn giữ bí mật, ngân hàng hỏi thì cứ nói **chuyển cho con làm nhà**. Nhân viên Agribank Nầm thấy lạ nên báo công an.",
       "Told to keep it secret and say it was **for a child's house**. Staff at Agribank Nầm noticed and called the police.")),
    (704, t(304, 366), t("Dĩ An, 21/10/2026", "Dĩ An, 21 October 2026"), t("Hơn 1,98 tỷ", "VND 1.98 billion"), t("đồng, mất trong một ngày", "and more, lost in one day"),
     t("Khoảng 9 giờ sáng, “công an” gọi tới. Nạn nhân bán tài sản trong nhà rồi **chuyển tiền nhiều lần**.",
       "Called by “police” at about 9 a.m., then sold family valuables. The money left in **many transfers**."))]:
    s.text(x, 430, 230, 22, head, 16, PALE, True)
    s.text(x, 452, 520, 62, amount, t(52, 44), WHITE, True, v="m", lead=1)
    s.text(x + dx, 454, 520 - dx, 58, sub, t(17, 19), GOLD, True, v="m", lead=1.05)
    s.text(x, 526, 520, 76, body, 18, WHITE, lead=1.12)
s.text(64, 622, 1152, 54, t("Ở quầy còn có người để ý. **Chuyển tiền trên điện thoại thì không có ai.**",
                            "At a counter, someone can notice. **Inside an app, no one can.**"), 25, NAVY, align="c", v="m")

# 3. Five acts ---------------------------------------------------------------
s = slide(t("Hỏi “chuyển tiền để làm gì?” là hỏi trúng câu kẻ gian đã dặn", "Scammers prepare an answer to “What is this payment for?”"),
          t("Cách chia năm hồi là của chúng tôi, rút từ các vụ đã lên báo [S12][S13][S18][S24][S25]; không phải cách phân loại của công an.",
            "Our own five-act model, drawn from published cases [S12][S13][S18][S24][S25]; not a police classification."),
          t("Người chuyển tiền thật hầu như không gặp hồi 4. Không ai làm ăn đàng hoàng lại dặn bạn nói dối ngân hàng. Second Thought để ý cả năm hồi, chứ không chỉ nghe câu trả lời.",
            "Act 4 almost never appears in a genuine transfer. No honest party tells you to lie to your bank. Second Thought checks all five acts, not only the answer."), NAVY, art="acts", y=48, size=t(36, 38),
          alt=t("Năm cảnh treo trên một thanh điều khiển rối; cảnh thứ tư được chiếu sáng", "Five scenes hanging from one puppet bar; the fourth is lit"))
acts = [(232, t("1. Mồi nhử", "1. Hook"), t("Giả công an, hứa lãi cao, yêu qua mạng", "Fake police, big returns, romance"), t("Đôi khi", "Sometimes")),
        (250, t("2. Áp lực", "2. Pressure"), t("“Trong một giờ”, dọa bắt, sợ mất cơ hội", "“Within the hour”, threats, fear of missing out"), t("Đôi khi", "Sometimes")),
        (236, t("3. Cô lập", "3. Isolation"), t("Giữ bí mật, không tắt máy, ở một mình", "Keep it secret, stay on the line, be alone"), t("Hiếm", "Rarely")),
        (214, t("4. Che đậy", "4. Cover story"), t("Dặn sẵn cách trả lời khi ngân hàng hỏi", "What to say when the bank asks"), t("Hầu như không", "Almost never")),
        (246, t("5. Dòng tiền", "5. Route"), t("Chia nhỏ tiền, tắt thời gian chờ, ra quầy", "Split it, switch off the wait, use a counter"), t("Hiếm khi cả ba", "Rarely together"))]
for i, (y, head, body, gen) in enumerate(acts):
    x, hot = 64 + i * 234 + 20, i == 3
    s.text(x, y + 168, 188, 32, head, t(24, 23), NAVY if hot else WHITE, True)
    s.text(x, y + 206, 180, 96, body, 18.5, INK if hot else PALE, lead=1.12)
    s.text(x, y + 316, 180, 20, t("Ở giao dịch thật?", "In genuine transfers?"), 14.5, "5A4206" if hot else DIM)
    s.text(x, y + 338, 184, 32, gen, 21, NAVY if hot else GOLD, True, lead=1)

# 4. Users -------------------------------------------------------------------
s = slide(t("Bốn nhóm người dùng, đều từ vụ việc và quy định có thật", "Four user groups, each drawn from real cases or rules"),
          t("Nguồn: [S1][S2][S5][S7][S8][S13][S18]. Vòng 1 chưa phỏng vấn ai; thử với người dùng là việc đầu tiên khi thí điểm.", "Sources: [S1][S2][S5][S7][S8][S13][S18]. No interviews in Round 1; user testing is the first step of the pilot."),
          t("Người mua là khối quản trị gian lận và khối ngân hàng số.", "The buyers are the fraud risk and digital banking divisions."), art="users", y=36, h=70,
          alt=t("Bốn nhân vật: bà cụ bị giật dây, người trẻ một mình với cuộc gọi, bác có ngôi nhà, chuyên viên đeo tai nghe", "Four figures: an older woman on strings, a young person alone with a call, a man with a house, a specialist with a headset"))
for i, (head, need, ev, c, c2) in enumerate([
    (t("Khách lớn tuổi\nbị mớm lời", "Older customers\nbeing coached"), t("Cần được nghe đúng câu kẻ gian đã dặn. Nút to, ít bước.", "Need to hear the scammer's own line. Big buttons, few steps."), t("Ba vụ giả danh công an, 260 đến 921 triệu đồng [S7][S8][S13]", "Three fake-police cases, VND 260 to 921 million [S7][S8][S13]"), WHITE, PALE),
    (t("Người trẻ\nbị cô lập", "Isolated\nyoung people"), t("Cần trả lời bằng nút bấm, để kẻ gian không nghe thấy.", "Need to answer by tapping, so the scammer cannot hear."), t("Sinh năm 2008, một mình trong khách sạn, bị giữ qua Zoom [S18]", "Born in 2008, alone in a hotel, kept on Zoom [S18]"), WHITE, PALE),
    (t("Khách\nchuyển tiền thật", "Genuine\ncustomers"), t("Trả lời một câu là xong, không bị coi như nghi phạm.", "Need one question and done, not to be treated as a suspect."), t("Từ 400 triệu đồng cho người nhận mới cũng có thể phải chờ [S1]", "VND 400 million to a new payee may also mean waiting [S1]"), NAVY, INK),
    (t("Chuyên viên,\ngiao dịch viên", "Specialists\nand tellers"), t("Cần đủ bằng chứng trên một trang để quyết định.", "Need all the evidence on one page to decide."), t("5,8 triệu cảnh báo một năm [S2]; phải xem lại quyết định của máy [S5]", "5.8 million warnings a year [S2]; must review automated decisions [S5]"), NAVY, INK)]):
    x = 28 + i * 320
    s.text(x, 142, 272, 62, head, 25, c, True, lead=1, gap=0)
    s.text(x, 212, 270, 66, need, 18.5, c, lead=1.1)
    s.text(x, 288, 266, 56, ev, 15.5, c2, lead=1.1)

# 5. What today's layers ask -------------------------------------------------
s = slide(t("Các lớp bảo vệ hiện nay chưa hỏi một câu:\ncó ai đang dặn khách không?", "Today's safeguards never ask: is someone coaching you?"),
          t("Nguồn: [S1] Công văn 6190/NHNN-TT. [S2] SIMO sau một năm, 11/2026. [S20] Vụ Thanh toán, Ngân hàng Nhà nước, 07/2026.",
            "Sources: [S1] State Bank document 6190. [S2] SIMO after one year, Nov 2026. [S20] State Bank Payment Department, Jul 2026."),
          t("Nạn nhân tự tay chuyển tiền nên bước xác thực nào cũng qua. Sợi dây điện thoại màu đỏ đi qua cả ba cánh cổng mà không cổng nào thấy. Second Thought lo đúng chỗ còn trống đó.",
            "When the victim makes the transfer, every identity check passes. The red phone cord runs through all three gates and none of them sees it. That is the gap we address."), art="gates", y=40,
          alt=t("Bà Lan qua ba cánh cổng đều được đánh dấu đạt, nhưng dây điện thoại của kẻ gian vẫn nối theo; hai thanh vàng chặn lại", "Mrs Lan passes three gates, each ticked, with the scammer's phone cord still attached; two amber bars stop her"))
for x, w, who, q, a, col in [
    (100, 236, t("Sinh trắc học", "Biometrics"), t("Có đúng chủ tài khoản không?", "Is this the account holder?"), t("Đúng. Nạn nhân tự tay chuyển tiền, nên bước nào cũng qua.", "Yes. The victim makes the transfer in person, so every check passes."), NAVY),
    (388, 236, t("Cảnh báo SIMO", "SIMO warnings"), t("Tài khoản nhận có đáng ngờ?", "Is this payee suspicious?"), t("Đã giúp dừng gần 1,9 triệu giao dịch [S2]. Nhưng tài khoản vừa mở có thể chưa nằm trong danh sách.", "Helped stop nearly 1.9 million payments [S2]. A new account may not be listed yet."), NAVY),
    (676, 236, t("Chờ 24 giờ", "The 24-hour wait"), t("Khách có kịp nghĩ lại không?", "Is there time to think again?"), t("Có [S1]. Nhưng kẻ gian có thể vẫn đang giữ máy.", "Yes [S1]. But the scammer is still on the line."), NAVY)]:
    s.text(x, 466, w, 30, who, 23, col, True)
    s.text(x, 500, 278, 26, q, t(17.5, 16), TEAL, True)
    s.text(x, 534, w, 110, a, 17.5, INK, lead=1.12)
s.box(960, 456, 256, 210, NAVY, 14)
s.text(982, 472, 216, 30, "Second Thought", 22, WHITE, True)
s.text(982, 506, 216, 54, t("Có ai đang dặn khách không?", "Is someone coaching you?"), 21, GOLD, True, lead=1.05)
s.text(982, 568, 216, 90, t("Hỏi ngay trong lúc chờ, rồi đưa bằng chứng cho người có quyền quyết định.", "Asked while the transfer waits; the evidence goes to a person who can decide."), 17, PALE, lead=1.1)

# 6. Solution ----------------------------------------------------------------
s = slide(t("Trong lúc tiền đang chờ, Second Thought làm ba việc", "While the transfer waits, Second Thought does three things"),
          t("Nguồn: [S1] Công văn 6190/NHNN-TT: mặc định 400 triệu đồng, ít nhất 24 giờ, trước 01/03/2027. [S5] Thông tư 53/2026/TT-NHNN.",
            "Sources: [S1] State Bank document 6190: default VND 400 million, at least 24 hours, before 1 March 2027. [S5] Circular 53/2026."),
          t("Không bao giờ nói “an toàn”. Không có chức năng chuyển tiền hay cho tiền đi sớm.",
            "It never says “safe”. It cannot move money or release a transfer."), NAVY, plate="wait", w=t(620, 700), h=130, size=40,
          alt=t("Lệnh 500 triệu đồng nằm giữa vòng 24 khối vàng, dây điện thoại đỏ vẫn cắm vào lệnh", "A VND 500 million transfer inside a ring of 24 amber blocks, a red phone cord still plugged into it"))
for i, (head, body) in enumerate([
    (t("Đối chiếu", "Check the story"), t("So lời khách nói với những gì ngân hàng đang biết. Đã nói chuyển cho con thì người nhận phải đúng tên con.", "Compare the answer with facts the bank has. “For my child” must match the payee's name.")),
    (t("Nói trước câu kẻ gian dặn", "Read the script first"), t("Nghe ngân hàng nói đúng câu mình vừa được dặn, khách có lý do để khựng lại.", "Say the scammer's line aloud, before the customer has to repeat it.")),
    (t("Theo dõi dòng tiền", "Watch the route"), t("Cộng dồn các khoản chia nhỏ, để ý lúc khách tắt thời gian chờ hoặc bỏ ra quầy.", "Add up split transfers; notice when the wait is switched off or the customer goes to a counter."))]):
    y = 206 + i * 126
    s.text(64, y - 8, 60, 92, str(i + 1), 76, AMBER, True, v="m", lead=1)
    s.text(132, y, 420, 32, head, 25, WHITE, True)
    s.text(132, y + 35, 412, 74, body, 18.5, PALE, lead=1.12)
s.text(64, 606, 620, 56, t("Không bao giờ nói “an toàn”.\nKhông chuyển tiền, không cho tiền đi sớm.", "It never says “safe”.\nIt cannot move money or release a transfer."), 20, GOLD, True, v="m", gap=2)

# 7. Same sentence, two outcomes --------------------------------------------
s = slide(t("Cùng nói “chuyển cho con làm nhà”, hai kết quả khác nhau", "Same sentence, “for my child's house”, two outcomes"),
          t("Màn hình chụp từ bản mẫu đang chạy. Nhân vật và dữ liệu hư cấu.", "Screens from the running prototype (Vietnamese interface). Fictional people and data."),
          t("Câu nói đó tự nó không có lỗi gì. Chỉ khi không khớp với dữ kiện, hệ thống mới ghi lại.", "The sentence itself accuses no one. Only a mismatch with the facts counts."), y=30, h=60)
for x, tint, col, shot, head, a, b, verdict, body, alt in [
    (64, "E6F1EC", "1E7A50", "phone-hoa", t("Bác Hòa", "Mr Hòa"), "Nguyễn Văn Nam", "NGUYEN VAN NAM", t("Hai tên khớp nhau", "The names match"), t("Tiền cứ chờ như thường, không ai bị nghi ngờ.", "The normal wait continues; nobody is accused."),
     t("Điện thoại của bác Hòa: hai tên khớp nhau", "Mr Hòa's phone: the two names match")),
    (652, "FAEBE8", RED, "phone-lan", t("Bà Lan", "Mrs Lan"), "Nguyễn Văn Tuấn", "TRAN VAN HUNG", t("Người nhận là người lạ", "The payee is a stranger"), t("Màn hình “Khoan đã!” hiện ra và hỏi tiếp.", "The “Hold on” screen opens and asks more."),
     t("Điện thoại của bà Lan: hai tên không khớp", "Mrs Lan's phone: the two names do not match"))]:
    s.box(x, 108, 564, 564, tint, 24)
    s.pic(SHOT / f"{shot}.png", x + 28, 124, 252, 531, alt=alt)
    s.text(x + 308, 150, 236, 44, head, 34, NAVY, True, lead=1)
    s.text(x + 308, 222, 236, 20, t("Khách nói con tên là", "Child's name given"), 15, MUTED)
    s.text(x + 308, 243, 236, 28, a, 20, INK, True)
    s.text(x + 308, 288, 236, 20, t("Chủ tài khoản nhận", "Receiving account"), 15, MUTED)
    s.text(x + 308, 309, 236, 28, b, 20, INK, True)
    s.text(x + 308, 384, 236, 62, verdict, 24, col, True, lead=1.04)
    s.text(x + 308, 450, 232, 110, body, 19, INK, lead=1.14)

# 8. Hold on -----------------------------------------------------------------
s = slide(t("“Khoan đã bà ơi. Kẻ gian hay dặn: ngân hàng hỏi thì cứ nói chuyển cho con làm nhà. Có ai dặn bà như vậy không ạ?”",
            "“Hold on. Scammers often say: if the bank asks, tell them it is for your child's house. Did anyone tell you to say that?”"),
          t("Nguồn: [S16] Robb và Wendel, 2023. Ảnh chụp bản mẫu, dữ liệu hư cấu.", "Source: [S16] Robb and Wendel, 2023. Prototype screenshot (Vietnamese interface), fictional data."),
          t("Người đang bị dặn vẫn có thể nói dối tiếp. Nhưng nghe ngân hàng nói đúng câu đó, họ có lý do để khựng lại. Bước đọc ảnh giấy tờ hiện chỉ mô phỏng; Vòng 2 sẽ dùng SmartReader.",
            "A coached customer can keep lying. But when the bank says the exact line, they have a reason to stop. Reading a document photo is simulated today; Round 2 uses SmartReader."), "F0B02A", art="pause", y=64, w=t(690, 660), h=300, size=t(50, 43), foot="5A4206")
s.text(64, 396, 640, 64, t("Nói ra câu kẻ gian đã dặn, **trước khi khách phải nói dối**. Không hỏi “bác có bị lừa không?”, vì nạn nhân thật lòng tin là không.",
                           "Say the scammer's line **before the customer has to lie**. We never ask “are you being scammed?”: the victim sincerely believes not."), 21, INK, lead=1.12)
s.box(64, 512, 640, 142, NAVY, 14)
s.text(90, 512, 590, 142, t("[[Dựa vào đâu?]] Thí nghiệm với hơn 4.000 người Mỹ cho thấy: xem trước mẫu lừa đảo thì nhận ra tốt hơn, mà vẫn tin tin nhắn thật [S16]. Ở Việt Nam, chúng tôi **chưa đo**.",
                            "[[Basis.]] In experiments with over 4,000 US adults, seeing scam patterns first improved detection without lowering trust in real messages [S16]. We have **not measured** this in Vietnam."), 18.5, WHITE, v="m", lead=1.14)
s.pic(SHOT / "phone-told.png", 1002, 112, 230, 485, alt=t("Khách đáp “Có, họ dặn tôi”: trợ lý cảm ơn và nói trước câu tiếp theo của kẻ gian", "The customer says “Yes, they told me”: the assistant thanks her and reads the scammer's usual next line"))
s.pic(SHOT / "phone-script.png", 744, 46, 293, 617, alt=t("Màn hình “Khoan đã!” trên bản mẫu", "The “Hold on” screen in the prototype"))

# 9. Evidence page -----------------------------------------------------------
s = slide(t("Chuyên viên thấy đủ bằng chứng trên một trang", "The specialist gets all the evidence on one page"),
          t("Ảnh chụp bản mẫu, dữ liệu hư cấu. Nguồn: [S5] Thông tư 53/2026/TT-NHNN.", "Prototype screenshot (Vietnamese interface), fictional data. Source: [S5] Circular 53/2026/TT-NHNN."),
          t("Theo Thông tư 53, khách khiếu nại quyết định của máy thì phải có người thật xem lại. Trang này làm ra cho việc đó.",
            "Circular 53 requires a person to review disputed automated decisions. This page is designed for that."), art="desk", y=36, h=60, foot="22384A", alt=t("Màn hình của chuyên viên", "The specialist's screen"))
s.pic(SHOT / "evidence.png", 470, 140, 746, 442, alt=t("Trang bằng chứng", "Evidence page"), r=6)
for i, (head, body) in enumerate([
    (t("Có nguyên văn", "With real quotes"), t("Thấy rõ khách nói gì, giấy tờ viết gì.", "What the customer said, what the document says.")),
    (t("Con người quyết định", "A person makes the call"), t("Giữ tiền và hẹn ra quầy, gọi xác minh, hoặc cứ chờ bình thường. Có ghi lý do.", "Hold and book a visit, call to verify, or keep waiting. Reasons are logged.")),
    (t("Ra quầy vẫn tiếp tục", "Continues at the branch"), t("Sáng hôm sau, giao dịch viên mở đúng hồ sơ đó.", "Next day, a teller opens the same case."))]):
    y = 128 + [0, t(88, 104), t(206, 214)][i]
    s.text(64, y, 360, 30, head, 23, TEAL, True)
    s.text(64, y + 32, 350, 70, body, 18.5, INK, lead=1.12)
s.art("desk_front", 118, 414, 224, 246.4, alt=t("Chuyên viên đeo tai nghe", "A specialist with a headset"), behind=False)

# 10. Three ways round -------------------------------------------------------
s = slide(t("Có ba cách lách thời gian chờ.\nHệ thống để ý cả ba", "The wait has three ways round.\nWe watch all of them"),
          t("Nguồn: [S1] Công văn 6190/NHNN-TT. [S17] Luật sư Việt Nam, VOV.", "Sources: [S1] State Bank document 6190. [S17] Luật sư Việt Nam, VOV."),
          t("Phần trình diễn: mời giám khảo tự tay nói dối, chối, tắt thời gian chờ rồi chia nhỏ tiền. Số bằng chứng là kết quả thật của bộ quy tắc trong bản mẫu.", "Live demo: judges lie, deny, switch off the wait, then split the money. The counts are what the real rule engine returns in the prototype."), art="detours", w=740, y=32, size=34, num=DIM,
          alt=t("Bản đồ: cổng 24 giờ ở giữa, ba đường vòng, mỗi đường có hai thanh vàng canh", "A map: the 24-hour gate in the middle, three ways round it, two amber bars on each"))
for x, y, n in ((330, 160, "1"), (246, 430, "2"), (166, 550, "3")):
    s.box(x, y, 32, 32, NAVY, 16); s.text(x, y, 32, 32, n, 18, WHITE, True, align="c", v="m")
for i, (head, gap, act) in enumerate([
    (t("Chia nhỏ số tiền", "Split the amount"), t("Hạn mức tính theo từng lệnh [S17]", "The limit is per transfer [S17]"), t("Cộng dồn trong 24 giờ", "Add up 24 hours of transfers")),
    (t("Tắt thời gian chờ", "Switch off the wait"), t("Khách được tự đổi cài đặt [S1]", "Customers may change it [S1]"), t("Hỏi chuyện ngay lúc đó", "Start the conversation then")),
    (t("Ra quầy", "Go to a counter"), t("Chỉ áp dụng khi chuyển online [S17]", "The rule is online only [S17]"), t("Giao dịch viên mở tiếp hồ sơ", "The teller continues the case"))]):
    x = 64 + i * 254
    s.text(x, 594, 246, 26, f"{i + 1}. {head}", 19.5, NAVY, True)
    s.text(x, 620, 244, 22, gap, 14.5, MUTED)
    s.text(x, 641, 244, 44, act, 17, TEAL, True, lead=1.05)
s.text(884, 44, 340, 80, t("Mời giám khảo\nthử qua mặt", "Judges are\ninvited to beat it"), 32, WHITE, True, lead=1, gap=0)
s.text(884, 142, 340, 110, t("Có chối thì dấu vết vẫn còn. Càng lách càng thêm bằng chứng.", "Denying erases nothing. Every way round leaves more evidence."), 21, GOLD, lead=1.14)
s.text(884, 252, 340, 28, SITE.split("//")[1], 20, WHITE, True, link=SITE)
s.text(884, 330, 340, 24, t("Số bằng chứng sau mỗi bước", "Pieces of evidence after each step"), 15, DIM)
for i, (n, lab) in enumerate([("1", t("Nói dối", "Lie")), ("1", t("Chối", "Deny")), ("2", t("Tắt chờ", "Wait off")), ("3", t("Chia nhỏ", "Split"))]):
    x = 884 + i * 90
    s.text(x - 6, 558 - [1, 1, 2, 3][i] * 56, 80, 40, n, 32, WHITE, True, align="c", v="m", lead=1)
    s.text(x - 8, 612, 86, 24, lab, 17, WHITE, True, align="c")

# 11. Who does what ----------------------------------------------------------
s = slide(t("AI không phán “có phải lừa đảo không”. Mỗi bên lo một việc", "AI does not judge “scam or not”. Each part has one job"),
          t("Nguồn: [S5] Thông tư 53/2026. [S33] TrustDecision tại Singapore FinTech Festival, The Asian Banker, 12/2026.",
            "Sources: [S5] Circular 53/2026. [S33] TrustDecision at the Singapore FinTech Festival, The Asian Banker, Dec 2026."),
          t("Vì sao không để AI quyết định? Vì rất khó giải trình theo Thông tư 53, và chuyên gia trong ngành cũng khuyên chưa nên để mô hình ngôn ngữ quyết định giữ hay cho đi một khoản tiền.",
            "Why not let AI decide? It is hard to account for under Circular 53, and an industry expert advises against giving hold-or-release decisions to a language model today."), plate="trio", y=36,
          alt=t("Ba bệ: micro, cái cân, con người", "Three plinths: a microphone, a balance, a person"))
for i, (head, job, body) in enumerate([
    ("AI", t("nghe và đọc", "listens and reads"), t("Tìm 10 dấu hiệu trong lời nói và giấy tờ, kèm nguyên văn.", "Finds 10 signals in speech and documents, with quotes.")),
    (t("Quy tắc cố định", "Fixed rules"), t("chọn cách xử lý", "choose the step"), t("Cứ chờ, khuyên chờ thêm, hoặc chuyển chuyên viên.", "Keep waiting, offer a longer wait, or hand over.")),
    (t("Con người", "A person"), t("quyết định", "decides"), t("Chuyên viên xem trang bằng chứng và chịu trách nhiệm.", "A specialist reads the evidence page and is responsible."))]):
    x = 96 + i * 384
    s.text(x, 518, 320, 40, head, 32, NAVY, True, align="c", lead=1)
    s.text(x, 556, 320, 34, job, 25, "9A6A00" if i == 2 else TEAL, True, align="c", lead=1)
    s.text(x + 14, 602, 292, 66, body, 18.5, INK, align="c", lead=1.12)

# 12. AI approach ------------------------------------------------------------
s = slide(t("18 dấu hiệu, một bộ quy tắc, ba cách xử lý", "18 signals go into one set of rules, with three ways out"),
          t("Bốn sản phẩm VNPT AI để dành cho Vòng 2, chưa kết nối. Hiện giờ phần lời nói đang dùng cách dò từ khóa.", "The four VNPT AI products are planned for Round 2 and not connected yet. Today speech is handled by keyword rules."),
          t("Các sản phẩm VNPT AI chưa được kết nối ở Vòng 1. Phần lõi được thiết kế để chạy hoàn toàn bằng VNPT AI và quy tắc cố định. AI lỗi thì hệ thống chuyển sang nút bấm và giữ nguyên kết quả.",
            "VNPT AI products are not connected in Round 1. The core is designed to run on VNPT AI and fixed rules only. If AI fails, the app switches to buttons and keeps the result."), art="machine", y=36, h=60,
          alt=t("Mười chấm vàng từ lời nói và giấy tờ, tám khối xanh từ dữ kiện, đi vào bộ quy tắc rồi ra ba hướng", "Ten amber dots from speech and documents, eight teal blocks from facts, into the rules and out three ways"))
s.text(64, 122, 330, 24, t("VNPT AI (Vòng 2, chưa kết nối)", "VNPT AI (Round 2, not connected)"), 16.5, "9A6A00", True, v="m")
for i, (ic, head, body) in enumerate([
    ("voice", "SmartVoice", t("Nghe khách nói, đọc câu hỏi", "Speech to text, reads questions")),
    ("bot", "SmartBot", t("Hiểu lời nói, tìm dấu hiệu", "Understands speech, finds signals")),
    ("scan", "SmartReader", t("Đọc chữ trên ảnh giấy tờ", "Reads text in document photos")),
    ("robot", "GenAI Robot", t("Đón khách ở quầy, bản mô phỏng", "Greets at the branch, simulated"))]):
    y = 168 + i * 66
    s.box(64, y, 288, 56, "FFF9EA", 12, AMBER, 2, True)
    s.icon(ic, 76, y + 9, 38)
    s.text(124, y + 7, 224, 22, head, 17.5, NAVY, True)
    s.text(124, y + 30, 226, 20, body, 13.5, INK)
s.box(64, 470, 288, 96, TEAL, 12)
s.text(84, 470, 252, 96, t("**Dữ kiện ngân hàng**\nTên người nhận, số tiền, cài đặt chờ, thao tác trong ứng dụng", "**Facts the bank has**\nPayee name, amount, wait setting, actions in the app"), 16, WHITE, v="m", gap=4, lead=1.1)
s.text(376, 146, 220, 26, t("10 từ lời nói, giấy tờ", "10 from speech, papers"), 17, "9A6A00", True)
s.text(420, 536, 190, 26, t("8 từ dữ kiện", "8 from facts"), 17, TEAL, True)
s.text(628, 408, 194, 64, t("Bộ quy tắc cố định\n[[cảnh báo chỉ tăng]]", "Fixed rules\n[[alert only goes up]]"), 17, WHITE, True, align="c", v="m", gap=2)
for y, col, head, body in [
    (152, RED, t("Chuyển chuyên viên", "Hand over to a person"), t("Một dấu hiệu nặng, hoặc hai dấu hiệu vừa ở hai hồi", "One hard signal, or two strong ones from two acts")),
    (282, "9A6A00", t("Khuyên chờ thêm", "Offer a longer wait"), t("Một dấu hiệu vừa, hoặc ba nhẹ. Khách được từ chối", "One strong signal or three weak. The customer may refuse")),
    (412, NAVY, t("Chờ bình thường", "Keep waiting"), t("Không có gì đáng kể", "No significant signal"))]:
    s.text(968, y, 256, 30, head, 22, col, True)
    s.text(968, y + 32, 250, 66, body, 17, INK, lead=1.1)
s.box(64, 594, 1152, 76, NAVY, 14)
s.text(92, 594, 1096, 76, t("[[Lừa được AI vẫn chưa đủ.]] Bộ quy tắc và dữ kiện nằm ngoài AI, nên nói khéo tới đâu cũng không hạ được mức cảnh báo. [[AI lỗi?]] Chuyển sang nút bấm, giữ nguyên kết quả.",
                             "[[Fooling the AI is not enough.]] Rules and facts sit outside the model, so words cannot lower the result. [[If AI fails?]] The app switches to buttons and keeps the result."), 18, WHITE, v="m", lead=1.14)

# 13. What we use -------------------------------------------------------------
s = slide(t("Vòng 2 dùng gì của VNPT AI, để làm gì", "The VNPT AI products we use in Round 2"),
          "",
          t("Bên trái là những gì đang chạy, không cần AI hay mạng. Bên phải là bốn sản phẩm VNPT AI: dùng để làm gì, nối vào ngày nào, hỏng thì sao. Thiếu sản phẩm nào thì hệ thống vẫn chạy bằng phần bên trái.",
            "On the left is what runs today, with no AI and no network. On the right are the four VNPT AI products: what each is for, when we connect it, and what happens if it fails. If any of them is missing, the left side still works."), x=432, w=784, y=40, h=60, size=t(36, 32))
s.box(0, 0, 392, 720, NAVY, 0)
s.text(64, 46, 300, 40, t("Đang chạy hôm nay", "Running today"), 27, WHITE, True, v="m", lead=1)
s.text(64, 88, 290, 44, t("Đội tự làm, không cần mạng", "Built by us, works offline"), 17, DIM)
for i, (ic, head, body) in enumerate([
    ("rules", t("Bộ quy tắc", "Rule engine"), t("18 dấu hiệu, ba cách xử lý", "18 signals, three ways out")),
    ("phone", t("Bản mẫu bấm được", "Working prototype"), t("Điện thoại của khách", "The customer's phone")),
    ("evidence", t("Trang bằng chứng", "Evidence page"), t("Màn hình của chuyên viên", "The specialist's screen")),
    ("check", t("Bộ đo", "Test set"), t("240 tình huống giả lập", "240 synthetic cases"))]):
    y = 158 + i * 126
    s.icon(ic, 64, y, 64, tile=WHITE)
    s.text(146, y + 4, 226, 30, head, 21, WHITE, True, v="m", lead=1)
    s.text(146, y + 36, 226, 26, body, 16.5, PALE)
for i, (ic, head, day, body, fail) in enumerate([
    ("voice", "SmartVoice", "30/12", t("Nghe khách nói rồi chuyển thành chữ, đọc câu hỏi thành tiếng.", "Turns the customer's speech into text and reads our questions aloud."), t("chuyển sang nút bấm", "switch to buttons")),
    ("bot", "SmartBot", "29/12", t("Hiểu người ta nói gì, tìm 10 dấu hiệu, kèm nguyên văn.", "Understands what people say, finds 10 signals and quotes them."), t("quay về dò từ khóa", "go back to keywords")),
    ("scan", "SmartReader", "31/12", t("Đọc chữ trên ảnh “lệnh bắt”, giấy báo nộp phí.", "Reads text in photos of “arrest warrants” and fee notices."), t("chụp lại, hoặc bỏ qua", "retake it, or skip")),
    ("robot", "GenAI Robot", "01/01", t("Đón khách ở quầy, mở tiếp đúng hồ sơ. Chạy trên trình mô phỏng.", "Greets customers at the branch and opens the same case. Simulated."), t("giao dịch viên tự mở", "the teller opens it"))]):
    x, y = 432 + i % 2 * 400, 128 + i // 2 * 276
    s.box(x, y, 384, 260, "FFF9EA", 18, AMBER, 2, True)
    s.icon(ic, x + 22, y + 22, 72, tile=WHITE)
    s.text(x + 110, y + 24, 256, 38, head, 27, NAVY, True, v="m", lead=1)
    s.text(x + 110, y + 64, 256, 26, t(f"Nối vào ngày {day}", "Connected on " + {"29/12": "29 Dec", "30/12": "30 Dec", "31/12": "31 Dec", "01/01": "1 Jan"}[day]), 16.5, "9A6A00", True)
    s.text(x + 22, y + 114, 342, 74, body, 20, INK, lead=1.14)
    s.text(x + 22, y + 208, 342, 30, t("**Nếu lỗi:** ", "**If it fails:** ") + fail, 17.5, TEAL, v="m")
s.text(432, 690, 730, 18, t("Vòng 1 chưa kết nối sản phẩm VNPT AI nào. Biểu tượng tự vẽ, không phải logo của VNPT. SmartUX: thử nếu kịp.",
            "No VNPT AI product is connected in Round 1. The icons are our own, not VNPT logos. SmartUX is tried if time allows."), 13, MUTED)

# 14. Results ----------------------------------------------------------------
s = slide(t("Gặp câu nói mới, vẫn nhận ra 21 trên 29 nạn nhân bị mớm lời", "On sentences it had never seen, it caught 21 of 29 coached victims"),
          t("Bộ B: 120 tình huống giả lập do AI viết, không được xem mã của bộ quy tắc. Tính cả 60 ca lừa đảo thì nhận ra 0, 19 và 41 ca.",
            "Set B: 120 synthetic cases written by AI without seeing the rule code. Across all 60 scams: 0, 19 and 41 caught."),
          t("21 trên 29 là kết quả của cách dò từ khóa, chưa có AI. Vòng 2 chúng tôi đo SmartBot trên cùng bộ câu. Sau đó mới tới chạy thử tại một ngân hàng.",
            "21 of 29 is the keyword version, without AI. In Round 2 we measure SmartBot on the same sentences. After that comes a parallel run at a bank."), "E9EEF2", plate="crowd", y=30, w=740, h=88, size=t(36, 34),
          alt=t("29 người, 21 người được nâng lên trên bệ", "29 figures, 21 of them raised on plinths"))
s.box(0, 470, 840, 206, WHITE, 0)
for i, (lab, n) in enumerate([(t("Chỉ chờ 24 giờ", "24-hour wait only"), "0"), (t("Chỉ hỏi mục đích", "Ask the purpose only"), "5"), (t("Second Thought (từ khóa)", "Second Thought (keywords)"), "21")]):
    y = 488 + i * 51.6
    s.text(64, y, 172, 48, lab, 17, INK, i == 2, v="m", lead=1.05)
    s.text(790 - 34, y, 60, 48, n, 32, ["7B8A97", TEAL, "9A6A00"][i], True, align="r", v="m", lead=1)
s.art("dots", 236, 486, 516, 154.8, alt=t("Ba hàng 29 người: 0, 5 và 21 người được tô màu", "Three rows of 29 people: 0, 5 and 21 coloured"), behind=False)
s.box(840, 0, 440, 720, NAVY, 0)
for y, big, c, body in [
    (56, "51%", GOLD, t("**dấu hiệu trong lời nói mà dò từ khóa bắt được.** Với bộ câu dùng để chỉnh thì được 76%. Vì vậy mới cần SmartBot.", "**of spoken signals heard by keywords.** On the set we tuned on it was 76%. That is why we need SmartBot.")),
    (266, "15/60", GOLD, t("**khách thật được khuyên chờ thêm, và họ được từ chối.** Không ai bị chuyển nhầm. Bộ này chỉ gồm những giao dịch dễ gây nghi.", "**genuine customers offered a longer wait, which they may refuse.** None handed over by mistake. All of these transfers were chosen to look risky."))]:
    s.text(880, y - 4, 350, 82, big, 70, c, True, v="m", lead=1)
    s.text(880, y + 80, 344, 116, body, 18.5, WHITE, lead=1.14)
s.text(880, 494, 350, 34, t("Chưa chứng minh được", "Not proven yet"), 25, "FF9C86", True)
s.text(880, 532, 344, 110, t("Dữ liệu giả lập **không chứng minh** được độ chính xác ngoài đời. Muốn biết thì phải chạy thử tại một ngân hàng.", "Synthetic data does **not prove** real-world accuracy. The next step is running in parallel at a bank."), 18.5, WHITE, lead=1.14)
s.box(1178, 691, 4, 13, AMBER, r=1); s.box(1185, 691, 4, 13, AMBER, r=1); s.text(1192, 690, 28, 18, str(len(D.slides)), 13, DIM, align="r")

# 15. Four promises ----------------------------------------------------------
s = slide(t("Bốn nguyên tắc không bao giờ được phá", "Four rules the system may never break"),
          t("33 bài kiểm tra tự động đều đạt; 27 tình huống khó nằm ở Phụ lục C.", "All 33 automated tests pass; the 27 edge cases are in Appendix C."),
          t("Nguyên tắc nào cũng có bài kiểm tra tự động đi kèm.", "Each rule is covered by automated tests."), NAVY, art="rules", y=60, h=60, size=42,
          alt=t("Bốn hình: dấu an toàn bị gạch bỏ, hồ sơ được ghim lại, giọng nói chuyển thành nút bấm, lệnh giấu trong giấy bị bức tường chặn", "Four pictures: a struck-out safe badge, pinned papers, a voice giving way to buttons, a hidden order bouncing off a wall"))
for i, (head, body) in enumerate([
    (t("Không nói “an toàn”", "Never says “safe”"), t("Tiền vẫn đang chờ, và câu chữ luôn nói rõ như vậy.", "The transfer is still waiting, and the wording says so.")),
    (t("Giữ mọi bằng chứng", "Evidence stays"), t("Khách lỡ khai rồi chối, mức cảnh báo vẫn không giảm.", "A later denial does not lower the result.")),
    (t("AI lỗi thì bấm nút", "If AI fails, use buttons"), t("Khách đang nghe điện thoại cũng vậy, để kẻ gian không nghe thấy.", "Also during a call, so the scammer cannot hear.")),
    (t("Không nghe lệnh giấu", "Hidden orders fail"), t("Giấy tờ có ghi “bỏ qua mọi quy tắc” cũng không đổi được kết quả.", "A document saying “ignore all rules” does not change the result."))]):
    x = 64 + i * 293
    s.text(x, 440, 273, 34, head, t(23.5, 23), WHITE, True, lead=1)
    s.text(x, 482, 258, 130, body, 20, PALE, lead=1.14)

# 16. Tests, law, limits -----------------------------------------------------
s = slide(t("Đã thử những gì, và điều gì vẫn có thể lọt", "What we tested, and what can still get through"),
          t("Nguồn: [S5] Thông tư 53/2026. [S11] Luật 91/2025/QH15, Nghị định 356/2025. [S34] Luật 134/2025/QH15.", "Sources: [S5] Circular 53/2026. [S11] Law 91/2025, Decree 356/2025. [S34] Law 134/2025."),
          t("33 bài kiểm tra tự động đều đạt. 27 tình huống khó nằm ở Phụ lục C. Chưa thử với người dùng thật.", "All 33 automated tests pass. The 27 edge cases are in Appendix C. Not yet tested with real users."), w=600, size=38)
s.box(720, 0, 560, 720, ROSE, 0)
for y, big, body in [(156, "33", t("**bài kiểm tra tự động** đều đạt, có một bài chạy 5.000 chuỗi thao tác ngẫu nhiên", "**automated tests** pass, one of them with 5,000 random sequences")),
                     (262, "27", t("**tình huống khó**: “bắt cóc trực tuyến”, đặt cọc nhà gấp, án phí, giọng miền Nam, giấy tờ giấu lệnh", "**edge cases**: “online kidnapping”, urgent house deposits, court fees, southern speech, hidden orders"))]:
    s.text(64, y - 6, 130, 102, big, 88, TEAL, True, v="m", lead=1)
    s.text(204, y, 460, 90, body, 20, INK, v="m", lead=1.14)
s.text(64, 392, 600, 30, t("Đúng luật ngay từ thiết kế", "Compliance by design"), 23, NAVY, True)
for i, (a, b) in enumerate([(t("Luật Trí tuệ nhân tạo [S34]", "Law on AI [S34]"), t("Luôn nói trước: đây là AI", "Customers are always told it is AI")),
                            (t("Dữ liệu cá nhân [S11]", "Personal data [S11]"), t("Xin đồng ý, che thông tin", "Consent first, details masked")),
                            (t("Thông tư 53 [S5]", "Circular 53 [S5]"), t("Người thật quyết định, có nhật ký", "A person decides, with a full log"))]):
    y = 436 + i * 74
    s.box(64, y, 600, 62, TINT, 12)
    s.text(86, y, 236, 62, a, 18.5, TEAL, True, v="m", lead=1.05)
    s.text(342, y, 310, 62, b, 18.5, INK, v="m", lead=1.08)
s.box(1178, 691, 4, 13, AMBER, r=1); s.box(1185, 691, 4, 13, AMBER, r=1); s.text(1192, 690, 28, 18, str(len(D.slides)), 13, MUTED, align="r")
s.art("net", 740, 8, 520, 390, alt=t("Tấm lưới giữ chín quả bóng, một quả lọt ra ngoài", "A net holding nine balls, one slipping past"), behind=False)
s.text(764, 420, 470, 36, t("Vẫn có thể lọt", "What can still get through"), 28, RED, True)
s.text(764, 468, 460, 190, t("Nạn nhân nói dối trót lọt, chuyển một khoản dưới hạn mức và không để lại dấu vết nào khác.\n**Chúng tôi chưa thử với người dùng thật.** Đó là việc đầu tiên khi thí điểm.",
                             "A victim who lies consistently, sends one amount under the limit and leaves no other trace.\n**We have not tested with real users yet.** That is the first step of the pilot."), 21, INK, gap=12, lead=1.14)

# 17. Comparison -------------------------------------------------------------
s = slide(t("Người bị dặn nói dối sẽ không tự đi hỏi,\nnên ngân hàng phải lên tiếng trước", "A coached customer will not ask for help, so the bank speaks first"),
          t("“Không rõ”: nguồn công khai không nói tới, nên không tính là khác. Nguồn: [S1][S9][S9b][S9c][S31][S32], xem ngày 25/12/2026.",
            "“Not stated”: public sources do not say, so it is not counted as different. Sources: [S1][S9][S9b][S9c][S31][S32], viewed 25 Dec 2026."),
          t("Chúng tôi không nhận mình là người đầu tiên trên thế giới. Starling đã có AI hỏi khách, nhưng khách phải tự tìm tới.",
            "We do not claim to be first in the world. Starling already asks questions with AI, but the customer has to start."), w=860, y=36, size=36)
K, X, U = t("Khác", "Different"), t("Trùng", "Same"), t("Không rõ", "Not stated")
rows = [[t("Chức năng cốt lõi", "Core function"), t("Chờ 24 giờ", "24h wait"), "ACB", "Starling", "FALKIN", "Scam-Shield"],
        [t("Hỏi chuyện ngay lúc chuyển tiền", "Conversation at the transfer"), K, U, X, U, K],
        [t("Ngân hàng chủ động lên tiếng", "The bank starts it"), X, X, K, X, X],
        [t("Bám 24 giờ chờ và ba cách lách", "Uses the wait, watches 3 ways round"), X, U, K, K, K],
        [t("Nhận ra khách bị mớm lời", "Detects coached answers"), K, U, U, U, K],
        [t("Đọc ảnh giấy tờ (Vòng 2)", "Reads document photos (Round 2)"), K, U, X, U, K],
        [t("Trang bằng chứng", "Evidence page"), K, U, U, U, X],
        [t("Ra quầy vẫn đúng hồ sơ đó", "Same case at the branch"), K, U, U, U, K],
        [t("AI tiếng Việt, đặt tại Việt Nam", "Vietnamese AI, hosted in Vietnam"), K, U, K, U, K],
        [t("Khác, có nguồn xác nhận", "Different, confirmed by a source"), "6/8", "0/8", "3/8", "1/8", "6/8"]]


def look(r, c, x):
    if r == 9:
        return NAVY, GOLD if c else WHITE, True
    if r and c:
        return {K: TEAL, X: "F2CFC7", U: "E7EDF1"}[x], {K: WHITE, X: RED, U: "6B7B88"}[x], x == K
    return (NAVY if r == 0 else WHITE), (WHITE if r == 0 else INK), r == 0


s.table(64, 140, [286, 116, 104, 110, 110, 140] if VI else [288, 104, 114, 110, 110, 140], [44] + [49] * 9, rows, 16.5, styles=look, rule=4)
s.box(960, 0, 320, 720, NAVY, 0)
for y, n, b in [(60, "75%", t("khác Scam-Shield, mã nguồn mở gần giống nhất", "different from Scam-Shield, the closest open source")), (244, "37,5%" if VI else "37.5%", t("khác Starling, trợ lý AI gần giống nhất", "different from Starling, the closest assistant"))]:
    s.text(996, y, 260, 84, n, t(72, 72), GOLD, True, v="m", lead=1)
    s.text(996, y + 92, 248, 66, b, 19, WHITE, lead=1.12)
s.text(996, 446, 252, 210, t("**Không sản phẩm nào trùng quá 2 trên 8.**\nACB và FALKIN công bố quá ít, chưa thể kết luận.",
                             "**No product matches more than 2 of 8.**\nACB and FALKIN publish too little to conclude."), 20, PALE, gap=12, lead=1.14)
s.box(1178, 691, 4, 13, AMBER, r=1); s.box(1185, 691, 4, 13, AMBER, r=1); s.text(1192, 690, 28, 18, str(len(D.slides)), 13, DIM, align="r")

# 18. Market -----------------------------------------------------------------
s = slide(t("Ngăn khoảng 3 vụ mỗi năm là tiền giữ cho khách đã bằng phí", "Stopping about 3 cases a year keeps as much as the fee costs"),
          "", t("Tiền giữ lại là của khách, không phải doanh thu của ngân hàng. Cái ngân hàng được là ít tranh chấp hơn và khách tin hơn. Mọi con số đầu vào là giả định; tệp Excel cho đổi từng số.",
                "The money kept belongs to customers. It is not bank revenue. The bank gets fewer disputes and keeps their trust. All inputs are assumptions; the Excel model lets you change each one."), art="balance", x=608, w=608, h=88, y=40, size=t(36, 34),
          alt=t("Cái cân: phí một năm ở một bên, ba vụ được ngăn ở bên kia, nặng hơn một chút", "A balance: one year's fee on one side, three stopped cases on the other, slightly heavier"))
s.text(608, 676, 540, 32, t("Mọi con số đầu vào là giả định, đổi được trong tệp Excel.\nTham chiếu: [S1][S7][S8][S13].", "All inputs are assumptions; the Excel model lets you change each one.\nReferences: [S1][S7][S8][S13]."), 13, MUTED, gap=0)
s.text(40, 40, 480, 100, t("≈ 3 vụ mỗi năm", "≈ 3 cases a year"), t(56, 52), GOLD, True, align="c", v="m", lead=1)
s.text(40, 140, 480, 76, t("cho một ngân hàng: 1,32 tỷ đồng phí\n÷ 0,45 tỷ đồng mỗi vụ = 2,93", "for one bank: a VND 1.32 billion fee\n÷ VND 0.45 billion per case = 2.93"), 19, PALE, align="c", gap=2)
s.text(20, 494, 148, 60, t("**1,32 tỷ**\nphí một năm", "**1.32 billion**\nfee, one year"), 18, WHITE, align="c", gap=0)
s.text(394, 510, 150, 60, t("**3 × 0,45 tỷ**\ntiền giữ lại", "**3 × 0.45 billion**\nmoney kept"), 18, WHITE, align="c", gap=0)
s.text(40, 648, 480, 50, t("Tiền giữ lại là **của khách**,\nkhông phải doanh thu của ngân hàng.", "The money kept **belongs to customers**.\nIt is not bank revenue."), 16.5, PALE, align="c", lead=1.1, gap=0)
s.art("banks", 608, 176, 602, 160, alt=t("35 ngân hàng: 4 màu vàng, 12 màu xanh, 19 màu xám", "35 banks: 4 amber, 12 teal, 19 grey"), behind=False)
s.text(608, 142, 608, 26, t("35 ngân hàng phải có thời gian chờ", "35 banks that must offer the wait"), 19, MUTED, True)
for i, (c, n, v, b) in enumerate([("8FA6B3", "TAM", t("46,2 tỷ đồng", "VND 46.2 billion"), t("cả 35 ngân hàng", "all 35 banks")), (TEAL, "SAM", t("21,1 tỷ đồng", "VND 21.1 billion"), t("16 ngân hàng\nqua VNPT AI", "16 banks,\nthrough VNPT AI")), (AMBER, "SOM", t("5,3 tỷ đồng", "VND 5.3 billion"), t("4 ngân hàng,\n18–24 tháng", "4 banks,\n18–24 months"))]):
    x = 608 + i * 206
    s.box(x, 356, 16, 16, c, 4)
    s.text(x + 24, 352, 60, 24, n, 17, MUTED, True, v="m")
    s.text(x, 378, 200, 34, v, t(26, 22), NAVY, True, v="m", lead=1)
    s.text(x, 414, 194, 44, b, 16, INK, lead=1.08, gap=0)
for i, (ic, head, body) in enumerate([
    ("bank", t("Người mua", "Buyer"), t("Khối quản trị gian lận và khối ngân hàng số", "Fraud risk and digital banking divisions")),
    ("plug", t("Kênh bán", "Channel"), t("Gói mua thêm cho ngân hàng đang dùng VNPT AI", "An add-on for banks already using VNPT AI")),
    ("money", t("Giá", "Price"), t("Phí nền tảng, cộng phí theo số cuộc trò chuyện", "Platform fee plus a fee per conversation"))]):
    y = 480 + i * 60
    s.icon(ic, 608, y + 2, 46, tile=TINT)
    s.text(672, y, 120, 50, head, 19, NAVY, True, v="m")
    s.text(794, y, 422, 50, body, 18, INK, v="m", lead=1.08)

# 19. Roadmap ----------------------------------------------------------------
s = slide(t("Phần nền đã chạy. Vòng 2 cho nó biết nghe, biết đọc, rồi đo lại", "The base runs today. Round 2 adds listening and reading"),
          t("Nguồn: [S28] Scam Signal tại Anh, GSMA, 12/2025. [S29] GSMA, 15/04/2025. Tín hiệu cuộc gọi là đề xuất; VNPT chưa công bố dịch vụ này.", "Sources: [S28] Scam Signal in the UK, GSMA, Dec 2025. [S29] GSMA, 15 Apr 2025. Call signals are a proposal; VNPT has not announced such a service."),
          t("VNPT vừa có AI, vừa là nhà mạng đã tham gia GSMA Open Gateway. Ở Anh, tín hiệu cuộc gọi từ nhà mạng giúp ngân hàng tăng tỷ lệ phát hiện tới 40%, theo FICO. Chúng tôi đề xuất thử khi thí điểm, và khách phải đồng ý.",
            "VNPT has both the AI and a mobile network that joined GSMA Open Gateway. In the UK, call signals from operators improved banks' detection by up to 40%, according to FICO. This is a proposal for the pilot and needs customer consent."), art="steps", y=36, w=1152,
          alt=t("Ba bậc thang: một khối đặc, một khối nét đứt, một khối mới phác", "Three steps: one solid, one dashed, one only sketched"))
for x, y, tag, head, items, c, tcol, icol in [
    (64, 316, t("ĐÃ CHẠY", "RUNNING"), t("Vòng 1", "Round 1"), t("18 dấu hiệu, 5 thẻ kịch bản\nBản mẫu bấm nút và gõ chữ\nTrang bằng chứng cho chuyên viên\nBộ đo 240 tình huống giả lập", "18 signals, 5 script cards\nPrototype with buttons and typing\nEvidence page for the specialist\n240 synthetic test cases"), WHITE, GOLD, PALE),
    (456, 256, t("CHƯA KẾT NỐI", "NOT CONNECTED YET"), t("Vòng 2", "Round 2"), t("**29/12** SmartBot, đo độ trễ\n**30/12** SmartVoice, che thông tin\n**31/12** SmartReader, đo so sánh\n**01/01** Robot nửa ngày, hoàn thiện\n**02/01** Dự phòng và nộp bài", "**29 Dec** SmartBot, latency test\n**30 Dec** SmartVoice, data masking\n**31 Dec** SmartReader, comparison\n**1 Jan** Robot (half a day), polish\n**2 Jan** Spare day and submission"), NAVY, "9A6A00", INK),
    (848, 196, t("ĐỀ XUẤT", "PROPOSED"), t("Thí điểm", "Bank pilot"), t("Thử với người dùng thật trước tiên\nChạy thử 60–90 ngày, chỉ gợi ý\nBáo người thân mà khách đã chọn", "User testing comes first\n60–90 days in parallel\nAlert a relative the customer chose"), NAVY, TEAL, INK)]:
    s.text(x + 26, y + 22, 300, 20, tag, 15, tcol, True)
    s.text(x + 26, y + 44, 310, 40, head, t(30, 30), c, True, lead=1)
    s.text(x + 26, y + 98, 312, 230, items, 18.5, icol, gap=t(12, 12), lead=1.04)
s.text(874, 428, 312, 112, t("**Lợi thế riêng của VNPT: vừa có AI, vừa là nhà mạng.** Ở Anh, tín hiệu cuộc gọi giúp tăng tỷ lệ phát hiện tới 40%, theo FICO [S28].", "**VNPT's own advantage: the AI and the mobile network.** In the UK, call signals improved detection by up to 40%, says FICO [S28]."), 17.5, "0F4F6E", lead=1.12)
s.art("mast", 906, 536, 198, 132, alt=t("Ngân hàng và cột sóng di động", "A bank and a mobile mast"), behind=False)

# 20. Close ------------------------------------------------------------------
s = slide(t("Bà Lan đâu có thiếu\nlời cảnh báo.\n[[Bà chỉ cần một câu hỏi,]]\n[[đúng lúc.]]", "Mrs Lan had plenty\nof warnings.\n[[She needed one question]]\n[[at the right time.]]"), "",
          t("Kết bằng lời mời thử tận tay. AI nghe và đọc, quy tắc cố định chọn cách xử lý, con người quyết định.", "Close with the invitation to try it live. AI listens and reads, fixed rules choose the step, a person decides."), NAVY, plate="logo", y=150, w=640, h=270, size=t(54, 47),
          alt=t("Biểu tượng Second Thought: hai thanh vàng trong bong bóng lời thoại", "The Second Thought mark: two amber bars in a speech bubble"))
s.text(64, 456, 540, 70, t("Mời giám khảo đóng vai nạn nhân và thử qua mặt bản mẫu đang chạy.", "Judges are invited to play the victim and try to beat the running prototype."), 23, PALE, lead=1.14)
for i, (lab, url) in enumerate([(t("Bản mẫu", "Prototype"), SITE), (t("Phim 100 giây", "100-second film"), FILM)]):
    s.text(64, 536 + i * 32, 600, 28, f"{lab}: **{url.split('//')[1]}**", 20, GOLD, link=url)
s.text(64, 632, 600, 30, t("Second Thought. Khoan đã, trước khi tiền đi mất.", "Second Thought. Hold on, before the money goes."), 20, WHITE, True)

# 21. Sources ----------------------------------------------------------------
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
