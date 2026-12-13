
# -*- coding: utf-8 -*-
"""
TRAIN KNN + SFACE - PHAN LOAI KHUON MAT KNOWN / UNKNOWN

Pipeline:
    Image -> YuNet -> SFace -> Embedding 128D
          -> KNN + Cosine Distance -> KNOWN / UNKNOWN

Dataset:
    dataset/
        KNOWN/
            person1/
                image1.jpg
                image2.jpg

        UNKNOWN/
            person2/
                image1.jpg
            person3/
                image1.jpg

Run:
    python models/train_knn_sface.py

Output:
    models/mat_knn_sface.npz
"""

from pathlib import Path
from collections import Counter
import random
import shutil
import tempfile

import cv2
import numpy as np

from PIL import Image


# =========================================================
# 1. CONFIGURATION - CHI CHINH SUA TAI DAY
# =========================================================

# ---------- Project paths ----------

ROOT_DIR = Path(__file__).resolve().parent.parent

DATASET_DIR = Path(
    r"E:\đồ án iot\filecode\chỉnh sửa\dataset"
)

YUNET_MODEL_PATH = (
    ROOT_DIR / r"E:\đồ án iot\filecode\chỉnh sửa\face_detection_yunet_2023mar.onnx"
)

SFACE_MODEL_PATH = (
    ROOT_DIR / r"E:\đồ án iot\filecode\chỉnh sửa\face_recognition_sface_2021dec.onnx"
)

MODEL_PATH = (
    ROOT_DIR / "models" / "mat_knn_sface.npz"
)


# ---------- Dataset split ----------

TRAIN_RATIO = 0.70
VALIDATION_RATIO = 0.15
TEST_RATIO = 0.15


# ---------- YuNet parameters ----------

YUNET_SCORE_THRESHOLD = 0.60
YUNET_NMS_THRESHOLD = 0.30
YUNET_TOP_K = 5000

MIN_FACE_SIZE = 40


# ---------- KNN parameters ----------

K_NEIGHBORS = 5

# Muc FAR toi da cho phep tren Validation.
# 0.01 = 1%
MAX_VALIDATION_FAR = 0.01


# ---------- Device ----------

# OpenCV SFace/YuNet mac dinh chay tren CPU
# Code nay su dung CPU de dam bao tuong thich.


# ---------- Reproducibility ----------

RANDOM_SEED = 42


# ---------- Image extensions ----------

SUPPORTED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".webp"
}


# ---------- Labels ----------

LABELS = {
    "UNKNOWN": 0,
    "KNOWN": 1
}


# =========================================================
# 2. INITIALIZATION
# =========================================================

def set_seed():

    random.seed(RANDOM_SEED)
    np.random.seed(RANDOM_SEED)


def check_config():

    if not DATASET_DIR.is_dir():
        raise SystemExit(
            f"Khong tim thay dataset: {DATASET_DIR}"
        )

    if not YUNET_MODEL_PATH.is_file():
        raise SystemExit(
            f"Khong tim thay YuNet ONNX: {YUNET_MODEL_PATH}"
        )

    if not SFACE_MODEL_PATH.is_file():
        raise SystemExit(
            f"Khong tim thay SFace ONNX: {SFACE_MODEL_PATH}"
        )

    if abs(
        TRAIN_RATIO + VALIDATION_RATIO + TEST_RATIO - 1.0
    ) > 1e-6:

        raise ValueError(
            "Tong TRAIN_RATIO + VALIDATION_RATIO + TEST_RATIO phai bang 1."
        )

    if min(
        TRAIN_RATIO,
        VALIDATION_RATIO,
        TEST_RATIO
    ) <= 0:

        raise ValueError(
            "Cac ty le chia dataset phai lon hon 0."
        )

    if K_NEIGHBORS < 1:
        raise ValueError("K_NEIGHBORS phai >= 1.")

    if not 0 <= MAX_VALIDATION_FAR <= 1:
        raise ValueError("MAX_VALIDATION_FAR phai nam trong [0, 1].")


