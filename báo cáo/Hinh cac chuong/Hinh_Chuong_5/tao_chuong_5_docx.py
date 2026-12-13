import json
import os
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(BASE_DIR, "Hinh_Chuong_5")
OUT_DOCX = os.path.join(BASE_DIR, "Chuong_5_Thi_cong_va_danh_gia_ket_qua.docx")

with open(os.path.join(IMG_DIR, "so_lieu_tong_hop.json"), "r", encoding="utf-8") as f:
    STATS = json.load(f)
with open(os.path.join(IMG_DIR, "access_logs_summary.json"), "r", encoding="utf-8") as f:
    ALOG = json.load(f)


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

    add_chapter_title(doc, "CHƯƠNG 5: THI CÔNG VÀ ĐÁNH GIÁ KẾT QUẢ")

    add_body(
        doc,
        "Chương này trình bày quá trình thi công mô hình thực tế, triển khai phần mềm và kết quả kiểm thử hệ thống khóa cửa thông minh "
        "sử dụng ESP32-S3 CAM. Mọi số liệu trình bày được trích xuất trực tiếp từ các tệp nhật ký vận hành (log/nhat_ky.csv), "
        "dữ liệu nhật ký truy cập trên Firebase Firestore (access_logs) và hồ sơ đánh giá mô hình nhận diện của nhóm. Các hạng mục chưa có "
        "số liệu đo đạc trực tiếp được giữ nguyên trạng thái [chưa có số liệu] cùng hướng dẫn đo bổ sung ở cuối chương."
    )

    # =========================================================
    # 5.1
    # =========================================================
    add_heading_1(doc, "5.1. Thi công mô hình")

    add_heading_2(doc, "5.1.1. Lắp ráp và hoàn thiện phần cứng")
    add_body(
        doc,
        "Mô hình phần cứng tại cửa được lắp ráp từ bo mạch ESP32-S3 CAM gắn cảm biến camera OV3660, động cơ Servo nối tại chân GPIO 14, "
        "LED hiển thị trạng thái nối tại chân GPIO 2 và khối nguồn pin Samsung theo sơ đồ phân bổ chân ở Mục 4.1.2. Trong quá trình thi công "
        "phần cứng, các tệp cấu hình cho thấy hệ thống chưa tích hợp bàn phím ma trận 4×3 và module Relay KY-019 vào firmware hiện tại; "
        "thao tác đóng/mở chốt cửa được thực hiện trực tiếp bằng động cơ Servo."
    )
    add_image_placeholder(
        doc,
        "Hình 5.1",
        "Ảnh chụp mô hình phần cứng thực tế sau khi lắp ráp hoàn chỉnh (ESP32-S3 CAM, OV3660, Servo, LED trạng thái và nguồn pin Samsung)."
    )

    add_heading_2(doc, "5.1.2. Triển khai chương trình và giao diện Web")
    add_body(
        doc,
        "Firmware ESP32_S3_CAM_optimized.ino được nạp lên bo mạch ESP32-S3 CAM, kết nối mạng Wi-Fi <SSID> với địa chỉ IP tĩnh <IP_ESP32>. "
        "Trên máy tính đóng vai trò máy chủ xử lý trung tâm (<IP_MAY_CHU>:5000), ứng dụng Flask (app.py) được khởi chạy cùng các tệp trọng số "
        "YuNet, SFace và gói mô hình SVM (models/mat_svm.joblib), đồng thời kết nối dịch vụ Firebase Authentication và Firestore để đồng bộ tài khoản, "
        "mã băm mật mã PIN và nhật ký truy cập."
    )
    add_image_placeholder(
        doc,
        "Hình 5.2",
        "Ảnh chụp giao diện Web đang vận hành thực tế (giám sát khung hình camera, bảng điều khiển đóng/mở khóa và lịch sử truy cập)."
    )

    # =========================================================
    # 5.2
    # =========================================================
    add_heading_1(doc, "5.2. Kiểm thử hệ thống")

    add_heading_2(doc, "5.2.1. Kiểm thử nhận diện khuôn mặt")
    add_body(
        doc,
        "Dữ liệu huấn luyện và đánh giá mô hình được thu thập trong thư mục dataset/ gồm 504 ảnh của 1 người dùng đã đăng ký (ký hiệu U01) "
        "và 231 ảnh thuộc 9 nhóm người chưa đăng ký (UNKNOWN/person1 đến person9), tổng cộng 735 ảnh thô. Theo log huấn luyện thực tế của hai nhánh "
        "SVM RBF (train_svm.py) và KNN Cosine (train_knn.py):"
    )
    add_bullet(
        doc,
        "Nhánh SVM RBF: ",
        "Sau khi lọc bỏ 254 ảnh trùng lặp bằng mã băm MD5 (còn 297 ảnh KNOWN, 184 ảnh UNKNOWN) và loại 15 ảnh không phát hiện/trích xuất được khuôn mặt, "
        "tổng số vector hợp lệ là 466 vector. Dữ liệu được chia theo nhóm phiên chụp: Train 406 vector (87,1%: 264 KNOWN, 142 UNKNOWN; 8 nhóm), "
        "Validation 31 vector (6,7%: 17 KNOWN, 14 UNKNOWN; 2 nhóm) và Test 29 vector (6,2%: 1 KNOWN, 28 UNKNOWN; 3 nhóm). Ngưỡng được chọn trên tập validation là "
        "xác suất SVM = 0,50 và độ tương đồng cosine = 0,42."
    )
    add_bullet(
        doc,
        "Nhánh KNN Cosine (K = 5): ",
        "Sử dụng toàn bộ 735 ảnh đầu vào (không lọc trùng MD5), chia thành Train 436 ảnh (trích xuất thành công 432: 349 KNOWN, 83 UNKNOWN; lỗi 4 ảnh), "
        "Validation 90 ảnh (thành công 89: 75 KNOWN, 14 UNKNOWN; lỗi 1 ảnh) và Test 209 ảnh (thành công 208: 74 KNOWN, 134 UNKNOWN; lỗi 1 ảnh). "
        "Với 349 vector trong gallery và mục tiêu Validation FAR <= 1,00%, ngưỡng khoảng cách cosine được chọn là 0,557359."
    )
    add_body(
        doc,
        "Bảng 5.1 tổng hợp đầy đủ các chỉ số Accuracy, Precision, Recall, F1-score, FAR và FRR từ hai log huấn luyện nói trên, "
        "và Hình 5.3 trực quan hóa ma trận nhầm lẫn trên tập Test."
    )

    add_table(
        doc,
        "Bảng 5.1. Kết quả đánh giá offline mô hình nhận diện khuôn mặt (nguồn: log train SVM/KNN, Hệ thống hoạt động.md & lần đo bổ sung)",
        ["Mô hình", "Tập dữ liệu / Lần đo", "Số mẫu (UNK / KNOWN)", "Accuracy", "Precision / Recall / F1", "FAR / FRR"],
        [
            ["SVM RBF", "Validation (lần 1)", "31 (14 / 17)", "64,52%", "1,0000 / 0,3529 / 0,5217", "0,00% / 64,71%"],
            ["SVM RBF", "Test (lần 1)", "29 (28 / 1)", "100% (KTC 95%: 88,3%–100%)", "1,0000 / 1,0000 / 1,0000", "0,00% / 0,00%"],
            ["SVM RBF", "Đo lại bổ sung (nhóm báo cáo)", "[chưa có chi tiết số mẫu]", "92,80%", "[chưa có số liệu]", "[chưa có số liệu]"],
            ["KNN (K=5)", "Validation (lần 1)", "89 (14 / 75)", "100,00%", "—", "0,00% / 0,00%"],
            ["KNN (K=5)", "Test (lần 1)", "208 (134 / 74)", "99,04% (KTC 95%: 96,6%–99,7%)", "0,9865 / 0,9865 / 0,9865", "0,75% / 1,35%"],
            ["KNN (K=5)", "Đo lại bổ sung (nhóm báo cáo)", "[chưa có chi tiết số mẫu]", "80,76%", "[chưa có số liệu]", "[chưa có số liệu]"],
        ],
        col_widths_cm=[2.2, 2.5, 2.5, 3.0, 3.4, 2.4],
    )

    add_body(
        doc,
        "Ghi chú đối với lần đo bổ sung: Khi nhóm thực hiện đo lại trên điều kiện đánh giá mới, mô hình SVM RBF đạt độ chính xác 92,80% "
        "(cao hơn mức 80,76% của mô hình KNN). Điều này phù hợp với nhận định về việc mô hình KNN ở lần chạy đầu có thể bị lạc quan do chia ngẫu nhiên "
        "theo ảnh, trong khi SVM RBF giữ được ranh giới phân tách ổn định hơn khi đánh giá lại. Tuy nhiên, cần bổ sung ma trận nhầm lẫn, số lượng mẫu "
        "KNOWN/UNKNOWN và giá trị FAR/FRR của lần đo 92,80% / 80,76% để đối chiếu đầy đủ."
    )

    add_figure(doc, "Hinh_5_3.png" if False else "Hinh_5_1.png",
               "Hình 5.3. Ma trận nhầm lẫn trên tập Test của mô hình SVM RBF và KNN Cosine.", width_cm=15.0)

    add_body(
        doc,
        "Bên cạnh đánh giá offline, hệ thống đã vận hành thực tế trên camera và ghi nhận tổng cộng 893 bản ghi trong tệp log/nhat_ky.csv "
        "từ ngày 21/11/2026 đến ngày 04/12/2026, gồm 464 lượt kết luận 'quen' (52,0%) và 429 lượt kết luận 'la' (48,0%) như minh họa ở Hình 5.4, "
        "cùng 304 ảnh chụp toàn khung lưu trong thư mục log/nguoi_la/. Tuy nhiên, tệp nhật ký này chưa lưu cột nhãn thực tế (ground truth) cho từng lượt "
        "nên chưa thể tính được tỷ lệ TP, FP, TN, FN ngoài hiện trường."
    )

    add_figure(doc, "Hinh_5_2.png",
               "Hình 5.4. Phân bố kết luận nhận diện ghi nhận trong log/nhat_ky.csv (n = 893).", width_cm=13.5)

    add_heading_2(doc, "5.2.2. Kiểm thử xác thực mật mã")
    add_body(
        doc,
        "Chức năng xác thực mật mã PIN qua giao diện Web (/api/access/verify) đã được kiểm thử thực tế và ghi nhận lại trong collection access_logs "
        "trên Firebase Firestore với tổng cộng 38 sự kiện (Hình 5.5). Kết quả cụ thể cho thấy hệ thống xử lý đúng cả ba kịch bản chính: "
        "11 lượt nhập đúng PIN và mở khóa thành công (ACCESS_GRANTED), 13 lượt nhập sai PIN dưới ngưỡng cho phép (INVALID_PASSWORD), "
        "và 6 lượt nhập sai PIN chạm ngưỡng 3 lần liên tiếp (THREE_FAILED_ATTEMPTS) kích hoạt khóa tạm thời 30 giây (trong đó ghi nhận 1 ảnh cảnh báo "
        "lưu thành công trong thư mục log/canh_bao/). Ngoài ra, nhật ký ghi nhận 2 lượt đổi mật mã PIN thành công (ACCESS_PIN_CHANGED)."
    )

    add_figure(doc, "Hinh_5_3.png",
               "Hình 5.5. Thống kê các sự kiện xác thực PIN và điều khiển cửa trên Firebase Firestore access_logs (n = 38).", width_cm=14.8)

    add_heading_2(doc, "5.2.3. Kiểm thử chức năng đóng/mở khóa và giám sát Web")
    add_body(
        doc,
        "Từ dữ liệu access_logs trên Firestore, chức năng điều khiển cửa thủ công qua Web (/api/door) ghi nhận 3 lượt mở khóa (DOOR_UNLOCKED) "
        "và 3 lượt khóa cửa (DOOR_LOCKED) thực hiện thành công. Bảng 5.2 đối chiếu trạng thái kiểm thử của hệ thống theo 5 yêu cầu chức năng (YC-01..YC-05) "
        "đã đặt ra ở Chương 3 và các tình huống xác thực ở Bảng 2.2."
    )

    add_table(
        doc,
        "Bảng 5.2. Kết quả đối chiếu kiểm thử chức năng theo yêu cầu hệ thống",
        ["Mã yêu cầu / Tình huống", "Nội dung kiểm thử", "Bằng chứng dữ liệu hiện có", "Trạng thái"],
        [
            ["YC-01 (Thu nhận & truyền ảnh)", "ESP32-S3 CAM chụp OV3660 gửi Flask qua /capture", "893 lượt ghi nhận từ camera trong log/nhat_ky.csv và 304 ảnh lưu tại log/nguoi_la/", "Đạt"],
            ["YC-02 (Nhận diện khuôn mặt)", "Phân loại Known/Unknown qua YuNet + SFace + SVM/KNN", "Có kết quả offline (Bảng 5.1) và 893 lượt log camera; chưa có nhãn thật đối chứng trực tiếp", "Đạt một phần"],
            ["YC-03 (Xác thực mật mã PIN)", "Nhập PIN đúng, sai (< 3 lần), sai 3 lần khóa 30 s & chụp ảnh", "30 lượt sự kiện PIN trên Firestore (11 đúng, 13 sai, 6 khóa 30 s) + 1 ảnh tại log/canh_bao/", "Đạt"],
            ["YC-04 (Đóng/mở khóa Servo)", "Mở khóa khi đúng PIN hoặc qua Web, tự khóa sau 5 s", "11 lượt ACCESS_GRANTED + 6 lượt DOOR_UNLOCKED/LOCKED trên Firestore", "Đạt (chưa đo trễ ms)"],
            ["YC-05 (Quản trị & giám sát Web)", "Đổi PIN, xem nhật ký, quản lý hồ sơ khuôn mặt", "2 lượt ACCESS_PIN_CHANGED trên Firestore; ảnh chụp giao diện thực tế [chưa có]", "Đạt (thiếu ảnh chụp)"],
            ["Tình huống kết hợp Face AND PIN (Bảng 2.2)", "Ràng buộc bắt buộc đúng khuôn mặt trước khi cho mở bằng PIN", "Trong app.py hiện tại nhận diện khuôn mặt và xác thực PIN chạy độc lập", "[chưa có số liệu] / Chưa liên kết"],
        ],
        col_widths_cm=[3.4, 4.4, 5.4, 2.8],
    )

    # =========================================================
    # 5.3
    # =========================================================
    add_heading_1(doc, "5.3. Đánh giá kết quả")

    add_heading_2(doc, "5.3.1. Đánh giá độ chính xác và thời gian phản hồi")
    add_body(
        doc,
        "Căn cứ phương pháp đánh giá hiệu năng sinh trắc học theo chuẩn ISO/IEC 19795-1 [25] và khoảng tin cậy Wilson 95% [26], Bảng 5.3 đối chiếu "
        "kết quả thực tế hiện có với bốn ngưỡng chấp nhận đã đặt ra ở Chương 1 (độ chính xác nhận diện >= 90%, xác thực mật mã đúng ở mọi lượt thử, "
        "thời gian phản hồi <= 3 giây, vận hành liên tục >= 24 giờ)."
    )

    add_table(
        doc,
        "Bảng 5.3. Đối chiếu kết quả hiện có với bốn ngưỡng chấp nhận ở Chương 1",
        ["Tiêu chí đánh giá", "Ngưỡng Chương 1", "Số liệu thực tế hiện có", "Đánh giá so với ngưỡng"],
        [
            ["Độ chính xác nhận diện khuôn mặt", ">= 90%", "Lần 1: SVM Val 64,52%, SVM Test 100% (1 KNOWN), KNN Test 99,04%. Đo lại bổ sung: SVM 92,80%, KNN 80,76%", "SVM ở lần đo lại đạt 92,80% (vượt ngưỡng >= 90%); cần bổ sung FAR/FRR và ma trận nhầm lẫn của lần đo này."],
            ["Khả năng xác thực mật mã (PIN)", "Đúng ở mọi lượt thử hợp lệ", "Firestore access_logs: 11/11 lượt đúng được mở; 13 lượt sai bị từ chối; 6 lượt sai 3 lần bị khóa 30 s", "Đạt yêu cầu chức năng trên 30 lượt thử PIN đã ghi nhận."],
            ["Thời gian phản hồi toàn trình", "<= 3 giây", "[chưa có số liệu] (chưa có log đo thời gian từ lúc chụp ảnh / nhấn mở đến khi Servo quay)", "[chưa có số liệu] – cần bổ sung phép đo thực tế."],
            ["Độ ổn định vận hành liên tục", ">= 24 giờ không treo", "[chưa có số liệu] (chưa có log ghi nhận chạy liên tục 24 giờ và số lần mất Wi-Fi/restart)", "[chưa có số liệu] – cần bổ sung phép đo thực tế."],
        ],
        col_widths_cm=[3.2, 2.8, 5.6, 4.4],
    )

    add_heading_2(doc, "5.3.2. Đánh giá độ ổn định và những hạn chế")
    add_body(
        doc,
        "Dựa trên phân tích dữ liệu thực tế trong Hệ thống hoạt động.md (Mục 12) và nhật ký vận hành, hệ thống hiện còn năm hạn chế chính cần khắc phục:"
    )
    add_bullet(
        doc,
        "1. Mất cân bằng tập dữ liệu và rò rỉ chia tập ở mô hình nhận diện: ",
        "Tập dataset hiện chỉ có 1 người dùng đăng ký (U01, 504 ảnh). Trên mô hình SVM RBF, FRR ở tập validation lên tới 64,71% (từ chối nhầm 11/17 mẫu U01) "
        "và tập test chỉ có 1 mẫu KNOWN. Trong khi đó, mô hình KNN đạt 99,04% trên tập test nhưng chia ảnh KNOWN ngẫu nhiên theo từng ảnh nên các ảnh cùng phiên chụp "
        "có thể xuất hiện ở cả tập huấn luyện và tập kiểm tra, đồng thời đường dẫn xuất file trong train_knn.py bị lệch sang thư mục cha."
    )
    add_bullet(
        doc,
        "2. Chưa có nhãn đối chứng ngoài hiện trường và thang đo không đồng nhất trong log cũ: ",
        "Tệp log/nhat_ky.csv ghi nhận 893 lượt nhưng không có nhãn thật để tính Accuracy thực tế trên camera; ngoài ra một số bản ghi giai đoạn đầu có điểm tin cậy "
        "vượt quá 1,0 (tối đa 1,733) do thay đổi phiên bản mô hình qua các ngày thử nghiệm."
    )
    add_bullet(
        doc,
        "3. Chưa liên kết chặt chẽ Face AND PIN và chưa có chống giả mạo: ",
        "Trong app.py hiện tại, bước nhận diện khuôn mặt chỉ hiển thị và ghi log, chưa khóa chéo điều kiện với bước nhập PIN; đồng thời mô hình YuNet + SFace "
        "chưa có cơ chế chống giả mạo (liveness/anti-spoofing) trước ảnh chụp hoặc video."
    )
    add_bullet(
        doc,
        "4. Chưa hoàn thiện phần cứng ngoại vi tại cửa: ",
        "Firmware hiện tại mới điều khiển Servo (GPIO 14) và LED (GPIO 2), chưa tích hợp bàn phím ma trận 4×3 để nhập PIN trực tiếp tại cửa."
    )
    add_bullet(
        doc,
        "5. Thiếu số liệu đo thời gian phản hồi và độ ổn định 24 giờ: ",
        "Cần thực hiện thêm hai phép đo định lượng này để hoàn tất đối chiếu với ngưỡng Chương 1."
    )

    # =========================================================
    # 5.4
    # =========================================================
    add_heading_1(doc, "5.4. Tổng kết chương")
    add_body(
        doc,
        "Chương 5 đã trình bày kết quả thi công và đánh giá hệ thống dựa trên dữ liệu thực tế thu được từ hồ sơ đánh giá mô hình, "
        "893 bản ghi nhật ký nhận diện và 38 sự kiện xác thực/điều khiển cửa trên Firebase Firestore. Hệ thống đã chứng minh khả năng "
        "vận hành các chức năng cốt lõi (thu ảnh ESP32-S3 CAM, nhận diện khuôn mặt ngoài thiết bị, xác thực PIN băm một chiều kèm khóa 30 giây "
        "và chụp ảnh cảnh báo khi sai 3 lần, điều khiển mở/đóng chốt Servo). Đồng thời, chương đã chỉ rõ các điểm còn thiếu số liệu (thời gian phản hồi, "
        "độ ổn định 24 giờ, nhãn đối chứng thực nghiệm trên camera) và các hạn chế kỹ thuật làm cơ sở cho kết luận và hướng phát triển ở Chương 6."
    )

    # =========================================================
    # TÀI LIỆU THAM KHẢO CỦA CHƯƠNG 5
    # =========================================================
    add_heading_1(doc, "TÀI LIỆU THAM KHẢO CỦA CHƯƠNG 5")
    refs = [
        "[25]. ISO/IEC. (2021). ISO/IEC 19795-1:2021 Information technology — Biometric performance testing and reporting — Part 1: Principles and framework. International Organization for Standardization.",
        "[26]. Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. Journal of the American Statistical Association, Vol. 22, No. 158, pp. 209–212.",
    ]
    for r in refs:
        add_body(doc, r, indent=False)

    # =========================================================
    # PHỤ LỤC RÀ SOÁT CHƯƠNG 5 (THEO MỤC 9)
    # =========================================================
    doc.add_page_break()
    add_heading_1(doc, "PHỤ LỤC RÀ SOÁT CHƯƠNG 5 (THEO YÊU CẦU MỤC 9)")

    add_heading_2(doc, "A. Khác biệt giữa bố cục dự kiến và bố cục cuối cùng")
    for item in [
        "Mục 5.2.1 tách rõ số liệu offline đã có (SVM RBF, KNN) với nhật ký vận hành camera (log/nhat_ky.csv) và nêu rõ phần thiếu nhãn thật đối chứng.",
        "Mục 5.2.2 và 5.2.3 khai thác trực tiếp 38 bản ghi thực tế từ Firebase Firestore access_logs (thay vì để trống toàn bộ như ước tính ban đầu trước khi truy vấn Firestore).",
        "Thêm Mục 5.4 (Tổng kết chương) để đồng bộ cấu trúc với Chương 2–4.",
    ]:
        add_bullet(doc, "", item)

    add_heading_2(doc, "B. Các ô [chưa có số liệu] và hướng dẫn thí nghiệm cần đo thêm")
    for item in [
        "Đo thời gian phản hồi (Mục 5.3.1): Ghi mốc t1 (lúc nhấn nút xác thực PIN / lúc chụp khung hình) và mốc t2 (lúc ESP32 nhận lệnh và quay Servo xong) trên tối thiểu 20 lượt, tính trung bình, min, max, độ lệch chuẩn.",
        "Đo độ ổn định 24 giờ (Mục 5.3.2): Cho ESP32-S3 CAM và Flask chạy liên tục 24 giờ, lưu log Serial của ESP32 (hàm loop() đã in uptime, rssi, cam_reinit, heap, psram mỗi 10 giây) để thống kê số lần mất Wi-Fi, số lần ESP.restart() và tỷ lệ khung hình lỗi.",
        "Kiểm thử camera có nhãn thật (Mục 5.2.1): Thu thập thêm tối thiểu 2–3 người KNOWN khác, tách phiên chụp độc lập cho tập Test; thử nghiệm thực tế qua camera (có ghi nhãn thật từng lượt ở các điều kiện sáng/góc/kính khác nhau) để lập ma trận nhầm lẫn hiện trường.",
    ]:
        add_bullet(doc, "", item)

    add_heading_2(doc, "C. Các thông tin [cần xác minh]")
    for item in [
        "Giải trình sự khác biệt phiên bản mô hình trong log/nhat_ky.csv (vì sao một số bản ghi cũ có điểm tin cậy > 1,0 trước khi chuyển sang SFace chuẩn hóa L2).",
        "Xác nhận đồng bộ đường dẫn xuất file trong train_knn.py trước khi so sánh chính thức KNN và SVM ở quy mô nhiều người.",
    ]:
        add_bullet(doc, "", item)

    add_heading_2(doc, "D. Các tài liệu tác giả cần cung cấp / xác nhận thêm")
    for item in [
        "Hình 5.1 (Mục 5.1.1): Ảnh chụp mô hình phần cứng thực tế.",
        "Hình 5.2 (Mục 5.1.2): Ảnh chụp giao diện Web đang hoạt động.",
        "Xác nhận quyền riêng tư nếu dự định chèn thêm ảnh chụp khuôn mặt người thật (hoặc ảnh cảnh báo trong log/nguoi_la/, log/canh_bao/) vào báo cáo.",
    ]:
        add_bullet(doc, "", item)

    add_heading_2(doc, "E. Bảng đối chiếu Hình, Bảng và vị trí được nhắc trong văn bản")
    add_table(
        doc,
        "Bảng 5.4. Đối chiếu Hình, Bảng và vị trí được nhắc trong Chương 5",
        ["Số hiệu", "Tên / Nội dung", "Vị trí đặt", "Vị trí được nhắc trong văn bản"],
        [
            ["Hình 5.1", "[Ảnh cần chèn] Mô hình phần cứng thực tế", "Mục 5.1.1", "Mục 5.1.1"],
            ["Hình 5.2", "[Ảnh cần chèn] Giao diện Web đang vận hành", "Mục 5.1.2", "Mục 5.1.2"],
            ["Hình 5.3", "Ma trận nhầm lẫn tập Test (SVM RBF & KNN Cosine)", "Mục 5.2.1", "Đoạn 1, Mục 5.2.1"],
            ["Hình 5.4", "Phân bố kết luận trong log/nhat_ky.csv (n = 893)", "Mục 5.2.1", "Đoạn 2, Mục 5.2.1"],
            ["Hình 5.5", "Thống kê sự kiện trên Firestore access_logs (n = 38)", "Mục 5.2.2", "Đoạn 1, Mục 5.2.2"],
            ["Bảng 5.1", "Kết quả đánh giá offline mô hình nhận diện", "Mục 5.2.1", "Đoạn 1, Mục 5.2.1"],
            ["Bảng 5.2", "Đối chiếu kiểm thử chức năng theo YC-01..YC-05", "Mục 5.2.3", "Đoạn 1, Mục 5.2.3"],
            ["Bảng 5.3", "Đối chiếu kết quả hiện có với 4 ngưỡng Chương 1", "Mục 5.3.1", "Đoạn 1, Mục 5.3.1"],
        ],
        col_widths_cm=[2.6, 6.2, 3.0, 4.2],
    )

    add_heading_2(doc, "F. Bảng truy nguyên nguồn gốc từng con số trong Chương 5")
    add_table(
        doc,
        "Bảng 5.5. Truy nguyên số liệu thực tế về tệp nguồn",
        ["Số liệu trong báo cáo", "Tệp / Nguồn gốc", "Chi tiết truy nguyên"],
        [
            ["504 ảnh KNOWN (U01), 231 ảnh UNKNOWN (9 nhóm)", "Thư mục dataset/KNOWN/, dataset/UNKNOWN/", "Đếm trực tiếp số tệp ảnh trong từng thư mục con (tho: 0 ảnh, vu: 504 ảnh)."],
            ["SVM Val (64,52%, FAR 0%, FRR 64,71%) & Test [[28,0],[0,1]]", "Hệ thống hoạt động.md (Mục 12.1)", "Dòng 84–87; KTC Wilson 95% tính bằng Hinh_Chuong_5/tinh_so_lieu_chuong_5.py."],
            ["KNN Val (14 UNK, 75 KNOWN) & Test [[133,1],[1,73]] (99,04%)", "Hệ thống hoạt động.md (Mục 12.1)", "Dòng 85, 89; KTC Wilson 95% tính bằng Hinh_Chuong_5/tinh_so_lieu_chuong_5.py."],
            ["893 bản ghi (464 quen, 429 la), 21/11–04/12/2026", "log/nhat_ky.csv", "Tính trực tiếp từ 893 dòng dữ liệu (bỏ dòng tiêu đề) bằng tinh_so_lieu_chuong_5.py."],
            ["304 ảnh người lạ; 1 ảnh cảnh báo sai PIN", "log/nguoi_la/, log/canh_bao/", "Đếm số tệp ảnh thực tế trong hai thư mục."],
            ["SVM 92,80%; KNN 80,76% (lần đo lại)", "Số liệu đo lại do nhóm cung cấp", "Ghi nhận bổ sung tại Bảng 5.1 & Bảng 5.3; cần lưu kèm log ma trận nhầm lẫn và số mẫu."],
            ["38 sự kiện (11 granted, 13 denied, 6 blocked, 6 door, 2 pin_changed)", "Firebase Firestore (collection access_logs)", "Truy xuất trực tiếp qua Admin SDK và lưu tóm tắt tại Hinh_Chuong_5/access_logs_summary.json."],
        ],
        col_widths_cm=[5.2, 4.4, 6.4],
    )

    add_heading_2(doc, "G. Bảng đánh giá độ dài từng mục và lý do")
    add_table(
        doc,
        "Bảng 5.6. Độ dài từng mục và lý do phân bổ",
        ["Mục", "Mức độ dài", "Lý do phân bổ"],
        [
            ["5.1.1 – 5.1.2", "Ngắn", "Chưa có ảnh chụp mô hình và giao diện Web thật trong thư mục; tránh mô tả suy diễn."],
            ["5.2.1 – 5.2.3", "Dài", "Có đầy đủ số liệu offline (Bảng 5.1), 893 dòng CSV và 38 sự kiện Firestore thật (Hình 5.3–5.5, Bảng 5.2)."],
            ["5.3.1 – 5.3.2", "Trung bình – Dài", "Đối chiếu trực tiếp 4 ngưỡng Chương 1 (Bảng 5.3) và phân tích 5 hạn chế thực tế dựa trên bằng chứng."],
            ["5.4", "Ngắn", "Tóm tắt kết quả đạt được và các hạng mục cần đo bổ sung."],
        ],
        col_widths_cm=[3.0, 3.2, 9.8],
    )

    doc.save(OUT_DOCX)
    print(f"Saved: {OUT_DOCX}")


if __name__ == "__main__":
    build_doc()
