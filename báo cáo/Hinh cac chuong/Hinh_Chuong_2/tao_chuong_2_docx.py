import os
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(BASE_DIR, "Hinh_Chuong_2")
OUT_DOCX = os.path.join(BASE_DIR, "Chuong_2_Tong_quan_giai_phap_cong_nghe.docx")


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


def add_labeled_para(doc, label, text):
    """Đoạn văn có nhãn in đậm mở đầu (ví dụ: 'Cơ sở lý thuyết:', 'Áp dụng vào đề tài:')."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.first_line_indent = Cm(1.0)
    r1 = p.add_run(label + " ")
    r1.bold = True
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(13)
    r2 = p.add_run(text)
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(13)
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


def add_formula(doc, expr_text, num_label):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.5
    r1 = p.add_run(f"{expr_text}          ({num_label})")
    r1.italic = True
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(13)
    return p


def add_figure(doc, filename, caption, width_cm=15.0):
    img_path = os.path.join(IMG_DIR, filename)
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    run_img = p_img.add_run()
    run_img.add_picture(img_path, width=Cm(width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(8)
    r_cap = p_cap.add_run(caption)
    r_cap.italic = True
    r_cap.font.name = "Times New Roman"
    r_cap.font.size = Pt(12)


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
    add_chapter_title(doc, "CHƯƠNG 2: TỔNG QUAN GIẢI PHÁP CÔNG NGHỆ")

    add_body(
        doc,
        "Chương này trình bày cơ sở lý thuyết và cách áp dụng từng giải pháp công nghệ vào đề tài "
        "“Mô hình khóa cửa thông minh sử dụng ESP32-S3 CAM để nhận diện khuôn mặt và mật mã”. "
        "Mỗi mục kỹ thuật được tổ chức thống nhất gồm phần cơ sở lý thuyết (khái niệm, nguyên lý, thông số, ưu/nhược điểm) "
        "và phần áp dụng vào đề tài (vai trò cụ thể, phương án kết nối và lưu ý thiết kế), làm nền tảng cho Chương 3."
    )

    # =========================================================
    # 2.1
    # =========================================================
    add_heading_1(doc, "2.1. Tổng quan về hệ thống khóa cửa thông minh")

    add_heading_2(doc, "2.1.1. Khái niệm hệ thống khóa cửa thông minh")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Khóa cửa thông minh (Smart Door Lock) là hệ thống kiểm soát ra vào điện tử sử dụng vi điều khiển kết hợp các phương thức "
        "xác thực số (như mật mã, thẻ từ, sinh trắc học) để đóng/mở chốt cửa thay thế chìa khóa cơ truyền thống [2], [4]. "
        "Ưu điểm của khóa thông minh là loại bỏ rủi ro sao chép chìa vật lý, hỗ trợ quản lý người dùng linh hoạt và tự động hóa thao tác đóng mở."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "Đề tài xây dựng mô hình khóa cửa thông minh kết hợp đồng thời nhận diện khuôn mặt và nhập mật mã (PIN), "
        "sử dụng nút phần cứng ESP32-S3 CAM đặt tại cửa và máy chủ xử lý AI nhằm bảo đảm độ an toàn cao với chi phí phù hợp cho quy mô đồ án."
    )

    add_heading_2(doc, "2.1.2. Ứng dụng IoT trong hệ thống kiểm soát ra vào")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Việc tích hợp Internet of Things (IoT) giúp hệ thống khóa cửa vượt ra khỏi giới hạn vận hành cục bộ, cho phép truyền dữ liệu "
        "trạng thái lên máy chủ, quản trị danh sách người dùng từ xa, lưu vết lịch sử truy cập và phát cảnh báo theo thời gian thực [2], [5], [6], [9]."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "IoT được ứng dụng để kết nối ESP32-S3 CAM với máy chủ Flask qua mạng Wi-Fi nội bộ: thiết bị tại cửa gửi ảnh chụp lên máy chủ "
        "xử lý và nhận lệnh mở khóa, đồng thời mọi lượt truy cập đều được lưu vào cơ sở dữ liệu SQLite để người quản lý theo dõi trên giao diện Web."
    )

    add_heading_2(doc, "2.1.3. Các phương thức xác thực người dùng")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Theo tổng quan về khóa đa yếu tố của Motwani và cộng sự [3], các phương thức xác thực được phân thành ba nhóm: "
        "yếu tố tri thức (mật mã PIN, OTP), yếu tố sở hữu (thẻ RFID, điện thoại) và yếu tố sinh trắc học (vân tay, khuôn mặt). "
        "Mỗi phương thức có mức độ tiện lợi, chi phí và lỗ hổng riêng như được đối chiếu trong Bảng 2.1."
    )

    add_table(
        doc,
        "Bảng 2.1. So sánh một số phương thức xác thực trong khóa cửa điện tử",
        ["Phương thức", "Nhóm yếu tố", "Ưu điểm chính", "Hạn chế chính"],
        [
            ["Chìa khóa cơ", "Sở hữu vật lý", "Không phụ thuộc nguồn điện, cấu tạo đơn giản.", "Dễ sao chép hoặc thất lạc; không lưu được nhật ký truy cập [2]."],
            ["Thẻ từ RFID", "Sở hữu", "Thao tác quẹt nhanh, chi phí thẻ thấp.", "Có thể bị mất, cho mượn hoặc sao chép thẻ trái phép [2], [3]."],
            ["Mật mã (PIN)", "Tri thức", "Chi phí thấp, dễ thay đổi mã định kỳ, không cần vật mang theo.", "Có nguy cơ bị nhìn trộm, đoán mã hoặc chia sẻ mật mã [1], [3]."],
            ["Vân tay", "Sinh trắc học", "Tính cá nhân hóa cao, khó cho mượn.", "Nhạy cảm với tay ướt, bẩn hoặc trầy xước; cần tiếp xúc trực tiếp [2], [3]."],
            ["Khuôn mặt", "Sinh trắc học", "Không tiếp xúc, tự nhiên với người dùng, lưu được ảnh sự kiện.", "Chịu ảnh hưởng của ánh sáng, góc mặt và cần cơ chế chống giả mạo [7], [8]."],
        ],
        col_widths_cm=[3.0, 2.8, 4.8, 5.4],
    )

    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "Từ so sánh ở Bảng 2.1, đề tài lựa chọn kết hợp nhận diện khuôn mặt (không tiếp xúc, cá nhân hóa cao) với mật mã PIN (bổ sung lớp bảo vệ "
        "khi khuôn mặt có nguy cơ bị giả mạo bằng ảnh chụp), tránh phụ thuộc vào một yếu tố đơn lẻ."
    )

    add_heading_2(doc, "2.1.4. Mô hình khóa cửa sử dụng nhận diện khuôn mặt và mật mã")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Xác thực đa yếu tố theo chính sách AND yêu cầu người dùng vượt qua đồng thời hai yếu tố độc lập (sinh trắc học và tri thức) trước khi "
        "hệ thống cấp quyền mở khóa [3], [7]. Cơ chế này làm giảm đáng kể xác suất truy cập trái phép so với các mô hình một yếu tố hoặc chính sách OR."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "Hệ thống triển khai luồng xác thực nối tiếp hai bước như minh họa ở Hình 2.1: (1) ESP32-S3 CAM chụp ảnh từ OV3660 và gửi HTTP lên máy chủ Flask "
        "để nhận diện khuôn mặt; (2) chỉ khi khuôn mặt hợp lệ (Known), người dùng mới được nhập mật mã PIN trên bàn phím ma trận 4×3; (3) đúng cả hai yếu tố "
        "mới kích hoạt Servo/Relay mở khóa và bật LED trạng thái. Mọi lượt xác thực (kể cả từ chối ở bước 1 hay sai PIN ở bước 2) đều được ghi vào SQLite "
        "theo bốn tình huống tổng hợp trong Bảng 2.2."
    )

    add_figure(doc, "Hinh_2_1.png", "Hình 2.1. Lưu đồ xác thực kết hợp khuôn mặt và mật mã.", width_cm=12.5)

    add_table(
        doc,
        "Bảng 2.2. Các tình huống xác thực và quyết định của hệ thống",
        ["Tình huống", "Kết quả khuôn mặt", "Kết quả mật mã (PIN)", "Quyết định của hệ thống"],
        [
            ["1", "Hợp lệ (Known)", "Đúng PIN", "Mở khóa cửa, bật LED trạng thái hợp lệ, ghi nhật ký thành công."],
            ["2", "Hợp lệ (Known)", "Sai PIN", "Giữ khóa đóng, bật LED cảnh báo, ghi nhật ký sai mật mã."],
            ["3", "Không hợp lệ (Unknown)", "Không cho phép nhập / Bỏ qua", "Từ chối ngay ở bước 1, giữ khóa đóng, ghi nhật ký người lạ."],
            ["4", "Không phát hiện mặt / Lỗi ảnh", "Không áp dụng", "Không mở khóa, yêu cầu chụp lại hoặc ghi nhật ký lỗi thu ảnh."],
        ],
        col_widths_cm=[2.0, 3.8, 3.8, 6.4],
    )

    # =========================================================
    # 2.2
    # =========================================================
    add_heading_1(doc, "2.2. Tổng quan về công nghệ IoT")

    add_heading_2(doc, "2.2.1. Khái niệm Internet of Things")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Internet of Things (IoT) là hệ sinh thái các thiết bị vật lý được gắn cảm biến, bộ xử lý nhúng và kết nối mạng nhằm thu thập dữ liệu, "
        "trao đổi thông tin với máy chủ và tự động hóa hành động điều khiển [9]."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "Trong đề tài, nút IoT là cụm ESP32-S3 CAM gắn tại cửa, giữ nhiệm vụ thu nhận dữ liệu hình ảnh và mật mã từ môi trường vật lý, "
        "truyền về máy chủ xử lý trung tâm và nhận lệnh điều khiển cơ cấu chốt cửa."
    )

    add_heading_2(doc, "2.2.2. Kiến trúc cơ bản của hệ thống IoT")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Kiến trúc IoT phổ biến gồm ba tầng: Tầng cảm biến và chấp hành (Perception Layer) thu thập dữ liệu và điều khiển phần cứng; "
        "Tầng mạng truyền thông (Network Layer) truyền tải gói tin; và Tầng ứng dụng (Application Layer) thực hiện phân tích, lưu trữ và giao tiếp người dùng [9]."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "Đề tài tổ chức hệ thống theo đúng mô hình ba tầng như Hình 2.2. Tầng 1 gồm ESP32-S3 CAM, camera OV3660, bàn phím ma trận 4×3, Servo (GPIO 14), "
        "Relay KY-019 và LED (GPIO 2). Tầng 2 sử dụng Wi-Fi và giao thức HTTP/TCP-IP. Tầng 3 đặt trên máy chủ gồm Flask Web Server, pipeline nhận diện khuôn mặt "
        "(YuNet + SFace + Cosine/SVM/KNN), SQLite và giao diện Web. Cách phân tầng này giải quyết giới hạn RAM/CPU của vi điều khiển khi chạy mô hình học sâu [8]."
    )

    add_figure(doc, "Hinh_2_2.png", "Hình 2.2. Kiến trúc ba tầng của hệ thống khóa cửa thông minh.", width_cm=14.8)

    add_heading_2(doc, "2.2.3. Giao thức truyền thông Wi-Fi")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Wi-Fi là công nghệ mạng cục bộ không dây chuẩn IEEE 802.11, quy định lớp MAC (dùng cơ chế CSMA/CA tránh xung đột và bảo mật CCMP/AES) "
        "cùng lớp PHY hoạt động trên các băng tần như 2,4 GHz và 5 GHz [10]. Wi-Fi cung cấp băng thông cao hơn đáng kể so với BLE hay Zigbee, "
        "đổi lại mức tiêu thụ dòng điện khi truyền phát lớn hơn."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "ESP32-S3 CAM tích hợp sẵn Wi-Fi 2,4 GHz chuẩn IEEE 802.11 b/g/n tốc độ tối đa 150 Mbps [12], đáp ứng tốt việc truyền ảnh JPEG từ OV3660 "
        "về máy chủ với độ trễ thấp. Để hạn chế tiêu thụ năng lượng trên nguồn pin Samsung và tránh nghẽn mạng, thiết bị chỉ gửi ảnh theo chu kỳ "
        "hoặc khi có sự kiện xác thực thay vì truyền luồng video thô liên tục."
    )

    add_heading_2(doc, "2.2.4. Giao thức HTTP trong giao tiếp thiết bị và máy chủ")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "HTTP (chuẩn hóa ngữ nghĩa tại RFC 9110) là giao thức tầng ứng dụng hoạt động theo mô hình Request–Response giữa client và server, "
        "sử dụng các phương thức như GET, POST và mã trạng thái chuẩn (200 OK, 400, 401...) để trao đổi dữ liệu [11]."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "ESP32-S3 CAM đóng vai trò HTTP client gửi ảnh JPEG và dữ liệu xác thực bằng yêu cầu POST tới các endpoint của máy chủ Flask, "
        "đồng thời nhận phản hồi JSON chứa kết quả nhận diện và lệnh mở khóa. Do HTTP mang tính phi trạng thái và chịu trễ thiết lập TCP, "
        "chương trình nhúng cần cấu hình timeout hợp lý và cơ chế thử lại khi kết nối Wi-Fi tạm thời gián đoạn."
    )

    # =========================================================
    # 2.3
    # =========================================================
    add_heading_1(doc, "2.3. Tổng quan về phần cứng")

    add_heading_2(doc, "2.3.1. Vi điều khiển ESP32-S3 CAM")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Theo datasheet chính thức của Espressif Systems [12], ESP32-S3 là vi điều khiển AIoT tích hợp CPU lõi kép Xtensa 32-bit LX7 xung nhịp tối đa 240 MHz, "
        "512 KB SRAM nội, 16 KB RTC SRAM, 384 KB ROM và hỗ trợ mở rộng Flash/PSRAM ngoài qua Octal/Quad SPI. Chip tích hợp Wi-Fi 2,4 GHz, Bluetooth 5 (LE), "
        "tối đa 45 chân GPIO mức logic 3,3 V, giao diện camera DVP 8/16-bit, bộ điều chế độ rộng xung LEDC và các khối bảo mật phần cứng (Secure Boot, AES-XTS) [12]."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "ESP32-S3 CAM là bộ điều khiển trung tâm tại cửa (Hình 2.3), đảm nhận thu ảnh từ OV3660, quét bàn phím ma trận 4×3, truyền nhận HTTP qua Wi-Fi "
        "và xuất tín hiệu điều khiển Servo (GPIO 14), Relay KY-019 cùng LED trạng thái (GPIO 2). Lưu ý thiết kế quan trọng là toàn bộ GPIO hoạt động ở "
        "mức 3,3 V (không nối trực tiếp tín hiệu 5 V) và nhiều chân GPIO đã bị bus DVP/SCCB của camera chiếm cố định, nên các ngoại vi phải gán vào các chân còn trống "
        "và tránh chân strapping."
    )

    add_figure(doc, "Hinh_2_3.png", "Hình 2.3. Sơ đồ khối kết nối phần cứng quanh ESP32-S3 CAM.", width_cm=14.8)

    add_heading_2(doc, "2.3.2. Module camera OV3660")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Theo datasheet của OmniVision [13], OV3660 là cảm biến ảnh CMOS màu 3 megapixel (độ phân giải tối đa QSXGA 2048×1536), kích thước quang học 1/5 inch, "
        "kích thước điểm ảnh 1,4 µm × 1,4 µm sử dụng công nghệ OmniBSI giúp cải thiện độ nhạy sáng. Cảm biến hỗ trợ giao diện dữ liệu DVP 8/10-bit, điều khiển "
        "qua bus SCCB (tương thích I2C, địa chỉ 0x3C), tích hợp bộ nén JPEG phần cứng cùng các chức năng AEC, AWB và khử nhấp nháy 50/60 Hz, đạt tốc độ tối đa "
        "15 fps ở QXGA và 60 fps ở VGA (640×480) [13]. Các thông số này khác biệt hoàn toàn so với cảm biến OV2640 (2 MP) đời cũ."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "OV3660 đóng vai trò mắt thu nhận khuôn mặt người đứng trước cửa. Việc tận dụng bộ nén JPEG phần cứng trực tiếp trên OV3660 giúp ESP32-S3 CAM "
        "thu được khung hình JPEG sẵn sàng truyền qua HTTP mà không tốn tài nguyên CPU để nén ảnh bằng phần mềm. Khi lắp đặt thực tế, cần đặt camera ngang tầm mặt "
        "và tránh nguồn sáng mạnh chiếu ngược từ phía sau để thuật toán AEC không làm tối vùng khuôn mặt."
    )

    add_heading_2(doc, "2.3.3. Bàn phím ma trận 4×3 nhập mật mã")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Bàn phím ma trận 4×3 gồm 12 phím (0–9, *, #) tổ chức thành 4 hàng và 3 cột, chỉ cần 7 chân GPIO để quét thay vì 12 chân độc lập. "
        "Vi điều khiển lần lượt xuất mức logic quét từng hàng và đọc trạng thái các cột để xác định phím được nhấn."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "Bàn phím ma trận 4×3 được dùng để người dùng nhập mật mã PIN ở bước xác thực thứ hai tại cửa sau khi khuôn mặt đã khớp. "
        "Khi lập trình trên ESP32-S3 CAM, cần bật điện trở kéo lên nội (internal pull-up) cho các chân đọc cột để tránh nhiễu thả nổi và bổ sung trễ chống dội phím "
        "(debounce) khoảng 20–50 ms. [cần xác minh: loại bàn phím 4×3 cụ thể và 7 chân GPIO gán trên mạch thực tế]."
    )

    add_heading_2(doc, "2.3.4. Module Relay 5VDC KY-019")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Module Relay 1 kênh 5VDC KY-019 sử dụng rơ-le cơ điện 5 V DC với tiếp điểm SPDT (COM, NO, NC) chịu tải tối đa 10 A (250 V AC hoặc 30 V DC). "
        "KY-019 tiêu chuẩn không dùng optocoupler mà dùng mạch kích transistor NPN (như S8050) kèm diode dập xung ngược 1N4007 mắc song song cuộn dây, "
        "kích hoạt ở mức HIGH và nhận được tín hiệu 3,3 V từ GPIO (dòng cuộn dây khoảng 70 mA lấy từ chân VCC 5 V)."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "KY-019 đóng vai trò tầng đóng/ngắt trung gian cho cơ cấu chấp hành hoặc tải công suất lớn hơn giới hạn dòng của chân GPIO ESP32-S3. "
        "Lưu ý thiết kế là cấp nguồn 5 V ổn định cho chân VCC của KY-019 (không lấy trực tiếp từ chân GPIO) và giữ diode bảo vệ nếu đóng cắt tải có tính cảm kháng."
    )

    add_heading_2(doc, "2.3.5. Cơ cấu khóa Servo và nguồn cấp pin Samsung")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Động cơ Servo điều khiển góc quay trục dựa trên độ rộng xung PWM chuẩn (chu kỳ 20 ms, tần số 50 Hz) theo cơ chế phản hồi vòng kín nội bộ. "
        "Nguồn pin Li-ion (như các cell pin Samsung) cung cấp điện áp danh định 3,7 V (đầy 4,2 V), đòi hỏi mạch quản lý sạc và mạch ổn áp DC-DC để tạo mức 5 V và 3,3 V ổn định."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "Đề tài sử dụng động cơ Servo nối vào chân GPIO 14 của ESP32-S3 CAM (qua kênh PWM LEDC 14-bit) để gạt chốt cửa giữa góc khóa (0°) và góc mở (90°) khi xác thực đạt. "
        "Khối pin Samsung cấp nguồn di động cho toàn bộ nút phần cứng tại cửa; do Servo và bộ phát Wi-Fi đều sinh dòng đỉnh tức thời lớn, cần tách đường nguồn 5 V ổn định "
        "cho Servo/Relay KY-019 và bố trí tụ lọc nguồn để tránh sụt áp gây reset ESP32-S3 CAM. [cần xác minh: mã Servo (ví dụ SG90/MG90S), cách đấu nối cụ thể giữa KY-019 với Servo, "
        "cũng như mã cell pin Samsung, dung lượng mAh và mạch ổn áp đi kèm]."
    )

    add_heading_2(doc, "2.3.6. LED hiển thị trạng thái")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Đèn LED phát sáng khi phân cực thuận với dòng điện định mức nhỏ (thường 5–20 mA) và điện áp thuận V_LED khoảng 1,8–3,2 V tùy màu sắc. "
        "Để bảo vệ LED và chân GPIO (mức V_GPIO = 3,3 V), cần mắc nối tiếp điện trở hạn dòng R tính theo định luật Ôm ở công thức (2.1):"
    )
    add_formula(doc, "R = (V_GPIO - V_LED) / I_LED", "2.1")
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "LED trạng thái nối tại chân GPIO 2 của ESP32-S3 CAM dùng để báo hiệu trực quan trạng thái chờ, mở khóa hợp lệ hoặc từ chối truy cập. "
        "Ví dụ với LED đỏ (V_LED ≈ 2,0 V) và dòng I_LED = 10 mA (0,01 A) ở mức V_GPIO = 3,3 V, điện trở cần dùng là R = (3,3 - 2,0) / 0,01 = 130 Ω "
        "(chọn giá trị chuẩn 150 Ω hoặc 220 Ω). [cần xác minh: màu LED và giá trị điện trở thực tế trên mạch]."
    )

    # =========================================================
    # 2.4
    # =========================================================
    add_heading_1(doc, "2.4. Tổng quan về công nghệ nhận diện khuôn mặt")

    add_heading_2(doc, "2.4.1. Khái niệm xử lý ảnh và thị giác máy tính")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Xử lý ảnh số tập trung vào các phép biến đổi điểm ảnh (lọc nhiễu, cân bằng sáng, thay đổi kích thước), còn thị giác máy tính (Computer Vision) "
        "trích xuất thông tin ngữ nghĩa từ ảnh để ra quyết định. Trong nhận diện khuôn mặt, cần tách biệt hai bước: phát hiện khuôn mặt (tìm vị trí vùng mặt) "
        "và nhận dạng danh tính (xác định người trong ảnh là ai hoặc người lạ) [8]."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "Máy chủ tiếp nhận ảnh JPEG từ OV3660, giải mã thành ma trận điểm ảnh trong OpenCV để thực hiện tuần tự bước phát hiện vị trí mặt, căn chỉnh hình học "
        "và trích xuất đặc trưng nhận dạng danh tính người mở cửa."
    )

    add_heading_2(doc, "2.4.2. Nguyên lý phát hiện khuôn mặt")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Phương pháp cổ điển Viola–Jones (2001) [14] dùng đặc trưng Haar kết hợp ảnh tích phân và tầng phân loại AdaBoost để phát hiện mặt nhanh trên CPU, "
        "nhưng dễ suy giảm khi mặt nghiêng hoặc ánh sáng phức tạp [8]. Để khắc phục, YuNet (Wu, Peng & Yu, 2023) [15] sử dụng mạng CNN không neo (anchor-free) "
        "siêu nhẹ với chỉ 75.856 tham số, đạt tốc độ mili-giây trên CPU đồng thời trả về khung bao khuôn mặt và 5 điểm mốc (hai mắt, đầu mũi, hai khóe miệng). "
        "Bảng 2.3 đối chiếu hai phương pháp này."
    )

    add_table(
        doc,
        "Bảng 2.3. So sánh Haar Cascade và YuNet trong phát hiện khuôn mặt",
        ["Tiêu chí", "Haar Cascade (Viola–Jones) [14]", "YuNet [15]"],
        [
            ["Cơ chế đặc trưng", "Đặc trưng Haar thủ công + AdaBoost cascade.", "Mạng CNN nhẹ (75.856 tham số), kiến trúc anchor-free."],
            ["Đầu ra trực tiếp", "Khung bao (bounding box) khuôn mặt.", "Khung bao khuôn mặt + điểm tin cậy + 5 điểm mốc (landmark)."],
            ["Độ ổn định với góc nghiêng/sáng", "Suy giảm nhanh khi mặt nghiêng hoặc ngược sáng [8].", "Ổn định hơn trước thay đổi tư thế và ánh sáng nhẹ."],
            ["Hỗ trợ căn chỉnh (Alignment)", "Không có sẵn landmark, cần mô hình phụ trợ.", "Có sẵn 5 điểm mốc phục vụ xoay/căn chỉnh trước khi trích xuất đặc trưng [18]."],
        ],
        col_widths_cm=[3.5, 5.8, 6.7],
    )

    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "Đề tài chọn YuNet chạy trên máy chủ để xác định vùng khuôn mặt lớn nhất và 5 điểm mốc phục vụ bước căn chỉnh kế tiếp. "
        "Cần lưu ý rằng YuNet chỉ giải quyết nhiệm vụ phát hiện khuôn mặt, không tự thực hiện nhận dạng danh tính người dùng."
    )

    add_heading_2(doc, "2.4.3. Nguyên lý trích xuất đặc trưng khuôn mặt")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Từ 5 điểm mốc do bộ phát hiện cung cấp, ảnh khuôn mặt được căn chỉnh (alignment) về tư thế chuẩn rồi đưa qua mạng học sâu để ánh xạ thành "
        "vector đặc trưng (embedding) kích thước cố định. Khởi đầu từ FaceNet (Schroff và cộng sự, 2015) [16] với hàm Triplet Loss, hướng tiếp cận "
        "hiện đại như SFace (Zhong và cộng sự, 2021) [17] sử dụng Sigmoid-Constrained Hypersphere Loss chuẩn hóa vector 128 chiều lên bề mặt siêu cầu "
        "và điều tiết gradient bằng hàm sigmoid để hạn chế quá khớp với mẫu nhiễu."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "Đề tài sử dụng mô hình SFace để chuyển ảnh khuôn mặt đã căn chỉnh thành vector 128 chiều đại diện cho danh tính người dùng (Hình 2.4). "
        "Do mô hình học sâu SFace cần tài nguyên tính toán và bộ nhớ lớn hơn giới hạn của vi điều khiển ESP32-S3, toàn bộ bước trích xuất đặc trưng "
        "được triển khai ngoài thiết bị (off-board) trên máy chủ Python [8]."
    )

    add_figure(doc, "Hinh_2_4.png", "Hình 2.4. Pipeline nhận diện khuôn mặt YuNet kết hợp SFace.", width_cm=15.5)

    add_heading_2(doc, "2.4.4. Phương pháp so sánh và xác thực khuôn mặt")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Để đối sánh hai vector đặc trưng 128 chiều u và v, thước đo phổ biến là độ tương đồng cosine (Cosine Similarity) theo công thức (2.2); "
        "khi u và v đã chuẩn hóa L2 về đơn vị, giá trị nằm trong [-1, 1] và càng gần 1 thì hai khuôn mặt càng tương đồng. Ngoài so khớp ngưỡng cosine "
        "với vector tâm (centroid), vector 128 chiều có thể làm đầu vào cho bộ phân loại học máy như SVM (nhân RBF) hoặc KNN để phân tách các lớp "
        "người đã đăng ký (Known) và người lạ (Unknown). Chất lượng xác thực được đánh giá qua FAR, FRR và Accuracy theo các công thức (2.3)–(2.5):"
    )
    add_formula(doc, "S_cos(u, v) = (u · v) / (||u||_2 * ||v||_2)", "2.2")
    add_formula(doc, "FAR = FP / (FP + TN)", "2.3")
    add_formula(doc, "FRR = FN / (FN + TP)", "2.4")
    add_formula(doc, "Accuracy = (TP + TN) / (TP + TN + FP + FN)", "2.5")
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "Hệ thống sử dụng vector SFace 128 chiều kết hợp so khớp độ tương đồng cosine và/hoặc bộ phân loại SVM/KNN để phân biệt Known và Unknown. "
        "Trong bài toán khóa cửa an ninh, việc tăng ngưỡng quyết định T giúp giảm FAR (hạn chế người lạ bị nhận nhầm) nhưng làm tăng FRR (tăng tỷ lệ "
        "từ chối nhầm người quen); do đó ngưỡng T được hiệu chỉnh trên tập validation để ưu tiên giữ FAR ở mức thấp trước khi thử nghiệm thực tế."
    )

    add_heading_2(doc, "2.4.5. Các yếu tố ảnh hưởng đến độ chính xác nhận diện")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Độ chính xác của hệ thống thị giác máy tính phụ thuộc mạnh vào chất lượng ảnh đầu vào: cường độ sáng (thiếu sáng, ngược sáng), góc nghiêng/quay đầu, "
        "nhòe chuyển động (motion blur), khoảng cách thu ảnh và vật che khuất như khẩu trang hoặc kính râm [8]."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "Khi người dùng đứng trước camera OV3660, các yếu tố trên có thể làm sai lệch 5 điểm mốc của YuNet và làm giảm điểm tương đồng cosine của SFace. "
        "Vì vậy, mô hình cần được thu thập dữ liệu huấn luyện ở nhiều điều kiện sáng và áp dụng bỏ phiếu qua nhiều khung hình liên tiếp để tăng độ ổn định."
    )

    # =========================================================
    # 2.5
    # =========================================================
    add_heading_1(doc, "2.5. Tổng quan về công nghệ phần mềm")

    add_heading_2(doc, "2.5.1. Ngôn ngữ lập trình Python")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Python là ngôn ngữ thông dịch bậc cao có cú pháp gọn, hỗ trợ mạnh mẽ hệ sinh thái xử lý ảnh, học máy (OpenCV, scikit-learn) và phát triển web."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "Python được chọn làm ngôn ngữ xây dựng toàn bộ máy chủ xử lý trung tâm, kết nối liền mạch từ giải mã ảnh HTTP, chạy mô hình AI đến ghi nhận dữ liệu."
    )

    add_heading_2(doc, "2.5.2. Thư viện OpenCV và công nghệ nhận diện khuôn mặt được lựa chọn")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "OpenCV là thư viện thị giác máy tính mã nguồn mở, từ phiên bản 4.5.4 tích hợp sẵn hai lớp DNN là cv2.FaceDetectorYN (YuNet) và cv2.FaceRecognizerSF "
        "(SFace) đọc trực tiếp mô hình ONNX, cung cấp sẵn hàm alignCrop() và feature() để chuẩn hóa ảnh và trích xuất embedding 128 chiều [18]."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "Đề tài lựa chọn YuNet + SFace trên OpenCV (có thể kết hợp SVM/KNN phân loại trên vector 128 chiều) vì nhẹ, chạy nhanh trên CPU máy chủ không cần GPU "
        "và dễ tích hợp vào Flask. Tuy nhiên, cần nhìn nhận hai hạn chế của giải pháp này: (1) chưa tích hợp sẵn mô-đun chống giả mạo (anti-spoofing) trước ảnh chụp "
        "hoặc video (nên cần lớp PIN thứ hai bổ trợ); (2) hiệu năng thực tế (Accuracy, FAR, FRR, độ trễ) phải được đo kiểm trên dữ liệu thực nghiệm ở Chương 4."
    )

    add_heading_2(doc, "2.5.3. Framework Flask xây dựng Web Server")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "Flask là micro-framework Python tuân theo chuẩn WSGI, có phần lõi tối giản nhưng linh hoạt để xây dựng API RESTful và phục vụ giao diện web [19]."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "Flask được dùng làm máy chủ trung tâm: nạp sẵn mô hình YuNet/SFace và bộ phân loại khi khởi động để xử lý tức thời các yêu cầu HTTP từ ESP32-S3 CAM "
        "và trang quản trị web. Bảng 2.4 liệt kê các endpoint dự kiến của máy chủ Flask."
    )

    add_table(
        doc,
        "Bảng 2.4. Các điểm cuối dự kiến của máy chủ Flask",
        ["Endpoint", "Phương thức", "Đối tượng gọi", "Chức năng chính"],
        [
            ["/api/recognize", "POST", "ESP32-S3 CAM", "Nhận ảnh JPEG từ OV3660, chạy YuNet + SFace và trả kết quả Known/Unknown."],
            ["/api/verify-pin", "POST", "ESP32-S3 CAM / Web", "Kiểm tra mật mã PIN sau bước nhận diện khuôn mặt, trả lệnh mở khóa."],
            ["/api/device/status", "POST / GET", "ESP32-S3 CAM", "Đồng bộ trạng thái thiết bị, hàng đợi lệnh đóng/mở cửa từ xa."],
            ["/api/logs", "GET", "Giao diện Web", "Truy vấn danh sách nhật ký truy cập và lọc theo trạng thái/thời gian."],
            ["/api/users", "GET / POST", "Giao diện Web", "Quản lý danh sách người dùng, đăng ký vector khuôn mặt và cập nhật mã PIN."],
        ],
        col_widths_cm=[3.6, 2.4, 3.2, 6.8],
    )

    add_heading_2(doc, "2.5.4. Cơ sở dữ liệu SQLite")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "SQLite là hệ quản trị cơ sở dữ liệu quan hệ nhúng (embedded RDBMS) lưu dữ liệu trong một tệp đơn trên đĩa, hỗ trợ SQL chuẩn và giao dịch ACID "
        "mà không cần tiến trình máy chủ CSDL riêng biệt [20]."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "SQLite được tích hợp trực tiếp qua mô-đun sqlite3 của Python để lưu dữ liệu hệ thống với hai bảng dự kiến: bảng users (lưu id, tên người dùng, "
        "vector đặc trưng 128 chiều và mã băm mật mã PIN thay cho ảnh gốc và PIN thô để bảo đảm riêng tư) và bảng access_logs (lưu thời điểm, danh tính, "
        "điểm nhận diện, kết quả PIN và quyết định đóng/mở khóa cho mọi lượt truy cập)."
    )

    add_heading_2(doc, "2.5.5. HTML, CSS và JavaScript")
    add_labeled_para(
        doc,
        "Cơ sở lý thuyết:",
        "HTML định nghĩa cấu trúc tài liệu web, CSS quy định bố cục trình bày và JavaScript xử lý tương tác động cũng như gọi API bất đồng bộ (Fetch API) phía trình duyệt."
    )
    add_labeled_para(
        doc,
        "Áp dụng vào đề tài:",
        "Bộ ba công nghệ này được dùng để xây dựng bảng điều khiển quản trị web giao tiếp với Flask, giúp người quản lý xem nhật ký truy cập từ SQLite, "
        "đăng ký người dùng mới, cập nhật mã PIN và theo dõi trạng thái trực tuyến của ESP32-S3 CAM."
    )

    # =========================================================
    # 2.6
    # =========================================================
    add_heading_1(doc, "2.6. Tổng kết chương")
    add_body(
        doc,
        "Chương 2 đã trình bày song song cơ sở lý thuyết và cách áp dụng vào đề tài cho toàn bộ các khối phần cứng, truyền thông, thuật toán thị giác máy tính "
        "và phần mềm máy chủ. Kiến trúc phân tách giữa nút thu nhận tại cửa (ESP32-S3 CAM, OV3660, bàn phím ma trận 4×3, Servo GPIO 14, Relay KY-019, LED GPIO 2, "
        "pin Samsung) và máy chủ xử lý AI (Python, OpenCV với YuNet + SFace kết hợp Cosine/SVM/KNN, Flask, SQLite) giúp hệ thống vừa gọn nhẹ ở biên vừa bảo đảm "
        "năng lực nhận diện và quản trị dữ liệu. Bảng 2.5 tổng hợp các công nghệ đã chọn và vai trò cụ thể làm cơ sở triển khai cho Chương 3."
    )

    add_table(
        doc,
        "Bảng 2.5. Tổng hợp công nghệ lựa chọn và vai trò trong hệ thống",
        ["Thành phần / Công nghệ", "Nhóm", "Vai trò cụ thể trong đề tài"],
        [
            ["ESP32-S3 CAM", "Phần cứng", "Vi điều khiển trung tâm tại cửa: thu ảnh từ camera, quét bàn phím 4×3, truyền HTTP qua Wi-Fi và điều khiển cơ cấu chấp hành (mức 3,3 V)."],
            ["Camera OV3660", "Phần cứng", "Cảm biến ảnh 3 MP tích hợp nén JPEG phần cứng qua DVP/SCCB, cung cấp khung hình khuôn mặt cho máy chủ."],
            ["Bàn phím ma trận 4×3", "Phần cứng", "Thiết bị nhập mật mã PIN bước 2 tại cửa bằng phương pháp quét 4 hàng × 3 cột."],
            ["Module Relay 5VDC KY-019 & Servo (GPIO 14)", "Phần cứng", "Khối chấp hành đóng/ngắt tải và xoay chốt khóa cửa (0°/90°) khi xác thực đạt."],
            ["Pin Samsung & LED (GPIO 2)", "Phần cứng", "Khối cấp nguồn cho nút phần cứng và đèn báo trạng thái xác thực (có điện trở hạn dòng)."],
            ["Wi-Fi (IEEE 802.11) & HTTP (RFC 9110)", "Truyền thông", "Kênh truyền ảnh JPEG từ ESP32-S3 CAM lên máy chủ và nhận lệnh phản hồi JSON."],
            ["YuNet + SFace (OpenCV) & Cosine / SVM / KNN", "AI / Thị giác máy tính", "Phát hiện khuôn mặt, căn chỉnh 5 điểm mốc, trích xuất vector 128 chiều và phân loại Known/Unknown."],
            ["Python, Flask, SQLite, HTML/CSS/JS", "Phần mềm", "Xây dựng API máy chủ, lưu trữ vector đặc trưng, mã băm PIN, nhật ký truy cập và giao diện quản trị Web."],
        ],
        col_widths_cm=[4.2, 3.0, 8.8],
    )

    # =========================================================
    # TÀI LIỆU THAM KHẢO CỦA CHƯƠNG 2
    # =========================================================
    add_heading_1(doc, "TÀI LIỆU THAM KHẢO CỦA CHƯƠNG 2")
    refs = [
        "[1]. Devram et al. (2025). Literature Review on Smart Door Lock Using Keypad and GSM. (Nguồn tham khảo Chương 1).",
        "[2]. Ziad, A., Darnila, E., & Kurniawati. (2024). Development and Implementation of an ESP32 Microcontroller and Monitoring System for Smart Door Lock Using RFID Sensor for E-KTP ID and Fingerprint Based on the Internet of Things. DOI: 10.29103/micoms.v4.2024. (Nguồn tham khảo Chương 1).",
        "[3]. Motwani et al. (2021). Multifactor door locking systems: a review. Materials Today: Proceedings. (Nguồn tham khảo Chương 1).",
        "[4]. Wong, S. H., & Sanudin, R. (2024). IoT-Based Smart Home Door Lock Security System Using ESP32. Evolution in Electrical and Electronic Engineering (EEEE), Vol. 5, No. 1, pp. 195–203. (Nguồn tham khảo Chương 1).",
        "[5]. Suasneda, G. et al. (2024). Perancangan Dan Implementasi Sistem Smart Door Lock Berbasis IoT Menggunakan ESP32-S3 Dan ESP32-CAM. (Nguồn tham khảo Chương 1).",
        "[6]. Omar et al. (2026). Low-Cost IoT-Based Smart Door Lock with Real-Time Telegram Integration. (Nguồn tham khảo Chương 1).",
        "[7]. Smart Door Lock System Using ESP32-CAM, Keypad and IR Sensor. (2026). IJCRT. (Nguồn tham khảo Chương 1).",
        "[8]. Kaka, I. A. (2026). Onboard or Offboard? A Measured Comparison of Classical and Deep Face Recognition on a Low-Cost UAV Companion Computer. (Nguồn tham khảo Chương 1).",
        "[9]. ETMIS Conference Team. (2025). Smart IoT Door Lock and Monitoring Security Management Framework. ITM Web of Conferences, Vol. 70, Art. 01018. (Nguồn tham khảo Chương 1).",
        "[10]. IEEE. (2021). IEEE Std 802.11-2020: IEEE Standard for Information Technology—Telecommunications and Information Exchange between Systems - Local and Metropolitan Area Networks—Specific Requirements - Part 11: Wireless LAN Medium Access Control (MAC) and Physical Layer (PHY) Specifications. IEEE Standards Association.",
        "[11]. Fielding, R., Nottingham, M., & Reschke, J. (2022). RFC 9110: HTTP Semantics. Internet Engineering Task Force (IETF).",
        "[12]. Espressif Systems. (2024). ESP32-S3 Series Datasheet. Espressif Systems (Shanghai) Co., Ltd.",
        "[13]. OmniVision Technologies. OV3660 3-Megapixel Color CMOS QSXGA (2048×1536) Image Sensor with OmniBSI Technology Datasheet. OmniVision Technologies, Inc. [cần xác minh: năm phát hành và mã phiên bản tài liệu chính thức].",
        "[14]. Viola, P., & Jones, M. (2001). Rapid Object Detection using a Boosted Cascade of Simple Features. Proceedings of the IEEE Computer Society Conference on Computer Vision and Pattern Recognition (CVPR).",
        "[15]. Wu, W., Peng, H., & Yu, S. (2023). YuNet: A Tiny Millisecond-level Face Detector. Machine Intelligence Research, Vol. 20, pp. 656–665. DOI: 10.1007/s11633-023-1423-y.",
        "[16]. Schroff, F., Kalenichenko, D., & Philbin, J. (2015). FaceNet: A Unified Embedding for Face Recognition and Clustering. Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition (CVPR).",
        "[17]. Zhong, Y., Deng, W., Hu, J., Zhao, D., Li, X., & Wen, D. (2021). SFace: Sigmoid-Constrained Hypersphere Loss for Robust Face Recognition. IEEE Transactions on Image Processing, Vol. 30, pp. 2587–2598.",
        "[18]. OpenCV Team. OpenCV Documentation: Deep Neural Network Based Face Detection and Recognition (cv::FaceDetectorYN, cv::FaceRecognizerSF). OpenCV.org.",
        "[19]. Pallets Projects. Flask Web Development Documentation. PalletsProjects.com.",
        "[20]. SQLite Consortium. SQLite Documentation. SQLite.org.",
    ]
    for r in refs:
        add_body(doc, r, indent=False)

    # =========================================================
    # PHỤ LỤC KIỂM TRA (MỤC 8)
    # =========================================================
    doc.add_page_break()
    add_heading_1(doc, "PHỤ LỤC RÀ SOÁT CHƯƠNG 2 (THEO YÊU CẦU MỤC 8)")

    add_heading_2(doc, "A. Danh sách các thông tin đánh dấu [cần xác minh]")
    for item in [
        "Năm phát hành và phiên bản chính thức của Datasheet OmniVision OV3660 trong Tài liệu tham khảo [13].",
        "Loại bàn phím ma trận 4×3 cụ thể (màng mỏng hay phím cơ) và 7 chân GPIO gán trên mạch thực tế (Mục 2.3.3).",
        "Mã động cơ Servo cụ thể (ví dụ SG90 hay MG90S) và cách đấu nối cụ thể với module Relay KY-019 (Mục 2.3.5).",
        "Mã cell pin Samsung (ví dụ 18650 3,7 V), dung lượng mAh và mạch sạc/ổn áp 5 V / 3,3 V đi kèm (Mục 2.3.5).",
        "Màu LED và giá trị điện trở hạn dòng thực tế lắp trên chân GPIO 2 (Mục 2.3.6).",
    ]:
        add_bullet(doc, "", item)

    add_heading_2(doc, "B. Các chỗ cần tác giả điền thông tin thực tế trước khi nộp")
    for item in [
        "Bổ sung mã model cụ thể của Servo, cell pin Samsung, mạch ổn áp và loại bàn phím 4×3 vào các vị trí [cần xác minh] ở Mục 2.3.",
        "Xác nhận lại sơ đồ đấu nối thực tế giữa KY-019 và Servo để mô tả nhất quán với Chương 3 (Thiết kế hệ thống).",
    ]:
        add_bullet(doc, "", item)

    add_heading_2(doc, "C. Bảng đối chiếu số Hình, Bảng, Công thức và vị trí trích dẫn")
    add_table(
        doc,
        "Bảng 2.6. Đối chiếu Hình, Bảng, Công thức và vị trí được nhắc trong văn bản",
        ["Số hiệu", "Tên / Nội dung", "Vị trí đặt", "Vị trí được nhắc trong văn bản"],
        [
            ["Hình 2.1", "Lưu đồ xác thực kết hợp khuôn mặt và mật mã", "Mục 2.1.4", "Phần Áp dụng, Mục 2.1.4"],
            ["Hình 2.2", "Kiến trúc ba tầng của hệ thống khóa cửa thông minh", "Mục 2.2.2", "Phần Áp dụng, Mục 2.2.2"],
            ["Hình 2.3", "Sơ đồ khối kết nối phần cứng quanh ESP32-S3 CAM", "Mục 2.3.1", "Phần Áp dụng, Mục 2.3.1"],
            ["Hình 2.4", "Pipeline nhận diện khuôn mặt YuNet kết hợp SFace", "Mục 2.4.3", "Phần Áp dụng, Mục 2.4.3"],
            ["Bảng 2.1", "So sánh một số phương thức xác thực", "Mục 2.1.3", "Phần Lý thuyết & Áp dụng, Mục 2.1.3"],
            ["Bảng 2.2", "Các tình huống xác thực và quyết định của hệ thống", "Mục 2.1.4", "Phần Áp dụng, Mục 2.1.4"],
            ["Bảng 2.3", "So sánh Haar Cascade và YuNet", "Mục 2.4.2", "Phần Lý thuyết, Mục 2.4.2"],
            ["Bảng 2.4", "Các điểm cuối dự kiến của máy chủ Flask", "Mục 2.5.3", "Phần Áp dụng, Mục 2.5.3"],
            ["Bảng 2.5", "Tổng hợp công nghệ lựa chọn và vai trò", "Mục 2.6", "Mục 2.6"],
            ["Công thức (2.1)", "Tính điện trở hạn dòng LED", "Mục 2.3.6", "Phần Lý thuyết, Mục 2.3.6"],
            ["Công thức (2.2)", "Độ tương đồng cosine", "Mục 2.4.4", "Phần Lý thuyết, Mục 2.4.4"],
            ["Công thức (2.3)–(2.5)", "FAR, FRR và Accuracy", "Mục 2.4.4", "Phần Lý thuyết, Mục 2.4.4"],
        ],
        col_widths_cm=[3.2, 5.8, 3.0, 4.0],
    )

    add_heading_2(doc, "D. Bảng đánh giá độ dài từng mục và lý do")
    add_table(
        doc,
        "Bảng 2.7. Độ dài từng mục và lý do phân bổ theo nguyên tắc Mục 3",
        ["Mục", "Mức độ dài", "Lý do phân bổ"],
        [
            ["2.1.1 – 2.1.2", "Ngắn", "Kiến thức nền khái quát, tách gọn 2 ý Lý thuyết & Áp dụng."],
            ["2.1.3 – 2.1.4", "Trung bình – Dài", "Trọng tâm mô tả chính sách xác thực Face AND PIN của đề tài, có Bảng 2.1, 2.2 và Hình 2.1."],
            ["2.2.1", "Ngắn", "Khái niệm nền về IoT."],
            ["2.2.2 – 2.2.4", "Trung bình", "Làm rõ kiến trúc 3 tầng, chuẩn IEEE 802.11 và RFC 9110 gắn với luồng truyền ảnh JPEG."],
            ["2.3.1 – 2.3.2", "Dài", "Phần cứng cốt lõi (ESP32-S3 CAM, OV3660), có thông số datasheet kiểm chứng và lưu ý thiết kế GPIO/DVP."],
            ["2.3.3 – 2.3.6", "Ngắn – Trung bình", "Ngoại vi phụ trợ (bàn phím 4×3, KY-019, Servo/Pin Samsung, LED + công thức 2.1), viết vừa đủ dùng."],
            ["2.4.1, 2.4.5", "Ngắn – Trung bình", "Khái niệm nền và các yếu tố ảnh hưởng thực tế."],
            ["2.4.2 – 2.4.4", "Dài", "Cốt lõi AI của đề tài: YuNet, SFace, Cosine, SVM/KNN, FAR/FRR/Accuracy và công thức (2.2)–(2.5)."],
            ["2.5.1, 2.5.5", "Ngắn", "Công cụ nền (Python, HTML/CSS/JS), không lan man."],
            ["2.5.2 – 2.5.4", "Trung bình – Dài", "Trọng tâm phần mềm: OpenCV (YuNet+SFace), endpoint Flask, thiết kế bảo mật CSDL SQLite."],
            ["2.6", "Ngắn – Trung bình", "Tóm tắt chương và Bảng 2.5 tổng hợp toàn bộ giải pháp."],
        ],
        col_widths_cm=[3.0, 3.2, 9.8],
    )

    doc.save(OUT_DOCX)
    print(f"Saved: {OUT_DOCX}")


if __name__ == "__main__":
    build_doc()