# =========================================================
# 3. LOAD YUNET + SFACE
# =========================================================

def get_opencv_safe_path(model_path):

    """
    Sao chep ONNX sang duong dan ASCII de tranh loi
    OpenCV khi duong dan Windows co tieng Viet.
    """

    model_path = Path(model_path)

    temp_dir = (
        Path(tempfile.gettempdir())
        / "smartdoor_onnx"
    )

    temp_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    safe_path = temp_dir / model_path.name

    shutil.copy2(
        model_path,
        safe_path
    )

    return str(safe_path)


def load_models():

    print("\nLoading YuNet and SFace...")

    yunet_path = get_opencv_safe_path(
        YUNET_MODEL_PATH
    )

    sface_path = get_opencv_safe_path(
        SFACE_MODEL_PATH
    )

    detector = cv2.FaceDetectorYN_create(
        yunet_path,
        "",
        (320, 240),
        YUNET_SCORE_THRESHOLD,
        YUNET_NMS_THRESHOLD,
        YUNET_TOP_K
    )

    recognizer = cv2.FaceRecognizerSF_create(
        sface_path,
        ""
    )

    print("YuNet loaded successfully.")
    print("SFace loaded successfully.")

    return detector, recognizer


# =========================================================
# 4. FACE DETECTION + SFACE EMBEDDING
# =========================================================

def read_image(path):

    """
    Doc anh bang PIL de ho tro duong dan Windows co dau.
    Tra ve anh BGR cho OpenCV.
    """

    try:

        image = Image.open(path).convert("RGB")

        image = np.asarray(
            image,
            dtype=np.uint8
        )

        image = cv2.cvtColor(
            image,
            cv2.COLOR_RGB2BGR
        )

        return image

    except Exception:

        return None


def extract_embedding(
    image,
    detector,
    recognizer
):

    """
    1. YuNet phat hien khuon mat.
    2. Chon khuon mat lon nhat.
    3. SFace alignCrop.
    4. SFace feature -> embedding 128D.
    5. L2 normalize.
    """

    if image is None:
        return None

    height, width = image.shape[:2]

    detector.setInputSize(
        (width, height)
    )

    _, faces = detector.detect(image)

    if faces is None or len(faces) == 0:
        return None

    # Chon khuon mat co dien tich lon nhat
    face = max(
        faces,
        key=lambda item: item[2] * item[3]
    )

    face_width = float(face[2])
    face_height = float(face[3])

    if min(face_width, face_height) < MIN_FACE_SIZE:
        return None

    # Can chinh khuon mat
    aligned_face = recognizer.alignCrop(
        image,
        face
    )

    # Trich xuat embedding
    feature = recognizer.feature(
        aligned_face
    )

    feature = np.asarray(
        feature,
        dtype=np.float32
    ).reshape(-1)

    # L2 normalization
    norm = np.linalg.norm(feature)

    if norm < 1e-12:
        return None

    feature = feature / norm

    return feature.astype(np.float32)


# =========================================================
# 5. COLLECT DATASET
# =========================================================

def collect_images():

    items = []

    for class_name, label in LABELS.items():

        class_dir = next(
            (
                path
                for path in DATASET_DIR.iterdir()
                if path.is_dir()
                and path.name.casefold() == class_name.casefold()
            ),
            None
        )

        if class_dir is None:

            raise SystemExit(
                f"Khong tim thay thu muc {class_name}"
            )

        images = [
            path
            for path in sorted(class_dir.rglob("*"))
            if path.is_file()
            and path.suffix.lower() in SUPPORTED_EXTENSIONS
        ]

        for path in images:

            relative = path.relative_to(class_dir)

            # Ten nguoi lay tu thu muc con
            if len(relative.parts) >= 2:
                person = relative.parts[0]
            else:
                person = "__root__"

            items.append({
                "path": path,
                "label": label,
                "person": person
            })

    counts = Counter(
        item["label"] for item in items
    )

    for label, name in [
        (0, "UNKNOWN"),
        (1, "KNOWN")
    ]:

        if counts[label] < 3:

            raise SystemExit(
                f"Lop {name} can it nhat 3 anh."
            )

    return items


