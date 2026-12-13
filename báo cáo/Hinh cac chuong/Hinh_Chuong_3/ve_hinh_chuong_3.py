import os
import matplotlib.pyplot as plt
import matplotlib.patches as patches

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams["font.family"] = "Arial"
plt.rcParams["axes.unicode_minus"] = False


def draw_box(ax, x, y, w, h, text, fc="#EEF4FB", ec="#2B5B84", lw=1.5, fontsize=9, bold=False, radius=0.08):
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


def draw_diamond(ax, cx, cy, w, h, text, fc="#FFF8E7", ec="#B8860B", lw=1.5, fontsize=8.8):
    pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
    poly = patches.Polygon(pts, closed=True, facecolor=fc, edgecolor=ec, linewidth=lw)
    ax.add_patch(poly)
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fontsize, color="#1A1A1A", linespacing=1.2)


def draw_arrow(ax, x1, y1, x2, y2, label="", lx=None, ly=None, color="#333333"):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>,head_width=0.25,head_length=0.4", color=color, lw=1.35)
    )
    if label:
        tx = (x1 + x2) / 2 if lx is None else lx
        ty = (y1 + y2) / 2 if ly is None else ly
        ax.text(tx, ty, label, ha="center", va="center", fontsize=8.2, color=color,
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.88))


def make_hinh_3_1():
    """Sơ đồ kiến trúc tổng thể thực tế: ESP32-S3 CAM <-> Flask Server <-> Firebase + Web."""
    fig, ax = plt.subplots(figsize=(9.5, 5.4), dpi=250)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8)
    ax.axis("off")

    draw_box(ax, 0.4, 2.0, 3.7, 4.4,
             "ESP32-S3 CAM (192.168.137.50)\n\n"
             "• Camera OV3660 (VGA, JPEG)\n"
             "• HTTP Server :80\n"
             "  (/capture, /door, /led, /cam)\n"
             "• Servo GPIO 14 (0°/90°, 5 s)\n"
             "• LED GPIO 2\n"
             "• statusTask (POST mỗi 2 s)",
             fc="#E8F5E9", ec="#2E7D32", fontsize=8.8)

    draw_box(ax, 5.1, 1.5, 4.3, 5.2,
             "MÁY CHỦ FLASK (Python)\n\n"
             "• recognition_worker():\n"
             "  YuNet + SFace + SVM RBF\n"
             "  Bỏ phiếu 3 khung hình\n"
             "• Xác thực PIN (/api/access/verify)\n"
             "  Sai 3 lần -> khóa 30 s + chụp ảnh\n"
             "• Điều khiển cửa (/api/door)\n"
             "• Lưu cục bộ: mat_svm.joblib,\n"
             "  nhat_ky.csv, log/nguoi_la/",
             fc="#E3F2FD", ec="#1565C0", fontsize=8.8)

    draw_box(ax, 10.3, 4.5, 3.3, 2.3,
             "FIREBASE CLOUD\n\n"
             "• Firebase Auth (đăng nhập)\n"
             "• Firestore:\n"
             "  users, access_logs,\n"
             "  PIN hash, commands",
             fc="#FFF8E1", ec="#EF6C00", fontsize=8.8)

    draw_box(ax, 10.3, 1.2, 3.3, 2.5,
             "GIAO DIỆN WEB\n(HTML/CSS/JS)\n\n"
             "• Live camera (/cam_frame)\n"
             "• Nhập PIN / Mở khóa\n"
             "• Quản lý khuôn mặt\n"
             "• Nhật ký & xuất CSV",
             fc="#F3E5F5", ec="#6A1B9A", fontsize=8.8)

    draw_arrow(ax, 4.15, 5.1, 5.05, 5.1, label="GET /capture", lx=4.6, ly=5.42)
    draw_arrow(ax, 4.15, 4.0, 5.05, 4.0, label="POST /status", lx=4.6, ly=4.32)
    draw_arrow(ax, 5.05, 2.8, 4.15, 2.8, label="GET /door?open=1", lx=4.6, ly=2.48)

    draw_arrow(ax, 9.45, 5.6, 10.25, 5.6, label="Sync/Log", lx=9.85, ly=5.92)
    draw_arrow(ax, 10.25, 4.9, 9.45, 4.9, label="Lệnh/Token", lx=9.85, ly=4.6)

    draw_arrow(ax, 9.45, 2.6, 10.25, 2.6, label="JSON/JPEG", lx=9.85, ly=2.92)
    draw_arrow(ax, 10.25, 1.9, 9.45, 1.9, label="HTTP API", lx=9.85, ly=1.58)

    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(OUT_DIR, "Hinh_3_1.png"), dpi=250)
    plt.close(fig)


