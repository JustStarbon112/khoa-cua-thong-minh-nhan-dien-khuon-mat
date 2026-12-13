import os
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(BASE_DIR, "Hinh_Chuong_3")
OUT_DOCX = os.path.join(BASE_DIR, "Chuong_3_Phuong_phap_giai_quyet.docx")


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


def add_figure(doc, filename, caption, width_cm=14.8):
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
    """Khung giữ chỗ cho ảnh thực tế mà người dùng sẽ tự chèn vào."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)
    cell = tbl.rows[0].cells[0]
    cell.width = Cm(15.0)
    set_cell_shading(cell, "FFF8E7")
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(14)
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
    add_chapter_title(doc, "CHƯƠNG 3: PHƯƠNG PHÁP GIẢI QUYẾT")

    add_body(
        doc,
        "Chương này trình bày phương pháp giải quyết bài toán khóa cửa thông minh sử dụng ESP32-S3 CAM kết hợp nhận diện khuôn mặt "
        "và mật mã dựa trên các thành phần đã lựa chọn ở Chương 2. Nội dung mô tả đúng kiến trúc và cơ chế vận hành hiện có của hệ thống "
        "(gồm firmware ESP32-S3 CAM, máy chủ Flask, pipeline nhận diện YuNet + SFace + SVM/KNN, giao diện Web và dịch vụ Firebase), "
        "đồng thời phân tách rõ phần đã triển khai với các hạng mục đề xuất mở rộng."
    )

    # =========================================================
    # 3.1
    # =========================================================
    add_heading_1(doc, "3.1. Phân tích yêu cầu hệ thống")

    add_heading_2(doc, "3.1.1. Yêu cầu chức năng")
    add_body(
        doc,
        "Xuất phát từ mục tiêu kiểm soát ra vào bằng khuôn mặt và mật mã, các yêu cầu chức năng cốt lõi của hệ thống được xác định như sau:"
    )
    add_bullet(doc, "YC-01 (Thu nhận và truyền ảnh trực tiếp): ", "Nút ESP32-S3 CAM thu nhận khung hình từ cảm biến OV3660, lưu đệm an toàn và cung cấp ảnh JPEG qua HTTP cho máy chủ Flask.")
    add_bullet(doc, "YC-02 (Nhận diện khuôn mặt): ", "Máy chủ tự động phát hiện khuôn mặt, trích xuất đặc trưng và phân loại người đã đăng ký (Known) hoặc người lạ (Unknown) thông qua cơ chế bỏ phiếu đa khung hình.")
    add_bullet(doc, "YC-03 (Xác thực mật mã PIN): ", "Hệ thống cho phép người dùng đã đăng nhập nhập mật mã PIN để mở khóa, đồng thời kiểm tra giới hạn số lần nhập sai và cảnh báo khi vượt ngưỡng.")
    add_bullet(doc, "YC-04 (Điều khiển đóng/mở khóa và tự động khóa): ", "ESP32-S3 CAM điều khiển cơ cấu chốt cửa (Servo) xoay mở khóa theo lệnh từ máy chủ và tự động khóa lại sau khoảng thời gian cấu hình.")
    add_bullet(doc, "YC-05 (Quản trị và giám sát qua Web): ", "Người quản trị có thể xem luồng hình ảnh trực tiếp, quản lý hồ sơ khuôn mặt, đổi mã PIN, theo dõi trạng thái thiết bị và tra cứu hoặc xuất nhật ký truy cập.")

    add_heading_2(doc, "3.1.2. Yêu cầu phi chức năng")
    add_body(
        doc,
        "Hệ thống hướng tới bốn tiêu chí đánh giá chất lượng: (1) độ chính xác nhận diện khuôn mặt với mục tiêu tỷ lệ chấp nhận sai (FAR) thấp trong quá trình chọn ngưỡng huấn luyện "
        "(mục tiêu cấu hình khi chọn ngưỡng trên tập validation là FAR không vượt quá 1%); (2) xác thực mật mã chính xác và phản hồi rõ số lần thử còn lại; "
        "(3) thời gian phản hồi đủ nhanh cho trải nghiệm mở cửa thực tế (máy chủ lấy ảnh mỗi 0,2 giây, ESP32 cập nhật ảnh mỗi 1.000 ms và tự khóa sau 5.000 ms); "
        "và (4) độ ổn định vận hành liên tục, có khả năng tự phục hồi khi kết nối Wi-Fi hoặc camera gặp sự cố."
    )

    add_heading_2(doc, "3.1.3. Yêu cầu về bảo mật và an toàn")
    add_body(
        doc,
        "Để bảo vệ quyền truy cập và dữ liệu người dùng, hệ thống áp dụng các nguyên tắc: (1) xác thực tài khoản quản trị qua Firebase Authentication trước khi truy cập "
        "các API điều khiển cửa, đổi PIN hoặc xem nhật ký; (2) xác thực giao tiếp thiết bị bằng khóa API (khi gọi lệnh đóng/mở cửa trực tiếp trên ESP32) và mã token thiết bị; "
        "(3) không lưu mật mã PIN dưới dạng văn bản thuần mà lưu mã băm một chiều; (4) giới hạn tối đa 3 lần nhập sai PIN liên tiếp trước khi khóa tạm thời 30 giây và chụp ảnh cảnh báo; "
        "và (5) đặt trạng thái khóa mặc định (đóng chốt) ngay khi cấp nguồn hoặc khởi động lại."
    )

    # =========================================================
    # 3.2
    # =========================================================
    add_heading_1(doc, "3.2. Đề xuất kiến trúc tổng thể")

    add_heading_2(doc, "3.2.1. Sơ đồ kiến trúc hệ thống")
    add_body(
        doc,
        "Như đã phân tích ở Mục 2.2.2 và Mục 2.4.3, vi điều khiển ESP32-S3 có giới hạn về bộ nhớ và năng lực tính toán cho các mạng nơ-ron trích xuất đặc trưng sâu. "
        "Vì vậy, hệ thống được tổ chức theo kiến trúc xử lý ngoài thiết bị (off-board): ESP32-S3 CAM đảm nhiệm thu ảnh và chấp hành tại cửa, còn toàn bộ tác vụ nhận diện khuôn mặt, "
        "xác thực mật mã và phục vụ Web Dashboard đặt trên máy chủ Flask kết nối với dịch vụ đám mây Firebase. Sơ đồ kiến trúc tổng thể thực tế được minh họa ở Hình 3.1."
    )

    add_figure(doc, "Hinh_3_1.png", "Hình 3.1. Sơ đồ kiến trúc tổng thể và luồng dữ liệu thực tế của hệ thống.", width_cm=15.2)

    add_image_placeholder(
        doc,
        "Hình 3.2",
        "Ảnh chụp mô hình phần cứng thực tế (ESP32-S3 CAM, camera OV3660, Servo, LED trạng thái và nguồn pin Samsung)."
    )

    add_heading_2(doc, "3.2.2. Phân chia chức năng giữa ESP32-S3 CAM và máy chủ")
    add_body(
        doc,
        "Sự phân công nhiệm vụ giữa hai thành phần chính giúp tránh quá tải cho vi điều khiển đồng thời giữ độ trễ giao tiếp ở mức thấp. "
        "Bảng 3.1 tổng hợp chi tiết vai trò của ESP32-S3 CAM và máy chủ Flask theo đúng cấu trúc đã triển khai."
    )

    add_table(
        doc,
        "Bảng 3.1. Phân chia nhiệm vụ giữa ESP32-S3 CAM và máy chủ Flask",
        ["Khối chức năng", "ESP32-S3 CAM (Biên / Tại cửa)", "Máy chủ Flask (Trung tâm)"],
        [
            ["Thu nhận hình ảnh", "Cấu hình OV3660, chụp ảnh JPEG định kỳ mỗi 1.000 ms, lưu vào bộ đệm có khóa mutex.", "Kéo ảnh JPEG định kỳ mỗi 0,2 s qua HTTP GET /capture và giải mã OpenCV."],
            ["Nhận diện khuôn mặt", "Không xử lý AI trên chip (nhường tài nguyên cho Wi-Fi và camera).", "Chạy YuNet + SFace + SVM RBF (hoặc KNN), bỏ phiếu 3 khung hình liên tiếp."],
            ["Xác thực mật mã (PIN)", "Chưa triển khai quét bàn phím 4×3 trong firmware hiện tại.", "Tiếp nhận PIN từ Web (/api/access/verify), đối chiếu mã băm trên Firestore."],
            ["Điều khiển chấp hành", "Nhận lệnh /door, điều khiển Servo (GPIO 14) và LED (GPIO 2), tự khóa sau 5.000 ms.", "Gửi lệnh mở/đóng cửa tới ESP32 theo kết quả xác thực PIN hoặc nút điều khiển Web."],
            ["Giám sát & Lưu trữ", "Gửi nhịp tim (heartbeat) RSSI, uptime lên máy chủ mỗi 2.000 ms.", "Lưu log CSV, ảnh người lạ/cảnh báo cục bộ; đồng bộ người dùng và log lên Firestore."],
        ],
        col_widths_cm=[3.4, 6.2, 6.4],
    )

    add_heading_2(doc, "3.2.3. Phương thức giao tiếp và các điểm cuối HTTP thực tế")
    add_body(
        doc,
        "Giao tiếp giữa ESP32-S3 CAM (địa chỉ IP tĩnh 192.168.137.50 trong mạng nội bộ) và máy chủ Flask (cổng 5000) sử dụng hoàn toàn giao thức HTTP/1.1 "
        "theo hai chiều kết hợp: chiều Pull (máy chủ chủ động gọi các endpoint trên cổng 80 của ESP32 để lấy ảnh hoặc ra lệnh mở cửa) và chiều Push "
        "(tác vụ nền trên ESP32 gửi bản tin JSON trạng thái lên máy chủ mỗi 2.000 ms kèm tiêu đề X-Token). Bảng 3.2 liệt kê đầy đủ các endpoint thực tế đang hoạt động."
    )

    add_table(
        doc,
        "Bảng 3.2. Các điểm cuối HTTP thực tế giữa ESP32-S3 CAM, máy chủ Flask và Web",
        ["Phía phục vụ", "Endpoint & Phương thức", "Cơ chế bảo vệ", "Chức năng thực tế"],
        [
            ["ESP32 (:80)", "GET /capture", "Mạng nội bộ", "Trả về khung hình JPEG mới nhất kèm header X-Frame-Seq; trả HTTP 503 nếu camera đang tắt."],
            ["ESP32 (:80)", "GET /door?open=1|0", "Tham số key (API_KEY)", "Điều khiển Servo mở (90°) hoặc khóa (0°) và cập nhật LED trạng thái."],
            ["ESP32 (:80)", "GET /cam?on=1|0, /led, /status", "Tham số key (API_KEY)", "Bật/tắt camera, điều khiển LED thủ công và đọc trạng thái heap/PSRAM."],
            ["Flask (:5000)", "POST /api/device/status", "Header X-Token", "Nhận RSSI, uptime, trạng thái camera từ ESP32 và trả về lệnh bật/tắt camera."],
            ["Flask (:5000)", "POST /api/access/verify", "Firebase Auth Token", "Kiểm tra mật mã PIN, khóa tạm 30 s và chụp ảnh nếu sai 3 lần, mở cửa nếu đúng."],
            ["Flask (:5000)", "POST /api/door, /api/access/change-pin", "Firebase Auth Token", "Điều khiển đóng/mở cửa từ xa trên Web và đổi mật mã PIN mở cửa."],
            ["Flask (:5000)", "GET /cam_frame, /api/state, /api/logs", "Firebase Auth Token", "Cung cấp khung hình đã vẽ nhãn nhận diện, trạng thái hệ thống và nhật ký truy cập."],
        ],
        col_widths_cm=[2.6, 4.4, 3.3, 5.7],
    )

    add_heading_2(doc, "3.2.4. Phương án lưu trữ dữ liệu và mô hình")
    add_body(
        doc,
        "Khác với phương án sử dụng SQLite cục bộ được nêu ở mức tổng quan lý thuyết tại Chương 2, phiên bản phần mềm hiện tại sử dụng kết hợp "
        "lưu trữ đám mây Firebase Firestore và hệ thống tệp cục bộ trên máy chủ nhằm đồng bộ trạng thái và đăng nhập đa thiết bị:"
    )
    add_bullet(doc, "Lưu trữ trên Firebase Firestore: ", "Lưu hồ sơ người quản trị (collection users gồm uid, email, display_name, thời điểm đăng nhập), cấu hình mã băm mật mã PIN mở cửa, hàng đợi lệnh điều khiển từ xa (commands) và nhật ký truy cập tổng hợp (access_logs).")
    add_bullet(doc, "Lưu trữ cục bộ trên máy chủ: ", "Lưu bộ dữ liệu ảnh khuôn mặt theo từng danh tính (thư mục dataset/KNOWN và dataset/UNKNOWN), gói mô hình đã huấn luyện (models/mat_svm.joblib và models/mat_knn_sface.npz), nhật ký nhận diện dạng bảng (log/nhat_ky.csv), ảnh chụp người lạ (log/nguoi_la/) và ảnh cảnh báo sai PIN (log/canh_bao/).")
    add_body(
        doc,
        "Ghi chú chuyển tiếp: Trong trường hợp triển khai hoàn toàn ngoại tuyến (offline) không phụ thuộc Internet, dữ liệu trên Firestore có thể chuyển đổi sang cơ sở dữ liệu SQLite cục bộ như thiết kế dự kiến ở Chương 2."
    )

    # =========================================================
    # 3.3
    # =========================================================
    add_heading_1(doc, "3.3. Phương pháp xác thực và huấn luyện mô hình khuôn mặt")

    add_heading_2(doc, "3.3.1. Thu nhận hình ảnh từ ESP32-S3 CAM và tiền xử lý")
    add_body(
        doc,
        "Trên ESP32-S3 CAM, tác vụ cameraTask (chạy trên Core 1 của CPU) thu khung hình từ cảm biến OV3660 ở độ phân giải VGA (640×480), định dạng nén JPEG với chất lượng "
        "cấu hình mức 20 (JPEG_QUALITY = 20) và giới hạn dung lượng mỗi khung hình dưới 300 KB. Ảnh được sao chép vào vùng đệm chia sẻ được bảo vệ bởi khóa mutex để tránh xung đột đọc/ghi "
        "khi máy chủ gửi yêu cầu HTTP GET /capture. Ở phía máy chủ, luồng nền recognition_worker() gửi yêu cầu lấy ảnh mỗi 0,2 giây (timeout 2 giây) và giải mã luồng byte JPEG "
        "thành ảnh màu BGR bằng hàm cv2.imdecode() của OpenCV."
    )

    add_heading_2(doc, "3.3.2. Phát hiện và căn chỉnh khuôn mặt bằng YuNet")
    add_body(
        doc,
        "Sau khi giải mã ảnh BGR, hệ thống gọi bộ phát hiện YuNet (tệp trọng số face_detection_yunet_2023mar.onnx, ngưỡng tin cậy 0,7 khi phát hiện toàn khung và 0,6 khi trích đặc trưng, "
        "ngưỡng triệt tiêu phi cực đại NMS là 0,3) để tìm tất cả khuôn mặt xuất hiện trong khung hình. Nếu có nhiều khuôn mặt, hàm mat_lon_nhat() chỉ chọn khuôn mặt có diện tích khung bao "
        "(chiều rộng × chiều cao) lớn nhất để ưu tiên người đứng gần camera nhất. Để đảm bảo chất lượng đặc trưng, hệ thống kiểm tra điều kiện chiều rộng khung mặt tối thiểu 65 pixel "
        "(MIN_FACE_WIDTH = 65); nếu nhỏ hơn ngưỡng này, người dùng được xem là đứng quá xa và không đưa vào phân loại."
    )
    add_body(
        doc,
        "Trước khi đưa vào mạng trích xuất đặc trưng, ảnh khuôn mặt cắt ra (từ hàm cat_mat()) được hàm trich_vector() kiểm tra kích thước: nếu cạnh nhỏ nhất dưới 300 pixel, "
        "hệ thống tự động thêm viền đệm 60 pixel (BORDER_REPLICATE) xung quanh để YuNet định vị lại chính xác 5 điểm mốc (hai mắt, mũi, hai khóe miệng), sau đó gọi hàm alignCrop() "
        "của SFace để xoay và căn chỉnh khuôn mặt về chuẩn đầu vào."
    )

    add_heading_2(doc, "3.3.3. Trích xuất đặc trưng SFace và phân loại SVM/KNN")
    add_body(
        doc,
        "Ảnh khuôn mặt sau căn chỉnh được đưa qua mô hình SFace (face_recognition_sface_2021dec.onnx) để trích xuất vector đặc trưng 128 chiều và chuẩn hóa độ dài L2 về vector đơn vị "
        "(theo cơ sở lý thuyết ở Mục 2.4.3). Nhằm nâng cao khả năng phân tách giữa người đã đăng ký và người lạ, hệ thống kết hợp vector SFace với bộ phân loại học máy được huấn luyện sẵn:"
    )
    add_bullet(doc, "Phương án chính (SVM RBF + Cosine, đang nạp trong Flask): ", "Pipeline gồm bộ chuẩn hóa StandardScaler và bộ phân loại Support Vector Machine nhân RBF (C = 2,0, gamma = 'scale', cân bằng trọng số lớp và bật ước lượng xác suất). Kết quả dự đoán chỉ được công nhận là người quen khi thỏa đồng thời ba điều kiện: lớp dự đoán khác UNKNOWN, xác suất SVM đạt ngưỡng svm_conf (mặc định 0,80) và độ tương đồng cosine với vector tâm (centroid) của người đó đạt ngưỡng cos_thr (mặc định 0,42).")
    add_bullet(doc, "Phương án dự phòng (KNN + Cosine Distance): ", "Hệ thống hỗ trợ chuyển đổi sang mô hình K-Nearest Neighbors lưu trong mat_knn_sface.npz (tính trung bình khoảng cách cosine tới K láng giềng gần nhất trong tập mẫu và so với ngưỡng threshold). Phương án này được dùng để đối chiếu thực nghiệm ở Chương 4.")

    add_heading_2(doc, "3.3.4. Quy trình chia tập dữ liệu, chọn ngưỡng và bỏ phiếu nhiều khung hình")
    add_body(
        doc,
        "Trong quá trình huấn luyện mô hình SVM, dữ liệu ảnh trong thư mục dataset/KNOWN và dataset/UNKNOWN được loại bỏ ảnh trùng lặp bằng mã băm MD5 và được chia thành ba tập "
        "Train / Validation / Test (tỷ lệ mục tiêu 70% / 15% / 15%) theo từng nhóm phiên chụp (các ảnh cách nhau hơn 1.800 giây hoặc chia khối liên tiếp nếu chỉ có một phiên). "
        "Cách chia theo phiên giúp tránh rò rỉ các ảnh chụp liên tiếp gần giống nhau giữa tập huấn luyện và tập kiểm tra. Trên tập validation, thuật toán quét lưới ngưỡng xác suất SVM "
        "(từ 0,5 đến 0,9) và ngưỡng cosine (từ 0,42 đến 0,68) để chọn cặp ngưỡng đạt mục tiêu FAR không vượt quá 1% nhưng có FRR thấp nhất."
    )
    add_body(
        doc,
        "Khi vận hành thời gian thực, nhằm tránh nhiễu nhất thời ở một khung hình đơn lẻ, hàm bo_phieu() sử dụng hàng đợi trượt gồm 3 khung hình gần nhất (SO_KHUNG_BO_PHIEU = 3). "
        "Hệ thống chỉ chốt kết luận cuối cùng là 'NGƯỜI QUEN' hoặc 'NGƯỜI LẠ' khi cả 3/3 khung hình liên tiếp cùng cho một kết quả thống nhất; nếu chưa đủ hoặc có sự bất đồng, "
        "trạng thái hiển thị là 'Đang xác định...'."
    )

    add_heading_2(doc, "3.3.5. Đưa ra kết quả xác thực và ghi nhận sự kiện")
    add_body(
        doc,
        "Ngay khi có kết luận ổn định từ bộ bỏ phiếu 3 khung hình, máy chủ vẽ khung bao và nhãn tên/điểm tin cậy lên ảnh hiển thị cho giao diện Web (/cam_frame), "
        "đồng thời ghi nhận kết quả vào tệp nhật ký cục bộ log/nhat_ky.csv (giãn cách tối thiểu 3 giây giữa hai lần ghi cùng loại) và lưu nhật ký sự kiện hệ thống. "
        "Riêng đối với trường hợp phát hiện 'NGƯỜI LẠ', hệ thống tự động lưu ảnh chụp toàn khung vào thư mục log/nguoi_la/ (giãn cách tối thiểu 5 giây giữa hai ảnh). "
        "Lưu ý quan trọng về hiện trạng triển khai: trong mã nguồn hiện tại, kết quả nhận diện khuôn mặt hợp lệ mới dừng ở mức hiển thị và ghi nhật ký giám sát, chưa tự động gửi lệnh mở chốt cửa."
    )

    add_image_placeholder(
        doc,
        "Hình 3.3",
        "Ảnh chụp kết quả nhận diện khuôn mặt trực tiếp trên giao diện Web (trường hợp Người quen và trường hợp Người lạ)."
    )

    # =========================================================
    # 3.4
    # =========================================================
    add_heading_1(doc, "3.4. Phương pháp xác thực mật mã (PIN)")

    add_heading_2(doc, "3.4.1. Tiếp nhận mã PIN")
    add_body(
        doc,
        "Trong phiên bản phần mềm hiện tại, mật mã PIN được tiếp nhận từ giao diện Web sau khi người dùng đã đăng nhập tài khoản qua Firebase Authentication và gửi yêu cầu "
        "POST tới endpoint /api/access/verify. Đối với phần cứng bàn phím ma trận 4×3 đã nêu trong thiết kế tổng thể, trình điều khiển quét phím trên firmware ESP32-S3 CAM "
        "chưa được tích hợp ở phiên bản mã nguồn hiện tại và được xếp vào hạng mục mở rộng khi hoàn thiện phần cứng tại cửa."
    )

    add_heading_2(doc, "3.4.2. Kiểm tra tính hợp lệ và giới hạn số lần nhập sai")
    add_body(
        doc,
        "Khi nhận được chuỗi mật mã (giới hạn độ dài từ 1 đến 128 ký tự; khi đổi mã PIN mới yêu cầu tối thiểu 4 ký tự), máy chủ kiểm tra trạng thái khóa tạm thời theo địa chỉ IP "
        "của máy khách (được đồng bộ an toàn luồng bằng khóa access_lock). Nếu IP đang trong thời gian bị khóa, máy chủ từ chối ngay với mã HTTP 429 kèm số giây còn lại. "
        "Nếu hợp lệ, máy chủ đọc chuỗi mã băm PIN hiện tại từ Firestore và đối chiếu bằng hàm check_password_hash(). Trường hợp khớp, bộ đếm lỗi của IP được xóa sạch, "
        "hệ thống ghi nhận sự kiện ACCESS_GRANTED lên Firestore và gửi lệnh mở cửa tới ESP32-S3 CAM."
    )

    add_heading_2(doc, "3.4.3. Xử lý trường hợp nhập sai vượt ngưỡng")
    add_body(
        doc,
        "Mỗi lần nhập sai mật mã, bộ đếm lỗi tăng thêm 1 và hệ thống trả về số lần thử còn lại (tối đa MAX_PASSWORD_ATTEMPTS = 3 lần) kèm ghi log INVALID_PASSWORD. "
        "Khi số lần nhập sai chạm ngưỡng 3 lần liên tiếp, hệ thống kích hoạt đồng thời ba biện pháp bảo vệ: (1) khóa chức năng nhập PIN đối với IP đó trong 30 giây "
        "(PASSWORD_LOCK_SECONDS = 30); (2) gọi hàm save_security_snapshot() để lấy khung hình mới nhất từ ESP32-S3 CAM lưu vào thư mục log/canh_bao/; và (3) ghi sự kiện cảnh báo "
        "THREE_FAILED_ATTEMPTS kèm đường dẫn ảnh vào Firestore."
    )

    add_heading_2(doc, "3.4.4. Quản lý và bảo vệ dữ liệu mật mã")
    add_body(
        doc,
        "Mật mã mở cửa được bảo vệ bằng hàm băm một chiều của thư viện Werkzeug (generate_password_hash) trước khi lưu lên Firestore, bảo đảm không thể đọc ngược ra mật mã gốc. "
        "Người quản trị có thể thay đổi mật mã qua endpoint /api/access/change-pin; hệ thống bắt buộc xác thực đúng mật mã cũ, kiểm tra mật mã mới có tối thiểu 4 ký tự, "
        "khác mật mã hiện tại và khớp với ô xác nhận trước khi cập nhật mã băm mới lên Firestore."
    )
    add_body(
        doc,
        "Phương án đề xuất liên kết hai yếu tố (chưa triển khai trong code hiện tại): Để thực thi chặt chẽ chính sách Face AND PIN như lưu đồ Chương 2, ở bước tiếp theo "
        "endpoint /api/access/verify cần kiểm tra thêm biến trạng thái state['recog'] của máy chủ, chỉ cho phép mở khóa bằng PIN khi kết quả nhận diện khuôn mặt gần nhất "
        "là 'quen' trong một khoảng thời gian hiệu lực nhất định (ví dụ 10–15 giây)."
    )

    # =========================================================
    # 3.5
    # =========================================================
    add_heading_1(doc, "3.5. Phương pháp điều khiển khóa cửa")

    add_heading_2(doc, "3.5.1. Điều khiển cơ cấu chấp hành Servo (GPIO 14) và LED (GPIO 2)")
    add_body(
        doc,
        "Trong firmware ESP32-S3 CAM (ESP32_S3_CAM_optimized.ino), cơ cấu chấp hành khóa cửa là động cơ Servo kết nối tại chân GPIO 14 và được điều khiển trực tiếp qua kênh PWM "
        "LEDC (kênh 4, tần số 50 Hz, độ phân giải 14-bit). Độ rộng xung điều khiển được ánh xạ tuyến tính từ 500 µs đến 2.400 µs tương ứng với góc quay từ 0° đến 180°, "
        "trong đó góc khóa mặc định là 0° (SERVO_LOCK_ANGLE) và góc mở khóa là 90° (SERVO_OPEN_ANGLE). Đèn LED trạng thái tại chân GPIO 2 được bật mức cao (HIGH) khi cửa mở "
        "và tắt (LOW) khi cửa khóa. Lưu ý: Module Relay 5VDC KY-019 được nêu trong thiết kế phần cứng tổng thể hiện chưa được khai báo chân điều khiển trong firmware hiện tại."
    )

    add_heading_2(doc, "3.5.2. Quy trình mở, tự động khóa và điều khiển từ xa")
    add_body(
        doc,
        "Khi xác thực PIN thành công hoặc người quản trị nhấn nút điều khiển trên Web (/api/door), máy chủ Flask gửi yêu cầu HTTP GET /door?open=1&key=... tới ESP32-S3 CAM. "
        "ESP32 kiểm tra khóa API_KEY trong chuỗi truy vấn; nếu hợp lệ sẽ quay Servo sang 90°, bật LED và ghi nhận mốc thời gian mở cửa. Sau 700 ms kể từ khi phát xung, "
        "hàm loop() tự động ngắt xung PWM trên GPIO 14 nhằm tránh hiện tượng rung trục và giảm dòng tiêu thụ tĩnh cho Servo. Khi đủ 5.000 ms (DOOR_OPEN_MS = 5000), "
        "firmware tự động gọi setDoor(false) để quay Servo về góc 0° (khóa cửa) và tắt LED, bảo đảm cửa không bị quên ở trạng thái mở."
    )

    add_heading_2(doc, "3.5.3. Cơ chế xử lý khi mất kết nối Wi-Fi và sự cố camera")
    add_body(
        doc,
        "Hệ thống tích hợp các cơ chế tự phục hồi cho hai lỗi phổ biến trong vận hành thực tế:"
    )
    add_bullet(doc, "Mất kết nối Wi-Fi trên ESP32-S3 CAM: ", "Hàm loop() kiểm tra trạng thái Wi-Fi mỗi 2.000 ms; nếu mất kết nối, thiết bị gọi WiFi.reconnect() để thử kết nối lại. Nếu thời gian mất Wi-Fi kéo dài quá 60.000 ms (WIFI_RESTART_AFTER_MS), ESP32 tự động khởi động lại (ESP.restart()) để khôi phục ngăn xếp mạng.")
    add_bullet(doc, "Lỗi camera OV3660 hoặc camera tắt: ", "Khi khởi động, ESP32 thử khởi tạo camera tối đa 3 lần; trong khi chạy, nếu số lần chụp lỗi liên tiếp đạt ngưỡng 5 lần (CAM_FAIL_REINIT = 5), thiết bị tự giải phóng và khởi tạo lại cảm biến. Nếu camera bị tắt từ xa qua lệnh Web, ESP32 trả mã HTTP 503 ở endpoint /capture và máy chủ Flask chuyển trạng thái hiển thị sang 'off' thay vì treo luồng nhận diện.")
    add_bullet(doc, "Mất kết nối giữa Flask và ESP32: ", "Nếu quá 8 giây (OFFLINE_AFTER = 8) không nhận được bản tin nhịp tim từ ESP32, máy chủ đánh dấu thiết bị ngoại tuyến (offline) trên giao diện giám sát.")

    # =========================================================
    # 3.6
    # =========================================================
    add_heading_1(doc, "3.6. Phương pháp quản lý và giám sát qua Web")

    add_heading_2(doc, "3.6.1. Xác thực tài khoản quản trị và quản lý hồ sơ khuôn mặt")
    add_body(
        doc,
        "Giao diện Web được xây dựng bằng HTML, CSS và JavaScript kết hợp với blueprint xác thực tại auth.py. Người dùng phải đăng nhập qua Firebase Authentication "
        "(hỗ trợ đăng nhập, đăng ký và đặt lại mật khẩu) để nhận token phiên làm việc. Sau khi đăng nhập, trang quản lý khuôn mặt (/faces) kết nối với nhóm API /api/faces "
        "cho phép tạo hồ sơ người dùng mới (tạo thư mục trong dataset/KNOWN/), đổi tên, xóa hồ sơ hoặc chụp mẫu ảnh khuôn mặt trực tiếp từ camera ESP32-S3 CAM."
    )

    add_heading_2(doc, "3.6.2. Quản lý lịch sử truy cập và xuất báo cáo CSV")
    add_body(
        doc,
        "Trang lịch sử (/history) truy vấn API /api/logs để hợp nhất và phân loại nhật ký thành hai nhóm: nhật ký hệ thống (trạng thái kết nối, nhận diện người quen/người lạ) "
        "và nhật ký khóa & PIN (sự kiện mở khóa, nhập sai PIN, đổi PIN từ Firestore). Ngoài ra, hệ thống cung cấp endpoint /api/logs/export cho phép xuất toàn bộ nhật ký "
        "thành tệp CSV phục vụ kiểm tra và lưu trữ ngoại tuyến."
    )

    add_heading_2(doc, "3.6.3. Giám sát luồng hình ảnh và trạng thái thiết bị theo thời gian thực")
    add_body(
        doc,
        "Trên bảng điều khiển chính, trình duyệt cập nhật định kỳ khung hình đã gắn nhãn nhận diện từ /cam_frame và đọc trạng thái tổng hợp từ /api/state "
        "(bao gồm trạng thái kết nối trực tuyến/ngoại tuyến, cường độ tín hiệu Wi-Fi RSSI, thời gian hoạt động uptime, trạng thái đóng/mở của cửa, kết quả nhận diện mới nhất "
        "và công tắc bật/tắt camera từ xa)."
    )

    add_image_placeholder(
        doc,
        "Hình 3.4",
        "Ảnh chụp giao diện Web Dashboard thực tế (giám sát camera trực tiếp, nhập PIN/điều khiển cửa và bảng nhật ký truy cập)."
    )

    # =========================================================
    # 3.7
    # =========================================================
    add_heading_1(doc, "3.7. Lưu đồ thuật toán tổng thể")

    add_heading_2(doc, "3.7.1. Lưu đồ khởi động ESP32-S3 CAM và máy chủ Flask")
    add_body(
        doc,
        "Hình 3.5 trình bày song song quy trình khởi tạo của hai thành phần khi cấp nguồn và khởi chạy hệ thống. ESP32-S3 CAM ưu tiên kiểm tra PSRAM, khởi tạo camera "
        "và đặt chốt cửa ở trạng thái khóa mặc định trước khi mở HTTP server; trong khi máy chủ Flask kết nối Firebase, nạp sẵn các trọng số ONNX/SVM vào bộ nhớ rồi mới chạy luồng nhận diện nền."
    )
    add_figure(doc, "Hinh_3_2.png", "Hình 3.5. Lưu đồ khởi động ESP32-S3 CAM và máy chủ Flask.", width_cm=15.0)

    add_heading_2(doc, "3.7.2. Lưu đồ luồng nhận diện khuôn mặt")
    add_body(
        doc,
        "Hình 3.6 mô tả chi tiết luồng xử lý bên trong hàm recognition_worker() của máy chủ Flask, từ khâu kéo ảnh JPEG, phát hiện và lọc kích thước khuôn mặt tối thiểu 65 pixel, "
        "trích xuất vector SFace 128 chiều, phân loại SVM kết hợp ngưỡng cosine cho đến bước bỏ phiếu 3 khung hình liên tiếp và ghi nhật ký/ảnh người lạ."
    )
    add_figure(doc, "Hinh_3_3.png", "Hình 3.6. Lưu đồ thuật toán nhận diện khuôn mặt và bỏ phiếu 3 khung hình.", width_cm=12.8)

    add_heading_2(doc, "3.7.3. Lưu đồ xác thực mật mã, cảnh báo và điều khiển đóng/mở khóa")
    add_body(
        doc,
        "Hình 3.7 tổng hợp quy trình xử lý tại endpoint /api/access/verify kết hợp với cơ chế điều khiển Servo trên ESP32-S3 CAM: kiểm tra khóa tạm thời 30 giây, "
        "đối chiếu mã băm PIN trên Firestore, chụp ảnh cảnh báo nếu sai đủ 3 lần và quy trình mở chốt 90° rồi tự động khóa lại sau 5.000 ms."
    )
    add_figure(doc, "Hinh_3_4.png", "Hình 3.7. Lưu đồ xác thực mật mã (PIN), cảnh báo sai 3 lần và điều khiển đóng/mở khóa.", width_cm=13.5)

    # =========================================================
    # 3.8
    # =========================================================
    add_heading_1(doc, "3.8. Tổng kết chương")
    add_body(
        doc,
        "Chương 3 đã mô tả đầy đủ phương pháp giải quyết bài toán khóa cửa thông minh dựa trên hiện trạng triển khai thực tế của hệ thống: "
        "nút phần cứng ESP32-S3 CAM thu nhận ảnh OV3660 và điều khiển Servo/LED tại cửa, máy chủ Flask xử lý nhận diện khuôn mặt ngoài thiết bị "
        "(YuNet + SFace + SVM RBF kết hợp bỏ phiếu 3 khung hình), xác thực mật mã PIN băm một chiều trên Firebase Firestore (giới hạn 3 lần sai, khóa 30 giây "
        "và chụp ảnh cảnh báo), cùng giao diện Web quản trị thời gian thực. Chương 4 tiếp theo sẽ trình bày quá trình lắp ráp, huấn luyện mô hình và đánh giá thực nghiệm hệ thống."
    )

    # =========================================================
    # PHỤ LỤC RÀ SOÁT CHƯƠNG 3
    # =========================================================
    doc.add_page_break()
    add_heading_1(doc, "PHỤ LỤC RÀ SOÁT CHƯƠNG 3")

    add_heading_2(doc, "A. Danh sách các nội dung [cần bổ sung] hoặc khác biệt giữa thiết kế ban đầu và code thực tế")
    for item in [
        "Cơ sở dữ liệu: Code app.py hiện sử dụng Firebase Firestore + CSV/joblib cục bộ, chưa triển khai SQLite như mô tả ở Chương 2 (đã ghi rõ trong Mục 3.2.4).",
        "Bàn phím ma trận 4×3 và Module Relay KY-019: Firmware ESP32_S3_CAM_optimized.ino hiện chưa tích hợp code quét bàn phím 4×3 và chân điều khiển Relay KY-019; PIN đang nhập qua giao diện Web và khóa dùng Servo tại GPIO 14 (đã ghi rõ ở Mục 3.4.1 và 3.5.1).",
        "Liên kết Face + PIN: Trong app.py hiện tại, recognition_worker() và /api/access/verify chạy độc lập; phương án ràng buộc Face trước khi cho mở khóa bằng PIN đã được tách rõ là phần đề xuất tại Mục 3.4.4.",
        "Thông số pin Samsung thực tế (dung lượng mAh, mạch sạc/ổn áp) chưa có trong mã nguồn để ghi thông số thời lượng pin.",
    ]:
        add_bullet(doc, "", item)

    add_heading_2(doc, "B. Danh sách các vị trí cần bạn tự chèn ảnh thực tế")
    for item in [
        "Hình 3.2 (Mục 3.2.1): Ảnh chụp mô hình phần cứng thực tế (ESP32-S3 CAM, OV3660, Servo, LED, pin Samsung).",
        "Hình 3.3 (Mục 3.3.5): Ảnh chụp kết quả nhận diện khuôn mặt trực tiếp trên giao diện Web (Người quen và Người lạ).",
        "Hình 3.4 (Mục 3.6.3): Ảnh chụp giao diện Web Dashboard thực tế (giám sát camera, nhập PIN/điều khiển cửa và nhật ký truy cập).",
    ]:
        add_bullet(doc, "", item)

    add_heading_2(doc, "C. Bảng đối chiếu Hình, Bảng và vị trí được nhắc trong văn bản")
    add_table(
        doc,
        "Bảng 3.3. Đối chiếu Hình, Bảng và vị trí được nhắc trong Chương 3",
        ["Số hiệu", "Tên / Nội dung", "Vị trí đặt", "Vị trí được nhắc trong văn bản"],
        [
            ["Hình 3.1", "Sơ đồ kiến trúc tổng thể và luồng dữ liệu thực tế", "Mục 3.2.1", "Đoạn 1, Mục 3.2.1"],
            ["Hình 3.2", "[Ảnh cần chèn] Mô hình phần cứng thực tế", "Mục 3.2.1", "Mục 3.2.1"],
            ["Hình 3.3", "[Ảnh cần chèn] Kết quả nhận diện trực tiếp trên Web", "Mục 3.3.5", "Mục 3.3.5"],
            ["Hình 3.4", "[Ảnh cần chèn] Giao diện Web Dashboard thực tế", "Mục 3.6.3", "Mục 3.6.3"],
            ["Hình 3.5", "Lưu đồ khởi động ESP32-S3 CAM và máy chủ Flask", "Mục 3.7.1", "Đoạn 1, Mục 3.7.1"],
            ["Hình 3.6", "Lưu đồ thuật toán nhận diện khuôn mặt và bỏ phiếu 3 khung hình", "Mục 3.7.2", "Đoạn 1, Mục 3.7.2"],
            ["Hình 3.7", "Lưu đồ xác thực mật mã (PIN), cảnh báo và điều khiển khóa", "Mục 3.7.3", "Đoạn 1, Mục 3.7.3"],
            ["Bảng 3.1", "Phân chia nhiệm vụ giữa ESP32-S3 CAM và máy chủ Flask", "Mục 3.2.2", "Đoạn 1, Mục 3.2.2"],
            ["Bảng 3.2", "Các điểm cuối HTTP thực tế giữa ESP32, Flask và Web", "Mục 3.2.3", "Đoạn 1, Mục 3.2.3"],
        ],
        col_widths_cm=[2.8, 6.4, 3.0, 3.8],
    )

    add_heading_2(doc, "D. Bảng đánh giá độ dài từng mục và lý do")
    add_table(
        doc,
        "Bảng 3.4. Độ dài từng mục và lý do phân bổ",
        ["Mục", "Mức độ dài", "Lý do phân bổ"],
        [
            ["3.1.1 – 3.1.3", "Trung bình", "Hệ thống hóa YC-01..YC-05, tiêu chí phi chức năng và yêu cầu an toàn từ mã nguồn."],
            ["3.2.1 – 3.2.4", "Dài", "Trọng tâm kiến trúc off-board, bảng phân chia nhiệm vụ, bảng endpoint thực tế và phương án lưu trữ Firestore + cục bộ."],
            ["3.3.1 – 3.3.5", "Dài", "Cốt lõi AI của đề tài: tham số OV3660, YuNet, SFace, SVM RBF/KNN, chia phiên 70/15/15, FAR <= 1% và bỏ phiếu 3 khung hình."],
            ["3.4.1 – 3.4.4", "Trung bình", "Mô tả đúng luồng PIN qua Web (/api/access/verify), khóa 30 s sau 3 lần sai, băm PIN và đề xuất liên kết Face + PIN."],
            ["3.5.1 – 3.5.3", "Trung bình", "Mô tả chi tiết điều khiển Servo GPIO 14 (PWM 50 Hz, tự khóa 5 s) và cơ chế tự phục hồi mất Wi-Fi/lỗi camera."],
            ["3.6.1 – 3.6.3", "Ngắn – Trung bình", "Mô tả các trang và API quản lý hồ sơ khuôn mặt, nhật ký/CSV và giám sát live."],
            ["3.7.1 – 3.7.3", "Trung bình – Dài", "Gắn 3 lưu đồ thuật toán (Hình 3.5–3.7) khớp đúng logic thực thi của hệ thống."],
            ["3.8", "Ngắn", "Đoạn tổng kết phương pháp và chuyển tiếp sang Chương 4."],
        ],
        col_widths_cm=[3.0, 3.2, 9.8],
    )

    doc.save(OUT_DOCX)
    print(f"Saved: {OUT_DOCX}")


if __name__ == "__main__":
    build_doc()