# =========================================================
# 6. SPLIT DATASET
# =========================================================

def split_image_group(samples, rng):

    """
    Chia anh theo ty le.
    """

    samples = samples.copy()

    rng.shuffle(samples)

    total = len(samples)

    n_train = max(
        1,
        round(total * TRAIN_RATIO)
    )

    n_val = max(
        1,
        round(total * VALIDATION_RATIO)
    )

    n_test = total - n_train - n_val

    if n_test < 1:

        n_test = 1
        n_train -= 1

    if n_train < 1 or n_val < 1:

        raise SystemExit(
            "Khong du anh de chia Train/Validation/Test."
        )

    train = samples[:n_train]

    val = samples[
        n_train:n_train + n_val
    ]

    test = samples[
        n_train + n_val:
    ]

    return train, val, test


def split_dataset(items):

    rng = random.Random(RANDOM_SEED)

    train_items = []
    val_items = []
    test_items = []

    for label, class_name in [
        (0, "UNKNOWN"),
        (1, "KNOWN")
    ]:

        samples = [
            item
            for item in items
            if item["label"] == label
        ]

        # UNKNOWN co the chia theo tung nguoi
        # de han che viec cung mot nguoi xuat hien
        # trong ca Validation va Test.

        if label == LABELS["UNKNOWN"]:

            people = {}

            for item in samples:

                people.setdefault(
                    item["person"],
                    []
                ).append(item)

            if len(people) >= 3:

                person_names = list(people.keys())

                rng.shuffle(person_names)

                n_people = len(person_names)

                n_train = max(
                    1,
                    round(n_people * TRAIN_RATIO)
                )

                n_val = max(
                    1,
                    round(n_people * VALIDATION_RATIO)
                )

                n_test = (
                    n_people - n_train - n_val
                )

                if n_test < 1:

                    n_test = 1
                    n_train -= 1

                if n_train >= 1:

                    train_people = person_names[:n_train]

                    val_people = person_names[
                        n_train:n_train + n_val
                    ]

                    test_people = person_names[
                        n_train + n_val:
                    ]

                    train_part = [
                        item
                        for person in train_people
                        for item in people[person]
                    ]

                    val_part = [
                        item
                        for person in val_people
                        for item in people[person]
                    ]

                    test_part = [
                        item
                        for person in test_people
                        for item in people[person]
                    ]

                else:

                    train_part, val_part, test_part = (
                        split_image_group(samples, rng)
                    )

            else:

                print(
                    "\nCanh bao: UNKNOWN co duoi 3 nhom nguoi."
                )

                print(
                    "UNKNOWN se duoc chia theo anh, co the co rui ro trung nguoi giua cac tap."
                )

                train_part, val_part, test_part = (
                    split_image_group(samples, rng)
                )

        else:

            train_part, val_part, test_part = (
                split_image_group(samples, rng)
            )

        train_items.extend(train_part)
        val_items.extend(val_part)
        test_items.extend(test_part)

    rng.shuffle(train_items)
    rng.shuffle(val_items)
    rng.shuffle(test_items)

    return train_items, val_items, test_items


def print_dataset_info(
    train_items,
    val_items,
    test_items
):

    total = (
        len(train_items)
        + len(val_items)
        + len(test_items)
    )

    print("\n" + "=" * 60)
    print("                 DATASET INFORMATION")
    print("=" * 60)

    for name, data in [
        ("TRAIN", train_items),
        ("VALIDATION", val_items),
        ("TEST", test_items)
    ]:

        counts = Counter(
            item["label"] for item in data
        )

        percentage = (
            len(data) / max(total, 1) * 100
        )

        print(
            f"\n{name}: {len(data)} anh ({percentage:.2f}%)"
        )

        print(
            f"  UNKNOWN: {counts[0]} anh"
        )

        print(
            f"  KNOWN  : {counts[1]} anh"
        )

    print("\n" + "-" * 60)
    print(f"TONG SO ANH: {total}")
    print("=" * 60)