def make_hinh_3_2():
    """Lưu đồ khởi động ESP32-S3 CAM và Flask Server."""
    fig, ax = plt.subplots(figsize=(9.0, 6.2), dpi=250)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 8.5)
    ax.axis("off")

    # Cột trái: ESP32-S3 CAM
    draw_box(ax, 0.7, 7.5, 4.4, 0.7, "ESP32-S3 CAM: Cấp nguồn & Khởi tạo", fc="#E8F5E9", ec="#2E7D32", bold=True)
    draw_arrow(ax, 2.9, 7.5, 2.9, 6.95)
    draw_box(ax, 0.7, 6.1, 4.4, 0.8, "Kiểm tra PSRAM, tạo frameMutex\nKhởi tạo Camera OV3660 (tối đa 3 lần)", fontsize=8.6)
    draw_arrow(ax, 2.9, 6.1, 2.9, 5.55)
    draw_box(ax, 0.7, 4.7, 4.4, 0.8, "Cấu hình LED (GPIO 2), Servo (GPIO 14)\nĐặt trạng thái khóa mặc định (0°)", fontsize=8.6)
    draw_arrow(ax, 2.9, 4.7, 2.9, 4.15)
    draw_box(ax, 0.7, 3.3, 4.4, 0.8, "Tạo cameraTask (Core 1)\nKết nối Wi-Fi IP tĩnh 192.168.137.50", fontsize=8.6)
    draw_arrow(ax, 2.9, 3.3, 2.9, 2.75)
    draw_box(ax, 0.7, 1.9, 4.4, 0.8, "Khởi động HTTP Server (:80)\nTạo statusTask (Core 0, mỗi 2000 ms)", fontsize=8.6)
    draw_arrow(ax, 2.9, 1.9, 2.9, 1.3)
    draw_box(ax, 0.9, 0.5, 4.0, 0.75, "Vào vòng lặp loop()\n(Tự khóa, kiểm tra Wi-Fi)", fc="#E8F5E9", ec="#2E7D32", bold=True)

    # Cột phải: Flask Server
    draw_box(ax, 6.8, 7.5, 4.5, 0.7, "MÁY CHỦ FLASK: Khởi động", fc="#E3F2FD", ec="#1565C0", bold=True)
    draw_arrow(ax, 9.05, 7.5, 9.05, 6.95)
    draw_box(ax, 6.8, 6.1, 4.5, 0.8, "Khởi tạo kết nối Firebase Admin\nvà lắng nghe Firestore commands", fontsize=8.6)
    draw_arrow(ax, 9.05, 6.1, 9.05, 5.55)
    draw_box(ax, 6.8, 4.7, 4.5, 0.8, "Nạp mô hình YuNet, SFace\nvà bundle SVM (mat_svm.joblib)", fontsize=8.6)
    draw_arrow(ax, 9.05, 4.7, 9.05, 4.15)
    draw_box(ax, 6.8, 3.3, 4.5, 0.8, "Khởi chạy luồng nền\nrecognition_worker()", fontsize=8.6)
    draw_arrow(ax, 9.05, 3.3, 9.05, 2.75)
    draw_box(ax, 6.8, 1.9, 4.5, 0.8, "Mở Web Server Flask (:5000)\nsẵn sàng phục vụ API & Dashboard", fc="#E3F2FD", ec="#1565C0", bold=True, fontsize=8.6)

    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(OUT_DIR, "Hinh_3_2.png"), dpi=250)
    plt.close(fig)


