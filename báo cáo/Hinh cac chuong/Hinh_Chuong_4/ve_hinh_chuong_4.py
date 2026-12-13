import os
import matplotlib.pyplot as plt
import matplotlib.patches as patches

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams["font.family"] = "Arial"
plt.rcParams["axes.unicode_minus"] = False


def draw_box(ax, x, y, w, h, text, fc="#EEF4FB", ec="#2B5B84", lw=1.5, fontsize=8.8, bold=False, radius=0.08):
    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.02,rounding_size={radius}",
        facecolor=fc, edgecolor=ec, linewidth=lw
    )
    ax.add_patch(box)
    ax.text(
        x + w / 2, y + h / 2, text,
        ha="center", va="center", fontsize=fontsize,
        fontweight="bold" if bold else "normal", color="#1A1A1A",
        linespacing=1.25
    )


def draw_arrow(ax, x1, y1, x2, y2, label="", lx=None, ly=None, color="#333333", style="-|>,head_width=0.22,head_length=0.38", ls="-"):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle=style, color=color, lw=1.3, linestyle=ls)
    )
    if label:
        tx = (x1 + x2) / 2 if lx is None else lx
        ty = (y1 + y2) / 2 if ly is None else ly
        ax.text(tx, ty, label, ha="center", va="center", fontsize=8.0, color=color,
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.88))


def make_hinh_4_1():
    """Sơ đồ khối phần cứng thực tế và khối mở rộng dự kiến."""
    fig, ax = plt.subplots(figsize=(9.2, 5.4), dpi=250)
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 8)
    ax.axis("off")

    draw_box(ax, 4.4, 2.9, 4.2, 2.2,
             "ESP32-S3 CAM\n(Lõi kép Xtensa LX7, 240 MHz,\nPSRAM, Wi-Fi 2,4 GHz, Logic 3,3 V)",
             fc="#E3F2FD", ec="#1565C0", bold=True, fontsize=9.2)

    draw_box(ax, 0.4, 5.5, 3.2, 1.5,
             "Module Camera OV3660\n(DVP 8-bit + SCCB,\nJPEG phần cứng VGA)",
             fc="#F3E5F5", ec="#6A1B9A")
    draw_box(ax, 0.4, 3.25, 3.2, 1.5,
             "Nguồn Pin Samsung\n(+ mạch ổn áp 5 V / 3,3 V)\n[Cần bổ sung mã IC]",
             fc="#EFEBE9", ec="#4E342E")
    draw_box(ax, 0.4, 0.7, 3.2, 1.5,
             "Bàn phím ma trận 4×3\n[Mở rộng - chưa tích hợp\ntrong firmware hiện tại]",
             fc="#F5F5F5", ec="#757575")

    draw_box(ax, 9.4, 5.5, 3.2, 1.5,
             "Máy chủ Flask + AI\n(Giao tiếp Wi-Fi / HTTP\nLAN cổng 5000)",
             fc="#E8F5E9", ec="#2E7D32")
    draw_box(ax, 9.4, 3.25, 3.2, 1.5,
             "Động cơ Servo (GPIO 14)\n(PWM 50 Hz, 14-bit,\ngóc 0° khóa / 90° mở)",
             fc="#E8F5E9", ec="#2E7D32")
    draw_box(ax, 9.4, 0.7, 3.2, 1.5,
             "LED trạng thái (GPIO 2)\n& Relay KY-019 [Mở rộng]",
             fc="#FFFDE7", ec="#F9A825")

    draw_arrow(ax, 3.65, 6.25, 4.35, 4.6, label="DVP + SCCB", lx=3.55, ly=5.35)
    draw_arrow(ax, 3.65, 4.0, 4.35, 4.0, label="5 V / 3,3 V", lx=4.0, ly=4.3)
    draw_arrow(ax, 3.65, 1.45, 4.35, 3.3, label="GPIO (dự kiến)", lx=3.45, ly=2.35, ls="--", color="#757575")

    draw_arrow(ax, 8.65, 4.6, 9.35, 6.25, label="HTTP/Wi-Fi", lx=9.35, ly=5.35)
    draw_arrow(ax, 8.65, 4.0, 9.35, 4.0, label="PWM (GPIO 14)", lx=9.0, ly=4.32)
    draw_arrow(ax, 8.65, 3.3, 9.35, 1.45, label="GPIO 2", lx=9.35, ly=2.35)

    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(OUT_DIR, "Hinh_4_1.png"), dpi=250)
    plt.close(fig)


