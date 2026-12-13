"""Dashboard Flask: bật/tắt camera ESP32-S3 + nhận diện khuôn mặt (YuNet + SFace + SVM) trên web.

Đặt file này CÙNG THƯ MỤC với nhan_dien.py, khuon_mat.py, dac_trung.py, models/ ...
Cài các thư viện dự án, đặt service account cạnh file này (hoặc cấu hình
FIREBASE_CREDENTIALS), rồi chạy: python app.py
"""
import os
import csv
import io
import ipaddress
import re
import shutil
import time
import threading
import hmac
import urllib.request
import urllib.error
import subprocess
from collections import deque
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import cv2
import numpy as np
from flask import Flask, request, jsonify, Response, g, render_template, redirect
from auth import auth_bp  # giao diện đăng nhập là module phụ

# Dùng lại code nhận diện đã có
from khuon_mat import tim_mat, mat_lon_nhat, cat_mat, luu_anh
from nhan_dien import (phan_loai, bo_phieu, ghi_log, nap_model, MODEL_FILE, ANH_LA_DIR,
                       SO_KHUNG_BO_PHIEU, GIAY_GIUA_2_LAN_GHI, GIAY_GIUA_2_ANH_LA)

# Firebase Firestore là phần bổ sung tùy chọn. Đặt đường dẫn khóa JSON trong
# biến môi trường FIREBASE_CREDENTIALS hoặc dùng serviceAccountKey.json cạnh app.
APP_DIR = os.path.dirname(os.path.abspath(__file__))
FIREBASE_CREDENTIALS = os.environ.get(
    "FIREBASE_CREDENTIALS",
    os.path.join(APP_DIR, "doaniot-50505-firebase-adminsdk-fbsvc-c9bb9766a9.json")
)
FIREBASE_STATUS_INTERVAL = 10  # đồng bộ cloud định kỳ; dashboard LAN đọc trực tiếp từ Flask
firebase_db = None
firebase_server_timestamp = None
firebase_status = "Chưa cấu hình"
firebase_lock = threading.Lock()
firebase_command_listener = None
last_firebase_status_write = 0.0
last_firebase_signature = None

TOKEN = os.environ.get("DEVICE_TOKEN", "123456")  # phải trùng DEVICE_TOKEN trong firmware
OFFLINE_AFTER = 8         # heartbeat 2 giây; cho phép mất vài gói trước khi báo offline
ESP32_HOST = os.environ.get("ESP32_HOST", "")
CAM_URL = os.environ.get("CAM_URL", f"http://{ESP32_HOST}/capture" if ESP32_HOST else "")
ESP32_API_KEY = os.environ.get("ESP32_API_KEY", "doi-chuoi-nay")

# Mật khẩu vào nhà: nên đặt biến môi trường HOUSE_PASSWORD khi triển khai thật.
# Giá trị mặc định chỉ phục vụ chạy thử đồ án; hãy thay đổi trước khi sử dụng.
HOUSE_PASSWORD = os.environ.get("HOUSE_PASSWORD", "1234")
MAX_PASSWORD_ATTEMPTS = 3
PASSWORD_LOCK_SECONDS = 30
SECURITY_CAPTURE_DIR = os.path.join("log", "canh_bao")

TEMPLATES_DIR = os.path.join(APP_DIR, "app desgin")
app = Flask(__name__, template_folder=TEMPLATES_DIR, static_folder="static")
app.register_blueprint(auth_bp)
state = {"cam_cmd": True, "cam_on": None, "door": "locked", "keypad_usb": False,
         "keypad_connected": False, "keypad_keys": 0,
         "rssi": None, "uptime": None, "last_seen": 0.0,
         "cam_command_id": None, "cam_completed_id": None,
         "recog": {"ket_luan": "none", "ten": "", "do_tin": 0.0}}
log = [time.strftime("%H:%M:%S") + "  Khởi động hệ thống Smart Door giám sát ESP32-S3"]
frame_store = {"status": "noconn", "jpg": None, "raw_jpg": None, "captured_at": 0.0, "seq": None}
lock = threading.Lock()
face_model_lock = threading.Lock()
face_gallery_lock = threading.Lock()
face_gallery = {}

def send_door_command_to_esp32(open_door=True):
    """Gửi lệnh mở (open=1) hoặc khóa (open=0) cửa xuống ESP32-S3 qua HTTP GET /door."""
    if not ESP32_HOST:
        return False, "ESP32 chưa báo IP; kiểm tra Wi-Fi và heartbeat."
    url = f"http://{ESP32_HOST}/door?open={'1' if open_door else '0'}&key={ESP32_API_KEY}"
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = resp.read().decode("utf-8", errors="ignore").strip()
            if data != ("open" if open_door else "locked"):
                return False, f"Phản hồi ESP32 không hợp lệ: {data}"
            return True, data
    except Exception as exc:
        print("Lỗi gửi lệnh điều khiển cửa tới ESP32:", exc)
        return False, str(exc)

# Đếm số lần nhập sai theo địa chỉ IP; khóa tạm sau lần sai thứ ba.
access_attempts = {}
access_lock = threading.Lock()


def check_access_attempt(pin_hash, password, source, client_ip):
    """Return (valid, capture, attempts_left, remaining, attempt, failed_at_check)."""
    key = (source, client_ip)
    now = time.time()
    with access_lock:
        attempt = access_attempts.setdefault(key, {"failed": 0, "locked_until": 0.0})
        if attempt["locked_until"] > now:
            remaining = max(1, int(attempt["locked_until"] - now + 0.999))
            return False, False, 0, remaining, attempt, attempt["failed"]
        if attempt["locked_until"]:
            attempt["failed"] = 0
            attempt["locked_until"] = 0.0
        if check_password_hash(pin_hash, password):
            return True, False, MAX_PASSWORD_ATTEMPTS - attempt["failed"], 0, attempt, attempt["failed"]
        attempt["failed"] += 1
        attempts_left = MAX_PASSWORD_ATTEMPTS - attempt["failed"]
        if attempts_left <= 0:
            attempt["locked_until"] = now + PASSWORD_LOCK_SECONDS
        return False, attempts_left <= 0, attempts_left, 0, attempt, attempt["failed"]


def clear_confirmed_access_attempt(source, client_ip, attempt, failed_at_check):
    # Do not erase failures from another request while the door command was in flight.
    with access_lock:
        key = (source, client_ip)
        if access_attempts.get(key) is attempt and attempt["failed"] == failed_at_check and not attempt["locked_until"]:
            access_attempts.pop(key, None)


def init_firebase():
    """Khởi tạo Firebase Admin SDK; không làm ứng dụng dừng nếu Firebase chưa sẵn sàng."""
    global firebase_db, firebase_server_timestamp, firebase_status
    try:
        import firebase_admin
        from firebase_admin import credentials, firestore
    except ImportError:
        firebase_status = "Chưa cài firebase-admin"
        print("Firebase: chưa cài thư viện. Chạy: pip install firebase-admin")
        return

    if not os.path.isfile(FIREBASE_CREDENTIALS):
        firebase_status = "Không tìm thấy file khóa Firebase"
        print("Firebase: không tìm thấy file khóa:", FIREBASE_CREDENTIALS)
        print("Đặt serviceAccountKey.json cạnh app hoặc cấu hình FIREBASE_CREDENTIALS.")
        return

    try:
        try:
            firebase_app = firebase_admin.get_app()
        except ValueError:
            credential = credentials.Certificate(FIREBASE_CREDENTIALS)
            firebase_app = firebase_admin.initialize_app(credential)
        firebase_db = firestore.client(app=firebase_app)
        firebase_server_timestamp = firestore.SERVER_TIMESTAMP
        device_snapshot = firebase_db.collection("devices").document("esp32s3").get()
        if device_snapshot.exists:
            device_data = device_snapshot.to_dict() or {}
            if isinstance(device_data.get("camera_command"), bool):
                state["cam_cmd"] = device_data["camera_command"]
                state["cam_command_id"] = device_data.get("camera_command_id")
        firebase_status = "Đã khởi tạo"
        start_remote_command_listener()
        load_initial_events()
        print("Firebase Admin SDK đã khởi tạo.")
    except Exception as exc:
        firebase_db = None
        firebase_status = "Lỗi khởi tạo Firebase"
        print("Firebase init error:", exc)


def load_initial_events():
    """Tải trước các sự kiện gần đây từ Firestore để nhật ký không bị trống khi khởi động."""
    global log
    if firebase_db is not None:
        try:
            import datetime
            from firebase_admin import firestore
            events_ref = firebase_db.collection("events").order_by("created_at", direction=firestore.Query.DESCENDING).limit(25).get()
            initial_logs = []
            for doc in events_ref:
                edata = doc.to_dict() or {}
                msg = edata.get("message")
                ts = edata.get("created_at")
                if msg:
                    time_str = ""
                    if hasattr(ts, "strftime"):
                        time_str = ts.strftime("%H:%M:%S")
                    elif hasattr(ts, "seconds"):
                        time_str = datetime.datetime.fromtimestamp(ts.seconds).strftime("%H:%M:%S")
                    else:
                        time_str = time.strftime("%H:%M:%S")
                    initial_logs.append(f"{time_str}  {msg}")
            if initial_logs:
                for item in reversed(initial_logs):
                    if item not in log:
                        log.insert(0, item)
        except Exception as exc:
            print("Không thể tải trước events Firestore:", exc)

    if not log:
        curr_time = time.strftime("%H:%M:%S")
        log.insert(0, f"{curr_time}  Cảm biến an ninh & AI nhận diện sẵn sàng hoạt động")
        log.insert(0, f"{curr_time}  ESP32-S3-CAM kết nối dịch vụ trực tuyến")
        log.insert(0, f"{curr_time}  Hệ thống SmartDoor IoT Access Hub khởi động thành công")