# =========================================================
# 7. EXTRACT ALL EMBEDDINGS
# =========================================================

def extract_dataset_embeddings(
    items,
    detector,
    recognizer,
    dataset_name
):

    embeddings = []
    labels = []
    paths = []

    failed = []

    print(
        f"\nExtracting embeddings: {dataset_name}"
    )

    total = len(items)

    for index, item in enumerate(items, start=1):

        path = item["path"]
        label = item["label"]

        image = read_image(path)

        feature = extract_embedding(
            image,
            detector,
            recognizer
        )

        if feature is None:

            failed.append(path)

            print(
                f"[SKIP] Khong tim thay khuon mat: {path.name}"
            )

            continue

        embeddings.append(feature)
        labels.append(label)
        paths.append(str(path))

        if index % 20 == 0 or index == total:

            print(
                f"Progress: {index}/{total}"
            )

    if not embeddings:

        raise RuntimeError(
            f"Khong trich xuat duoc embedding cho {dataset_name}."
        )

    embeddings = np.asarray(
        embeddings,
        dtype=np.float32
    )

    labels = np.asarray(
        labels,
        dtype=np.int64
    )

    print(
        f"\n{dataset_name}:"
    )

    print(
        f"  Thanh cong: {len(embeddings)}"
    )

    print(
        f"  That bai  : {len(failed)}"
    )

    counts = Counter(labels.tolist())

    print(
        f"  UNKNOWN   : {counts[0]}"
    )

    print(
        f"  KNOWN     : {counts[1]}"
    )

    return embeddings, labels, paths


# =========================================================
# 8. KNN + COSINE DISTANCE
# =========================================================

def cosine_distances(
    query_embedding,
    gallery_embeddings
):

    """
    Cosine Distance = 1 - Cosine Similarity.

    Embeddings da duoc L2 normalize.
    """

    similarities = np.dot(
        gallery_embeddings,
        query_embedding
    )

    distances = 1.0 - similarities

    distances = np.clip(
        distances,
        0.0,
        2.0
    )

    return distances


def knn_distance(
    query_embedding,
    gallery_embeddings,
    k
):

    """
    Lay K embedding gan nhat trong Gallery.

    Diem KNN = trung binh Cosine Distance
    cua K hang xom gan nhat.

    Distance cang nho -> cang giong nguoi quen.
    """

    distances = cosine_distances(
        query_embedding,
        gallery_embeddings
    )

    k = min(
        k,
        len(distances)
    )

    nearest = np.partition(
        distances,
        k - 1
    )[:k]

    return float(
        np.mean(nearest)
    )


def calculate_distances(
    query_embeddings,
    gallery_embeddings
):

    results = []

    for embedding in query_embeddings:

        distance = knn_distance(
            embedding,
            gallery_embeddings,
            K_NEIGHBORS
        )

        results.append(distance)

    return np.asarray(
        results,
        dtype=np.float32
    )


# =========================================================
# 9. CALIBRATE THRESHOLD USING VALIDATION
# =========================================================

def calculate_far_frr(
    labels,
    distances,
    threshold
):

    # Distance <= threshold -> KNOWN
    predicted = (
        distances <= threshold
    ).astype(int)

    unknown_mask = labels == LABELS["UNKNOWN"]
    known_mask = labels == LABELS["KNOWN"]

    unknown_total = int(
        np.sum(unknown_mask)
    )

    known_total = int(
        np.sum(known_mask)
    )

    false_accept = int(
        np.sum(
            predicted[unknown_mask] == LABELS["KNOWN"]
        )
    )

    false_reject = int(
        np.sum(
            predicted[known_mask] == LABELS["UNKNOWN"]
        )
    )

    far = (
        false_accept / unknown_total
        if unknown_total > 0
        else 0.0
    )

    frr = (
        false_reject / known_total
        if known_total > 0
        else 0.0
    )

    return far, frr