def make_hinh_4_2():
    """Sơ đồ phân bổ chân GPIO của ESP32-S3 CAM theo firmware."""
    fig, ax = plt.subplots(figsize=(9.2, 5.2), dpi=250)
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 7.6)
    ax.axis("off")

    draw_box(ax, 4.3, 1.2, 4.4, 5.2,
             "VI ĐIỀU KHIỂN\nESP32-S3 CAM\n\n"
             "• Bus DVP (8-bit): GPIO 8–13, 16–18\n"
             "• XCLK / PCLK: GPIO 15 / 13\n"
             "• VSYNC / HREF: GPIO 6 / 7\n"
             "• SCCB (I2C): GPIO 4 (SDA), 5 (SCL)\n"
             "• Chấp hành: GPIO 14 (Servo)\n"
             "• Báo hiệu: GPIO 2 (LED)",
             fc="#E3F2FD", ec="#1565C0", fontsize=8.8)

    draw_box(ax, 0.3, 4.7, 3.2, 1.7,
             "Dữ liệu ảnh OV3660\nD0..D7 -> GPIO 11, 9, 8,\n10, 12, 18, 17, 16",
             fc="#F3E5F5", ec="#6A1B9A", fontsize=8.4)
    draw_box(ax, 0.3, 2.5, 3.2, 1.7,
             "Xung & Đồng bộ OV3660\nXCLK (15), PCLK (13),\nVSYNC (6), HREF (7)",
             fc="#F3E5F5", ec="#6A1B9A", fontsize=8.4)
    draw_box(ax, 0.3, 0.4, 3.2, 1.5,
             "Cấu hình thanh ghi SCCB\nSDA -> GPIO 4\nSCL -> GPIO 5",
             fc="#F3E5F5", ec="#6A1B9A", fontsize=8.4)

    draw_box(ax, 9.5, 4.5, 3.2, 1.7,
             "Động cơ Servo\nTín hiệu PWM -> GPIO 14\n(LEDC kênh 4, 50 Hz)",
             fc="#E8F5E9", ec="#2E7D32", fontsize=8.5)
    draw_box(ax, 9.5, 2.3, 3.2, 1.6,
             "LED trạng thái\nAnode -> R -> GPIO 2\nCathode -> GND",
             fc="#FFFDE7", ec="#F9A825", fontsize=8.5)
    draw_box(ax, 9.5, 0.4, 3.2, 1.4,
             "Chân GPIO trống còn lại\nDành cho Bàn phím 4×3\nvà Relay KY-019 (mở rộng)",
             fc="#F5F5F5", ec="#757575", fontsize=8.2)

    draw_arrow(ax, 3.55, 5.55, 4.25, 5.2)
    draw_arrow(ax, 3.55, 3.35, 4.25, 3.8)
    draw_arrow(ax, 3.55, 1.15, 4.25, 2.1)

    draw_arrow(ax, 8.75, 5.1, 9.45, 5.35)
    draw_arrow(ax, 8.75, 3.4, 9.45, 3.1)
    draw_arrow(ax, 8.75, 1.6, 9.45, 1.1, ls="--", color="#757575")

    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(OUT_DIR, "Hinh_4_2.png"), dpi=250)
    plt.close(fig)


def make_hinh_4_3():
    """Sơ đồ cấu trúc lưu trữ Firebase Firestore và tệp cục bộ."""
    fig, ax = plt.subplots(figsize=(9.2, 5.0), dpi=250)
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 7.2)
    ax.axis("off")

    draw_box(ax, 0.4, 5.9, 5.8, 0.75, "FIREBASE FIRESTORE (ĐÁM MÂY)", fc="#FFF8E1", ec="#EF6C00", bold=True)
    draw_box(ax, 0.4, 3.9, 2.75, 1.7,
             "Collection: users\n• uid (PK)\n• email\n• display_name\n• last_login_at",
             fc="#FFFDF7", ec="#EF6C00", fontsize=8.2)
    draw_box(ax, 3.45, 3.9, 2.75, 1.7,
             "Collection: access_logs\n• result, event\n• action / message\n• firebase_uid, email\n• image_path, timestamp",
             fc="#FFFDF7", ec="#EF6C00", fontsize=8.2)
    draw_box(ax, 0.4, 1.6, 2.75, 1.9,
             "Cấu hình PIN mở cửa\n(settings / access_pin)\n• pin_hash (Werkzeug)\n• updated_by\n• updated_at",
             fc="#FFFDF7", ec="#EF6C00", fontsize=8.2)
    draw_box(ax, 3.45, 1.6, 2.75, 1.9,
             "Collection: commands\n• cam / door command\n• command_id\n• completed_id\n• trạng thái đồng bộ",
             fc="#FFFDF7", ec="#EF6C00", fontsize=8.2)

    draw_box(ax, 6.8, 5.9, 5.8, 0.75, "LƯU TRỮ CỤC BỘ TRÊN MÁY CHỦ", fc="#E8F5E9", ec="#2E7D32", bold=True)
    draw_box(ax, 6.8, 3.9, 2.75, 1.7,
             "Thư mục dataset/\n• KNOWN/<tên_người>/\n• UNKNOWN/<nhóm>/\n(Ảnh khuôn mặt 160×160)",
             fc="#F7FCF8", ec="#2E7D32", fontsize=8.2)
    draw_box(ax, 9.85, 3.9, 2.75, 1.7,
             "Thư mục models/\n• mat_svm.joblib\n  (SVC, centroids, ngưỡng)\n• mat_knn_sface.npz",
             fc="#F7FCF8", ec="#2E7D32", fontsize=8.2)
    draw_box(ax, 6.8, 1.6, 5.8, 1.9,
             "Thư mục log/\n• nhat_ky.csv (thoi_gian, ket_qua, ten, do_tin)\n"
             "• nguoi_la/ (ảnh chụp toàn khung khi phát hiện Unknown)\n"
             "• canh_bao/ (ảnh chụp từ save_security_snapshot khi sai PIN 3 lần)",
             fc="#F7FCF8", ec="#2E7D32", fontsize=8.3)

    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(OUT_DIR, "Hinh_4_3.png"), dpi=250)
    plt.close(fig)