def start_remote_command_listener():
    """Nghe lệnh camera mới từ collection commands trên Firestore."""
    global firebase_command_listener
    if firebase_db is None or firebase_command_listener is not None:
        return

    def on_commands(snapshot, changes, read_time):
        pending_changes = sorted(
            (change for change in changes if change.type.name == "ADDED"),
            key=lambda change: (
                change.document.to_dict().get("requested_at").timestamp()
                if hasattr(change.document.to_dict().get("requested_at"), "timestamp") else 0
            )
        )
        for change in pending_changes:
            command_doc = change.document
            command = command_doc.to_dict() or {}
            camera = command.get("camera")
            if (command.get("status") != "pending" or command.get("device_id") != "esp32s3"
                    or not isinstance(camera, bool)):
                continue
            state["cam_cmd"] = camera
            state["cam_command_id"] = command_doc.id
            add_log("Lệnh từ xa: " + ("BẬT" if camera else "TẮT") + " camera")
            sync_device_to_firebase(force=True, online=(time.time() - state["last_seen"] < OFFLINE_AFTER))
            try:
                command_doc.reference.update({
                    "status": "accepted",
                    "accepted_at": firebase_server_timestamp,
                })
            except Exception as exc:
                print("Firebase command acknowledgement error:", exc)

    try:
        firebase_command_listener = (
            firebase_db.collection("commands")
            .where("status", "==", "pending")
            .on_snapshot(on_commands)
        )
    except Exception as exc:
        firebase_status = "Lỗi nghe lệnh Firestore"
        print("Firebase command listener error:", exc)


def firestore_add(collection_name, document):
    """Thêm một sự kiện lên Firestore; lỗi Cloud không làm hỏng Flask."""
    global firebase_status
    if firebase_db is None:
        return False
    payload = dict(document)
    payload["created_at"] = firebase_server_timestamp
    payload.setdefault("source", "flask_server")
    try:
        firebase_db.collection(collection_name).add(payload)
        firebase_status = "Đang đồng bộ"
        return True
    except Exception as exc:
        firebase_status = "Lỗi ghi Firestore"
        print("Firebase write error (%s): %s" % (collection_name, exc))
        return False
def get_access_pin_hash():
    """Đọc hash PIN từ Firestore; tự khởi tạo từ PIN cũ nếu chưa có."""
    if firebase_db is None:
        raise RuntimeError("Firestore chưa kết nối.")

    pin_ref = firebase_db.collection(
        "settings"
    ).document("access_control")

    snapshot = pin_ref.get()

    if snapshot.exists:
        data = snapshot.to_dict() or {}
        pin_hash = data.get("pin_hash")

        if isinstance(pin_hash, str) and pin_hash:
            return pin_hash

        raise RuntimeError("Dữ liệu PIN trong Firestore không hợp lệ.")

    # Khởi tạo lần đầu bằng PIN đang được cấu hình trong app.py
    if not isinstance(HOUSE_PASSWORD, str) or not HOUSE_PASSWORD:
        raise RuntimeError("PIN mặc định chưa được cấu hình.")

    initial_hash = generate_password_hash(HOUSE_PASSWORD)

    try:
        pin_ref.create({
            "pin_hash": initial_hash,
            "created_at": firebase_server_timestamp,
            "updated_at": firebase_server_timestamp,
            "updated_by": "system"
        })
    except Exception:
        # Tránh ghi đè nếu một tiến trình khác vừa khởi tạo tài liệu.
        snapshot = pin_ref.get()
        data = snapshot.to_dict() or {}

        existing_hash = data.get("pin_hash")

        if isinstance(existing_hash, str) and existing_hash:
            return existing_hash

        raise

    return initial_hash


def update_access_pin(new_password, updated_by=""):
    """Băm PIN mới và lưu vào Firestore."""
    if firebase_db is None:
        raise RuntimeError("Firestore chưa kết nối.")

    pin_ref = firebase_db.collection(
        "settings"
    ).document("access_control")

    new_hash = generate_password_hash(new_password)

    pin_ref.set({
        "pin_hash": new_hash,
        "updated_at": firebase_server_timestamp,
        "updated_by": updated_by or "unknown"
    }, merge=True)

    return True

def sync_device_to_firebase(force=False, online=True):
    """Cập nhật trạng thái mới nhất; giới hạn ghi định kỳ để tiết kiệm quota."""
    global last_firebase_status_write, last_firebase_signature, firebase_status
    if firebase_db is None:
        return False

    now = time.time()
    signature = (state.get("cam_on"), state.get("cam_cmd"), bool(online))
    with firebase_lock:
        changed = signature != last_firebase_signature
        due = now - last_firebase_status_write >= FIREBASE_STATUS_INTERVAL
        if not (force or changed or due):
            return True

        recog = state.get("recog", {})
        payload = {
            "camera": state.get("cam_on"),
            "camera_command": state.get("cam_cmd"),
            "camera_command_id": state.get("cam_command_id"),
            "wifi_rssi": state.get("rssi"),
            "uptime": state.get("uptime"),
            "online": bool(online),
            "recognition_status": recog.get("ket_luan", "none"),
            "recognition_name": recog.get("ten", ""),
            "recognition_confidence": recog.get("do_tin", 0.0),
            "last_seen": firebase_server_timestamp,
            "updated_at": firebase_server_timestamp,
        }
        try:
            firebase_db.collection("devices").document("esp32s3").set(payload, merge=True)
            last_firebase_status_write = now
            last_firebase_signature = signature
            firebase_status = "Đang đồng bộ"
            return True
        except Exception as exc:
            # Giới hạn retry: không thử ghi liên tục mỗi giây khi Cloud gặp lỗi.
            last_firebase_status_write = now
            last_firebase_signature = signature
            firebase_status = "Lỗi ghi Firestore"
            print("Firebase device sync error:", exc)
            return False


def add_log(msg, source="flask_server"):
    time_str = time.strftime("%H:%M:%S")
    entry = f"{time_str}  {msg}"
    log.insert(0, entry)
    del log[50:]
    # Đồng bộ nhật ký sự kiện lên Cloud (nếu Firebase đã cấu hình).
    firestore_add("events", {"message": str(msg), "time": time_str, "source": source})


def check_device_token():
    """Chỉ dùng TOKEN dùng chung để xác thực request do ESP32 gửi lên."""
    if not hmac.compare_digest(request.headers.get("X-Token", ""), TOKEN):
        return jsonify(error="unauthorized", message="TOKEN thiết bị không hợp lệ."), 401
    return None


