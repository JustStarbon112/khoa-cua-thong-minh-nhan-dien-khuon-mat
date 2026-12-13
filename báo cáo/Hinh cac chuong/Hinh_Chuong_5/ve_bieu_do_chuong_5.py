import json
import os
import matplotlib.pyplot as plt
import numpy as np

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
plt.rcParams["font.family"] = "Arial"
plt.rcParams["axes.unicode_minus"] = False

with open(os.path.join(OUT_DIR, "so_lieu_tong_hop.json"), "r", encoding="utf-8") as f:
    stats = json.load(f)
with open(os.path.join(OUT_DIR, "access_logs_summary.json"), "r", encoding="utf-8") as f:
    alog = json.load(f)


def make_hinh_5_1():
    """Ma trận nhầm lẫn tập Test: SVM RBF và KNN Cosine."""
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.0), dpi=250)
    svm_cm = np.array([[28, 0], [0, 1]])
    knn_cm = np.array([[133, 1], [1, 73]])
    labels = ["UNKNOWN", "KNOWN"]

    for ax, cm, title in [
        (axes[0], svm_cm, "SVM RBF (Tập Test: 29 mẫu)"),
        (axes[1], knn_cm, "KNN Cosine K=5 (Tập Test: 208 mẫu)"),
    ]:
        im = ax.imshow(cm, cmap="Blues", aspect="auto")
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(labels, fontsize=9)
        ax.set_yticklabels(labels, fontsize=9)
        ax.set_xlabel("Nhãn dự đoán", fontsize=9.5, fontweight="bold")
        ax.set_ylabel("Nhãn thực tế", fontsize=9.5, fontweight="bold")
        ax.set_title(title, fontsize=10, fontweight="bold", pad=8)
        thresh = cm.max() / 2.0
        for i in range(2):
            for j in range(2):
                ax.text(j, i, str(cm[i, j]), ha="center", va="center",
                        fontsize=12, fontweight="bold",
                        color="white" if cm[i, j] > thresh else "#1A1A1A")
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    plt.tight_layout(pad=1.0)
    plt.savefig(os.path.join(OUT_DIR, "Hinh_5_1.png"), dpi=250)
    plt.close(fig)


def make_hinh_5_2():
    """Biểu đồ số lượt ghi nhận Người quen / Người lạ trong log/nhat_ky.csv."""
    fig, ax = plt.subplots(figsize=(6.8, 4.2), dpi=250)
    cats = ["Người quen (quen)", "Người lạ (la)"]
    vals = [stats["csv"]["quen_count"], stats["csv"]["la_count"]]
    colors = ["#2E7D32", "#C62828"]
    bars = ax.bar(cats, vals, color=colors, width=0.48, edgecolor="#222222", linewidth=0.8)
    ax.set_ylabel("Số bản ghi (lượt)", fontsize=10, fontweight="bold")
    ax.set_title("Phân bố kết luận nhận diện trong log/nhat_ky.csv (n = 893)", fontsize=10.5, fontweight="bold", pad=10)
    ax.set_ylim(0, max(vals) * 1.18)
    ax.grid(axis="y", linestyle="--", alpha=0.45)

    for b, v in zip(bars, vals):
        pct = v / sum(vals) * 100
        ax.text(b.get_x() + b.get_width() / 2, v + 12, f"{v} ({pct:.1f}%)",
                ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    plt.tight_layout(pad=0.6)
    plt.savefig(os.path.join(OUT_DIR, "Hinh_5_2.png"), dpi=250)
    plt.close(fig)


def make_hinh_5_3():
    """Biểu đồ thống kê sự kiện từ Firebase Firestore access_logs (n = 38)."""
    ev = alog["events"]
    mapping = [
        ("ACCESS_GRANTED", "PIN đúng &\nmở khóa"),
        ("INVALID_PASSWORD", "Nhập sai PIN\n(< 3 lần)"),
        ("THREE_FAILED_ATTEMPTS", "Sai PIN 3 lần\n(khóa 30 s)"),
        ("DOOR_UNLOCKED", "Mở khóa\nthủ công Web"),
        ("DOOR_LOCKED", "Khóa cửa\nthủ công Web"),
        ("ACCESS_PIN_CHANGED", "Đổi mật mã\nPIN"),
    ]
    labels = [m[1] for m in mapping]
    vals = [ev.get(m[0], 0) for m in mapping]
    colors = ["#2E7D32", "#EF6C00", "#C62828", "#1565C0", "#546E7A", "#6A1B9A"]

    fig, ax = plt.subplots(figsize=(8.6, 4.4), dpi=250)
    bars = ax.bar(labels, vals, color=colors, width=0.52, edgecolor="#222222", linewidth=0.8)
    ax.set_ylabel("Số sự kiện (lượt)", fontsize=10, fontweight="bold")
    ax.set_title("Thống kê sự kiện xác thực PIN & điều khiển cửa trên Firestore access_logs (n = 38)",
                 fontsize=10.2, fontweight="bold", pad=10)
    ax.set_ylim(0, max(vals) * 1.22)
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    plt.xticks(fontsize=8.8)

    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.35, str(v),
                ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    plt.tight_layout(pad=0.6)
    plt.savefig(os.path.join(OUT_DIR, "Hinh_5_3.png"), dpi=250)
    plt.close(fig)


if __name__ == "__main__":
    make_hinh_5_1()
    make_hinh_5_2()
    make_hinh_5_3()
    print("Generated Hinh_5_1.png .. Hinh_5_3.png")
