# -*- coding: utf-8 -*-
"""Chuan hoa dataset khuon mat ve anh 160x160.

- Anh 160x160: xem la anh da crop, giu nguyen noi dung va sao chep sang output.
- Anh kich thuoc khac: dung YuNet/Haar trong khuon_mat.py de tim mat lon nhat,
  sau do cat_mat() voi le=0.15 va kich thuoc=160.
- Khong tim thay mat/khong doc duoc anh: bo qua va ghi vao crop_report.csv.

Can dat file nay cung thu muc voi khuon_mat.py va dac_trung.py.
"""

from __future__ import annotations

import argparse
import csv
import shutil
import sys
from pathlib import Path

import cv2

# Dung dung ham cat mat cua project de ket qua phu hop voi luc nhan dien.
try:
    import khuon_mat as km
except Exception as exc:
    raise SystemExit(
        "Khong import duoc khuon_mat.py. Hay dat crop_dataset_160.py cung thu muc "
        "voi khuon_mat.py va dac_trung.py, dong thoi cai du cac thu vien cua project.\n"
        f"Chi tiet: {type(exc).__name__}: {exc}"
    ) from exc

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
TARGET_SIZE = 160


def save_jpg(path: Path, image) -> None:
    """Luu JPG, ho tro duong dan Windows co dau."""
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, encoded = cv2.imencode(
        ".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), 95]
    )
    if not ok:
        raise RuntimeError("OpenCV khong ma hoa duoc anh JPG")
    encoded.tofile(str(path))


def is_inside(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Crop/resize dataset khuon mat thanh 160x160 va giu nguyen cay thu muc."
    )
    parser.add_argument("--input", default="dataset", help="Thu muc dataset goc (mac dinh: dataset)")
    parser.add_argument("--output", default="dataset_160", help="Thu muc ket qua (mac dinh: dataset_160)")
    args = parser.parse_args()

    input_root = Path(args.input).expanduser().resolve()
    output_root = Path(args.output).expanduser().resolve()

    if not input_root.is_dir():
        print(f"LOI: Khong tim thay thu muc dataset: {input_root}")
        return 1
    if input_root == output_root or is_inside(output_root, input_root):
        print("LOI: Thu muc output phai nam ben ngoai thu muc input.")
        return 1
    if output_root.exists() and any(output_root.iterdir()):
        print(f"LOI: Thu muc output da co du lieu: {output_root}")
        print("Hay doi ten/xoa thu muc output cu hoac chon ten output khac.")
        return 1

    files = sorted(
        p for p in input_root.rglob("*")
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    )
    if not files:
        print(f"Khong tim thay anh trong: {input_root}")
        return 1

    print(f"Dataset nguon : {input_root}")
    print(f"Dataset output: {output_root}")
    print(f"So anh tim thay: {len(files)}")
    if getattr(km, "_yunet", None) is None:
        print("CANH BAO: khuon_mat.py dang khong khoi tao duoc YuNet; ham tim_mat se dung Haar fallback.")
        print("De crop on dinh hon, hay dat face_detection_yunet_2023mar.onnx canh khuon_mat.py.")
    else:
        print("Bo phat hien: YuNet (tu khuon_mat.py)")

    copied = 0
    cropped = 0
    skipped_no_face = 0
    skipped_read = 0
    errors = 0
    report_rows = []

    for index, src in enumerate(files, start=1):
        relative = src.relative_to(input_root)
        # Chuan hoa tat ca file dau ra ve JPG de thong nhat dinh dang.
        dst = (output_root / relative).with_suffix(".jpg")

        try:
            image = km.doc_anh(str(src))
            if image is None:
                skipped_read += 1
                report_rows.append([str(relative), "SKIP_READ_ERROR", "", ""])
                print(f"[{index}/{len(files)}] BO QUA (khong doc duoc): {relative}")
                continue

            height, width = image.shape[:2]

            if (width, height) == (TARGET_SIZE, TARGET_SIZE):
                # Cac anh 160x160 trong dataset hien tai da la anh crop.
                face = image
                status = "COPIED_160x160"
                copied += 1
            else:
                faces = km.tim_mat(image)
                box = km.mat_lon_nhat(faces)
                if box is None:
                    skipped_no_face += 1
                    report_rows.append([
                        str(relative), "SKIP_NO_FACE", f"{width}x{height}", ""
                    ])
                    print(f"[{index}/{len(files)}] BO QUA (khong tim thay mat): {relative}")
                    continue

                face = km.cat_mat(image, box, le=0.15, kich_thuoc=TARGET_SIZE)
                status = "CROPPED_FACE"
                cropped += 1

            if face is None or face.size == 0 or face.shape[:2] != (TARGET_SIZE, TARGET_SIZE):
                errors += 1
                report_rows.append([str(relative), "ERROR_BAD_OUTPUT", f"{width}x{height}", ""])
                print(f"[{index}/{len(files)}] LOI kich thuoc dau ra: {relative}")
                continue

            save_jpg(dst, face)
            report_rows.append([
                str(relative), status, f"{width}x{height}", f"{TARGET_SIZE}x{TARGET_SIZE}"
            ])
            print(f"[{index}/{len(files)}] {status}: {relative}")

        except Exception as exc:
            errors += 1
            report_rows.append([str(relative), f"ERROR: {type(exc).__name__}: {exc}", "", ""])
            print(f"[{index}/{len(files)}] LOI xu ly {relative}: {type(exc).__name__}: {exc}")

    output_root.mkdir(parents=True, exist_ok=True)
    report_path = output_root / "crop_report.csv"
    with report_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["source_relative_path", "status", "source_size", "output_size"])
        writer.writerows(report_rows)

    print("\n========== TONG KET ==========")
    print(f"Anh da co 160x160, sao chep : {copied}")
    print(f"Anh tim thay mat va da crop: {cropped}")
    print(f"Bo qua - khong tim thay mat: {skipped_no_face}")
    print(f"Bo qua - khong doc duoc anh : {skipped_read}")
    print(f"Loi khac                   : {errors}")
    print(f"Thu muc ket qua             : {output_root}")
    print(f"Bao cao                     : {report_path}")

    if skipped_no_face or skipped_read or errors:
        print("\nLuu y: Kiem tra crop_report.csv va cac anh bi bo qua truoc khi huan luyen.")
    else:
        print("Tat ca anh da duoc xuat thanh anh 160x160.")

    return 0 if errors == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
