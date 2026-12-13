import os
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(BASE_DIR, "Hinh_Chuong_4")
OUT_DOCX = os.path.join(BASE_DIR, "Chuong_4_Thiet_ke_va_trien_khai_he_thong.docx")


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


def add_image_placeholder(doc, fig_label, description):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)
    cell = tbl.rows[0].cells[0]
    cell.width = Cm(15.0)
    set_cell_shading(cell, "FFF8E7")
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(12)
    p.paragraph_format.line_spacing = 1.35
    r1 = p.add_run(f"[ẢNH CẦN CHÈN VÀO – {fig_label}]\n")
    r1.bold = True
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(12)
    r2 = p.add_run(description)
    r2.italic = True
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(12)

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(3)
    p_cap.paragraph_format.space_after = Pt(8)
    r_cap = p_cap.add_run(f"{fig_label}. {description}")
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
    add_chapter_title(doc, "CHƯƠNG 4: THIẾT KẾ VÀ TRIỂN KHAI HỆ THỐNG")

    add_body(
        doc,
        "Chương này trình bày chi tiết quá trình thiết kế và triển khai thực tế của hệ thống khóa cửa thông minh sử dụng ESP32-S3 CAM, "
        "dựa trên cơ sở lý thuyết ở Chương 2 và phương pháp giải quyết ở Chương 3. Nội dung tập trung vào cấu hình phần cứng (sơ đồ khối, "
        "bảng phân bổ chân GPIO, thiết kế nguồn và cơ cấu chấp hành), cấu trúc phần mềm (firmware Arduino-ESP32, mô-đun nhận diện khuôn mặt Python, "
        "máy chủ Flask, giao diện Web và lưu trữ Firebase Firestore), cùng quy trình tích hợp tổng thể. Các số liệu kiểm thử, độ chính xác và "
        "thời gian phản hồi thực tế sẽ được trình bày ở Chương 5."
    )

    # =========================================================
    # 4.1
    # =========================================================
    add_heading_1(doc, "4.1. Thiết kế phần cứng")

    add_heading_2(doc, "4.1.1. Sơ đồ khối hệ thống")
    add_body(
        doc,
        "Dựa trên kiến trúc xử lý ngoài thiết bị đã chọn ở Mục 3.2.1, phần cứng tại cửa được tổ chức xoay quanh vi điều khiển trung tâm "
        "ESP32-S3 CAM [12], kết nối trực tiếp với cảm biến camera OV3660 [13], động cơ Servo chấp hành tại chân GPIO 14, LED trạng thái tại "
        "chân GPIO 2 và khối cấp nguồn từ pin Samsung. Cụm phần cứng tại cửa trao đổi dữ liệu ảnh và lệnh điều khiển qua Wi-Fi với máy chủ Flask. "
        "Hình 4.1 minh họa sơ đồ khối phần cứng thực tế và hướng tín hiệu giữa các khối (trong đó bàn phím ma trận 4×3 và module Relay 5VDC KY-019 "
        "được thể hiện ở trạng thái khối mở rộng do chưa tích hợp trong firmware hiện tại)."
    )
    add_figure(doc, "Hinh_4_1.png", "Hình 4.1. Sơ đồ khối phần cứng và hướng tín hiệu của hệ thống.", width_cm=15.0)

    add_heading_2(doc, "4.1.2. Bảng phân bổ chân GPIO và kết nối linh kiện")
    add_body(
        doc,
        "Trong tệp firmware ESP32_S3_CAM_optimized.ino, phần lớn các chân GPIO của ESP32-S3 đã được gán cố định cho giao diện song song DVP 8-bit "
        "và bus điều khiển SCCB của cảm biến OV3660. Hai chân ngoại vi được sử dụng cho cơ cấu khóa và hiển thị là GPIO 14 (Servo) và GPIO 2 (LED). "
        "Bảng 4.1 liệt kê đầy đủ bảng phân bổ chân thực tế trích xuất từ firmware, và Hình 4.2 minh họa sơ đồ kết nối chân tương ứng."
    )

    add_table(
        doc,
        "Bảng 4.1. Bảng phân bổ chân GPIO của ESP32-S3 CAM theo firmware thực tế",
        ["Linh kiện", "Chân linh kiện", "Chân ESP32-S3", "Chức năng", "Mức logic / Chuẩn giao tiếp"],
        [
            ["Camera OV3660", "D0 – D7", "GPIO 11, 9, 8, 10, 12, 18, 17, 16", "Truyền 8 bit dữ liệu ảnh song song", "DVP 8-bit, mức 3,3 V"],
            ["Camera OV3660", "XCLK / PCLK", "GPIO 15 / GPIO 13", "Xung nhịp cấp cho cảm biến (20 MHz) & xung điểm ảnh", "3,3 V"],
            ["Camera OV3660", "VSYNC / HREF", "GPIO 6 / GPIO 7", "Đồng bộ khung hình và đồng bộ dòng", "3,3 V"],
            ["Camera OV3660", "SIOD / SIOC", "GPIO 4 (SDA) / GPIO 5 (SCL)", "Bus cấu hình thanh ghi cảm biến", "SCCB (tương thích I2C), 3,3 V"],
            ["Động cơ Servo", "Tín hiệu (Signal)", "GPIO 14", "Điều khiển góc quay đóng/mở chốt (0° / 90°)", "PWM LEDC kênh 4, 50 Hz, 3,3 V"],
            ["LED trạng thái", "Anode (+)", "GPIO 2 (qua điện trở hạn dòng)", "Báo trạng thái mở khóa (HIGH) / khóa (LOW)", "Digital Output, 3,3 V"],
            ["Bàn phím 4×3 & Relay KY-019", "Hàng/Cột & Signal", "[Chưa gán trong firmware]", "Mở rộng nhập PIN tại cửa và đóng/ngắt tải", "GPIO trống còn lại, 3,3 V"],
        ],
        col_widths_cm=[2.9, 2.8, 3.6, 4.1, 2.6],
    )

    add_figure(doc, "Hinh_4_2.png", "Hình 4.2. Sơ đồ phân bổ chân kết nối trên ESP32-S3 CAM (vẽ minh họa theo firmware).", width_cm=15.0)

    add_image_placeholder(
        doc,
        "Hình 4.3",
        "Sơ đồ nguyên lý (schematic) mạch điện thực tế của nhóm (chụp hoặc xuất từ phần mềm thiết kế mạch)."
    )

    add_heading_2(doc, "4.1.3. Thiết kế nguồn và mạch điều khiển cơ cấu chấp hành")
    add_body(
        doc,
        "Phần cấp nguồn và mạch chấp hành tại cửa gồm ba điểm thiết kế chính:"
    )
    add_bullet(
        doc,
        "Mạch hạn dòng cho LED trạng thái (GPIO 2): ",
        "Áp dụng công thức (2.1) ở Chương 2 với điện áp ngõ ra GPIO là V_GPIO = 3,3 V [12], điện áp thuận giả định cho LED đỏ V_LED = 2,0 V và dòng mong muốn I_LED = 10 mA, "
        "giá trị điện trở tính được là R = (3,3 - 2,0) / 0,01 = 130 Ω (lựa chọn điện trở tiêu chuẩn 150 Ω hoặc 220 Ω để bảo vệ chân GPIO). "
        "[cần bổ sung: giá trị điện trở thực tế và màu LED đang lắp trên mạch]."
    )
    add_bullet(
        doc,
        "Điều khiển Servo tại GPIO 14: ",
        "Tín hiệu PWM tần số 50 Hz (chu kỳ 20.000 µs) được tạo bằng bộ định thời LEDC độ phân giải 14-bit (giá trị cực đại 16.383). Độ rộng xung từ 500 µs (góc 0°) "
        "đến 2.400 µs (góc 180°) được tính theo công thức (4.1) trích từ logic hàm servoWrite() trong firmware:"
    )
    add_formula(doc, "duty = ((500 + góc * 1900 / 180) * (2^14 - 1)) / 20000", "4.1")
    add_body(
        doc,
        "Ngoài ra, firmware tự động ngắt xung PWM (đưa duty về 0) sau 700 ms kể từ khi di chuyển xong để tránh Servo rung và giảm dòng tiêu thụ tĩnh."
    )
    add_bullet(
        doc,
        "Thiết kế nguồn từ pin Samsung và bảo vệ tải: ",
        "Khối pin Samsung cấp nguồn cho ESP32-S3 CAM và Servo. Do ESP32-S3 khi phát Wi-Fi và Servo khi quay đều sinh dòng đỉnh tức thời lớn, đường nguồn 5 V cấp cho Servo "
        "(và module Relay KY-019 khi mở rộng) cần có tụ lọc nguồn và tách riêng khỏi đường 3,3 V nuôi lõi vi điều khiển để tránh sụt áp gây reset. "
        "[cần bổ sung: mã cell pin Samsung cụ thể, dung lượng mAh, mã IC hạ áp/tăng áp thực tế và danh mục linh kiện BOM đầy đủ]."
    )

    # =========================================================
    # 4.2
    # =========================================================
    add_heading_1(doc, "4.2. Thiết kế và triển khai phần mềm")

    add_heading_2(doc, "4.2.1. Triển khai firmware ESP32-S3 CAM trên Arduino-ESP32")
    add_body(
        doc,
        "Firmware của nút phần cứng (ESP32_S3_CAM_optimized.ino) được phát triển trên nền tảng Arduino-ESP32 [21], sử dụng các thư viện esp_camera.h, "
        "esp_http_server.h, WiFi.h, HTTPClient.h và nhân thời gian thực FreeRTOS. Để tránh tình trạng đọc khung hình bị xé hoặc treo vòng lặp chính khi truyền mạng, "
        "firmware tổ chức song song hai tác vụ trên hai lõi CPU cùng một vòng lặp giám sát. Bảng 4.2 tổng hợp khai báo các tác vụ, hàm xử lý và công dụng cụ thể trong firmware."
    )

    add_table(
        doc,
        "Bảng 4.2. Bảng khai báo các thành phần chính trong firmware ESP32-S3 CAM",
        ["Tên tác vụ / Hàm", "Lõi / Giao thức", "Tham số chính", "Công dụng cụ thể"],
        [
            ["initCamera() & applySensorSettings()", "Hàm khởi tạo", "FRAMESIZE_VGA (640×480), JPEG_QUALITY = 20, XCLK 20 MHz, 2 framebuffer trong PSRAM", "Cấu hình bus DVP/SCCB của OV3660, bật chế độ nén JPEG phần cứng và tinh chỉnh cân bằng sáng."],
            ["cameraTask()", "FreeRTOS Core 1", "Chu kỳ 1.000 ms, giới hạn khung <= 300 KB, CAM_FAIL_REINIT = 5", "Chụp khung hình mới từ OV3660, sao chép vào vùng đệm chia sẻ có khóa frameMutex và tự khởi tạo lại camera nếu lỗi 5 lần liên tiếp."],
            ["captureHandler()", "HTTP GET /capture (:80)", "Trả ảnh JPEG, header X-Frame-Seq", "Cung cấp khung hình mới nhất cho máy chủ Flask; trả mã HTTP 503 nếu camera đang ở trạng thái tắt."],
            ["doorHandler() & servoWrite()", "HTTP GET /door (:80)", "Tham số open=1|0, key=<API_KEY>, GPIO 14 (0°/90°), GPIO 2", "Kiểm tra khóa API_KEY, điều khiển Servo mở/khóa cửa và bật/tắt LED trạng thái."],
            ["camHandler(), ledHandler(), statusHandler()", "HTTP GET (:80)", "Tham số key=<API_KEY>", "Bật/tắt camera từ xa, điều khiển LED thủ công và xuất thông số heap/PSRAM dạng JSON."],
            ["statusTask()", "FreeRTOS Core 0", "Chu kỳ 2.000 ms, Header X-Token=<DEVICE_TOKEN>", "Gửi nhịp tim (cam_on, RSSI, uptime) lên /api/device/status của Flask và nhận lại lệnh bật/tắt camera."],
            ["loop()", "Vòng lặp chính", "DOOR_OPEN_MS = 5.000 ms, WIFI_RESTART_AFTER_MS = 60.000 ms", "Tự động đóng cửa sau 5 giây, ngắt xung PWM Servo sau 700 ms, kiểm tra và tự kết nối lại Wi-Fi (tự khởi động lại nếu mất quá 60 giây)."],
        ],
        col_widths_cm=[3.6, 2.8, 4.2, 5.4],
    )

    add_body(
        doc,
        "Về cấu hình mạng, ESP32-S3 CAM kết nối vào mạng Wi-Fi <SSID> ở chế độ Station (WIFI_STA) với địa chỉ IP tĩnh <IP_ESP32> và gửi dữ liệu trạng thái "
        "tới máy chủ Flask tại địa chỉ <IP_MAY_CHU>:5000. Toàn bộ thông tin nhạy cảm (tên mạng, mật khẩu Wi-Fi, khóa <API_KEY> và <DEVICE_TOKEN>) được tách riêng "
        "ở phần cấu hình đầu chương trình để thuận tiện thay đổi khi triển khai."
    )

    add_heading_2(doc, "4.2.2. Triển khai chương trình nhận diện khuôn mặt và xác thực mật mã")
    add_body(
        doc,
        "Chương trình nhận diện khuôn mặt chạy trên máy chủ Python [18], [22], được chia thành bốn mô-đun có chức năng độc lập nhằm dễ bảo trì và huấn luyện lại mô hình. "
        "Bảng 4.3 liệt kê cấu trúc các mô-đun, hàm cốt lõi và tham số cài đặt thực tế."
    )

    add_table(
        doc,
        "Bảng 4.3. Bảng khai báo các mô-đun và hàm nhận diện khuôn mặt (Python)",
        ["Mô-đun", "Tên lớp / Hàm chính", "Tham số cấu hình thực tế", "Công dụng cụ thể"],
        [
            ["khuon_mat.py", "tim_mat(), mat_lon_nhat(), cat_mat()", "YuNet (face_detection_yunet_2023mar.onnx, conf = 0,7, NMS = 0,3)", "Phát hiện khuôn mặt trên khung hình BGR, lọc lấy khuôn mặt có diện tích lớn nhất và cắt vùng ảnh mặt."],
            ["dac_trung.py", "nap_sface(), trich_vector()", "YuNet (conf = 0,6), biên đệm le = 60 px (nếu cạnh < 300 px), SFace (128-D)", "Căn chỉnh khuôn mặt theo 5 điểm mốc qua alignCrop() và trích xuất vector đặc trưng SFace 128 chiều chuẩn hóa L2."],
            ["train_svm.py", "chia_phien(), luồng huấn luyện SVM", "Split 70/15/15 theo phiên (1.800 s), StandardScaler + SVC RBF (C = 2,0), FAR <= 1%", "Loại ảnh trùng MD5, chọn cặp ngưỡng (svm_conf, cos_thr) trên tập validation và xuất gói models/mat_svm.joblib."],
            ["nhan_dien.py", "nap_svm(), phan_loai_svm(), bo_phieu()", "svm_conf = 0,80, cos_thr = 0,42, SO_KHUNG_BO_PHIEU = 3, MIN_FACE_WIDTH = 65 px", "Nạp gói mô hình, phân loại Known/Unknown và yêu cầu 3/3 khung hình liên tiếp thống nhất trước khi kết luận."],
        ],
        col_widths_cm=[2.6, 3.6, 4.4, 5.4],
    )

    add_body(
        doc,
        "Đối với xác thực mật mã PIN, quá trình kiểm tra được thực hiện tại máy chủ Flask qua hàm verify_access_password() trong tệp app.py. "
        "Mật mã mặc định <PIN_MAC_DINH> (hoặc biến môi trường HOUSE_PASSWORD) được băm một chiều bằng hàm generate_password_hash() của thư viện Werkzeug [23] "
        "trước khi lưu lên Firestore và đối chiếu bằng check_password_hash(). Hệ thống duy trì bộ đếm lỗi theo địa chỉ IP (được bảo vệ bằng khóa access_lock): "
        "khi nhập sai đủ MAX_PASSWORD_ATTEMPTS = 3 lần, máy chủ khóa nhập PIN trong PASSWORD_LOCK_SECONDS = 30 giây, gọi save_security_snapshot() lưu ảnh cảnh báo "
        "vào thư mục log/canh_bao/ và ghi nhận sự kiện lên Firestore. Như đã nêu ở Chương 3, bàn phím 4×3 chưa có trong firmware và bước nhận diện khuôn mặt hiện "
        "hoạt động song song để giám sát/ghi log chứ chưa khóa chéo với bước nhập PIN."
    )

    add_heading_2(doc, "4.2.3. Triển khai máy chủ Flask, giao diện Web và lưu trữ dữ liệu")
    add_body(
        doc,
        "Máy chủ web được xây dựng bằng framework Flask [19] (tệp app.py kết hợp blueprint xác thực auth.py), nạp sẵn mô hình nhận diện khi khởi động và mở luồng nền "
        "recognition_worker(). Bảng 4.4 tổng hợp đầy đủ các route API và trang giao diện Web đang được khai báo trong máy chủ Flask cùng công dụng của từng thành phần."
    )

    add_table(
        doc,
        "Bảng 4.4. Bảng khai báo các route API và trang Web trong máy chủ Flask",
        ["Khai báo Route / Endpoint", "Xác thực yêu cầu", "Công dụng cụ thể"],
        [
            ["@app.post(\"/api/auth/profile\")", "Firebase ID Token", "Lưu và cập nhật hồ sơ tối thiểu của tài khoản quản trị đã đăng nhập (uid, email, display_name, last_login_at) lên collection users trên Firestore."],
            ["@app.post(\"/api/device/status\")", "Header X-Token", "Tiếp nhận nhịp tim từ ESP32-S3 CAM (cam_on, RSSI, uptime), cập nhật trạng thái trực tuyến và trả về lệnh bật/tắt camera."],
            ["@app.post(\"/api/command\")", "Firebase ID Token", "Nhận lệnh bật/tắt camera từ giao diện Web và đồng bộ trạng thái lệnh."],
            ["@app.post(\"/api/door\")", "Firebase ID Token", "Điều khiển mở hoặc khóa cửa thủ công từ bảng điều khiển Web và ghi nhật ký lên Firestore."],
            ["@app.post(\"/api/access/verify\")", "Firebase ID Token", "Kiểm tra mật mã PIN mở cửa; mở khóa nếu đúng, khóa 30 giây và chụp ảnh cảnh báo nếu sai 3 lần."],
            ["@app.post(\"/api/access/change-pin\")", "Firebase ID Token", "Đổi mật mã PIN mới sau khi xác thực PIN cũ, kiểm tra độ dài tối thiểu 4 ký tự và cập nhật mã băm lên Firestore."],
            ["@app.get(\"/api/state\") & /cam_frame", "Firebase ID Token", "Trả về trạng thái hệ thống dạng JSON (cửa, camera, kết quả nhận diện) và khung hình JPEG đã gắn nhãn."],
            ["@app.route(\"/api/faces...\")", "Firebase ID Token", "Quản lý hồ sơ khuôn mặt trong dataset/KNOWN/: liệt kê, tạo mới, đổi tên, xóa và chụp mẫu ảnh từ ESP32."],
            ["@app.get(\"/api/logs\") & /api/logs/export", "Firebase ID Token", "Tổng hợp nhật ký hệ thống + nhật ký khóa/PIN theo JSON và hỗ trợ xuất tệp CSV."],
            ["Các route trang HTML (/, /control, /settings, /history, /faces)", "Firebase Auth (UI)", "Phục vụ 8 mẫu giao diện Web trong thư mục app desgin/ (đăng nhập, đăng ký, dashboard, điều khiển, cài đặt, lịch sử, quản lý khuôn mặt)."],
        ],
        col_widths_cm=[4.5, 3.2, 8.3],
    )

    add_body(
        doc,
        "Về lưu trữ dữ liệu, hệ thống kết hợp Firebase Firestore [24] (lưu trữ đám mây cho users, access_logs, commands và cấu hình pin_hash) cùng hệ thống thư mục cục bộ "
        "trên máy chủ (dataset/, models/, log/nhat_ky.csv, log/nguoi_la/, log/canh_bao/), như được tổ chức trong Hình 4.4."
    )
    add_figure(doc, "Hinh_4_3.png", "Hình 4.4. Cấu trúc lưu trữ dữ liệu trên Firebase Firestore và máy chủ cục bộ.", width_cm=15.0)

    add_image_placeholder(
        doc,
        "Hình 4.5",
        "Ảnh chụp màn hình các trang giao diện Web thực tế (Trang đăng nhập, Bảng điều khiển giám sát camera & mở khóa, Trang quản lý khuôn mặt và Trang lịch sử)."
    )

    # =========================================================
    # 4.3
    # =========================================================
    add_heading_1(doc, "4.3. Tích hợp hệ thống")

    add_heading_2(doc, "4.3.1. Kết nối phần cứng và phần mềm")
    add_body(
        doc,
        "Quá trình tích hợp phần cứng ESP32-S3 CAM với máy chủ Flask và Firebase Firestore được thực hiện qua mạng LAN Wi-Fi băng tần 2,4 GHz. "
        "ESP32-S3 CAM chạy HTTP Server trên cổng 80 tại địa chỉ <IP_ESP32>, còn máy chủ Flask chạy trên cổng 5000 tại địa chỉ <IP_MAY_CHU>. "
        "Hai bên trao đổi dữ liệu ảnh nhị phân (image/jpeg) qua endpoint /capture và bản tin điều khiển JSON qua /api/device/status, /door. "
        "Hình 4.6 trình bày sơ đồ trình tự (Sequence Diagram) mô tả thứ tự tương tác giữa người dùng Web, máy chủ Flask, ESP32-S3 CAM và Firebase Firestore "
        "trong một chu kỳ giám sát khuôn mặt kết hợp mở khóa bằng mật mã PIN."
    )
    add_figure(doc, "Hinh_4_4.png", "Hình 4.6. Sơ đồ trình tự tương tác giữa các thành phần trong một lượt xác thực.", width_cm=15.4)

    add_heading_2(doc, "4.3.2. Quy trình vận hành tổng thể của hệ thống")
    add_body(
        doc,
        "Khi toàn bộ phần cứng và phần mềm được cấp nguồn và khởi động theo lưu đồ ở Mục 3.7.1, hệ thống vận hành khép kín theo ba luồng song song: "
        "(1) luồng thu nhận ảnh trên ESP32-S3 CAM cập nhật khung hình OV3660 mỗi 1.000 ms và gửi nhịp tim mỗi 2.000 ms; (2) luồng recognition_worker() trên Flask "
        "kéo ảnh mỗi 0,2 giây, chạy YuNet + SFace + SVM RBF và bỏ phiếu 3 khung hình để hiển thị nhãn Người quen/Người lạ lên Web cũng như ghi log/nguoi_la/; "
        "và (3) luồng xác thực mật mã và điều khiển khóa qua giao diện Web cho phép người dùng đã đăng nhập gửi PIN tới /api/access/verify để mở chốt Servo 90° trong 5 giây "
        "trước khi tự động khóa lại (chi tiết từng nhánh xử lý xem lại các lưu đồ Hình 3.5–3.7 ở Chương 3)."
    )

    # =========================================================
    # 4.4
    # =========================================================
    add_heading_1(doc, "4.4. Tổng kết chương")
    add_body(
        doc,
        "Chương 4 đã trình bày đầy đủ thiết kế phần cứng, phần mềm và phương án tích hợp thực tế của mô hình khóa cửa thông minh sử dụng ESP32-S3 CAM. "
        "Các thông số chân GPIO, cấu hình camera OV3660, công thức tính PWM Servo và điện trở LED, cấu trúc các mô-đun nhận diện khuôn mặt Python, "
        "bảng khai báo các endpoint Flask cùng sơ đồ lưu trữ Firestore và lưu trữ cục bộ đã được chuẩn hóa thống nhất với mã nguồn hiện có. "
        "Chương 5 tiếp theo sẽ trình bày quá trình thi công mô hình hoàn chỉnh, thiết lập kịch bản kiểm thử và đánh giá hiệu năng hệ thống bằng số liệu thực nghiệm."
    )

    # =========================================================
    # TÀI LIỆU THAM KHẢO CỦA CHƯƠNG 4
    # =========================================================
    add_heading_1(doc, "TÀI LIỆU THAM KHẢO CỦA CHƯƠNG 4")
    refs = [
        "[12]. Espressif Systems. (2024). ESP32-S3 Series Datasheet. Espressif Systems (Shanghai) Co., Ltd. (Nguồn tham khảo Chương 2).",
        "[13]. OmniVision Technologies. OV3660 3-Megapixel Color CMOS QSXGA (2048×1536) Image Sensor with OmniBSI Technology Datasheet. [cần xác minh: năm phát hành và mã phiên bản]. (Nguồn tham khảo Chương 2).",
        "[18]. OpenCV Team. OpenCV Documentation: Deep Neural Network Based Face Detection and Recognition (cv::FaceDetectorYN, cv::FaceRecognizerSF). OpenCV.org. (Nguồn tham khảo Chương 2).",
        "[19]. Pallets Projects. Flask Web Development Documentation. PalletsProjects.com. (Nguồn tham khảo Chương 2).",
        "[21]. Espressif Systems. Arduino-ESP32 Official Documentation (esp_camera, WiFi, HTTPClient, LEDC PWM). docs.espressif.com. [cần xác minh: phiên bản Arduino-ESP32 core cài đặt thực tế trong Arduino IDE].",
        "[22]. Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python (StandardScaler, SVC). Journal of Machine Learning Research, Vol. 12, pp. 2825–2830.",
        "[23]. Pallets Projects. Werkzeug Documentation: Password Hashing Utilities (generate_password_hash, check_password_hash). werkzeug.palletsprojects.com.",
        "[24]. Google Firebase. Firebase Authentication & Cloud Firestore Documentation. firebase.google.com/docs.",
    ]
    for r in refs:
        add_body(doc, r, indent=False)

    # =========================================================
    # PHỤ LỤC RÀ SOÁT CHƯƠNG 4 (THEO MỤC 9)
    # =========================================================
    doc.add_page_break()
    add_heading_1(doc, "PHỤ LỤC RÀ SOÁT CHƯƠNG 4 (THEO YÊU CẦU MỤC 9)")

    add_heading_2(doc, "A. Các chỗ khác biệt giữa bố cục dự kiến và bố cục cuối cùng")
    for item in [
        "Mục 4.1.2 đổi tên thành 'Bảng phân bổ chân GPIO và kết nối linh kiện': bổ sung bảng chân chính xác từ ESP32_S3_CAM_optimized.ino và đặt khung chờ cho schematic thật vì chưa có file schematic trong thư mục.",
        "Mục 4.1.3 điều chỉnh theo cơ cấu Servo (GPIO 14) + LED (GPIO 2) + pin Samsung thực tế, tách riêng phần KY-019 là khối mở rộng.",
        "Mục 4.2.1 bỏ phần đọc bàn phím 4×3 và điều khiển Relay vì firmware hiện tại chưa triển khai.",
        "Mục 4.2.3 thay thiết kế CSDL SQLite bằng cấu trúc Firebase Firestore + lưu trữ cục bộ (CSV/joblib/dataset) đúng theo app.py.",
        "Không chèn khối mã nguồn (tuân thủ yêu cầu mới của tác giả); thay bằng các bảng khai báo hàm/route API (Bảng 4.2, 4.3, 4.4).",
    ]:
        add_bullet(doc, "", item)

    add_heading_2(doc, "B. Các thông tin đánh dấu [cần bổ sung] / [cần xác minh] / [mâu thuẫn]")
    for item in [
        "[cần bổ sung]: Giá trị điện trở hạn dòng thực tế và màu LED lắp trên chân GPIO 2 (Mục 4.1.3).",
        "[cần bổ sung]: Mã cell pin Samsung cụ thể, dung lượng mAh, mã IC hạ áp/sạc và bảng danh mục linh kiện BOM đầy đủ (Mục 4.1.3).",
        "[cần bổ sung]: Các chân GPIO dự kiến gán cho bàn phím ma trận 4×3 và module Relay KY-019 khi tích hợp mở rộng (Bảng 4.1).",
        "[cần xác minh]: Phiên bản cụ thể của Arduino-ESP32 core và các thư viện Python đang cài đặt trên máy thử nghiệm (Tài liệu tham khảo [21]).",
        "[mâu thuẫn đã xử lý]: Chương 2 thiết kế dự kiến SQLite và bàn phím 4×3/Relay KY-019, nhưng mã nguồn app.py dùng Firebase Firestore và firmware dùng Servo GPIO 14 + Web PIN; đã ghi rõ trạng thái thực tế và phần mở rộng.",
    ]:
        add_bullet(doc, "", item)

    add_heading_2(doc, "C. Các tài liệu tác giả cần cung cấp / tự chèn thêm")
    for item in [
        "Hình 4.3 (Mục 4.1.2): Sơ đồ nguyên lý (schematic) mạch điện thực tế của nhóm.",
        "Hình 4.5 (Mục 4.2.3): Ảnh chụp màn hình các trang giao diện Web thực tế từ thư mục app desgin/.",
        "Thông số thật của khối pin Samsung, mạch ổn áp và giá trị điện trở LED.",
    ]:
        add_bullet(doc, "", item)

    add_heading_2(doc, "D. Bảng đối chiếu số Hình, Bảng, Công thức và vị trí được nhắc trong văn bản")
    add_table(
        doc,
        "Bảng 4.5. Đối chiếu Hình, Bảng, Công thức và vị trí được nhắc trong Chương 4",
        ["Số hiệu", "Tên / Nội dung", "Vị trí đặt", "Vị trí được nhắc trong văn bản"],
        [
            ["Hình 4.1", "Sơ đồ khối phần cứng và hướng tín hiệu", "Mục 4.1.1", "Đoạn 1, Mục 4.1.1"],
            ["Hình 4.2", "Sơ đồ phân bổ chân kết nối trên ESP32-S3 CAM", "Mục 4.1.2", "Đoạn 1, Mục 4.1.2"],
            ["Hình 4.3", "[Ảnh cần chèn] Sơ đồ nguyên lý mạch điện thực tế", "Mục 4.1.2", "Mục 4.1.2"],
            ["Hình 4.4", "Cấu trúc lưu trữ dữ liệu Firestore và máy chủ cục bộ", "Mục 4.2.3", "Đoạn 2, Mục 4.2.3"],
            ["Hình 4.5", "[Ảnh cần chèn] Giao diện Web thực tế", "Mục 4.2.3", "Mục 4.2.3"],
            ["Hình 4.6", "Sơ đồ trình tự tương tác giữa các thành phần", "Mục 4.3.1", "Đoạn 1, Mục 4.3.1"],
            ["Bảng 4.1", "Bảng phân bổ chân GPIO của ESP32-S3 CAM", "Mục 4.1.2", "Đoạn 1, Mục 4.1.2"],
            ["Bảng 4.2", "Khai báo các thành phần chính trong firmware ESP32-S3 CAM", "Mục 4.2.1", "Đoạn 1, Mục 4.2.1"],
            ["Bảng 4.3", "Khai báo các mô-đun và hàm nhận diện khuôn mặt", "Mục 4.2.2", "Đoạn 1, Mục 4.2.2"],
            ["Bảng 4.4", "Khai báo các route API và trang Web trong Flask", "Mục 4.2.3", "Đoạn 1, Mục 4.2.3"],
            ["Công thức (4.1)", "Tính giá trị duty PWM điều khiển góc Servo", "Mục 4.1.3", "Đoạn 2, Mục 4.1.3"],
        ],
        col_widths_cm=[3.2, 6.0, 3.0, 3.8],
    )

    add_heading_2(doc, "E. Bảng đánh giá độ dài từng mục và lý do")
    add_table(
        doc,
        "Bảng 4.6. Độ dài từng mục và lý do phân bổ",
        ["Mục", "Mức độ dài", "Lý do phân bổ"],
        [
            ["4.1.1 – 4.1.3", "Dài", "Trọng tâm phần cứng: sơ đồ khối, bảng chân GPIO đầy đủ của OV3660/Servo/LED và tính toán PWM/hạn dòng."],
            ["4.2.1 – 4.2.3", "Dài", "Trọng tâm triển khai phần mềm: 3 bảng khai báo chi tiết firmware, module AI và toàn bộ API Flask + cấu trúc Firestore."],
            ["4.3.1 – 4.3.2", "Trung bình", "Làm rõ giao tiếp mạng LAN và sơ đồ trình tự; tham chiếu lại lưu đồ Chương 3 để tránh trùng lặp."],
            ["4.4", "Ngắn", "Tóm tắt chương và chuyển tiếp sang Chương 5 (Thi công và đánh giá thực nghiệm)."],
        ],
        col_widths_cm=[3.0, 3.2, 9.8],
    )

    doc.save(OUT_DOCX)
    print(f"Saved: {OUT_DOCX}")


if __name__ == "__main__":
    build_doc()
