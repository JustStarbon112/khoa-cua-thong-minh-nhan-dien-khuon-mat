import os
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DOCX = os.path.join(BASE_DIR, "Chuong_6_Tong_ket.docx")


def set_cell_shading(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    tcPr.append(shd)


def set_table_borders(table):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for name in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = OxmlElement(f"w:{name}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "4")
        b.set(qn("w:space"), "0")
        b.set(qn("w:color"), "888888")
        borders.append(b)
    tblPr.append(borders)


def configure_document(doc):
    for sec in doc.sections:
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.left_margin = Cm(3.0)
        sec.right_margin = Cm(2.0)
        sec.top_margin = Cm(2.0)
        sec.bottom_margin = Cm(2.0)

    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    style.font.size = Pt(13)
    style.font.color.rgb = RGBColor(0, 0, 0)
    pf = style.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(6)


def add_chapter_title(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(12)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text.upper())
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(14)
    return p


def add_heading_1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text)
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(13)
    return p


def add_heading_2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text)
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(13)
    return p


def add_body(doc, text, indent=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(6)
    if indent:
        p.paragraph_format.first_line_indent = Cm(1.0)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(13)
    return p


def add_bullet(doc, lead, text):
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(4)
    if lead:
        r1 = p.add_run(lead)
        r1.bold = True
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(13)
    r2 = p.add_run(text)
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(13)
    return p


def add_table(doc, caption, headers, rows, col_widths_cm=None):
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(6)
    p_cap.paragraph_format.space_after = Pt(4)
    r_cap = p_cap.add_run(caption)
    r_cap.bold = True
    r_cap.font.name = "Times New Roman"
    r_cap.font.size = Pt(12)

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)

    hdr_cells = tbl.rows[0].cells
    for j, h in enumerate(headers):
        hdr_cells[j].text = ""
        set_cell_shading(hdr_cells[j], "D9E2F3")
        hdr_cells[j].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = hdr_cells[j].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)

    for i, row_data in enumerate(rows):
        row_cells = tbl.rows[i + 1].cells
        for j, val in enumerate(row_data):
            row_cells[j].text = ""
            row_cells[j].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = row_cells[j].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing = 1.25
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(val)
            r.font.name = "Times New Roman"
            r.font.size = Pt(12)

    if col_widths_cm:
        for row in tbl.rows:
            for j, w in enumerate(col_widths_cm):
                row.cells[j].width = Cm(w)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def build_doc():
    doc = Document()
    configure_document(doc)

    # TIÊU ĐỀ CHƯƠNG
    add_chapter_title(doc, "CHƯƠNG 6: TỔNG KẾT")

    add_body(
        doc,
        "Chương này tổng kết toàn bộ kết quả đạt được của đề tài “Mô hình khóa cửa thông minh sử dụng ESP32-S3 CAM để nhận diện khuôn mặt và mật mã” "
        "trên cơ sở đối chiếu giữa bốn mục tiêu, bốn khoảng trống nghiên cứu ở Chương 1 với sản phẩm triển khai ở Chương 4 và số liệu kiểm thử ở Chương 5. "
        "Đồng thời, chương trình bày trung thực những hạn chế còn tồn tại và đề xuất các hướng phát triển khả thi cho giai đoạn tiếp theo."
    )

    # =========================================================
    # 6.1
    # =========================================================
    add_heading_1(doc, "6.1. Kết quả đạt được")
    add_body(
        doc,
        "Về mặt sản phẩm thực tế, nhóm đã xây dựng được hệ thống khóa cửa thông minh theo kiến trúc xử lý ngoài thiết bị (off-board): "
        "cụm phần cứng tại cửa gồm bo mạch ESP32-S3 CAM gắn cảm biến OV3660, động cơ Servo tại chân GPIO 14, LED trạng thái tại chân GPIO 2 và khối nguồn pin Samsung "
        "(Mục 4.1.1–4.1.3); firmware Arduino-ESP32 vận hành đa tác vụ FreeRTOS thu nhận ảnh JPEG, gửi nhịp tim và điều khiển đóng/mở chốt tự động sau 5.000 ms (Mục 4.2.1); "
        "máy chủ Flask tích hợp pipeline nhận diện khuôn mặt YuNet + SFace + SVM RBF/KNN (Mục 4.2.2), xác thực mật mã PIN băm một chiều trên Firebase Firestore "
        "kèm khóa tạm thời 30 giây và chụp ảnh cảnh báo khi sai 3 lần, cùng 8 giao diện Web quản trị và xuất báo cáo CSV (Mục 4.2.3)."
    )
    add_body(
        doc,
        "Bảng 6.1 đối chiếu bốn kết quả tối thiểu theo phiếu giao đề tài (Mục 1.2, Bảng 1.1) với sản phẩm và số liệu thực tế ở Chương 4–5."
    )

    add_table(
        doc,
        "Bảng 6.1. Đối chiếu bốn kết quả tối thiểu ở Chương 1 với sản phẩm thực tế",
        ["STT", "Kết quả tối thiểu (Bảng 1.1)", "Sản phẩm & kết quả thực tế (Chương 4–5)", "Mức độ đạt", "Căn cứ"],
        [
            ["1", "Mô hình phần cứng gồm ESP32-S3 CAM, camera, bàn phím, relay, khóa điện, LED trạng thái.", "Đã lắp đặt cụm ESP32-S3 CAM + OV3660 + Servo (GPIO 14) + LED (GPIO 2) + pin Samsung; chưa tích hợp bàn phím 4×3 và Relay KY-019 vào mạch/firmware thực tế; chưa có file schematic.", "Đạt một phần", "Mục 4.1.1–4.1.3, Bảng 4.1, Mục 5.1.1"],
            ["2", "Firmware ESP32-S3 CAM kết nối Wi-Fi, thu ảnh, đọc mật mã và đóng/mở khóa theo xác thực.", "Firmware ESP32_S3_CAM_optimized.ino đã kết nối Wi-Fi IP tĩnh, chụp ảnh OV3660 (1.000 ms), gửi nhịp tim (2.000 ms) và điều khiển Servo mở/tự khóa sau 5.000 ms; chưa tích hợp đọc phím tại cửa.", "Đạt một phần", "Mục 4.2.1, Bảng 4.2, Mục 5.1.2"],
            ["3", "Chương trình nhận diện khuôn mặt + xác thực PIN; Web giám sát, quản lý người dùng, lịch sử và CSDL.", "Hoàn thiện pipeline YuNet + SFace + SVM RBF/KNN trên Flask, xác thực PIN băm trên Firestore (khóa 30 s + chụp ảnh sai 3 lần), 8 giao diện Web và xuất CSV. Tuy nhiên nhận diện và PIN chạy tách rời (chưa khóa chéo) và dùng Firestore thay cho SQLite.", "Đạt một phần", "Mục 4.2.2–4.2.3, Bảng 4.3–4.4, Mục 5.2.2–5.2.3"],
            ["4", "Tích hợp, kiểm thử và đánh giá theo 4 tiêu chí: độ chính xác nhận diện, xác thực PIN, thời gian phản hồi, độ ổn định.", "Đã có đánh giá offline (SVM đo lại 92,80%, KNN 80,76%), 893 bản ghi log/nhat_ky.csv (thiếu nhãn thật) và 38 sự kiện access_logs Firestore (11/11 đúng PIN). Thiếu số liệu thời gian phản hồi và độ ổn định 24 giờ.", "Đạt một phần", "Mục 5.2.1–5.3.2, Bảng 5.1–5.3"],
        ],
        col_widths_cm=[1.0, 3.8, 5.8, 2.2, 3.2],
    )

    add_body(
        doc,
        "Đối chiếu với bốn tiêu chí định lượng ở Mục 1.2 (Bảng 5.3, Mục 5.3.1): tiêu chí xác thực mật mã đạt yêu cầu chức năng trên 30 lượt thử PIN đã ghi nhận trên Firestore "
        "(11/11 lượt đúng mở khóa, 13 lượt sai bị từ chối, 6 lượt sai 3 lần bị khóa 30 giây); tiêu chí độ chính xác nhận diện đạt 92,80% ở lần đo lại với SVM RBF "
        "(nhưng chưa đủ ma trận nhầm lẫn và nhãn đối chứng trên camera để kết luận đạt ổn định ngưỡng >= 90%); còn thời gian phản hồi (ngưỡng <= 3 giây) và độ ổn định "
        "vận hành liên tục (ngưỡng >= 24 giờ) hiện vẫn ở trạng thái [chưa có số liệu — xem Chương 5, Bảng 5.3]."
    )
    add_body(
        doc,
        "Về bốn khoảng trống nghiên cứu đã đặt ra ở Mục 1.1, Bảng 6.2 tóm tắt mức độ giải quyết của đề tài dựa trên bằng chứng thực tế."
    )

    add_table(
        doc,
        "Bảng 6.2. Đối chiếu mức độ giải quyết bốn khoảng trống nghiên cứu ở Chương 1",
        ["Khoảng trống (Mục 1.1)", "Mức độ lấp đầy và bằng chứng thực tế"],
        [
            ["Phần cứng: thiếu mô hình tích hợp ESP32-S3 CAM, bàn phím, relay/khóa điện ổn định.", "Giải quyết được cụm thu ảnh OV3660 và chấp hành Servo GPIO 14 + LED GPIO 2 (Mục 4.1.2); phần bàn phím 4×3 và Relay KY-019 mới dừng ở mức thiết kế mở rộng."],
            ["Firmware: thiếu chương trình nhúng đồng thời thu ảnh, đọc mật mã và điều khiển khóa.", "Đã giải quyết tác vụ thu ảnh song song và điều khiển khóa tự động trên FreeRTOS (Bảng 4.2); phần đọc mật mã từ bàn phím tại cửa chưa được triển khai."],
            ["Phần mềm: thiếu kết hợp khuôn mặt + mật mã cùng Web quản lý và CSDL lịch sử đồng bộ.", "Đã xây dựng đủ Web quản trị, đồng bộ Firestore (access_logs, users), xuất CSV và mô-đun nhận diện (Bảng 4.4); còn thiếu bước khóa chéo điều kiện Face AND PIN."],
            ["Đánh giá: thiếu đánh giá định lượng 4 tiêu chí trên hệ thống tích hợp.", "Đã thu được dữ liệu offline SVM/KNN và 38 sự kiện Firestore (Bảng 5.1, Hình 5.5); còn thiếu phép đo thời gian phản hồi, độ ổn định 24 giờ và nhãn thật khi chạy camera."],
        ],
        col_widths_cm=[5.2, 10.8],
    )

    # =========================================================
    # 6.2
    # =========================================================
    add_heading_1(doc, "6.2. Những hạn chế của đề tài")
    add_body(
        doc,
        "Qua quá trình triển khai (Chương 4) và phân tích kết quả thực nghiệm (Mục 5.3.2), đề tài còn năm hạn chế chính:"
    )
    add_bullet(
        doc,
        "Nhóm nhận diện & dữ liệu: ",
        "Tập dữ liệu người dùng đã đăng ký mới có 1 người (U01, 504 ảnh). Mô hình SVM RBF ở lần đánh giá validation đầu tiên có FRR cao (64,71%) và tập test chỉ có 1 mẫu KNOWN, "
        "trong khi mô hình KNN ở lần đầu bị chia ngẫu nhiên theo ảnh dẫn đến nguy cơ rò rỉ dữ liệu giữa train và test và bị giảm còn 80,76% khi đo lại (Mục 5.2.1, Bảng 5.1). "
        "Ngoài ra, 893 bản ghi trong log/nhat_ky.csv không lưu nhãn thật đối chứng nên chưa đánh giá được độ chính xác thực tế qua camera."
    )
    add_bullet(
        doc,
        "Nhóm an ninh & liên kết xác thực: ",
        "Hệ thống chưa có cơ chế chống giả mạo khuôn mặt (liveness/anti-spoofing) trước ảnh in hoặc màn hình (Mục 2.5.2, Mục 5.3.2); trong app.py hiện tại, bước nhận diện khuôn mặt "
        "và bước nhập PIN hoạt động độc lập thay vì ràng buộc chặt chẽ Face AND PIN (Mục 3.4.4, Bảng 5.2); giao tiếp HTTP trong mạng LAN chưa mã hóa HTTPS/TLS."
    )
    add_bullet(
        doc,
        "Nhóm phần cứng: ",
        "Firmware chưa tích hợp bàn phím ma trận 4×3 và module Relay 5VDC KY-019 (Mục 4.1.2, Mục 5.1.1); thiếu tài liệu sơ đồ nguyên lý (schematic), danh mục linh kiện BOM "
        "và thông số dung lượng thực tế của khối nguồn pin Samsung (Mục 4.1.3)."
    )
    add_bullet(
        doc,
        "Nhóm phần mềm & lưu trữ: ",
        "Hệ thống phụ thuộc kết nối Internet để truy cập Firebase Firestore và mạng Wi-Fi nội bộ để truyền ảnh về máy chủ Flask; chưa có cơ chế hàng đợi sự kiện cục bộ (SQLite) khi mất mạng."
    )
    add_bullet(
        doc,
        "Nhóm quy mô kiểm thử: ",
        "Chưa có số liệu đo thời gian phản hồi toàn trình (ms/giây) và log vận hành liên tục 24 giờ để đối chiếu đầy đủ với ngưỡng Chương 1 (Bảng 5.3)."
    )

    # =========================================================
    # 6.3
    # =========================================================
    add_heading_1(doc, "6.3. Hướng phát triển")
    add_body(
        doc,
        "Các đề xuất dưới đây là phương án định hướng chưa thực hiện trong phạm vi đồ án hiện tại, được xây dựng tương ứng với từng hạn chế đã nêu ở Mục 6.2 (Bảng 6.3)."
    )

    add_table(
        doc,
        "Bảng 6.3. Đề xuất hướng phát triển gắn với từng hạn chế của hệ thống",
        ["Hạn chế ở Mục 6.2", "Hướng phát triển đề xuất (chưa triển khai)"],
        [
            ["Dữ liệu 1 người KNOWN, thiếu nhãn thật trên camera, chưa ổn định giữa các lần đo.", "Thu thập bổ sung dữ liệu nhiều người dùng qua nhiều phiên sáng/góc mặt khác nhau; chuẩn hóa chia tập theo phiên cho cả SVM và KNN; bổ sung công cụ gán nhãn đối chứng khi test trực tiếp trên camera."],
            ["Chưa có chống giả mạo (liveness), chưa khóa chéo Face + PIN, HTTP chưa mã hóa.", "Ràng buộc điều kiện khuôn mặt hợp lệ trong biến trạng thái trước khi cho phép xác thực PIN ở /api/access/verify; tích hợp kiểm tra thực thể sống (nháy mắt/chuyển động đầu hoặc mô-đun anti-spoofing); bật HTTPS/TLS cho kênh truyền."],
            ["Chưa tích hợp bàn phím 4×3 và Relay KY-019 vào firmware.", "Gán chân GPIO trống trên ESP32-S3 CAM cho bàn phím 4×3 và Relay KY-019 (kèm khóa điện 12 V); hoàn thiện bản vẽ schematic và bảng BOM đầy đủ."],
            ["Phụ thuộc Internet (Firestore) và máy chủ ngoài.", "Bổ sung cơ sở dữ liệu SQLite dự phòng trên máy chủ (hoặc bộ nhớ đệm trên ESP32) để xác thực ngoại tuyến khi mất Internet; nghiên cứu tối ưu hóa suy luận nhẹ trên biên khi phần cứng cho phép."],
            ["Thiếu số liệu thời gian phản hồi và độ ổn định 24 giờ.", "Thực hiện đo đạc đầy đủ 20+ lượt thời gian phản hồi đầu–cuối và ghi log Serial liên tục 24 giờ theo hướng dẫn ở Phụ lục Chương 5 để hoàn thiện đánh giá."],
        ],
        col_widths_cm=[5.6, 10.4],
    )

    # =========================================================
    # 6.4
    # =========================================================
    add_heading_1(doc, "6.4. Kết luận")
    add_body(
        doc,
        "Đề tài đã hoàn thành mục tiêu xây dựng mô hình thử nghiệm khóa cửa thông minh sử dụng ESP32-S3 CAM, kết hợp nhận diện khuôn mặt ngoài thiết bị "
        "(YuNet + SFace + SVM/KNN) với xác thực mật mã PIN và giao diện Web quản trị đồng bộ Firebase Firestore. Trong phạm vi dữ liệu thực nghiệm hiện có "
        "(1 người dùng đăng ký, 38 sự kiện xác thực PIN/cửa trên Firestore và 893 lượt ghi nhận camera), các chức năng lõi đã vận hành theo đúng thiết kế phần mềm; "
        "tuy nhiên hệ thống mới đạt mức hoàn thành một phần so với toàn bộ chỉ tiêu ban đầu do còn thiếu phần cứng bàn phím tại cửa, chưa khóa chéo hai yếu tố và "
        "cần bổ sung số liệu đo thời gian phản hồi cũng như độ ổn định 24 giờ trước khi triển khai thực tế."
    )

    # =========================================================
    # PHỤ LỤC RÀ SOÁT CHƯƠNG 6 & ĐỒNG BỘ TOÀN BÁO CÁO (MỤC 8 & 9)
    # =========================================================
    doc.add_page_break()
    add_heading_1(doc, "PHỤ LỤC RÀ SOÁT CHƯƠNG 6 VÀ ĐỒNG BỘ TOÀN BÁO CÁO")

    add_heading_2(doc, "A. Khác biệt giữa bố cục dự kiến và bố cục cuối cùng của Chương 6")
    for item in [
        "Thêm Mục 6.4 (Kết luận) để chốt lại mức độ hoàn thành đúng với quy mô thực nghiệm của đồ án.",
        "Bổ sung Bảng 6.2 (đối chiếu 4 khoảng trống Chương 1) và Bảng 6.3 (nối hạn chế ở 6.2 với hướng phát triển ở 6.3).",
        "Không phát sinh tài liệu tham khảo mới ngoài [1]–[26] nên bỏ mục Tài liệu tham khảo riêng của Chương 6 theo đúng hướng dẫn ở Mục 6.",
    ]:
        add_bullet(doc, "", item)

    add_heading_2(doc, "B. Các ô / nhận định đánh dấu [chưa có số liệu] hoặc [cần xác minh]")
    for item in [
        "Thời gian phản hồi toàn trình (ngưỡng <= 3 giây): [chưa có số liệu — xem Chương 5, Bảng 5.3].",
        "Độ ổn định vận hành liên tục (ngưỡng >= 24 giờ): [chưa có số liệu — xem Chương 5, Bảng 5.3].",
        "Độ chính xác thực tế trên camera (893 bản ghi log/nhat_ky.csv): thiếu cột nhãn thật; lần đo lại SVM 92,80% / KNN 80,76% chưa có ma trận nhầm lẫn và FAR/FRR.",
    ]:
        add_bullet(doc, "", item)

    add_heading_2(doc, "C. Bảng truy nguyên nội dung Chương 6 về Chương 4–5")
    add_table(
        doc,
        "Bảng 6.4. Truy nguyên kết quả và hạn chế ở Chương 6 về Chương 4–5",
        ["Nội dung nêu ở Chương 6", "Nguồn gốc tại Chương 4–5"],
        [
            ["Phần cứng ESP32-S3 CAM, OV3660, Servo GPIO 14, LED GPIO 2, pin Samsung", "Mục 4.1.1–4.1.3, Bảng 4.1, Mục 5.1.1"],
            ["Firmware Wi-Fi IP tĩnh, chụp 1.000 ms, nhịp tim 2.000 ms, tự khóa 5.000 ms", "Mục 4.2.1, Bảng 4.2, Mục 5.1.2"],
            ["Pipeline YuNet + SFace + SVM/KNN, đo lại SVM 92,80%, KNN 80,76%", "Mục 4.2.2, Bảng 4.3, Mục 5.2.1, Bảng 5.1"],
            ["893 lượt log/nhat_ky.csv (thiếu nhãn thật) & 38 sự kiện Firestore (11/11 đúng PIN)", "Mục 5.2.1, Mục 5.2.2, Hình 5.4, Hình 5.5"],
            ["Chưa khóa chéo Face AND PIN; thiếu thời gian phản hồi & ổn định 24 giờ", "Mục 3.4.4, Bảng 5.2, Bảng 5.3, Mục 5.3.2"],
        ],
        col_widths_cm=[7.8, 8.2],
    )

    add_heading_2(doc, "D. Bảng rà soát đề xuất chỉnh sửa các phần khác của báo cáo (theo Mục 8)")
    add_table(
        doc,
        "Bảng 6.5. Đề xuất chỉnh sửa để đồng bộ toàn bộ báo cáo từ Chương 1 đến Chương 6",
        ["Vị trí cần rà soát", "Nội dung hiện tại", "Đề xuất sửa (chờ tác giả duyệt)"],
        [
            ["Tóm tắt / Abstract", "Các ô [...] chờ điền số liệu thật.", "Điền số liệu thực tế từ Chương 5 (SVM đo lại 92,80%, KNN 80,76%, 38 sự kiện Firestore PIN/cửa) và ghi rõ 2 chỉ số chưa đo (thời gian phản hồi, ổn định 24 h)."],
            ["Chương 1 – Mục 1.2 & Bảng 1.1", "Cột 'Vị trí trình bày' ghi: STT 1 (Chương 2; Mục 3.1; Mục 4.1), STT 2 (Mục 3.2; Mục 4.2), STT 3 (Mục 3.3; Mục 3.4; Mục 4.3), STT 4 (Mục 4.4; Chương 5).", "Cập nhật lại số mục cho khớp thực tế đã viết: STT 1 -> Mục 4.1, 5.1; STT 2 -> Mục 3.5, 4.2.1; STT 3 -> Mục 3.3, 3.4, 3.6, 4.2.2, 4.2.3; STT 4 -> Mục 4.3, Chương 5."],
            ["Chương 2 – Mục 2.3.3–2.3.5 & 2.5.4", "Nêu bàn phím 4×3, Relay KY-019 và SQLite như thiết kế dự kiến.", "Giữ nguyên ở Chương 2 (cơ sở lý thuyết), nhưng thêm 1 câu mở ngoặc đối chiếu rằng phần triển khai thực tế tại Chương 4 dùng Web PIN + Servo GPIO 14 + Firestore."],
            ["Danh mục Tài liệu tham khảo chung", "Chương 1: [1]–[9]; Chương 2: [10]–[20]; Chương 3: dùng lại; Chương 4: [21]–[24]; Chương 5: [25]–[26].", "Gộp thành danh mục chung [1]–[26] liên tục ở cuối đồ án, kiểm tra không trùng số và bổ sung năm/phiên bản còn [cần xác minh] ở [13] và [21]."],
        ],
        col_widths_cm=[3.8, 5.4, 6.8],
    )

    add_heading_2(doc, "E. Bảng đánh giá độ dài từng mục và lý do")
    add_table(
        doc,
        "Bảng 6.6. Độ dài từng mục của Chương 6 và lý do phân bổ",
        ["Mục", "Mức độ dài", "Lý do phân bổ"],
        [
            ["6.1. Kết quả đạt được", "Trung bình – Dài", "Tổng hợp đầy đủ 4 kết quả tối thiểu (Bảng 6.1), 4 tiêu chí định lượng và 4 khoảng trống (Bảng 6.2)."],
            ["6.2. Những hạn chế", "Trung bình", "Trình bày súc tích 5 nhóm hạn chế có bằng chứng trực tiếp từ Chương 4–5."],
            ["6.3. Hướng phát triển", "Ngắn – Trung bình", "Nối trực tiếp từng hạn chế sang hướng khắc phục đề xuất trong Bảng 6.3."],
            ["6.4. Kết luận", "Ngắn", "1 đoạn khẳng định khách quan mức độ hoàn thành theo quy mô thử nghiệm."],
        ],
        col_widths_cm=[4.0, 3.2, 8.8],
    )

    doc.save(OUT_DOCX)
    print(f"Saved: {OUT_DOCX}")


if __name__ == "__main__":
    build_doc()
