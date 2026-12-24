"""Build the market and impact workbook. Usage: python make_model.py out.xlsx

Every result is a live formula. The value computed here is stored next to it, so previewers that do
not calculate still show numbers.
"""
import sys
from math import ceil

import xlsxwriter

# key, Vietnamese, English, unit, low, middle, high, basis, number format
INPUTS = [
    ("n_tam", "Số ngân hàng thuộc diện áp dụng thời gian chờ", "Banks that must offer the waiting period", "ngân hàng", 30, 35, 40, "Giả định. Chưa có thống kê chính thức. Căn cứ: Công văn 6190 [S1]", "#,##0"),
    ("n_sam", "Trong đó: tiếp cận được qua VNPT AI", "Of which: reachable through VNPT AI", "ngân hàng", 12, 16, 20, "Giả định. Cần VNPT AI xác nhận", "#,##0"),
    ("n_som", "Trong đó: triển khai trong 18–24 tháng", "Of which: live within 18–24 months", "ngân hàng", 2, 4, 6, "Giả định", "#,##0"),
    ("fee", "Phí nền tảng mỗi ngân hàng mỗi năm", "Platform fee per bank per year", "tỷ đồng", 0.6, 1.0, 1.5, "Giả định. Chốt sau thí điểm", "0.00"),
    ("talks", "Số cuộc trò chuyện mỗi ngân hàng mỗi năm", "Conversations per bank per year", "cuộc", 20000, 40000, 70000, "Giả định. Để so sánh: SIMO có 5,8 triệu cảnh báo một năm [S2]", "#,##0"),
    ("price", "Phí mỗi cuộc trò chuyện", "Fee per conversation", "đồng", 5000, 8000, 12000, "Giả định", "#,##0"),
    ("cases", "Số vụ bị mớm lời mà chỉ chờ thì không chặn được, mỗi ngân hàng mỗi năm", "Coached cases per bank per year that waiting alone does not stop", "vụ", 50, 120, 250, "Giả định. Ngân hàng không công bố", "#,##0"),
    ("value", "Giá trị trung bình một vụ", "Average value of one case", "tỷ đồng", 0.3, 0.45, 0.6, "Giả định. Ba vụ đã công bố: 0,26; 0,40; 0,921 tỷ [S7][S8][S13]", "0.00"),
    ("rate", "Tỷ lệ vụ ngăn thêm được", "Share of those cases stopped", "%", 0.25, 0.4, 0.55, "Giả định. Phải đo khi chạy song song tại ngân hàng", "0%"),
    ("handover", "Tỷ lệ chuyển cho chuyên viên", "Share handed to a specialist", "%", 0.05, 0.08, 0.12, "Giả định", "0%"),
    ("minutes", "Số phút tiết kiệm mỗi hồ sơ nhờ trang bằng chứng", "Minutes saved per case by the evidence page", "phút", 4, 7, 10, "Giả định", "#,##0"),
]

# key, Vietnamese, English, unit, formula (names in braces), Python equivalent, format
RESULTS = [
    ("THỊ TRƯỜNG | MARKET",),
    ("per_bank", "Doanh thu mỗi ngân hàng mỗi năm", "Revenue per bank per year", "tỷ đồng", "={fee}+{talks}*{price}/1000000000", lambda v: v["fee"] + v["talks"] * v["price"] / 1e9, "0.00"),
    ("tam", "TAM", "TAM", "tỷ đồng/năm", "={n_tam}*{per_bank}", lambda v: v["n_tam"] * v["per_bank"], "0.00"),
    ("sam", "SAM", "SAM", "tỷ đồng/năm", "={n_sam}*{per_bank}", lambda v: v["n_sam"] * v["per_bank"], "0.00"),
    ("som", "SOM", "SOM", "tỷ đồng/năm", "={n_som}*{per_bank}", lambda v: v["n_som"] * v["per_bank"], "0.00"),
    ("HÒA VỐN | BREAK-EVEN",),
    ("breakeven", "Số vụ cần ngăn mỗi năm để tiền giữ được cho khách bằng phí ngân hàng trả", "Cases to stop per year for customer money protected to equal the fee", "vụ", "=IF({value}=0,0,ROUNDUP({per_bank}/{value},0))", lambda v: ceil(v["per_bank"] / v["value"]), "#,##0"),
    ("needed", "Tương đương tỷ lệ vụ phải ngăn được", "As a share of coached cases", "%", "=IF({cases}=0,0,{breakeven}/{cases})", lambda v: v["breakeven"] / v["cases"], "0.0%"),
    ("TÁC ĐỘNG MỖI NGÂN HÀNG MỖI NĂM | IMPACT PER BANK PER YEAR",),
    ("saved", "Tiền giữ lại cho khách hàng", "Customer money protected", "tỷ đồng", "={cases}*{value}*{rate}", lambda v: v["cases"] * v["value"] * v["rate"], "0.00"),
    ("handed", "Số hồ sơ chuyển chuyên viên", "Cases handed to specialists", "hồ sơ", "={talks}*{handover}", lambda v: v["talks"] * v["handover"], "#,##0"),
    ("hours", "Giờ chuyên viên tiết kiệm", "Specialist hours saved", "giờ", "={handed}*{minutes}/60", lambda v: v["handed"] * v["minutes"] / 60, "#,##0.0"),
]

