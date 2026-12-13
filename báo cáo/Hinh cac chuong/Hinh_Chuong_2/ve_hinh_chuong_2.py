import os
import matplotlib.pyplot as plt
import matplotlib.patches as patches

os.makedirs(os.path.dirname(os.path.abspath(__file__)), exist_ok=True)
OUT_DIR = os.path.dirname(os.path.abspath(__file__))

plt.rcParams["font.family"] = "Arial"
plt.rcParams["axes.unicode_minus"] = False


def draw_box(ax, x, y, w, h, text, fc="#EEF4FB", ec="#2B5B84", lw=1.5, fontsize=9.5, bold=False, radius=0.02):
    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.01,rounding_size={radius}",
        facecolor=fc, edgecolor=ec, linewidth=lw
    )
    ax.add_patch(box)
    ax.text(
        x + w / 2, y + h / 2, text,
        ha="center", va="center", fontsize=fontsize,
        fontweight="bold" if bold else "normal", color="#1A1A1A",
        linespacing=1.25
    )


def draw_diamond(ax, cx, cy, w, h, text, fc="#FFF8E7", ec="#B8860B", lw=1.5, fontsize=9):
    pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
    poly = patches.Polygon(pts, closed=True, facecolor=fc, edgecolor=ec, linewidth=lw)
    ax.add_patch(poly)
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fontsize, color="#1A1A1A", linespacing=1.2)


def draw_arrow(ax, x1, y1, x2, y2, label="", lx=None, ly=None, color="#333333"):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>,head_width=0.28,head_length=0.45", color=color, lw=1.4)
    )
    if label:
        tx = (x1 + x2) / 2 if lx is None else lx
        ty = (y1 + y2) / 2 if ly is None else ly
        ax.text(tx, ty, label, ha="center", va="center", fontsize=8.5, color=color,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))


def make_hinh_2_1():
    fig, ax = plt.subplots(figsize=(7.2, 8.6), dpi=250)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 12)
    ax.axis("off")

    draw_box(ax, 3.2, 11.0, 3.6, 0.7, "Bắt đầu / Trạng thái chờ", fc="#E8F5E9", ec="#2E7D32", bold=True, radius=0.25)
    draw_arrow(ax, 5.0, 11.0, 5.0, 10.35)

    draw_box(ax, 2.3, 9.45, 5.4, 0.85, "ESP32-S3 CAM chụp ảnh (OV3660)\nvà gửi qua HTTP đến Flask Server")
    draw_arrow(ax, 5.0, 9.45, 5.0, 8.85)

    draw_box(ax, 2.3, 7.95, 5.4, 0.85, "Máy chủ phát hiện (YuNet), trích xuất\nvector SFace 128-D và so khớp danh tính")
    draw_arrow(ax, 5.0, 7.95, 5.0, 7.35)

    draw_diamond(ax, 5.0, 6.45, 4.2, 1.7, "Khuôn mặt hợp lệ\n(Known)?")
    draw_arrow(ax, 7.1, 6.45, 8.4, 6.45, label="Không", lx=7.65, ly=6.72)
    draw_box(ax, 7.6, 4.5, 2.2, 1.1, "Từ chối truy cập\nBật LED cảnh báo\nGhi log SQLite", fc="#FDECEA", ec="#C62828")
    draw_arrow(ax, 8.4, 6.45, 8.7, 5.65)

    draw_arrow(ax, 5.0, 5.6, 5.0, 5.0, label="Có", lx=5.35, ly=5.3)
    draw_box(ax, 2.5, 4.15, 5.0, 0.8, "Yêu cầu nhập mật mã (PIN)\ntừ bàn phím ma trận 4×3")
    draw_arrow(ax, 5.0, 4.15, 5.0, 3.6)

    draw_diamond(ax, 5.0, 2.75, 4.0, 1.6, "Mật mã (PIN)\nchính xác?")
    draw_arrow(ax, 7.0, 2.75, 8.7, 2.75, label="Sai", lx=7.75, ly=3.0)
    draw_arrow(ax, 8.7, 2.75, 8.7, 4.45)

    draw_arrow(ax, 5.0, 1.95, 5.0, 1.4, label="Đúng", lx=5.4, ly=1.68)
    draw_box(ax, 2.1, 0.45, 5.8, 0.9, "Kích hoạt Servo (GPIO 14) / Relay KY-019 mở khóa\nBật LED hợp lệ & Ghi nhật ký thành công (SQLite)", fc="#E8F5E9", ec="#2E7D32", bold=True)

    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(OUT_DIR, "Hinh_2_1.png"), dpi=250)
    plt.close(fig)