def calibrate_threshold(
    val_labels,
    val_distances
):

    """
    Chon threshold tren Validation.

    Uu tien:
        1. FAR <= MAX_VALIDATION_FAR
        2. FRR thap nhat

    Khong su dung Test de chon threshold.
    """

    candidates = np.unique(
        np.concatenate([
            np.array([0.0]),
            val_distances,
            np.array([float(np.max(val_distances)) + 1e-8])
        ])
    )

    feasible = []

    for threshold in candidates:

        far, frr = calculate_far_frr(
            val_labels,
            val_distances,
            float(threshold)
        )

        if far <= MAX_VALIDATION_FAR:

            feasible.append(
                (frr, far, float(threshold))
            )

    if feasible:

        # FRR thap nhat, sau do FAR thap nhat
        best = min(
            feasible,
            key=lambda item: (
                item[0],
                item[1],
                -item[2]
            )
        )

    else:

        # Neu khong co threshold dat FAR muc tieu,
        # chon threshold co FAR thap nhat.
        best = min(
            (
                calculate_far_frr(
                    val_labels,
                    val_distances,
                    float(threshold)
                )[0],
                calculate_far_frr(
                    val_labels,
                    val_distances,
                    float(threshold)
                )[1],
                float(threshold)
            )
            for threshold in candidates
        )

        best = (
            best[1],
            best[0],
            best[2]
        )

    best_frr, best_far, best_threshold = best

    print("\n" + "=" * 60)
    print("             VALIDATION THRESHOLD")
    print("=" * 60)

    print(
        f"K Neighbors       : {K_NEIGHBORS}"
    )

    print(
        f"Target Validation FAR: {MAX_VALIDATION_FAR * 100:.2f}%"
    )

    print(
        f"Selected Threshold: {best_threshold:.6f}"
    )

    print(
        f"Validation FAR    : {best_far * 100:.2f}%"
    )

    print(
        f"Validation FRR    : {best_frr * 100:.2f}%"
    )

    print("=" * 60)

    return best_threshold


# =========================================================
# 10. PREDICTION
# =========================================================

def predict_embeddings(
    embeddings,
    gallery_embeddings,
    threshold
):

    distances = calculate_distances(
        embeddings,
        gallery_embeddings
    )

    predictions = (
        distances <= threshold
    ).astype(int)

    return predictions, distances


# =========================================================
# 11. EVALUATION
# =========================================================

def evaluate_test(
    actual,
    predicted
):

    # Rows: Actual
    # Columns: Predicted
    # Order: UNKNOWN (0), KNOWN (1)

    confusion = np.zeros(
        (2, 2),
        dtype=int
    )

    for true_label, pred_label in zip(
        actual,
        predicted
    ):

        confusion[
            true_label,
            pred_label
        ] += 1

    tn = confusion[0, 0]
    fp = confusion[0, 1]
    fn = confusion[1, 0]
    tp = confusion[1, 1]

    total = tn + fp + fn + tp

    accuracy = (
        (tn + tp) / total
        if total > 0
        else 0.0
    )

    precision = (
        tp / (tp + fp)
        if tp + fp > 0
        else 0.0
    )

    recall = (
        tp / (tp + fn)
        if tp + fn > 0
        else 0.0
    )

    f1 = (
        2 * precision * recall
        / (precision + recall)
        if precision + recall > 0
        else 0.0
    )

    # Nguoi la bi nhan nham thanh nguoi quen
    far = (
        fp / (fp + tn)
        if fp + tn > 0
        else 0.0
    )

    # Nguoi quen bi nhan nham thanh nguoi la
    frr = (
        fn / (fn + tp)
        if fn + tp > 0
        else 0.0
    )

    print("\n" + "=" * 60)
    print("                  TEST RESULTS")
    print("=" * 60)

    print("\nCONFUSION MATRIX")
    print("                 Predicted")
    print("                 UNKNOWN  KNOWN")

    print(
        f"Actual UNKNOWN   {tn:7d}  {fp:5d}"
    )

    print(
        f"Actual KNOWN     {fn:7d}  {tp:5d}"
    )

    print("\nCLASSIFICATION METRICS")

    print(
        f"Accuracy  : {accuracy:.4f} ({accuracy * 100:.2f}%)"
    )

    print(
        f"Precision : {precision:.4f}"
    )

    print(
        f"Recall    : {recall:.4f}"
    )

    print(
        f"F1-score  : {f1:.4f}"
    )

    print(
        f"FAR       : {far:.4f} ({far * 100:.2f}%)"
    )

    print(
        f"FRR       : {frr:.4f} ({frr * 100:.2f}%)"
    )

    print("=" * 60)

    return {
        "accuracy": float(accuracy),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "far": float(far),
        "frr": float(frr),
        "confusion_matrix": confusion.tolist()
    }