def make_hinh_4_4():
    """Sơ đồ trình tự (Sequence Diagram) tích hợp phần cứng - Flask - Firestore."""
    fig, ax = plt.subplots(figsize=(9.5, 6.2), dpi=250)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 9.2)
    ax.axis("off")

    actors = [
        (1.6, "Người dùng /\nWeb Client", "#F3E5F5", "#6A1B9A"),
        (5.2, "Máy chủ Flask\n(+ YuNet/SFace)", "#E3F2FD", "#1565C0"),
        (9.0, "ESP32-S3 CAM\n(OV3660 + Servo)", "#E8F5E9", "#2E7D32"),
        (12.4, "Firebase\nFirestore", "#FFF8E1", "#EF6C00"),
    ]
    for cx, label, fc, ec in actors:
        draw_box(ax, cx - 1.3, 8.0, 2.6, 0.9, label, fc=fc, ec=ec, bold=True, fontsize=8.5)
        ax.plot([cx, cx], [0.5, 8.0], linestyle="--", color="#888888", linewidth=1.1)

    seq = [
        (7.3, 5.2, 9.0, "1. GET /capture (mỗi 0,2 s)"),
        (6.6, 9.0, 5.2, "2. Trả ảnh JPEG (OV3660 VGA)"),
        (5.9, 5.2, 5.2, "3. YuNet + SFace + SVM -> Bỏ phiếu 3 khung (lưu log/nguoi_la nếu lạ)"),
        (5.1, 1.6, 5.2, "4. POST /api/access/verify (PIN + Firebase ID Token)"),
        (4.4, 5.2, 12.4, "5. Đọc pin_hash từ Firestore & đối chiếu"),
        (3.7, 5.2, 9.0, "6. GET /door?open=1&key=<API_KEY> (nếu PIN đúng)"),
        (3.0, 9.0, 9.0, "7. Quay Servo 90°, bật LED; sau 5 s tự quay về 0°"),
        (2.2, 5.2, 12.4, "8. Ghi sự kiện ACCESS_GRANTED vào access_logs"),
        (1.5, 5.2, 1.6, "9. Trả JSON 200 OK (door: open)"),
        (0.8, 9.0, 5.2, "10. POST /api/device/status (nhịp tim mỗi 2 s)"),
    ]
    for y, x1, x2, text in seq:
        if x1 == x2:
            ax.annotate("", xy=(x1 + 0.1, y - 0.25), xytext=(x1 + 0.1, y + 0.1),
                        arrowprops=dict(arrowstyle="-|>", color="#1565C0", lw=1.2))
            ax.text(x1 + 0.25, y - 0.08, text, ha="left", va="center", fontsize=8.0, color="#1565C0",
                    bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="#1565C0", lw=0.7))
        else:
            draw_arrow(ax, x1, y, x2, y, label=text, lx=(x1 + x2) / 2, ly=y + 0.22)

    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(OUT_DIR, "Hinh_4_4.png"), dpi=250)
    plt.close(fig)


if __name__ == "__main__":
    make_hinh_4_1()
    make_hinh_4_2()
    make_hinh_4_3()
    make_hinh_4_4()
    print("Generated Hinh_4_1.png .. Hinh_4_4.png")