def make_hinh_2_2():
    fig, ax = plt.subplots(figsize=(8.2, 5.4), dpi=250)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 8)
    ax.axis("off")

    layers = [
        (0.5, 5.4, 11.0, 2.1, "#E8F4FD", "#1565C0", "TẦNG 3: TẦNG ỨNG DỤNG (APPLICATION LAYER)",
         "• Web Server Flask (Python): API xác thực, giao diện quản trị HTML/CSS/JS\n"
         "• Xử lý AI (OpenCV): YuNet phát hiện mặt + SFace trích xuất 128-D + Cosine/SVM/KNN\n"
         "• Cơ sở dữ liệu SQLite: Lưu vector đặc trưng, mã băm PIN và nhật ký truy cập"),
        (0.5, 2.9, 11.0, 1.8, "#FFF8E1", "#EF6C00", "TẦNG 2: TẦNG MẠNG TRUYỀN THÔNG (NETWORK LAYER)",
         "• Kết nối không dây Wi-Fi chuẩn IEEE 802.11 b/g/n (băng tần 2,4 GHz)\n"
         "• Giao thức HTTP/TCP-IP (Request–Response): Truyền ảnh JPEG và nhận lệnh đóng/mở khóa"),
        (0.5, 0.4, 11.0, 1.8, "#E8F5E9", "#2E7D32", "TẦNG 1: TẦNG CẢM BIẾN VÀ CHẤP HÀNH (PERCEPTION LAYER)",
         "• Vi điều khiển ESP32-S3 CAM (thu nhận ảnh từ OV3660, xử lý ngoại vi mức 3,3 V)\n"
         "• Đầu vào: Bàn phím ma trận 4×3   |   Đầu ra: Servo (GPIO 14), Relay 5VDC KY-019, LED trạng thái"),
    ]
    for x, y, w, h, fc, ec, title, body in layers:
        box = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.15",
                                     facecolor=fc, edgecolor=ec, linewidth=1.8)
        ax.add_patch(box)
        ax.text(x + 0.3, y + h - 0.38, title, ha="left", va="center", fontsize=10, fontweight="bold", color=ec)
        ax.text(x + 0.3, y + (h - 0.65) / 2, body, ha="left", va="center", fontsize=9, color="#1A1A1A", linespacing=1.45)

    draw_arrow(ax, 4.5, 2.25, 4.5, 2.85, label="Ảnh JPEG / PIN", lx=3.35, ly=2.55)
    draw_arrow(ax, 7.5, 2.85, 7.5, 2.25, label="Lệnh mở/từ chối", lx=8.75, ly=2.55)
    draw_arrow(ax, 4.5, 4.75, 4.5, 5.35, label="HTTP POST/GET", lx=3.35, ly=5.05)
    draw_arrow(ax, 7.5, 5.35, 7.5, 4.75, label="JSON phản hồi", lx=8.75, ly=5.05)

    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(OUT_DIR, "Hinh_2_2.png"), dpi=250)
    plt.close(fig)


