# -*- coding: utf-8 -*-
"""Nhan dien khuon mat realtime (YuNet + SFace) bang SVM hoac KNN.

Chay: python nhan_dien.py [--model svm|knn] [--debug]
Phim: m = doi SVM <-> KNN, q = thoat
"""
import os
import csv
import time
import argparse
from collections import deque, Counter

import cv2
import joblib
import numpy as np

from khuon_mat import Camera, tim_mat, mat_lon_nhat, cat_mat, luu_anh

GOC = os.path.dirname(os.path.abspath(__file__))
MODEL_FILES = {"svm": os.path.join(GOC, "models", "mat_svm.joblib"),
               "knn": os.path.join(GOC, "models", "mat_knn_sface.npz")}
MODEL_FILE = MODEL_FILES["svm"]          # app.py dang dung bien nay, giu nguyen

LOG_DIR = os.path.join(GOC, "log")
LOG_CSV = os.path.join(LOG_DIR, "nhat_ky.csv")
ANH_LA_DIR = os.path.join(LOG_DIR, "nguoi_la")

SO_KHUNG_BO_PHIEU = 3
SO_PHIEU_CAN = 3
MIN_FACE_WIDTH = 65
GIAY_GIUA_2_LAN_GHI = 3
GIAY_GIUA_2_ANH_LA = 5
NHAN_LA = "nguoi_la"
DEBUG = False


def _vector(mat_bgr):
    """Embedding SFace da chuan hoa L2, hoac None."""
    from dac_trung import trich_vector
    emb = trich_vector(mat_bgr)
    if emb is None:
        return None
    emb = np.asarray(emb, dtype=np.float32).reshape(-1)
    n = np.linalg.norm(emb)
    return emb / n if n > 1e-12 else None


# ---------------- SVM + Cosine ----------------
def nap_svm():
    from dac_trung import nap_sface
    p = MODEL_FILES["svm"]
    if not os.path.exists(p):
        raise FileNotFoundError(f"Chua co model SVM: {p}\nHay chay train_svm.py.")
    b = joblib.load(p)
    if not (isinstance(b, dict) and "centroids" in b and "class_names" in b):
        raise SystemExit("Model SVM khong hop le hoac la model HOG cu. Hay train lai bang train_svm.py.")
    nap_sface()
    return {"loai": "svm", "bundle": b}


def phan_loai_svm(mo, mat_bgr):
    """Tra ve (ten, cosine) neu nhan ra, (nguoi_la, cosine) neu khong."""
    b = mo.get("bundle", mo)
    emb = _vector(mat_bgr)
    if emb is None:
        return NHAN_LA, 0.0
    xs = b["model"].predict_proba(emb.reshape(1, -1))[0]
    i = int(np.argmax(xs))
    ten, p = b["class_names"][i], float(xs[i])
    cs = b["centroids"]
    cos_ten = float(emb @ cs[ten]) if ten in cs else 0.0
    cos_max = max((float(emb @ v) for v in cs.values()), default=0.0)
    ok = (ten != b.get("unknown_label", "UNKNOWN")
          and p >= float(b.get("svm_conf", 0.80))
          and cos_ten >= float(b.get("cos_thr", 0.42)))
    if DEBUG:
        print(f"[SVM] Raw:{ten} | SVM:{p*100:.1f}% | Cos:{cos_ten:.3f} | "
              f"CosGanNhat:{cos_max:.3f} -> {'KNOWN' if ok else 'UNKNOWN'}")
    return (ten, cos_ten) if ok else (NHAN_LA, cos_ten if ten in cs else cos_max)


# ---------------- KNN + Cosine Distance ----------------
def nap_knn():
    from dac_trung import nap_sface
    p = MODEL_FILES["knn"]
    if not os.path.exists(p):
        raise FileNotFoundError(f"Chua co model KNN: {p}\nHay chay models/train_knn_sface.py.")
    with np.load(p, allow_pickle=False) as d:
        g = np.asarray(d["gallery_embeddings"], dtype=np.float32)
        thr, k = float(d["threshold"]), int(d["k_neighbors"])
    if g.ndim != 2 or g.shape[1] != 128 or len(g) == 0:
        raise SystemExit("Gallery KNN rong hoac khong phai embedding SFace 128 chieu.")
    n = np.linalg.norm(g, axis=1, keepdims=True)
    if k < 1 or np.any(n < 1e-12):
        raise SystemExit("Gallery hoac K_NEIGHBORS khong hop le.")
    nap_sface()
    print(f"[KNN] Gallery: {len(g)} embedding | K={k} | Threshold={thr:.6f}")
    return {"loai": "knn", "gallery": g / n, "threshold": thr, "k": min(k, len(g))}


def phan_loai_knn(mo, mat_bgr):
    """Trung binh K cosine distance gan nhat <= threshold -> nguoi_quen."""
    emb = _vector(mat_bgr)
    if emb is None or emb.shape[0] != 128:
        return NHAN_LA, 0.0
    k = mo["k"]
    d = np.clip(1.0 - mo["gallery"] @ emb, 0.0, 2.0)
    tb = float(np.mean(np.partition(d, k - 1)[:k]))
    ok = tb <= mo["threshold"]
    if DEBUG:
        print(f"[KNN] Distance:{tb:.4f} | Similarity:{1-tb:.4f} | "
              f"Threshold:{mo['threshold']:.4f} -> {'KNOWN' if ok else 'UNKNOWN'}")
    return ("nguoi_quen" if ok else NHAN_LA), 1.0 - tb