def get_request_token():
    """Lấy Firebase ID token từ header Authorization hoặc cookie smartdoor_token."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        if token:
            return token
    cookie_token = request.cookies.get("smartdoor_token", "").strip()
    if cookie_token:
        return cookie_token
    return ""


def check_firebase_user():
    """Xác thực Firebase ID token gửi từ trình duyệt qua Authorization: Bearer hoặc cookie."""
    if firebase_db is None:
        return jsonify(error="firebase_admin_unavailable",
                       message="Server chưa cấu hình Firebase Admin SDK/service account."), 503

    id_token = get_request_token()
    if not id_token:
        return jsonify(error="unauthorized", message="Bạn cần đăng nhập tài khoản."), 401

    try:
        from firebase_admin import auth as firebase_auth
        g.firebase_user = firebase_auth.verify_id_token(id_token, check_revoked=False, clock_skew_seconds=10)
        return None
    except Exception as exc:
        print("FIREBASE TOKEN ERROR:", repr(exc))
        return jsonify(
            error="unauthorized",
            message="Phiên đăng nhập không hợp lệ hoặc đã hết hạn."
        ), 401


def is_authenticated_request():
    """Kiểm tra nhanh phiên đăng nhập cho các route render giao diện HTML."""
    id_token = get_request_token()
    if not id_token:
        return False
    if firebase_db is None:
        return True
    try:
        from firebase_admin import auth as firebase_auth
        user = firebase_auth.verify_id_token(id_token, check_revoked=False, clock_skew_seconds=10)
        g.firebase_user = user
        return True
    except Exception:
        return False


# ---------------- Luồng nhận diện chạy nền ----------------
def set_frame(status, jpg=None, raw_jpg=None, seq=None):
    """Lưu ảnh đã vẽ khung để hiển thị và ảnh JPEG gốc để chụp cảnh báo."""
    with lock:
        frame_store["status"] = status
        frame_store["jpg"] = jpg
        frame_store["raw_jpg"] = raw_jpg
        frame_store["captured_at"] = time.monotonic() if status == "ok" and raw_jpg else 0.0
        frame_store["seq"] = seq if status == "ok" else None


def save_security_snapshot():
    """Lưu khung hình camera mới nhất khi nhập sai mật khẩu đủ 3 lần.

    Trả về tên tệp nếu lưu thành công, ngược lại trả về None.
    """
    with lock:
        raw_jpg = frame_store.get("raw_jpg")
        status = frame_store.get("status")

    if status != "ok" or not raw_jpg:
        return None

    # Kiểm tra dữ liệu có phải ảnh đọc được trước khi lưu.
    image = cv2.imdecode(np.frombuffer(raw_jpg, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        return None

    os.makedirs(SECURITY_CAPTURE_DIR, exist_ok=True)
    filename = "canh_bao_%d.jpg" % time.time_ns()
    file_path = os.path.join(SECURITY_CAPTURE_DIR, filename)
    with open(file_path, "wb") as image_file:
        image_file.write(raw_jpg)
    return filename


def set_recog(ket_luan, ten="", do_tin=0.0):
    state["recog"] = {"ket_luan": ket_luan, "ten": ten, "do_tin": round(float(do_tin), 3)}


def recognition_worker():
    """Lấy ảnh từ ESP32 -> YuNet/SFace + SVM -> bỏ phiếu, vẽ khung và ghi log."""
    try:
        # Dùng đúng wrapper mà phan_loai() trong nhan_dien.py yêu cầu.
        mo = nap_model("svm")
    except Exception as exc:
        message = f"Không nạp được model nhận diện: {type(exc).__name__}: {exc}"
        print(message)
        set_frame("error")
        set_recog("error", message, 0.0)
        return
    lich_su = deque(maxlen=SO_KHUNG_BO_PHIEU)
    load_face_gallery()
    lan_ghi = {}
    lan_anh_la = 0.0
    kl_cu = "none"
    last_frame_seq = None
    face_present = False
    absent_frames = 0
    last_face_unlock = 0.0

    while True:
        try:
            with urllib.request.urlopen(CAM_URL, timeout=2) as r:
                frame_seq = r.headers.get("X-Frame-Seq")
                data = r.read()
            if frame_seq is not None and frame_seq == last_frame_seq:
                time.sleep(0.2)
                continue
            last_frame_seq = frame_seq
        except urllib.error.HTTPError as e:      # 503 = ESP32 báo camera đang tắt
            set_frame("off" if e.code == 503 else "noconn")
            set_recog("none")
            lich_su.clear()
            kl_cu = "none"
            face_present = False
            absent_frames = 0
            time.sleep(0.5)
            continue
        except Exception:
            set_frame("noconn")
            set_recog("none")
            lich_su.clear()
            kl_cu = "none"
            face_present = False
            absent_frames = 0
            time.sleep(0.5)
            continue

        try:
            frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
            if frame is None:
                time.sleep(0.1)
                continue

            hien_thi = frame.copy()
            box = mat_lon_nhat(tim_mat(frame))
            nhan, mau, do_tin = "KHONG THAY MAT", (200, 200, 200), 0.0
            kl, ten_kl = "none", ""

            if box is None:
                lich_su.clear()
                absent_frames += 1
                if absent_frames >= 3:
                    face_present = False
            else:
                absent_frames = 0
                mat = cat_mat(frame, box)
                with face_model_lock:
                    ten, do_tin = phan_loai(mo, mat)
                    if ten == "nguoi_la":
                        from nhan_dien import _vector
                        emb = _vector(mat)
                        if emb is not None:
                            with face_gallery_lock:
                                gallery = {name: tuple(vectors) for name, vectors in face_gallery.items()}
                            matched, score = match_new_face(emb, mo["bundle"]["class_names"], gallery)
                            if matched:
                                ten, do_tin = matched, score
                lich_su.append(ten)
                kl, ten_kl = bo_phieu(lich_su)

                if kl == "quen":
                    nhan, mau = "NGUOI QUEN: " + ten_kl, (0, 200, 0)
                    now = time.monotonic()
                    if not face_present and now - last_face_unlock >= 15 and (
                            time.time() - state["last_seen"] < OFFLINE_AFTER and
                            state["door"] == "locked"):
                        # One attempt per face presence; never retrigger on each frame.
                        face_present = True
                        last_face_unlock = now
                        opened, response = send_door_command_to_esp32(True)
                        if opened:
                            state["door"] = response
                            add_log(f"Khuôn mặt {ten_kl}: đã gửi lệnh mở cửa")
                            firestore_add("access_logs", {
                                "source": "face", "event": "ACCESS_GRANTED",
                                "result": "granted", "name": ten_kl,
                            })
                        else:
                            add_log(f"Khuôn mặt {ten_kl}: ESP32 không xác nhận mở cửa")
                elif kl == "la":
                    nhan, mau = "NGUOI LA", (0, 0, 255)
                else:
                    nhan, mau = "DANG XAC DINH...", (0, 200, 255)

                if kl != "cho":
                    bay_gio = time.time()
                    if bay_gio - lan_ghi.get(kl, 0) > GIAY_GIUA_2_LAN_GHI:
                        ghi_log(kl, ten_kl, do_tin)
                        lan_ghi[kl] = bay_gio
                    if kl == "la" and bay_gio - lan_anh_la > GIAY_GIUA_2_ANH_LA:
                        luu_anh(os.path.join(ANH_LA_DIR, "la_%d.jpg" % int(bay_gio * 1000)), frame)
                        lan_anh_la = bay_gio

                x, y, w, h = box
                cv2.rectangle(hien_thi, (x, y), (x + w, y + h), mau, 2)

            if kl in ("quen", "la") and kl != kl_cu:
                if kl == "quen":
                    add_log("Nhận diện: NGƯỜI QUEN (" + ten_kl + ")")
                else:
                    add_log("CẢNH BÁO: Phát hiện NGƯỜI LẠ trước cửa")
            kl_cu = kl

            cv2.putText(hien_thi, "%s (%.2f)" % (nhan, do_tin), (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, mau, 2)
            ok, buf = cv2.imencode(".jpg", hien_thi, [cv2.IMWRITE_JPEG_QUALITY, 80])
            if ok:
                set_frame("ok", buf.tobytes(), data, frame_seq)
            set_recog(kl, ten_kl, do_tin)
        except Exception as e:
            print("Loi nhan dien:", e)
            time.sleep(0.2)

        time.sleep(0.8)


# ---------------- Firebase Authentication profile ----------------
@app.post("/api/auth/profile")
def sync_authenticated_profile():
    """Lưu hồ sơ tối thiểu của tài khoản đã đăng nhập; không lưu mật khẩu."""
    bad = check_firebase_user()
    if bad:
        return bad

    user = g.firebase_user
    uid = user.get("uid")
    if not uid:
        return jsonify(ok=False, message="Không xác định được tài khoản Firebase."), 401

    if firebase_db is not None:
        try:
            ref = firebase_db.collection("users").document(uid)
            snapshot = ref.get()
            requested_profile = request.get_json(silent=True) or {}
            display_name = str(requested_profile.get("display_name") or user.get("name") or "").strip()[:80]
            profile = {
                "uid": uid,
                "email": user.get("email", ""),
                "display_name": display_name,
                "last_login_at": firebase_server_timestamp,
            }
            if not snapshot.exists:
                profile["created_at"] = firebase_server_timestamp
            ref.set(profile, merge=True)
        except Exception as exc:
            print("Firebase profile sync error:", exc)
            return jsonify(ok=False, message="Đăng nhập được nhưng chưa lưu được hồ sơ lên Firestore."), 503

    return jsonify(ok=True, uid=uid, email=user.get("email", ""),
                   display_name=user.get("name", ""))


# ---------------- API ----------------
@app.post("/api/device/status")
def device_status():
    """ESP32 gửi trạng thái lên, nhận lại lệnh mong muốn (cam bật hay tắt)."""
    bad = check_device_token()
    if bad:
        return bad
    d = request.get_json(silent=True) or {}
    global CAM_URL, ESP32_HOST
    reported_ip = d.get("ip")
    if isinstance(reported_ip, str):
        try:
            address = ipaddress.ip_address(reported_ip)
            if address.version == 4 and address.is_private:
                ESP32_HOST = str(address)
                if "CAM_URL" not in os.environ:
                    CAM_URL = f"http://{ESP32_HOST}/capture"
        except ValueError:
            pass

    now = time.time()
    if now - state["last_seen"] > OFFLINE_AFTER:
        add_log("ESP32 online")
    cam_on = d.get("cam_on")
    if cam_on is not None and cam_on != state["cam_on"]:
        add_log("Camera ESP32 hiện " + ("BẬT" if cam_on else "TẮT"))
    reported_door = d.get("door")
    if reported_door in ("open", "locked"):
        state["door"] = reported_door
    state.update(cam_on=cam_on, keypad_usb=d.get("keypad_usb") is True,
                 keypad_connected=d.get("keypad_connected") is True,
                 keypad_keys=d.get("keypad_keys") if type(d.get("keypad_keys")) is int else 0,
                 rssi=d.get("rssi"), uptime=d.get("uptime"), last_seen=now)
    command_id = state.get("cam_command_id")
    if (firebase_db is not None and command_id and cam_on is state.get("cam_cmd")
            and state.get("cam_completed_id") != command_id):
        try:
            firebase_db.collection("commands").document(command_id).update({
                "status": "completed",
                "applied_at": firebase_server_timestamp,
            })
            state["cam_completed_id"] = command_id
        except Exception as exc:
            print("Firebase command completion error:", exc)
    sync_device_to_firebase(online=True)
    return jsonify(cam=state["cam_cmd"])


@app.post("/api/command")
def command():
    """Dashboard gửi lệnh bật/tắt camera."""
    bad = check_firebase_user()
    if bad:
        return bad
    d = request.get_json(silent=True) or {}
    state["cam_cmd"] = bool(d.get("cam"))
    add_log("Dashboard gửi lệnh " + ("BẬT" if state["cam_cmd"] else "TẮT") + " camera")
    sync_device_to_firebase(force=True, online=(time.time() - state["last_seen"] < OFFLINE_AFTER))
    return jsonify(ok=True)


@app.post("/api/door")
def control_door():
    """Điều khiển mở/khóa cửa từ web dashboard."""
    bad = check_firebase_user()
    if bad:
        return bad
    data = request.get_json(silent=True) or {}
    open_door = bool(data.get("open", False))

    ok, resp_str = send_door_command_to_esp32(open_door)
    action_text = "MỞ" if open_door else "KHÓA"
    user_email = g.firebase_user.get("email", "unknown")

    if ok:
        state["door"] = resp_str
        add_log(f"Người dùng {user_email} gửi lệnh {action_text} cửa.")
        firestore_add("access_logs", {
            "result": "success",
            "event": "DOOR_UNLOCKED" if open_door else "DOOR_LOCKED",
            "action": "open" if open_door else "lock",
            "firebase_uid": g.firebase_user.get("uid"),
            "firebase_email": user_email,
        })
        return jsonify(ok=True, door="open" if open_door else "locked", message=f"Đã gửi lệnh {action_text} cửa thành công.")
    else:
        add_log(f"Lệnh {action_text} cửa thất bại (ESP32: {resp_str})")
        return jsonify(ok=False, door=state["door"], message=f"Không kết nối được ESP32: {resp_str}"), 502


@app.post("/api/access/verify")
def verify_access_password():
    """Kiểm tra PIN mở cửa; chụp ảnh sau 3 lần nhập sai."""

    # Bắt buộc đăng nhập Firebase
    bad = check_firebase_user()
    if bad:
        return bad

    data = request.get_json(silent=True) or {}
    password = data.get("password")

    if not isinstance(password, str) or not password or len(password) > 128:
        return jsonify(
            ok=False,
            message="Vui lòng nhập mật khẩu hợp lệ."
        ), 400

    # Đọc mã PIN đã băm từ Firestore
    try:
        current_pin_hash = get_access_pin_hash()
    except Exception as exc:
        print("Access PIN verification error:", exc)
        return jsonify(
            ok=False,
            message="Không thể xác thực mã PIN. Firestore chưa sẵn sàng."
        ), 503

    client_ip = request.remote_addr or "unknown"
    authenticated, should_capture, attempts_left, remaining, attempt, failed_at_check = (
        check_access_attempt(current_pin_hash, password, "web", client_ip)
    )
    if remaining:
        return jsonify(
            ok=False,
            locked=True,
            captured=False,
            remaining_seconds=remaining,
            message="Bạn đã nhập sai 3 lần. Vui lòng thử lại sau %d giây." % remaining,
        ), 429

    # PIN chính xác -> Mở cửa
    if authenticated:
        opened, door_response = send_door_command_to_esp32(open_door=True)
        if not opened:
            add_log("PIN đúng nhưng không gửi được lệnh mở cửa tới ESP32")
            return jsonify(ok=False, door=state["door"],
                           message=f"PIN đúng nhưng cửa chưa mở: {door_response}"), 502
        clear_confirmed_access_attempt("web", client_ip, attempt, failed_at_check)
        add_log("Xác thực mật khẩu thành công - Mở cửa vào nhà")
        state["door"] = door_response

        firestore_add("access_logs", {
            "result": "granted",
            "event": "ACCESS_GRANTED",
            "message": "Xác thực mật khẩu thành công - Đã mở cửa",
            "firebase_uid": g.firebase_user.get("uid"),
            "firebase_email": g.firebase_user.get("email", ""),
        })

        return jsonify(
            ok=True,
            event="ACCESS_GRANTED",
            door="open",
            message="Mật khẩu chính xác. Mời bạn vào nhà!",
        )

    # Nhập sai đủ 3 lần
    if should_capture:
        snapshot_name = save_security_snapshot()

        firestore_add("access_logs", {
            "result": "blocked",
            "event": "THREE_FAILED_ATTEMPTS",
            "attempts": MAX_PASSWORD_ATTEMPTS,
            "firebase_uid": g.firebase_user.get("uid"),
            "firebase_email": g.firebase_user.get("email", ""),
            "image_saved": bool(snapshot_name),
            "image_path": os.path.join(
                SECURITY_CAPTURE_DIR, snapshot_name
            ) if snapshot_name else None,
        })

        if snapshot_name:
            add_log(
                "CẢNH BÁO: nhập sai mật khẩu 3 lần; đã chụp ảnh %s"
                % snapshot_name
            )
            capture_message = "Đã chụp và lưu ảnh cảnh báo: " + snapshot_name
        else:
            add_log(
                "CẢNH BÁO: nhập sai mật khẩu 3 lần; camera không sẵn sàng"
            )
            capture_message = (
                "Không chụp được ảnh vì camera đang tắt hoặc mất kết nối."
            )

        return jsonify(
            ok=False,
            locked=True,
            captured=bool(snapshot_name),
            attempts_left=0,
            remaining_seconds=PASSWORD_LOCK_SECONDS,
            message="Bạn đã nhập sai mật khẩu 3 lần. " + capture_message,
        ), 429

    # Nhập sai nhưng chưa đủ 3 lần
    failed_count = MAX_PASSWORD_ATTEMPTS - attempts_left

    add_log(
        "Nhập sai mật khẩu vào nhà từ IP %s (%d/%d)"
        % (client_ip, failed_count, MAX_PASSWORD_ATTEMPTS)
    )

    firestore_add("access_logs", {
        "result": "denied",
        "event": "INVALID_PASSWORD",
        "attempt": failed_count,
        "attempts_left": attempts_left,
        "firebase_uid": g.firebase_user.get("uid"),
        "firebase_email": g.firebase_user.get("email", ""),
    })

    return jsonify(
        ok=False,
        locked=False,
        attempts_left=attempts_left,
        message="Mật khẩu không đúng. Bạn còn %d lần thử." % attempts_left,
    )


@app.post("/api/device/keypad")
def device_keypad():
    """Verify a physical keypad submission using the device token, not a user session."""
    bad = check_device_token()
    if bad:
        return bad

    data = request.get_json(silent=True)
    password = data.get("password") if isinstance(data, dict) else None
    if not isinstance(password, str) or not re.fullmatch(r"[0-9]{1,12}", password):
        return jsonify(ok=False, message="Mã PIN phải gồm 1 đến 12 chữ số."), 400

    try:
        pin_hash = get_access_pin_hash()
    except Exception as exc:
        print("Keypad PIN verification error:", exc)
        return jsonify(ok=False, message="Không thể xác thực mã PIN. Firestore chưa sẵn sàng."), 503

    client_ip = request.remote_addr or "unknown"
    authenticated, should_capture, attempts_left, remaining, attempt, failed_at_check = (
        check_access_attempt(pin_hash, password, "keypad", client_ip)
    )
    if remaining:
        return jsonify(ok=False, locked=True, captured=False, remaining_seconds=remaining,
                       message="Bàn phím tạm khóa. Vui lòng thử lại sau %d giây." % remaining), 429

    if authenticated:
        opened, door_response = send_door_command_to_esp32(True)
        if not opened:
            add_log("Keypad: PIN đúng nhưng ESP32 không xác nhận mở cửa", source="keypad")
            firestore_add("access_logs", {"source": "keypad", "result": "failed",
                                          "event": "DOOR_OPEN_FAILED"})
            return jsonify(ok=False, door=state["door"], message="ESP32 chưa xác nhận mở cửa."), 502
        clear_confirmed_access_attempt("keypad", client_ip, attempt, failed_at_check)
        state["door"] = door_response
        add_log("Keypad: xác thực PIN thành công - Đã mở cửa", source="keypad")
        firestore_add("access_logs", {"source": "keypad", "result": "granted",
                                      "event": "ACCESS_GRANTED"})
        return jsonify(ok=True, event="ACCESS_GRANTED", door="open",
                       message="Đã mở cửa.")

    if should_capture:
        snapshot_name = save_security_snapshot()
        firestore_add("access_logs", {
            "source": "keypad", "result": "blocked", "event": "THREE_FAILED_ATTEMPTS",
            "attempts": MAX_PASSWORD_ATTEMPTS, "image_saved": bool(snapshot_name),
            "image_path": os.path.join(SECURITY_CAPTURE_DIR, snapshot_name) if snapshot_name else None,
        })
        add_log("Keypad: CẢNH BÁO nhập sai PIN 3 lần; " +
                ("đã chụp ảnh %s" % snapshot_name if snapshot_name else "camera không sẵn sàng"),
                source="keypad")
        return jsonify(ok=False, locked=True, captured=bool(snapshot_name), attempts_left=0,
                       remaining_seconds=PASSWORD_LOCK_SECONDS,
                       message="Bàn phím tạm khóa sau 3 lần nhập sai."), 429

    add_log("Keypad: nhập sai PIN (%d/%d)" % (MAX_PASSWORD_ATTEMPTS - attempts_left, MAX_PASSWORD_ATTEMPTS),
            source="keypad")
    firestore_add("access_logs", {"source": "keypad", "result": "denied", "event": "INVALID_PASSWORD",
                                  "attempt": MAX_PASSWORD_ATTEMPTS - attempts_left, "attempts_left": attempts_left})
    return jsonify(ok=False, locked=False, attempts_left=attempts_left,
                   message="PIN không đúng."), 200


@app.post("/api/access/change-password")
def change_access_password():
    """Đổi mã PIN sau khi xác thực PIN hiện tại."""

    # Bắt buộc đăng nhập Firebase
    bad = check_firebase_user()
    if bad:
        return bad

    data = request.get_json(silent=True) or {}

    old_password = data.get("old_password")
    new_password = data.get("new_password")
    confirm_password = data.get("confirm_password")

    # Kiểm tra dữ liệu đầu vào
    if not all(isinstance(p, str) and p for p in (
        old_password, new_password, confirm_password
    )):
        return jsonify(
            ok=False,
            message="Vui lòng nhập đầy đủ các trường."
        ), 400

    if len(old_password) > 128 or len(new_password) > 128:
        return jsonify(
            ok=False,
            message="Mã PIN không được vượt quá 128 ký tự."
        ), 400

    if new_password != confirm_password:
        return jsonify(
            ok=False,
            message="Mã PIN mới nhập lại không khớp."
        ), 400

    if len(new_password) < 4:
        return jsonify(
            ok=False,
            message="Mã PIN mới phải có ít nhất 4 ký tự."
        ), 400

    try:
        # Đọc PIN hash hiện tại từ Firestore
        current_hash = get_access_pin_hash()

        # Xác thực PIN cũ
        if not check_password_hash(current_hash, old_password):
            return jsonify(
                ok=False,
                message="Mã PIN hiện tại không chính xác."
            ), 403

        # Không cho phép sử dụng lại PIN cũ
        if check_password_hash(current_hash, new_password):
            return jsonify(
                ok=False,
                message="Mã PIN mới phải khác mã PIN hiện tại."
            ), 400

        user_email = g.firebase_user.get("email", "")

        # Lưu PIN mới dưới dạng hash vào Firestore
        update_access_pin(
            new_password,
            updated_by=user_email
        )

    except Exception as exc:
        print("Change access PIN error:", exc)

        return jsonify(
            ok=False,
            message="Không thể cập nhật mã PIN. Vui lòng kiểm tra kết nối Firestore."
        ), 503

    add_log(
        "Tài khoản %s đã thay đổi mã PIN mở cửa." % user_email
    )

    firestore_add("access_logs", {
        "result": "success",
        "event": "ACCESS_PIN_CHANGED",
        "firebase_uid": g.firebase_user.get("uid"),
        "firebase_email": user_email
    })

    return jsonify(
        ok=True,
        message="Đổi mã PIN mở cửa thành công!"
    )


@app.get("/api/state")
def get_state():
    bad = check_firebase_user()
    if bad:
        return bad
    online = time.time() - state["last_seen"] < OFFLINE_AFTER
    sync_device_to_firebase(online=online)
    response = jsonify(cam_cmd=state["cam_cmd"], cam_on=state["cam_on"],
                       keypad_usb=state["keypad_usb"], keypad_connected=state["keypad_connected"],
                       keypad_keys=state["keypad_keys"],
                       door=state.get("door", "locked"), rssi=state["rssi"],
                       uptime=state["uptime"], online=online, recog=state["recog"],
                       log=log, firebase_status=firebase_status,
                       last_seen=state["last_seen"] or None)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    return response


@app.get("/api/cam")
def cam_frame():
    """Trả khung hình mới nhất đã vẽ khung nhận diện. 503 = camera tắt, 502 = không kết nối."""
    bad = check_firebase_user()
    if bad:
        return bad
    with lock:
        status, jpg = frame_store["status"], frame_store["jpg"]
    if status == "ok" and jpg:
        return Response(jpg, mimetype="image/jpeg", headers={"Cache-Control": "no-store"})
    return Response(status, status=503 if status == "off" else 502)


def _format_firestore_ts(ts, fallback=""):
    if hasattr(ts, "strftime"):
        return ts.strftime("%Y-%m-%d %H:%M:%S")
    if hasattr(ts, "seconds"):
        return datetime.fromtimestamp(ts.seconds).strftime("%Y-%m-%d %H:%M:%S")
    return str(fallback or "")


def _csv_response(headers_row, rows, filename):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\r\n")
    writer.writerow(headers_row)
    writer.writerows(rows)
    return Response(
        buf.getvalue().encode("utf-8-sig"),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


KNOWN_DIR = os.path.join(APP_DIR, "dataset", "KNOWN")
FACE_LOG_CSV = os.path.join(APP_DIR, "log", "nhat_ky.csv")
SUPPORTED_IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def load_face_gallery():
    """Load a small per-person gallery for profiles captured without retraining SVM."""
    from dac_trung import doc_anh
    from nhan_dien import _vector

    gallery = {}
    if os.path.isdir(KNOWN_DIR):
        with face_model_lock:
            for entry in os.scandir(KNOWN_DIR):
                if not entry.is_dir():
                    continue
                files = sorted((f for f in os.scandir(entry.path)
                                if f.is_file() and os.path.splitext(f.name)[1].lower() in SUPPORTED_IMG_EXTS),
                               key=lambda f: f.stat().st_mtime, reverse=True)[:8]
                vectors = []
                for f in files:
                    try:
                        image = doc_anh(f.path)
                        vec = _vector(image) if image is not None else None
                        if vec is not None:
                            vectors.append(vec)
                    except Exception as exc:
                        print("Face gallery sample skipped:", type(exc).__name__)
                if vectors:
                    gallery[entry.name] = vectors
            with face_gallery_lock:
                face_gallery.clear()
                face_gallery.update(gallery)


def match_new_face(emb, model_names, gallery, threshold=0.72, margin=0.08):
    """Only match enrolled profiles absent from the existing SVM model."""
    scores = sorted(((max(float(emb @ vec) for vec in vectors), name)
                     for name, vectors in gallery.items()
                     if len(vectors) >= 3 and name not in model_names), reverse=True)
    if scores and scores[0][0] >= threshold and (
            len(scores) == 1 or scores[0][0] - scores[1][0] >= margin):
        return scores[0][1], scores[0][0]
    return None, 0.0


def _safe_face_name(raw_name):
    name = str(raw_name or "").strip()
    if not name or name in (".", "..") or len(name) > 60:
        return None
    if re.search(r'[\\/:*?"<>|\x00-\x1f]', name):
        return None
    return name


def _face_dir_for(name):
    safe = _safe_face_name(name)
    if not safe:
        return None, None
    base = os.path.realpath(KNOWN_DIR)
    target = os.path.realpath(os.path.join(base, safe))
    if not target.startswith(base + os.sep):
        return None, None
    return safe, target


def _count_face_images(folder):
    if not os.path.isdir(folder):
        return 0
    return sum(
        1 for entry in os.scandir(folder)
        if entry.is_file() and os.path.splitext(entry.name)[1].lower() in SUPPORTED_IMG_EXTS
    )


@app.get("/api/faces")
def list_faces():
    """Trả danh sách hồ sơ khuôn mặt thật từ dataset/KNOWN và thống kê từ log/nhat_ky.csv."""
    bad = check_firebase_user()
    if bad:
        return bad

    last_recog = {}
    if os.path.isfile(FACE_LOG_CSV):
        try:
            with open(FACE_LOG_CSV, "r", newline="", encoding="utf-8-sig") as f:
                reader = csv.reader(f)
                next(reader, None)
                for row in reader:
                    if len(row) >= 4 and row[1] == "quen":
                        try:
                            conf_val = float(row[3])
                        except ValueError:
                            conf_val = 0.0
                        last_recog[row[2]] = {"time": row[0], "conf": round(conf_val, 3)}
        except Exception as exc:
            print("Read face log error:", exc)

    faces = []
    total_samples = 0
    if os.path.isdir(KNOWN_DIR):
        for entry in sorted(os.scandir(KNOWN_DIR), key=lambda e: e.name.lower()):
            if not entry.is_dir():
                continue
            samples = _count_face_images(entry.path)
            total_samples += samples
            rec = last_recog.get(entry.name) or {}
            faces.append({
                "name": entry.name,
                "samples": samples,
                "active": samples > 0,
                "last_seen": rec.get("time", ""),
                "conf": rec.get("conf", 0.0),
            })

    return jsonify(
        ok=True,
        faces=faces,
        total_samples=total_samples,
        model_exists=os.path.isfile(MODEL_FILE),
        model_name="YuNet + SVM (Server-side)",
    )


@app.post("/api/faces")
def create_face_profile():
    """Tạo thư mục hồ sơ khuôn mặt mới trong dataset/KNOWN."""
    bad = check_firebase_user()
    if bad:
        return bad
    data = request.get_json(silent=True) or {}
    safe, target = _face_dir_for(data.get("name"))
    if not safe:
        return jsonify(ok=False, message="Tên hồ sơ không hợp lệ."), 400
    if os.path.exists(target):
        return jsonify(ok=False, message=f"Hồ sơ '{safe}' đã tồn tại."), 409
    os.makedirs(target, exist_ok=True)
    with face_gallery_lock:
        face_gallery.pop(safe, None)
    add_log(f"Thêm hồ sơ khuôn mặt mới: {safe}")
    return jsonify(ok=True, name=safe, message=f"Đã tạo hồ sơ '{safe}'.")


@app.post("/api/faces/rename")
def rename_face_profile():
    """Đổi tên thư mục hồ sơ trong dataset/KNOWN."""
    bad = check_firebase_user()
    if bad:
        return bad
    data = request.get_json(silent=True) or {}
    old_safe, old_dir = _face_dir_for(data.get("old_name"))
    new_safe, new_dir = _face_dir_for(data.get("new_name"))
    if not old_safe or not new_safe:
        return jsonify(ok=False, message="Tên hồ sơ không hợp lệ."), 400
    if not os.path.isdir(old_dir):
        return jsonify(ok=False, message=f"Không tìm thấy hồ sơ '{old_safe}'."), 404
    if old_safe == new_safe:
        return jsonify(ok=True, name=new_safe)
    if os.path.exists(new_dir):
        return jsonify(ok=False, message=f"Hồ sơ '{new_safe}' đã tồn tại."), 409
    os.rename(old_dir, new_dir)
    with face_gallery_lock:
        if old_safe in face_gallery:
            face_gallery[new_safe] = face_gallery.pop(old_safe)
    add_log(f"Đổi tên hồ sơ khuôn mặt: {old_safe} -> {new_safe}")
    return jsonify(ok=True, name=new_safe, message=f"Đã đổi tên thành '{new_safe}'.")


@app.post("/api/faces/delete")
def delete_face_profile():
    """Xóa thư mục hồ sơ trong dataset/KNOWN."""
    bad = check_firebase_user()
    if bad:
        return bad
    data = request.get_json(silent=True) or {}
    safe, target = _face_dir_for(data.get("name"))
    if not safe or not os.path.isdir(target):
        return jsonify(ok=False, message="Không tìm thấy hồ sơ cần xóa."), 404
    shutil.rmtree(target)
    with face_gallery_lock:
        face_gallery.pop(safe, None)
    add_log(f"Xóa hồ sơ khuôn mặt: {safe}")
    return jsonify(ok=True, message=f"Đã xóa hồ sơ '{safe}'.")


@app.post("/api/faces/capture")
def capture_face_sample():
    """Chụp và cắt 1 ảnh khuôn mặt từ camera ESP32-S3 lưu vào dataset/KNOWN/<name>."""
    bad = check_firebase_user()
    if bad:
        return bad
    data = request.get_json(silent=True) or {}
    safe, target = _face_dir_for(data.get("name"))
    if not safe:
        return jsonify(ok=False, message="Tên hồ sơ không hợp lệ."), 400
    if not os.path.isdir(target):
        return jsonify(ok=False, message="Hãy tạo hồ sơ trước khi chụp."), 404
    if _count_face_images(target) >= 8:
        return jsonify(ok=False, message="Đã đủ 8 ảnh mẫu; xóa ảnh kém chất lượng trước khi thêm."), 409

    with lock:
        status = frame_store.get("status")
        raw_jpg = frame_store.get("raw_jpg")
        captured_at = frame_store.get("captured_at", 0.0)
        current_seq = frame_store.get("seq")
    if status != "ok" or not raw_jpg or time.monotonic() - captured_at > 3:
        return jsonify(ok=False, message="Camera chưa sẵn sàng hoặc đang tắt."), 503

    frame = cv2.imdecode(np.frombuffer(raw_jpg, np.uint8), cv2.IMREAD_COLOR)
    if frame is None:
        return jsonify(ok=False, message="Không giải mã được khung hình từ camera."), 500

    with face_model_lock:
        boxes = tim_mat(frame)
        if len(boxes) != 1:
            return jsonify(ok=False, message="Chỉ một khuôn mặt được ở trong khung hình."), 400
        box = boxes[0]
        if min(box[2:]) < 65:
            return jsonify(ok=False, message="Hãy đưa mặt lại gần camera hơn."), 400
        mat = cat_mat(frame, box)
        sharpness = cv2.Laplacian(cv2.cvtColor(mat, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
        if sharpness < 30:
            return jsonify(ok=False, message="Ảnh bị mờ; giữ yên đầu và chụp lại."), 400
        from nhan_dien import _vector
        vec = _vector(mat)
        if vec is None:
            return jsonify(ok=False, message="Không trích xuất được đặc trưng; thử thêm ánh sáng."), 400
    with face_gallery_lock:
        if current_seq and any(f.name.endswith(f"_frame{current_seq}.jpg") for f in os.scandir(target)
                               if f.is_file()):
            return jsonify(ok=False, message="Khung hình này đã được lưu; đợi camera chụp khung mới."), 409
        vectors = face_gallery.get(safe, [])
        if vectors and max(float(vec @ old) for old in vectors) > 0.97:
            return jsonify(ok=False, message="Ảnh quá giống mẫu trước; đổi góc mặt hoặc ánh sáng."), 409
        if _count_face_images(target) >= 8:
            return jsonify(ok=False, message="Đã đủ 8 ảnh mẫu."), 409
        filename = f"{safe}_{int(time.time() * 1000)}_frame{current_seq}.jpg" if current_seq else f"{safe}_{int(time.time() * 1000)}.jpg"
        luu_anh(os.path.join(target, filename), mat)
        face_gallery.setdefault(safe, []).append(vec)
        total = _count_face_images(target)
    add_log(f"Chụp ảnh mẫu cho hồ sơ {safe} ({total} ảnh)")
    return jsonify(ok=True, filename=filename, samples=total,
                   message=f"Đã lưu ảnh mẫu ({total}/8). Cần ít nhất 3 ảnh khác góc để nhận diện; chụp đủ rồi kiểm tra thực tế.")


@app.get("/api/logs")
def get_logs_json():
    """Trả danh sách sự kiện có phân loại cho trang Lịch sử hoạt động."""
    bad = check_firebase_user()
    if bad:
        return bad

    def _classify(msg, ts_str):
        m = str(msg or "")
        if "NGƯỜI LẠ" in m or ("CẢNH BÁO" in m and "lạ" in m):
            return {"time": ts_str, "cat": "unknown", "kind": "bad", "title": m, "sub": "Cảnh báo an ninh", "alert": True}
        if "NGƯỜI QUEN" in m:
            return {"time": ts_str, "cat": "face", "kind": "ok", "title": m, "sub": "Nhận diện khuôn mặt", "alert": False}
        if "sai" in m or "3 lần" in m:
            return {"time": ts_str, "cat": "door", "kind": "bad", "title": m, "sub": "Bảo mật cửa & PIN", "alert": True}
        if any(k in m for k in ("cửa", "PIN", "mật khẩu", "DOOR")):
            return {"time": ts_str, "cat": "door", "kind": "ok", "title": m, "sub": "Điều khiển cửa & PIN", "alert": False}
        return {"time": ts_str, "cat": "system", "kind": "info", "title": m, "sub": "Sự kiện hệ thống", "alert": False}

    items = []
    if firebase_db is not None:
        try:
            from firebase_admin import firestore
            docs = (
                firebase_db.collection("events")
                .order_by("created_at", direction=firestore.Query.DESCENDING)
                .limit(100)
                .get()
            )
            for doc in docs:
                d = doc.to_dict() or {}
                msg = d.get("message", "")
                if not msg:
                    continue
                ts_str = _format_firestore_ts(d.get("created_at"), d.get("time", ""))
                items.append(_classify(msg, ts_str))
        except Exception as exc:
            print("Get logs error:", exc)

    if not items:
        for item in log:
            parts = item.split("  ", 1)
            t_part = parts[0] if len(parts) > 1 else ""
            m_part = parts[1] if len(parts) > 1 else item
            items.append(_classify(m_part, t_part))

    return jsonify(ok=True, items=items)


@app.get("/api/logs/export")
def export_logs_csv():
    """Xuất nhật ký tổng hợp (Hệ thống + Khóa & PIN) thành 1 file CSV."""
    bad = check_firebase_user()
    if bad:
        return bad

    export_type = (request.args.get("type") or "all").strip().lower()

    def _collect_access_rows():
        out = []
        if firebase_db is not None:
            try:
                from firebase_admin import firestore
                docs = (
                    firebase_db.collection("access_logs")
                    .order_by("created_at", direction=firestore.Query.DESCENDING)
                    .limit(500)
                    .get()
                )
                for doc in docs:
                    d = doc.to_dict() or {}
                    out.append([
                        _format_firestore_ts(d.get("created_at")),
                        d.get("event", ""),
                        d.get("result", ""),
                        d.get("firebase_email", ""),
                        d.get("message", ""),
                    ])
            except Exception as exc:
                print("Export access_logs error:", exc)
        if not out:
            for item in log:
                parts = item.split("  ", 1)
                t_part = parts[0] if len(parts) > 1 else ""
                m_part = parts[1] if len(parts) > 1 else item
                if any(k in m_part for k in ("cửa", "PIN", "mật khẩu", "DOOR")):
                    out.append([t_part, "EVENT", "", "", m_part])
        return out

    def _collect_system_rows():
        out = []
        if firebase_db is not None:
            try:
                from firebase_admin import firestore
                docs = (
                    firebase_db.collection("events")
                    .order_by("created_at", direction=firestore.Query.DESCENDING)
                    .limit(500)
                    .get()
                )
                for doc in docs:
                    d = doc.to_dict() or {}
                    msg = d.get("message", "")
                    if not msg:
                        continue
                    ts_str = _format_firestore_ts(d.get("created_at"), d.get("time", ""))
                    out.append([ts_str, msg])
            except Exception as exc:
                print("Export events error:", exc)
        if not out:
            for item in log:
                parts = item.split("  ", 1)
                time_part = parts[0] if len(parts) > 1 else ""
                msg_part = parts[1] if len(parts) > 1 else item
                out.append([time_part, msg_part])
        return out

    if export_type == "access":
        return _csv_response(
            ["Thời gian", "Sự kiện", "Kết quả", "Tài khoản", "Chi tiết"],
            _collect_access_rows(),
            "door_access_logs.csv",
        )

    if export_type == "system":
        return _csv_response(
            ["Thời gian", "Nội dung sự kiện"],
            _collect_system_rows(),
            "smart_door_logs.csv",
        )

    # Mặc định (all): gộp nhật ký Hệ thống + Khóa & PIN vào 1 file CSV duy nhất
    combined = []
    for ts_str, msg in _collect_system_rows():
        combined.append([ts_str, "Hệ thống", "EVENT", msg, ""])
    for ts_str, event, result, email, msg in _collect_access_rows():
        detail = msg or event
        combined.append([ts_str, "Khóa & PIN", f"{event} ({result})" if result else event, detail, email])

    combined.sort(key=lambda r: r[0] or "", reverse=True)
    return _csv_response(
        ["Thời gian", "Phân loại", "Sự kiện", "Chi tiết", "Tài khoản"],
        combined,
        "smart_door_logs.csv",
    )


PAGE = """<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Smart Door - ESP32-S3</title>
<style>
  *{box-sizing:border-box}
  body{font-family:system-ui,sans-serif;max-width:520px;margin:24px auto;padding:0 16px;background:#f4f5f7;color:#222}
  .card{background:#fff;border-radius:12px;padding:16px;margin-bottom:12px;box-shadow:0 1px 3px #0002}
  h1{font-size:21px;margin:8px 0 16px} h2{font-size:18px;margin:0 0 12px}
  .row{display:flex;justify-content:space-between;gap:10px;padding:4px 0}
  .dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;background:#bbb}
  .on{background:#2e9e4f}.off{background:#d33}
  button{width:100%;padding:13px;font-size:16px;border:0;border-radius:9px;color:#fff;cursor:pointer;font-weight:650}
  button:disabled{opacity:.55;cursor:not-allowed}
  input{width:100%;padding:12px;border:1px solid #cbd0d8;border-radius:8px;font-size:15px;margin:6px 0 12px}
  label{font-size:13px;font-weight:650;color:#444}
  .primary{background:#2563eb}.secondary{background:#64748b}.success{background:#23834b}
  .hidden{display:none!important}.hint{font-size:13px;color:#64748b;line-height:1.5}
  #accessMsg{font-size:14px;line-height:1.5;margin:10px 0 0;white-space:pre-line}
  #view{background:#111;border-radius:8px;min-height:180px;display:flex;align-items:center;justify-content:center;overflow:hidden}
  #cam{width:100%;display:none}#camMsg{color:#bbb;padding:24px;text-align:center}
  #recog{font-size:20px;text-align:center;font-weight:700;padding:6px 0 0}
  #log{font-family:ui-monospace,monospace;font-size:13px;max-height:200px;overflow:auto;white-space:pre-line}
  #accessBtn{background:#2563eb;font-size:16px;padding:13px}
  .topbar{display:flex;align-items:center;justify-content:space-between;gap:12px}
  #logoutBtn{width:auto;padding:8px 12px;background:#64748b;font-size:13px}
</style></head><body>
<div id="loading" class="card">Đang kiểm tra phiên đăng nhập...</div>
<div id="dashboard" class="hidden">
  <h1>Hệ thống cửa thông minh ESP32-S3</h1>
  <div class="card topbar">
    <div><b id="userLabel">Đã đăng nhập</b><div class="hint">Dashboard giám sát ESP32-S3</div></div>
    <button id="logoutBtn" type="button">ĐĂNG XUẤT</button>
  </div>
  <div class="card">
    <div class="row"><span>Thiết bị</span><span><span id="dot" class="dot"></span><b id="online">...</b></span></div>
    <div class="row"><span>Camera</span><b id="cam_state">...</b></div>
    <div class="row"><span>WiFi RSSI</span><b id="rssi">...</b></div>
    <div class="row"><span>Thời gian chạy</span><b id="up">...</b></div>
    <div class="row"><span>Firebase Cloud</span><b id="firebase_state">...</b></div>
  </div>
  <div class="card">
    <div id="view"><img id="cam" alt="camera"><div id="camMsg">Đang kết nối camera...</div></div>
    <div id="recog">...</div>
  </div>
  <div class="card"><button id="btn" class="success" type="button">...</button></div>
  <div class="card">
    <b>Xác thực vào nhà</b>
    <p class="hint">Nhập mật khẩu cửa. Nếu nhập sai 3 lần liên tiếp, hệ thống sẽ chụp ảnh từ camera và lưu vào thư mục cảnh báo.</p>
    <form id="accessForm">
      <label for="accessPassword">Mật khẩu vào nhà</label>
      <input id="accessPassword" type="password" maxlength="128" autocomplete="off" placeholder="Nhập mật khẩu vào nhà" required>
      <button id="accessBtn" type="submit">XÁC THỰC</button>
    </form>
    <p id="accessMsg" role="status" aria-live="polite"></p>
  </div>
  <div class="card">
  <h2>Cài đặt bảo mật</h2>
  <p class="hint">
    Thay đổi mã PIN mở cửa. Mã PIN mới phải có ít nhất 4 ký tự.
  </p>

  <form id="changePinForm">
    <label for="oldPin">Mã PIN hiện tại</label>
    <input
      id="oldPin"
      type="password"
      maxlength="128"
      autocomplete="current-password"
      placeholder="Nhập mã PIN hiện tại"
      required
    >

    <label for="newPin">Mã PIN mới</label>
    <input
      id="newPin"
      type="password"
      minlength="4"
      maxlength="128"
      autocomplete="new-password"
      placeholder="Nhập mã PIN mới"
      required
    >

    <label for="confirmPin">Xác nhận mã PIN mới</label>
    <input
      id="confirmPin"
      type="password"
      minlength="4"
      maxlength="128"
      autocomplete="new-password"
      placeholder="Nhập lại mã PIN mới"
      required
    >

    <button
      id="changePinBtn"
      class="primary"
      type="submit"
    >
      ĐỔI MÃ PIN
    </button>
  </form>

  <p id="changePinMsg" role="status" aria-live="polite"></p>
</div>
  <div class="card"><b>Nhật ký</b><div id="log"></div></div>
</div>

<script type="module">
import { initializeApp } from "https://www.gstatic.com/firebasejs/12.19.0/firebase-app.js";
import { getAuth, onAuthStateChanged, signOut } from "https://www.gstatic.com/firebasejs/12.19.0/firebase-auth.js";
import { getFirestore, collection, addDoc, doc, onSnapshot, serverTimestamp } from "https://www.gstatic.com/firebasejs/12.19.0/firebase-firestore.js";
import { firebaseConfig } from "/static/firebase_config.js";

const $ = (id) => document.getElementById(id);
let auth = null, db = null, currentUser = null, frameTimer = null, lastUrl = null, want = true, refreshTimer = null, deviceUnsubscribe = null;

try {
  const firebaseApp = initializeApp(firebaseConfig);
  auth = getAuth(firebaseApp);
  db = getFirestore(firebaseApp);
} catch (error) {
  $("loading").textContent = "Không khởi tạo được Firebase. Hãy kiểm tra static/firebase_config.js và tải lại trang.";
}

async function authHeaders() {
  if (!currentUser) throw new Error("Bạn chưa đăng nhập.");
  const idToken = await currentUser.getIdToken();
  return {"Authorization": "Bearer " + idToken, "Content-Type": "application/json"};
}

function showRecog(g) {
  const el = $("recog");
  let t = "Không thấy mặt", c = "#888";
  const conf = " (" + (g.do_tin || 0).toFixed(2) + ")";
  if (g.ket_luan === "quen") { t = "NGƯỜI QUEN: " + g.ten + conf; c = "#2e9e4f"; }
  else if (g.ket_luan === "la") { t = "NGƯỜI LẠ" + conf; c = "#d33"; }
  else if (g.ket_luan === "cho") { t = "Đang xác định..."; c = "#d90"; }
  el.textContent = t;
  el.style.color = c;
}

function watchDeviceStatus() {
  if (deviceUnsubscribe) deviceUnsubscribe();
  deviceUnsubscribe = onSnapshot(doc(db, "devices", "esp32s3"), (snapshot) => {
    if (!snapshot.exists()) return;
    const d = snapshot.data();
    want = d.camera_command ?? want;
    $("dot").className = "dot " + (d.online ? "on" : "off");
    $("online").textContent = d.online ? "Online" : "Offline";
    $("cam_state").textContent = d.camera === null || d.camera === undefined ? "chưa rõ" : (d.camera ? "ĐANG BẬT" : "ĐANG TẮT");
    $("up").textContent = d.uptime === null || d.uptime === undefined ? "-" : d.uptime + " s";
    showRecog({ket_luan:d.recognition_status, ten:d.recognition_name, do_tin:d.recognition_confidence});
  }, (error) => {
    $("firebase_state").textContent = "Không đọc được trạng thái Firestore";
  });
}

async function refresh() {
  if (!currentUser) return;
  try {
    const r = await fetch("/api/state", {cache: "no-store", headers: await authHeaders()});
    if (r.status === 401) { await signOut(auth); return; }
    const s = await r.json();
    want = s.cam_cmd;
    $("dot").className = "dot " + (s.online ? "on" : "off");
    $("online").textContent = s.online ? "Online" : "Offline";
    $("cam_state").textContent = s.cam_on === null ? "chưa rõ" : (s.cam_on ? "ĐANG BẬT" : "ĐANG TẮT");
    $("rssi").textContent = s.rssi === null ? "-" : s.rssi + " dBm";
    $("up").textContent = s.uptime === null ? "-" : s.uptime + " s";
    $("firebase_state").textContent = s.firebase_status || "Chưa cấu hình";
    const b = $("btn");
    b.textContent = want ? "TẮT CAMERA" : "BẬT CAMERA";
    b.style.background = want ? "#d33" : "#2e9e4f";
    showRecog(s.recog);
    $("log").textContent = (s.log || []).join("\\n");
  } catch (e) {
    $("online").textContent = "Mất kết nối server";
  }
}

$("btn").addEventListener("click", async () => {
  if (!currentUser || !db) return;
  try {
    await addDoc(collection(db, "commands"), {
      device_id: "esp32s3",
      camera: !want,
      status: "pending",
      requested_by: currentUser.uid,
      requested_at: serverTimestamp()
    });
    refresh();
  } catch (error) { alert("Không gửi được lệnh lên Firestore: " + error.message); }
});

$("accessForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const passwordInput = $("accessPassword"), button = $("accessBtn"), message = $("accessMsg");
  if (!passwordInput.value) return;
  button.disabled = true;
  message.textContent = "Đang kiểm tra mật khẩu...";
  message.style.color = "#555";
  let keepDisabled = false;
  try {
    const response = await fetch("/api/access/verify", {
      method:"POST", headers:await authHeaders(), body:JSON.stringify({password:passwordInput.value})
    });
    const result = await response.json();
    message.textContent = result.message || "Không thể xác thực.";
    message.style.color = result.ok ? "#23833b" : "#c62828";
    if (result.ok || result.locked) passwordInput.value = "";
    if (result.locked) {
      keepDisabled = true;
      window.setTimeout(() => { button.disabled = false; }, (result.remaining_seconds || 30) * 1000);
    }
    refresh();
  } catch (error) {
    message.textContent = error.message || "Không kết nối được máy chủ.";
    message.style.color = "#c62828";
  } finally {
    if (!keepDisabled) button.disabled = false;
  }
});

$("changePinForm").addEventListener("submit", async (event) => {
  event.preventDefault();

  const form = $("changePinForm");
  const oldPin = $("oldPin").value;
  const newPin = $("newPin").value;
  const confirmPin = $("confirmPin").value;

  const button = $("changePinBtn");
  const message = $("changePinMsg");

  // Kiểm tra mã PIN mới
  if (newPin.length < 4) {
    message.textContent = "Mã PIN mới phải có ít nhất 4 ký tự.";
    message.style.color = "#c62828";
    return;
  }

  if (newPin !== confirmPin) {
    message.textContent = "Mã PIN mới nhập lại không khớp.";
    message.style.color = "#c62828";
    return;
  }

  button.disabled = true;
  message.textContent = "Đang cập nhật mã PIN...";
  message.style.color = "#555";

  try {
    const response = await fetch("/api/access/change-password", {
      method: "POST",
      headers: await authHeaders(),
      body: JSON.stringify({
        old_password: oldPin,
        new_password: newPin,
        confirm_password: confirmPin
      })
    });

    const result = await response.json();

    message.textContent = result.message || "Không thể cập nhật mã PIN.";
    
    if (response.ok && result.ok) {
      message.style.color = "#23833b";

      // Xóa dữ liệu sau khi đổi PIN thành công
      form.reset();
    } else {
      message.style.color = "#c62828";
    }

  } catch (error) {
    message.textContent =
      error.message || "Không kết nối được máy chủ.";

    message.style.color = "#c62828";

  } finally {
    button.disabled = false;
  }
});

async function frame() {
  if (!currentUser) return;
  try {
    const r = await fetch("/api/cam", {headers:await authHeaders()});
    if (r.ok) {
      const u = URL.createObjectURL(await r.blob());
      $("cam").src = u;
      $("cam").style.display = "block";
      $("camMsg").style.display = "none";
      if (lastUrl) URL.revokeObjectURL(lastUrl);
      lastUrl = u;
    } else {
      $("cam").style.display = "none";
      $("camMsg").style.display = "block";
      $("camMsg").textContent = r.status === 503 ? "Camera đang tắt" : "Không kết nối được camera";
    }
  } catch (e) {
    $("cam").style.display = "none";
    $("camMsg").style.display = "block";
    $("camMsg").textContent = "Mất kết nối server";
  }
  frameTimer = window.setTimeout(frame, 900);
}

$("logoutBtn").addEventListener("click", async () => {
  if (auth) await signOut(auth);
});

if (auth) {
  onAuthStateChanged(auth, (user) => {
    currentUser = user;
    if (!user) {
      $("loading").textContent = "Bạn chưa đăng nhập. Đang chuyển đến trang đăng nhập...";
      $("dashboard").classList.add("hidden");
      if (frameTimer) clearTimeout(frameTimer);
      if (refreshTimer) { clearInterval(refreshTimer); refreshTimer = null; }
      if (deviceUnsubscribe) { deviceUnsubscribe(); deviceUnsubscribe = null; }
      if (lastUrl) { URL.revokeObjectURL(lastUrl); lastUrl = null; }
      window.location.replace("/login");
      return;
    }
    $("loading").classList.add("hidden");
    $("dashboard").classList.remove("hidden");
    $("userLabel").textContent = user.displayName || user.email || "Đã đăng nhập";
    refresh();
    watchDeviceStatus();
    frame();
    if (!refreshTimer) refreshTimer = setInterval(refresh, 1000);
  });
}
</script></body></html>"""


@app.get("/")
@app.get("/dashboard")
def index():
    if not is_authenticated_request():
        resp = redirect("/login")
        resp.delete_cookie("smartdoor_token")
        return resp
    return render_template("smart-lock-dashboard.html")


@app.get("/control")
@app.get("/lock-control")
def control_page():
    if not is_authenticated_request():
        resp = redirect("/login")
        resp.delete_cookie("smartdoor_token")
        return resp
    return render_template("smart-lock-control.html")


@app.get("/settings")
def settings_page():
    if not is_authenticated_request():
        resp = redirect("/login")
        resp.delete_cookie("smartdoor_token")
        return resp
    return render_template("smart-lock-settings.html")


@app.get("/history")
def history_page():
    if not is_authenticated_request():
        resp = redirect("/login")
        resp.delete_cookie("smartdoor_token")
        return resp
    return render_template("smart-lock-history.html")


@app.get("/faces")
def faces_page():
    if not is_authenticated_request():
        resp = redirect("/login")
        resp.delete_cookie("smartdoor_token")
        return resp
    if os.path.isfile(os.path.join(TEMPLATES_DIR, "smart-lock-faces.html")):
        return render_template("smart-lock-faces.html")
    return redirect("/")


@app.get("/legacy")
def legacy_page():
    return Response(PAGE, mimetype="text/html")




if __name__ == "__main__":
    if not os.path.exists(MODEL_FILE):
        raise SystemExit(
            "Chưa có model " + MODEL_FILE +
            ". Chạy train_svm.py trước."
        )

    # Khởi tạo Firebase
    init_firebase()

    # Khởi động luồng nhận diện khuôn mặt
    threading.Thread(
        target=recognition_worker,
        daemon=True
    ).start()

    tunnel_process = None

    cloudflared_path = shutil.which("cloudflared")

    if cloudflared_path:
        tunnel_process = subprocess.Popen(
            [
                cloudflared_path,
                "tunnel",
                "--url",
                "http://localhost:5000"
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1
        )

        def show_tunnel_link():
            for line in tunnel_process.stdout:
                match = re.search(
                    r"https://[a-zA-Z0-9-]+\.trycloudflare\.com",
                    line
                )

                if match:
                    print(
                        "\nLink đăng nhập: "
                        + match.group(0)
                        + "/login\n",
                        flush=True
                    )

                elif "ERR" in line:
                    print("[TUNNEL ERROR]", line.strip(), flush=True)

        threading.Thread(
            target=show_tunnel_link,
            daemon=True
        ).start()

    else:
        print("Không tìm thấy cloudflared trong PATH.")

    try:
        app.run(
            host="0.0.0.0",
            port=int(os.environ.get("FLASK_PORT", "5000")),
            debug=False,
            use_reloader=False
        )

    finally:
        if tunnel_process is not None:
            tunnel_process.terminate()


