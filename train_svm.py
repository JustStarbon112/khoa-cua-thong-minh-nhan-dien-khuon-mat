
# -*- coding: utf-8 -*-
"""YuNet + SFace + SVM RBF
Chia Train / Validation / Test theo NHOM, in Confusion Matrix.
"""

import hashlib
import re
import warnings
from collections import Counter
from pathlib import Path

import joblib
import numpy as np

from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)

from dac_trung import trich_vector, doc_anh

warnings.filterwarnings("ignore", category=FutureWarning)

# ========================= CAU HINH =========================

ROOT = Path(__file__).resolve().parent
DATASET = ROOT / "dataset"
MODEL_PATH = ROOT / "models" / "mat_svm.joblib"

EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
UNKNOWN = "UNKNOWN"

GIAY_TACH_PHIEN = 1800

FAR_MUC_TIEU = 0.01

LUOI_SVM = (0.5, 0.6, 0.7, 0.8, 0.9)
LUOI_COS = tuple(round(float(c), 2) for c in np.arange(0.42, 0.70, 0.02))

RANDOM_STATE = 42


# ========================= 1. DOC DATASET =========================

def chia_phien(nguoi, files):
    ts = []

    for f in files:
        m = re.search(r"_(\d{12,})\.", f.name)
        ts.append(int(m.group(1)) / 1000 if m else None)

    phien = 0
    nhom = []

    for i in range(len(files)):
        if (
            i
            and ts[i] is not None
            and ts[i - 1] is not None
            and ts[i] - ts[i - 1] > GIAY_TACH_PHIEN
        ):
            phien += 1

        nhom.append(phien)

    if len(set(nhom)) < 2:
        n = len(files)

        if n < 3:
            raise SystemExit(
                f"{nguoi}: Can it nhat 3 anh de chia nhom."
            )

        nhom = [min(2, i * 3 // n) for i in range(n)]

        print(
            f"  [{nguoi}] Chi 1 phien chup -> chia 3 khoi lien tiep"
        )

    return [f"KNOWN/{nguoi}/s{p}" for p in nhom]


def liet_ke_anh():
    muc = []
    da_thay = set()
    so_trung = 0

    for loai in ("KNOWN", "UNKNOWN"):
        goc = DATASET / loai

        if not goc.exists():
            raise SystemExit(f"Khong tim thay: {goc}")

        theo_nguoi = {}

        for p in sorted(goc.rglob("*")):
            if not (p.is_file() and p.suffix.lower() in EXT):
                continue

            phan = p.relative_to(goc).parts

            if loai == "KNOWN":
                if len(phan) < 2:
                    raise SystemExit(
                        f"Anh KNOWN phai nam trong thu muc ten nguoi: {p}"
                    )
                nguoi = phan[0]
            else:
                nguoi = phan[0] if len(phan) > 1 else "_goc"

            md5 = hashlib.md5(p.read_bytes()).hexdigest()

            if md5 in da_thay:
                so_trung += 1
                continue

            da_thay.add(md5)
            theo_nguoi.setdefault(nguoi, []).append(p)

        for nguoi, files in theo_nguoi.items():
            if loai == "UNKNOWN":
                muc += [
                    (str(f), UNKNOWN, f"UNKNOWN/{nguoi}")
                    for f in files
                ]
            else:
                muc += [
                    (str(f), nguoi, g)
                    for f, g in zip(files, chia_phien(nguoi, files))
                ]

    print(f"Anh trung da bo: {so_trung}")

    return muc


# ========================= 2. TRICH XUAT SFACE =========================

def trich_tat_ca(muc):
    X, ten, nhom = [], [], []
    loi = Counter()

    for duong_dan, ten_lop, g in muc:
        anh = doc_anh(duong_dan)
        vec = None if anh is None else trich_vector(anh)

        if vec is None:
            loi[g] += 1
            continue

        X.append(vec)
        ten.append(ten_lop)
        nhom.append(g)

    if loi:
        print("Anh khong trich xuat duoc:", dict(loi))

    return (
        np.asarray(X, dtype=np.float32),
        np.asarray(ten),
        np.asarray(nhom),
    )


# ========================= 3. CHIA TRAIN / VAL / TEST =========================

def chia_du_lieu(ten, nhom):
    """
    Chia theo nhom, khong tach anh cung nhom vao nhieu tap.

    Moi lop can it nhat 3 nhom:
    - 1 nhom Train
    - 1 nhom Validation
    - 1 nhom Test

    Neu co nhieu nhom hon, uu tien phan bo gan 70/15/15.
    """

    rng = np.random.default_rng(RANDOM_STATE)

    tap = {
        "train": [],
        "val": [],
        "test": [],
    }

    for lop in sorted(set(ten)):
        nhom_lop = sorted(set(nhom[ten == lop]))

        if len(nhom_lop) < 3:
            raise SystemExit(
                f"Lop {lop} chi co {len(nhom_lop)} nhom. "
                "Can it nhat 3 nhom de chia Train/Val/Test."
            )

        rng.shuffle(nhom_lop)

        n = len(nhom_lop)

        if n == 3:
            n_train, n_val, n_test = 1, 1, 1
        else:
            n_train = max(1, round(n * 0.70))
            n_val = max(1, round(n * 0.15))
            n_test = n - n_train - n_val

            if n_test < 1:
                n_train -= 1
                n_test = 1

        tap["train"].extend(nhom_lop[:n_train])
        tap["val"].extend(nhom_lop[n_train:n_train + n_val])
        tap["test"].extend(nhom_lop[n_train + n_val:])

    idx_train = np.where(np.isin(nhom, tap["train"]))[0]
    idx_val = np.where(np.isin(nhom, tap["val"]))[0]
    idx_test = np.where(np.isin(nhom, tap["test"]))[0]

    return idx_train, idx_val, idx_test


# ========================= 4. MODEL =========================

def tao_model():
    return make_pipeline(
        StandardScaler(),
        SVC(
            kernel="rbf",
            C=2.0,
            gamma="scale",
            class_weight="balanced",
            probability=True,
            random_state=42,
        ),
    )


def tinh_centroid(X, ten):
    kq = {}

    for t in sorted(set(ten) - {UNKNOWN}):
        v = X[ten == t].mean(axis=0)
        norm = np.linalg.norm(v)

        if norm > 0:
            kq[t] = (v / norm).astype(np.float32)

    return kq


# ========================= 5. DU DOAN =========================

def du_doan(model, centroids, X, svm_thr, cos_thr):
    raw = model.predict(X)
    prob = model.predict_proba(X).max(axis=1)

    ket_qua = []

    for i in range(len(X)):
        lop = raw[i]

        if lop == UNKNOWN:
            ket_qua.append(UNKNOWN)
            continue

        cen = centroids.get(lop)

        if cen is None:
            ket_qua.append(UNKNOWN)
            continue

        cosine = float(X[i] @ cen)

        if prob[i] >= svm_thr and cosine >= cos_thr:
            ket_qua.append("KNOWN")
        else:
            ket_qua.append(UNKNOWN)

    return np.asarray(ket_qua)


# ========================= 6. DANH GIA =========================

def danh_gia(ten_that, du_doan_ten, tieu_de):
    """
    Confusion Matrix:
                 Pred UNKNOWN   Pred KNOWN
    Actual UNKNOWN
    Actual KNOWN
    """

    y_true = np.where(ten_that == UNKNOWN, UNKNOWN, "KNOWN")

    cm = confusion_matrix(
        y_true,
        du_doan_ten,
        labels=[UNKNOWN, "KNOWN"],
    )

    acc = accuracy_score(y_true, du_doan_ten)

    precision = precision_score(
        y_true,
        du_doan_ten,
        pos_label="KNOWN",
        zero_division=0,
    )

    recall = recall_score(
        y_true,
        du_doan_ten,
        pos_label="KNOWN",
        zero_division=0,
    )

    f1 = f1_score(
        y_true,
        du_doan_ten,
        pos_label="KNOWN",
        zero_division=0,
    )

    tn, fp, fn, tp = cm.ravel()

    far = fp / (fp + tn) if (fp + tn) else 0
    frr = fn / (fn + tp) if (fn + tp) else 0

    print(f"\n========== {tieu_de} ==========")

    print(f"Accuracy : {acc:.4f} ({acc:.2%})")
    print(f"Precision: {precision:.4f}")
    print(f"Recall   : {recall:.4f}")
    print(f"F1-score : {f1:.4f}")
    print(f"FAR      : {far:.4f} ({far:.2%})")
    print(f"FRR      : {frr:.4f} ({frr:.2%})")

    print("\nConfusion Matrix:")
    print("                 Pred UNKNOWN   Pred KNOWN")
    print(f"Actual UNKNOWN   {tn:10d}   {fp:10d}")
    print(f"Actual KNOWN     {fn:10d}   {tp:10d}")

    return far, frr


# ========================= 7. CHON NGUONG =========================

def chon_nguong(model, centroids, X_val, ten_val):
    ung_vien = []

    for s_thr in LUOI_SVM:
        for c_thr in LUOI_COS:
            pred = du_doan(
                model,
                centroids,
                X_val,
                s_thr,
                c_thr,
            )

            y_true = np.where(
                ten_val == UNKNOWN,
                UNKNOWN,
                "KNOWN",
            )

            cm = confusion_matrix(
                y_true,
                pred,
                labels=[UNKNOWN, "KNOWN"],
            )

            tn, fp, fn, tp = cm.ravel()

            far = fp / (fp + tn) if (fp + tn) else 0
            frr = fn / (fn + tp) if (fn + tp) else 0

            dat_far = far <= FAR_MUC_TIEU

            ung_vien.append(
                (
                    not dat_far,
                    far if not dat_far else 0,
                    frr,
                    s_thr,
                    c_thr,
                )
            )

    ung_vien.sort()

    return ung_vien[0][3], ung_vien[0][4]


# ========================= 8. MAIN =========================

def main():
    print("\n========== YUNET + SFACE + SVM RBF ==========")

    muc = liet_ke_anh()

    print("\n========== DATASET ==========")

    for lop in ("KNOWN", "UNKNOWN"):
        so_anh = sum(1 for _, t, _ in muc if (
            t == UNKNOWN if lop == "UNKNOWN" else t != UNKNOWN
        ))
        print(f"{lop}: {so_anh} anh")

    X, ten, nhom = trich_tat_ca(muc)

    if len(X) == 0:
        raise SystemExit("Khong trich xuat duoc vector.")

    if UNKNOWN not in set(ten) or len(set(ten) - {UNKNOWN}) == 0:
        raise SystemExit("Dataset phai co ca KNOWN va UNKNOWN.")

    print(f"\nTong vector hop le: {len(X)}")

    # Chia tap theo nhom
    idx_train, idx_val, idx_test = chia_du_lieu(ten, nhom)

    print("\n========== DATA SPLIT ==========")

    for ten_tap, idx in [
        ("TRAIN", idx_train),
        ("VALIDATION", idx_val),
        ("TEST", idx_test),
    ]:
        phan_tram = len(idx) / len(X) * 100

        n_known = np.sum(ten[idx] != UNKNOWN)
        n_unknown = np.sum(ten[idx] == UNKNOWN)

        print(
            f"{ten_tap:12s}: {len(idx):4d} vector "
            f"({phan_tram:.1f}%) | "
            f"KNOWN={n_known} | UNKNOWN={n_unknown}"
        )

    print("\nSo nhom:")
    print(f"Train      : {len(set(nhom[idx_train]))}")
    print(f"Validation : {len(set(nhom[idx_val]))}")
    print(f"Test       : {len(set(nhom[idx_test]))}")

    # Huấn luyện bằng Train
    model = tao_model().fit(X[idx_train], ten[idx_train])

    centroids_train = tinh_centroid(
        X[idx_train],
        ten[idx_train],
    )

    # Chọn ngưỡng bằng Validation
    svm_thr, cos_thr = chon_nguong(
        model,
        centroids_train,
        X[idx_val],
        ten[idx_val],
    )

    print("\n========== CHOSEN THRESHOLDS ==========")
    print(f"SVM threshold     : {svm_thr:.2f}")
    print(f"Cosine threshold  : {cos_thr:.2f}")

    # Đánh giá Validation
    pred_val = du_doan(
        model,
        centroids_train,
        X[idx_val],
        svm_thr,
        cos_thr,
    )

    danh_gia(
        ten[idx_val],
        pred_val,
        "VALIDATION RESULTS",
    )

    # Đánh giá Test độc lập
    pred_test = du_doan(
        model,
        centroids_train,
        X[idx_test],
        svm_thr,
        cos_thr,
    )

    danh_gia(
        ten[idx_test],
        pred_test,
        "FINAL TEST RESULTS",
    )

    # Train lại toàn bộ dữ liệu để lưu model triển khai
    final_model = tao_model().fit(X, ten)

    final_centroids = tinh_centroid(X, ten)

    bundle = {
        "model": final_model,
        "class_names": sorted(set(ten)),
        "centroids": final_centroids,
        "unknown_label": UNKNOWN,
        "svm_conf": float(svm_thr),
        "cos_thr": float(cos_thr),
        "feature": "YuNet + SFace 128d (L2)",
        "dataset": str(DATASET.resolve()),
    }

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, MODEL_PATH)

    print("\n========== SAVE MODEL ==========")
    print(f"Da luu: {MODEL_PATH}")
    print("Hoan tat!")


if __name__ == "__main__":
    main()