def make_hinh_2_3():
    fig, ax = plt.subplots(figsize=(8.6, 5.2), dpi=250)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 7.5)
    ax.axis("off")

    draw_box(ax, 4.1, 2.8, 3.8, 1.9, "ESP32-S3 CAM\n(Xtensa LX7 240 MHz,\nWi-Fi 2,4 GHz, Logic 3,3 V)",
             fc="#E3F2FD", ec="#1565C0", bold=True, fontsize=10)

    draw_box(ax, 0.4, 5.1, 3.0, 1.3, "Camera OV3660\n(3 MP, DVP + SCCB,\nnén JPEG phần cứng)", fc="#F3E5F5", ec="#6A1B9A")
    draw_box(ax, 0.4, 2.9, 3.0, 1.3, "Bàn phím ma trận 4×3\n(7 chân quét hàng–cột,\nnhập mật mã PIN)", fc="#FFF3E0", ec="#E65100")
    draw_box(ax, 0.4, 0.7, 3.0, 1.3, "Nguồn Pin Samsung\n(+ mạch ổn áp 5 V / 3,3 V)", fc="#EFEBE9", ec="#4E342E")

    draw_box(ax, 8.6, 5.1, 3.0, 1.3, "Máy chủ Flask + AI\n(Giao tiếp Wi-Fi / HTTP\ntrong mạng nội bộ)", fc="#E8F5E9", ec="#2E7D32")
    draw_box(ax, 8.6, 2.9, 3.0, 1.3, "Servo (GPIO 14) &\nModule Relay KY-019 5VDC\n(Chấp hành đóng/mở khóa)", fc="#E8F5E9", ec="#2E7D32")
    draw_box(ax, 8.6, 0.7, 3.0, 1.3, "LED trạng thái (GPIO 2)\n(+ điện trở hạn dòng)", fc="#FFFDE7", ec="#F9A825")

    draw_arrow(ax, 3.45, 5.75, 4.05, 4.35, label="DVP/SCCB", lx=3.2, ly=4.85)
    draw_arrow(ax, 3.45, 3.55, 4.05, 3.55, label="GPIO", lx=3.75, ly=3.85)
    draw_arrow(ax, 3.45, 1.35, 4.05, 2.95, label="5 V / 3,3 V", lx=3.2, ly=2.15)

    draw_arrow(ax, 7.95, 4.35, 8.55, 5.75, label="Wi-Fi HTTP", lx=8.7, ly=4.85)
    draw_arrow(ax, 7.95, 3.55, 8.55, 3.55, label="PWM / Tín hiệu", lx=8.25, ly=3.95)
    draw_arrow(ax, 7.95, 2.95, 8.55, 1.35, label="GPIO 2", lx=8.7, ly=2.15)

    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(OUT_DIR, "Hinh_2_3.png"), dpi=250)
    plt.close(fig)


def make_hinh_2_4():
    fig, ax = plt.subplots(figsize=(9.2, 3.4), dpi=250)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 4.5)
    ax.axis("off")

    steps = [
        (0.3, 1.4, 2.1, 1.6, "1. Ảnh đầu vào\n(JPEG từ OV3660)", "#E3F2FD", "#1565C0"),
        (2.8, 1.4, 2.4, 1.6, "2. Phát hiện mặt\nYuNet\n(BBox + 5 landmarks)", "#F3E5F5", "#6A1B9A"),
        (5.6, 1.4, 2.2, 1.6, "3. Căn chỉnh\n(Alignment)\n& chuẩn hóa kích thước", "#FFF8E1", "#EF6C00"),
        (8.2, 1.4, 2.5, 1.6, "4. Trích xuất đặc trưng\nSFace\n(Vector 128 chiều)", "#E8F5E9", "#2E7D32"),
        (11.1, 1.4, 2.6, 1.6, "5. So khớp & Phân loại\nCosine / SVM / KNN\n(Known / Unknown)", "#FDECEA", "#C62828"),
    ]
    for x, y, w, h, text, fc, ec in steps:
        draw_box(ax, x, y, w, h, text, fc=fc, ec=ec, fontsize=8.8, bold=False)

    draw_arrow(ax, 2.45, 2.2, 2.75, 2.2)
    draw_arrow(ax, 5.25, 2.2, 5.55, 2.2)
    draw_arrow(ax, 7.85, 2.2, 8.15, 2.2)
    draw_arrow(ax, 10.75, 2.2, 11.05, 2.2)

    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(OUT_DIR, "Hinh_2_4.png"), dpi=250)
    plt.close(fig)


if __name__ == "__main__":
    make_hinh_2_1()
    make_hinh_2_2()
    make_hinh_2_3()
    make_hinh_2_4()
    print("Generated Hinh_2_1.png .. Hinh_2_4.png")