# =========================================================
# 12. SAVE KNN GALLERY
# =========================================================

def save_model(
    gallery_embeddings,
    threshold,
    metrics
):

    MODEL_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Luu Gallery embeddings va cac tham so
    with open(MODEL_PATH, "wb") as file:

        np.savez_compressed(
            file,
            gallery_embeddings=gallery_embeddings,
            threshold=np.float32(threshold),
            k_neighbors=np.int32(K_NEIGHBORS),
            image_size=np.int32(128),
            embedding_size=np.int32(128),
            labels=LABELS,
            test_metrics=metrics
        )

    print("\n" + "=" * 60)
    print("                  SAVE MODEL")
    print("=" * 60)

    print(
        f"Gallery embeddings: {len(gallery_embeddings)}"
    )

    print(
        f"K Neighbors       : {K_NEIGHBORS}"
    )

    print(
        f"Threshold         : {threshold:.6f}"
    )

    print(
        f"Saved at          : {MODEL_PATH.resolve()}"
    )

    print("=" * 60)


# =========================================================
# 13. MAIN
# =========================================================

def main():

    set_seed()
    check_config()

    print("\nSMART DOOR - YUNET + SFACE + KNN")

    # 1. Load models
    detector, recognizer = load_models()

    # 2. Collect dataset
    items = collect_images()

    print(
        f"\nTotal dataset images: {len(items)}"
    )

    # 3. Split dataset
    train_items, val_items, test_items = split_dataset(
        items
    )

    print_dataset_info(
        train_items,
        val_items,
        test_items
    )

    # 4. Extract embeddings
    train_embeddings, train_labels, _ = (
        extract_dataset_embeddings(
            train_items,
            detector,
            recognizer,
            "TRAIN"
        )
    )

    val_embeddings, val_labels, _ = (
        extract_dataset_embeddings(
            val_items,
            detector,
            recognizer,
            "VALIDATION"
        )
    )

    test_embeddings, test_labels, _ = (
        extract_dataset_embeddings(
            test_items,
            detector,
            recognizer,
            "TEST"
        )
    )

    # 5. Build Gallery using KNOWN training embeddings only
    gallery_embeddings = train_embeddings[
        train_labels == LABELS["KNOWN"]
    ]

    if len(gallery_embeddings) == 0:

        raise RuntimeError(
            "Gallery rong. Khong co embedding KNOWN trong Train."
        )

    print("\n" + "=" * 60)
    print("                  KNN GALLERY")
    print("=" * 60)

    print(
        f"Registered embeddings: {len(gallery_embeddings)}"
    )

    print(
        f"K Neighbors          : {min(K_NEIGHBORS, len(gallery_embeddings))}"
    )

    print("=" * 60)

    # 6. Validation distances
    val_distances = calculate_distances(
        val_embeddings,
        gallery_embeddings
    )

    # 7. Calibrate threshold from Validation
    threshold = calibrate_threshold(
        val_labels,
        val_distances
    )

    # 8. Test prediction
    print("\nEvaluating on independent TEST set...")

    test_predictions, test_distances = predict_embeddings(
        test_embeddings,
        gallery_embeddings,
        threshold
    )

    # 9. Test metrics
    metrics = evaluate_test(
        test_labels,
        test_predictions
    )

    # 10. Save Gallery
    save_model(
        gallery_embeddings,
        threshold,
        metrics
    )

    print("\nHOAN TAT KNN + SFACE.")


if __name__ == "__main__":
    main()
