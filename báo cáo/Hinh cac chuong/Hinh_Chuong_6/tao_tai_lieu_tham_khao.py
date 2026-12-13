import os
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DOCX = os.path.join(BASE_DIR, "Tai_lieu_tham_khao.docx")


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


def build_doc():
    doc = Document()
    configure_document(doc)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(6)
    p_title.paragraph_format.space_after = Pt(12)
    p_title.paragraph_format.line_spacing = 1.5
    r_title = p_title.add_run("TÀI LIỆU THAM KHẢO")
    r_title.bold = True
    r_title.font.name = "Times New Roman"
    r_title.font.size = Pt(14)

    refs = [
        "[1]. Devram et al. (2025). Literature Review on Smart Door Lock Using Keypad and GSM.",
        "[2]. Ziad, A., Darnila, E., & Kurniawati. (2024). Development and Implementation of an ESP32 Microcontroller and Monitoring System for Smart Door Lock Using RFID Sensor for E-KTP ID and Fingerprint Based on the Internet of Things. Conference proceedings, Universitas Malikussaleh. DOI: 10.29103/micoms.v4.2024.",
        "[3]. Motwani et al. (2021). Multifactor door locking systems: a review. Materials Today: Proceedings.",
        "[4]. Wong, S. H., & Sanudin, R. (2024). IoT-Based Smart Home Door Lock Security System Using ESP32. Evolution in Electrical and Electronic Engineering (EEEE), Vol. 5, No. 1, pp. 195–203. DOI: 10.30880/eeee.2024.05.01.025.",
        "[5]. Suasneda, G. et al. (2024). Perancangan Dan Implementasi Sistem Smart Door Lock Berbasis IoT Menggunakan ESP32-S3 Dan ESP32-CAM.",
        "[6]. Omar et al. (2026). Low-Cost IoT-Based Smart Door Lock with Real-Time Telegram Integration.",
        "[7]. Smart Door Lock System Using ESP32-CAM, Keypad and IR Sensor. (2026). IJCRT, file IJCRT2602745.",
        "[8]. Kaka, I. A. (2026). Onboard or Offboard? A Measured Comparison of Classical and Deep Face Recognition on a Low-Cost UAV Companion Computer.",
        "[9]. ETMIS Conference Team. (2025). Smart IoT Door Lock and Monitoring Security Management Framework. ITM Web of Conferences, Vol. 70, Art. 01018. DOI: 10.1051/itmconf/20257001018.",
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
        "[21]. Espressif Systems. Arduino-ESP32 Official Documentation (esp_camera, WiFi, HTTPClient, LEDC PWM). docs.espressif.com. [cần xác minh: phiên bản Arduino-ESP32 core cài đặt thực tế trong Arduino IDE].",
        "[22]. Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python (StandardScaler, SVC). Journal of Machine Learning Research, Vol. 12, pp. 2825–2830.",
        "[23]. Pallets Projects. Werkzeug Documentation: Password Hashing Utilities (generate_password_hash, check_password_hash). werkzeug.palletsprojects.com.",
        "[24]. Google Firebase. Firebase Authentication & Cloud Firestore Documentation. firebase.google.com/docs.",
        "[25]. ISO/IEC. (2021). ISO/IEC 19795-1:2021 Information technology — Biometric performance testing and reporting — Part 1: Principles and framework. International Organization for Standardization.",
        "[26]. Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. Journal of the American Statistical Association, Vol. 22, No. 158, pp. 209–212.",
    ]

    for ref in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.first_line_indent = Cm(-0.8)
        r = p.add_run(ref)
        r.font.name = "Times New Roman"
        r.font.size = Pt(13)

    doc.save(OUT_DOCX)
    print(f"Saved: {OUT_DOCX}")


if __name__ == "__main__":
    build_doc()