def make_hinh_3_3():
    """Lưu đồ thuật toán nhận diện khuôn mặt và bỏ phiếu 3 khung hình."""
    fig, ax = plt.subplots(figsize=(7.8, 8.8), dpi=250)
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 12.2)
    ax.axis("off")

    draw_box(ax, 2.8, 11.2, 4.4, 0.7, "Bắt đầu chu kỳ recognition_worker()", fc="#E3F2FD", ec="#1565C0", bold=True)
    draw_arrow(ax, 5.0, 11.2, 5.0, 10.65)

    draw_box(ax, 2.3, 9.8, 5.4, 0.8, "Gửi HTTP GET /capture lấy ảnh JPEG từ ESP32\nGiải mã OpenCV (cv2.imdecode)")
    draw_arrow(ax, 5.0, 9.8, 5.0, 9.25)

    draw_box(ax, 2.3, 8.4, 5.4, 0.8, "Phát hiện khuôn mặt (YuNet) & chọn khung lớn nhất\n(mat_lon_nhat)")
    draw_arrow(ax, 5.0, 8.4, 5.0, 7.85)

    draw_diamond(ax, 5.0, 7.0, 4.2, 1.5, "Phát hiện được mặt\nvà w >= 65 px?")
    draw_arrow(ax, 7.1, 7.0, 8.5, 7.0, label="Không", lx=7.7, ly=7.28)
    draw_box(ax, 7.8, 5.3, 2.4, 1.0, "Xóa bộ đệm bỏ phiếu\nTrạng thái: Không thấy\nmặt / Quá xa", fc="#FFF8E1", ec="#EF6C00", fontsize=8.2)
    draw_arrow(ax, 8.5, 7.0, 8.8, 6.35)

    draw_arrow(ax, 5.0, 6.25, 5.0, 5.7, label="Có", lx=5.35, ly=5.98)
    draw_box(ax, 2.1, 4.75, 5.8, 0.9, "Cắt mặt, thêm viền nếu < 300 px, căn chỉnh 5 điểm mốc\nTrích vector SFace 128-D (chuẩn hóa L2)")
    draw_arrow(ax, 5.0, 4.75, 5.0, 4.2)

    draw_box(ax, 2.1, 3.25, 5.8, 0.9, "Dự đoán SVM RBF + kiểm tra ngưỡng svm_conf & cos_thr\nĐưa nhãn vào hàng đợi bỏ phiếu (3 khung hình)")
    draw_arrow(ax, 5.0, 3.25, 5.0, 2.75)

    draw_diamond(ax, 5.0, 1.95, 4.2, 1.4, "Đủ 3/3 khung\nthống nhất?")
    draw_arrow(ax, 7.1, 1.95, 8.8, 1.95, label="Chưa", lx=7.85, ly=2.22)
    draw_box(ax, 7.9, 0.5, 2.3, 0.9, "Hiển thị:\nĐang xác định...", fc="#FFF8E1", ec="#EF6C00", fontsize=8.4)
    draw_arrow(ax, 8.8, 1.95, 9.0, 1.45)

    draw_arrow(ax, 5.0, 1.25, 5.0, 0.9, label="Đủ", lx=5.35, ly=1.08)
    draw_box(ax, 1.8, 0.15, 6.4, 0.72, "Kết luận NGƯỜI QUEN / NGƯỜI LẠ, ghi nhat_ky.csv\n& lưu ảnh người lạ (nếu Unknown)", fc="#E8F5E9", ec="#2E7D32", bold=True, fontsize=8.5)

    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(OUT_DIR, "Hinh_3_3.png"), dpi=250)
    plt.close(fig)