# ---------------- Chon model / bo phieu / log ----------------
def nap_model(loai):
    if loai == "svm":
        return nap_svm()
    if loai == "knn":
        return nap_knn()
    raise ValueError(f"Model khong duoc ho tro: {loai}")


def phan_loai(mo, mat_bgr):
    return (phan_loai_svm if mo["loai"] == "svm" else phan_loai_knn)(mo, mat_bgr)


def bo_phieu(lich_su):
    """Tra ve ("quen", ten) | ("la", nguoi_la) | ("cho", "")."""
    if len(lich_su) < SO_KHUNG_BO_PHIEU:
        return "cho", ""
    ten, so = Counter(lich_su).most_common(1)[0]
    if so < SO_PHIEU_CAN:
        return "cho", ""
    return ("la", NHAN_LA) if ten == NHAN_LA else ("quen", ten)


def gui_lenh(ket_luan, ten):
    """Hien chi in lenh, chua dieu khien khoa vat ly."""
    print(f"[LENH] {'OPEN' if ket_luan == 'quen' else 'DENY'} ({ten})")


def ghi_log(ket_luan, ten, do_tin):
    os.makedirs(LOG_DIR, exist_ok=True)
    moi = not os.path.exists(LOG_CSV)
    with open(LOG_CSV, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        if moi:
            w.writerow(["thoi_gian", "ket_qua", "ten", "do_tin"])
        w.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), ket_luan, ten, f"{do_tin:.3f}"])


# ---------------- Chuong trinh chinh ----------------
def main():
    global DEBUG
    ap = argparse.ArgumentParser(description="Nhan dien khuon mat SVM hoac KNN + SFace.")
    ap.add_argument("--model", choices=("svm", "knn"), default="svm")
    ap.add_argument("--debug", action="store_true", help="In chi tiet tung khung")
    a = ap.parse_args()
    DEBUG = a.debug

    try:
        mo = nap_model(a.model)
    except FileNotFoundError as e:
        raise SystemExit(str(e)) from e
    print(f"Da nap model: {mo['loai'].upper()} | m = doi model, q = thoat")

    cam = Camera()
    ls = deque(maxlen=SO_KHUNG_BO_PHIEU)
    lan_ghi, lan_anh_la, kl_cu, khung_cu, hien = {}, 0, "cho", -1, None

    while True:
        frame = cam.lay()
        if frame is None:
            cv2.waitKey(100)
            continue

        if cam.so_khung != khung_cu:             # chi xu ly khung hinh moi
            khung_cu, hien = cam.so_khung, frame.copy()
            box = mat_lon_nhat(tim_mat(frame))
            nhan, mau, do_tin = "KHONG THAY MAT", (200, 200, 200), 0.0

            if box is None or box[2] < MIN_FACE_WIDTH:
                ls.clear()
                kl_cu = "cho"
                if box is not None:
                    nhan, mau = f"QUA XA ({box[2]}px)", (0, 165, 255)
            else:
                ten, do_tin = phan_loai(mo, cat_mat(frame, box))
                ls.append(ten)
                kl, ten_kl = bo_phieu(ls)
                if kl == "quen":
                    nhan = "NGUOI QUEN" if mo["loai"] == "knn" else f"NGUOI QUEN: {ten_kl}"
                    mau = (0, 200, 0)
                elif kl == "la":
                    nhan, mau = "NGUOI LA", (0, 0, 255)
                else:
                    nhan, mau = "DANG XAC DINH...", (0, 200, 255)

                if kl != "cho":
                    t = time.time()
                    if kl != kl_cu:
                        gui_lenh(kl, ten_kl)
                    if t - lan_ghi.get(kl, 0) > GIAY_GIUA_2_LAN_GHI:
                        ghi_log(kl, ten_kl, do_tin)
                        lan_ghi[kl] = t
                    if kl == "la" and t - lan_anh_la > GIAY_GIUA_2_ANH_LA:
                        luu_anh(os.path.join(ANH_LA_DIR, f"la_{int(t*1000)}.jpg"), frame)
                        lan_anh_la = t
                kl_cu = kl

            if box is not None:
                x, y, w, h = box
                cv2.rectangle(hien, (x, y), (x + w, y + h), mau, 2)
            cv2.putText(hien, f"{nhan} ({do_tin:.2f})", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, mau, 2)
            cv2.putText(hien, f"MODEL: {mo['loai'].upper()} | M: DOI MODEL | Q: THOAT", (10, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

        if hien is not None:
            cv2.imshow("Nhan dien khuon mat", hien)

        key = cv2.waitKey(30) & 0xFF
        if key == ord("q"):
            break
        if key == ord("m"):                      # doi SVM <-> KNN
            try:
                mo = nap_model("knn" if mo["loai"] == "svm" else "svm")
                ls.clear()
                kl_cu = "cho"
                print(f"Da chuyen sang model {mo['loai'].upper()}.")
            except FileNotFoundError as e:
                print(e)

    cam.dung()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()