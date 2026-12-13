import csv
import json
import math
import os
from collections import Counter
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.dirname(os.path.abspath(__file__))


def wilson_ci(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denom
    half = (z * math.sqrt((p * (1 - p) + z**2 / (4 * n)) / n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def analyze_csv():
    csv_path = os.path.join(BASE_DIR, "log", "nhat_ky.csv")
    rows = list(csv.reader(open(csv_path, encoding="utf-8-sig")))[1:]
    quen_scores = [float(r[3]) for r in rows if r[1] == "quen"]
    la_scores = [float(r[3]) for r in rows if r[1] == "la"]
    dates = [r[0] for r in rows]
    summary = {
        "total_rows": len(rows),
        "quen_count": len(quen_scores),
        "la_count": len(la_scores),
        "first_ts": dates[0],
        "last_ts": dates[-1],
        "quen_mean": float(np.mean(quen_scores)),
        "quen_std": float(np.std(quen_scores, ddof=1)),
        "quen_min": float(np.min(quen_scores)),
        "quen_max": float(np.max(quen_scores)),
        "la_mean": float(np.mean(la_scores)),
        "la_std": float(np.std(la_scores, ddof=1)),
        "la_min": float(np.min(la_scores)),
        "la_max": float(np.max(la_scores)),
    }
    return summary, quen_scores, la_scores


def analyze_offline_models():
    # Số liệu trích nguyên văn từ Mục 12, Hệ thống hoạt động.md
    svm_test_acc = 29 / 29
    knn_test_acc = (133 + 73) / (134 + 74)
    knn_far = 1 / 134
    knn_frr = 1 / 74
    return {
        "svm_val": {"acc": 0.6452, "precision": 1.00, "recall": 0.3529, "far": 0.0, "frr": 0.6471},
        "svm_test": {"tn": 28, "fp": 0, "fn": 0, "tp": 1, "acc": svm_test_acc,
                     "ci95": wilson_ci(29, 29)},
        "knn_val": {"unknown": 14, "known": 75, "far": 0.0, "frr": 0.0},
        "knn_test": {"tn": 133, "fp": 1, "fn": 1, "tp": 73,
                     "acc": knn_test_acc, "far": knn_far, "frr": knn_frr,
                     "acc_ci95": wilson_ci(206, 208),
                     "far_ci95": wilson_ci(1, 134),
                     "frr_ci95": wilson_ci(1, 74)},
    }


if __name__ == "__main__":
    csv_sum, _, _ = analyze_csv()
    off_sum = analyze_offline_models()
    out = {"csv": csv_sum, "offline": off_sum}
    with open(os.path.join(OUT_DIR, "so_lieu_tong_hop.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))