def make_hinh_3_4():
    """Lưu đồ xác thực mật mã (PIN), cảnh báo sai 3 lần và điều khiển đóng/mở khóa."""
    fig, ax = plt.subplots(figsize=(8.2, 8.6), dpi=250)
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 12)
    ax.axis("off")

    draw_box(ax, 2.6, 11.0, 5.0, 0.7, "Người dùng đăng nhập Web & gửi PIN (/api/access/verify)", fc="#E3F2FD", ec="#1565C0", bold=True)
    draw_arrow(ax, 5.1, 11.0, 5.1, 10.45)

    draw_diamond(ax, 5.1, 9.6, 4.4, 1.5, "IP đang bị khóa\ntạm thời (30 s)?")
    draw_arrow(ax, 7.3, 9.6, 8.9, 9.6, label="Có", lx=8.0, ly=9.88)
    draw_box(ax, 8.1, 8.1, 2.5, 0.9, "Trả HTTP 429\n(Còn X giây khóa)", fc="#FDECEA", ec="#C62828", fontsize=8.5)
    draw_arrow(ax, 8.9, 9.6, 9.2, 9.05)

    draw_arrow(ax, 5.1, 8.85, 5.1, 8.3, label="Không", lx=5.55, ly=8.58)
    draw_box(ax, 2.4, 7.45, 5.4, 0.8, "Đọc mã băm PIN từ Firestore\nSo khớp bằng check_password_hash()")
    draw_arrow(ax, 5.1, 7.45, 5.1, 6.9)

    draw_diamond(ax, 5.1, 6.05, 4.0, 1.5, "Mật mã PIN\nchính xác?")
    draw_arrow(ax, 7.1, 6.05, 8.9, 6.05, label="Sai", lx=7.9, ly=6.32)

    draw_diamond(ax, 8.9, 4.35, 3.4, 1.5, "Sai đủ\n3 lần?")
    draw_arrow(ax, 8.9, 6.05, 8.9, 5.15)
    draw_arrow(ax, 8.9, 3.6, 8.9, 2.85, label="Có", lx=9.25, ly=3.25)
    draw_box(ax, 7.4, 1.75, 3.2, 1.05, "Khóa 30 s, chụp ảnh cảnh báo\n(log/canh_bao/) & ghi Firestore", fc="#FDECEA", ec="#C62828", fontsize=8.3)

    draw_arrow(ax, 7.2, 4.35, 6.55, 4.35, label="Chưa", lx=6.88, ly=4.62)
    draw_box(ax, 4.2, 3.8, 2.3, 0.9, "Ghi log sai PIN\nTrả số lần còn lại", fc="#FFF8E1", ec="#EF6C00", fontsize=8.3)

    draw_arrow(ax, 3.1, 6.05, 2.0, 6.05, label="Đúng", lx=2.6, ly=6.32)
    draw_box(ax, 0.4, 4.35, 3.5, 0.95, "Ghi log ACCESS_GRANTED\nGửi GET /door?open=1 tới ESP32", fc="#E8F5E9", ec="#2E7D32", fontsize=8.5)
    draw_arrow(ax, 2.0, 6.05, 2.0, 5.35)
    draw_arrow(ax, 2.0, 4.35, 2.0, 3.6)
    draw_box(ax, 0.4, 2.6, 3.5, 0.95, "ESP32 quay Servo 90°, bật LED\nNgắt xung PWM sau 700 ms", fc="#E8F5E9", ec="#2E7D32", fontsize=8.5)
    draw_arrow(ax, 2.0, 2.6, 2.0, 1.9)
    draw_box(ax, 0.4, 0.9, 3.5, 0.95, "Sau DOOR_OPEN_MS = 5000 ms\nTự động quay Servo về 0° (khóa)", fc="#E8F5E9", ec="#2E7D32", bold=True, fontsize=8.5)

    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(OUT_DIR, "Hinh_3_4.png"), dpi=250)
    plt.close(fig)


if __name__ == "__main__":
    make_hinh_3_1()
    make_hinh_3_2()
    make_hinh_3_3()
    make_hinh_3_4()
    print("Generated Hinh_3_1.png .. Hinh_3_4.png")