SOURCES = [
    ("S1", "Công văn 6190/NHNN-TT: mặc định 400 triệu đồng, chờ tối thiểu 24 giờ, trước 01/03/2027", "https://sbv.gov.vn/en/w/-kh%C3%A1ch-h%C3%A0ng-ch%E1%BB%A7-%C4%91%E1%BB%99ng-l%E1%BB%B1a-ch%E1%BB%8Dn-h%E1%BA%A1n-m%E1%BB%A9c-giao-d%E1%BB%8Bch-v%C3%A0-th%E1%BB%9Di-gian-ch%E1%BB%9D-ph%C3%B9-h%E1%BB%A3p-"),
    ("S2", "SIMO một năm: 5,8 triệu cảnh báo, gần 1,9 triệu giao dịch dừng hoặc hủy, gần 7.200 tỷ đồng", "https://www.sggp.org.vn/ngan-lua-dao-thoi-ai-them-la-chan-tang-canh-giac-post880459.html"),
    ("S7", "LPBank Lục Nam: 400 triệu đồng", "https://vnba.org.vn/vi/lpbank-lien-tiep-ngan-chan-cac-vu-lua-dao-chiem-doat-tai-san-19719.htm"),
    ("S8", "Agribank Cầu Ràm: 260 triệu đồng", "https://thitruongtaichinhtiente.vn/nhan-dien-duoc-dau-hieu-gia-mao-lua-dao-de-ho-tro-khach-hang-cua-nhan-vien-ngan-hang-hanh-dong-nho-mang-y-nghia-lon-69337.html"),
    ("S13", "Agribank Nầm, Hà Tĩnh: 921 triệu đồng, khách bị dặn trước câu trả lời ngân hàng", "https://cafef.vn/cong-an-xac-minh-ngan-chan-giao-dich-chuyen-tien-nhu-sau-188261104055012807.chn"),
]


def main(path):
    book = xlsxwriter.Workbook(path)
    base = {"font_name": "Arial", "font_size": 11, "valign": "vcenter", "text_wrap": True}
    f = lambda **k: book.add_format({**base, **k})
    title, head = f(bold=True, font_size=16, font_color="#0B2235", text_wrap=False), f(bold=True, bg_color="#0B2235", font_color="#FFFFFF", border=1)
    text, note, band = f(border=1), f(border=1, font_color="#555555", font_size=10), f(bold=True, bg_color="#DCE9EF")
    plain = f(text_wrap=False)
    scenarios = ["Thấp | Low", "Trung bình | Middle", "Cao | High", "Tự nhập | Yours"]
    heads = ["Nội dung", "English", "Đơn vị | Unit", *scenarios]

    s1 = book.add_worksheet("Giả định")
    s2 = book.add_worksheet("Kết quả")
    s3 = book.add_worksheet("Nguồn")
    for s in (s1, s2):
        s.hide_gridlines(2)
        s.set_column("A:B", 46)
        s.set_column("C:C", 14)
        s.set_column("D:G", 15)
        s.set_landscape(); s.set_paper(9); s.fit_to_pages(1, 0)

    s1.write("A1", "Second Thought: giả định đầu vào | Input assumptions", title)
    s1.write("A2", "Sửa các ô vàng ở cột G rồi xem trang Kết quả. | Edit the yellow cells in column G, then open the results sheet.", plain)
    s1.write("A3", "Mọi con số ở đây là giả định, chưa phải số đo. | Every number here is an assumption, not a measurement.", plain)
    s1.set_column("H:H", 52)
    s1.write_row("A5", heads + ["Căn cứ | Basis"], head)
    cell, vals = {}, [{} for _ in range(4)]
    for r, (key, vi, en, unit, lo, mid, hi, basis, fmt) in enumerate(INPUTS, start=5):
        s1.write_row(r, 0, [vi, en, unit], text)
        for c, x in enumerate((lo, mid, hi, mid)):
            look = {"border": 1, "num_format": fmt, "font_color": "#0000FF"}
            if c == 3:
                look["bg_color"] = "#FFFF00"
            s1.write_number(r, 3 + c, x, f(**look))
            vals[c][key] = x
        s1.write(r, 7, basis, note)
        cell[key] = ("'Giả định'!", r + 1)
    s1.freeze_panes(5, 1)

    s2.write("A1", "Second Thought: thị trường và tác động | Market and impact", title)
    s2.write("A2", "Kết quả tính từ trang Giả định. Tiền giữ lại là của khách hàng, không phải doanh thu của ngân hàng.", plain)
    s2.write("A3", "Calculated from the assumptions. Money protected belongs to customers; it is not bank revenue.", plain)
    s2.write_row("A5", heads, head)
    r = 5
    for row in RESULTS:
        if len(row) == 1:
            s2.write_row(r, 0, [row[0]] + [""] * 6, band)
            r += 1
            continue
        key, vi, en, unit, formula, calc, fmt = row
        s2.write_row(r, 0, [vi, en, unit], text)
        cell[key] = ("", r + 1)
        for c in range(4):
            col = "DEFG"[c]
            refs = {k: f"{sheet}{col}{n}" for k, (sheet, n) in cell.items()}
            vals[c][key] = calc(vals[c])
            linked = formula.count("{") == 1
            s2.write_formula(r, 3 + c, formula.format(**refs), f(border=1, num_format=fmt, bold=key in ("som", "breakeven"), font_color="#008000" if linked else "#000000"), vals[c][key])
        r += 1
    s2.freeze_panes(5, 1)

    s3.set_column("A:A", 8); s3.set_column("B:B", 80); s3.set_column("C:C", 70)
    s3.write_row("A1", ["Mã | ID", "Nội dung | Fact", "Liên kết | Link"], head)
    for i, (sid, fact, url) in enumerate(SOURCES, start=1):
        s3.write(i, 0, sid, text); s3.write(i, 1, fact, text); s3.write_url(i, 2, url, f(border=1, font_color="#0563C1", underline=1), string=url[:80])
    s2.activate(); s2.set_first_sheet()
    book.close()


if __name__ == "__main__":
    main(sys.argv[1])
