# Test nhận diện tức thì với Firebase Realtime Database

Script: `ai_bridge_rtdb.py` (SFace + YuNet, không dùng Flask / Firestore / SVM / `.pkl`).

## 1. Cách hoạt động

- Danh sách khuôn mặt nằm ở `smart_door/faces_db`, được nạp vào RAM và tự cập nhật khi sửa hoặc xóa trên Firebase.
- Ngưỡng đọc từ `smart_door/system_config` (tự tạo lần đầu chạy).
- Mỗi sự kiện ghi vào `door_control` và `alerts_and_logs`.

| Cos so với centroid | Kết quả |
|---|---|
| ≥ 0.55 | Mở ngay ở khung hình đầu tiên (`INSTANT`) |
| 0.42 – dưới 0.55 | Cần 2 khung liên tiếp (`CONFIRMED`) |
| < 0.42 | `UNKNOWN`, ghi cảnh báo kèm ảnh Base64 (cách nhau tối thiểu 10 giây) |

Mặt nhỏ hơn 65 px bị bỏ qua (`TOO FAR`).

## 2. Thiết lập Firebase

1. Firebase Console → Build → **Realtime Database** → Create Database (project `doaniot-50505`, riêng với Firestore).
2. Chép URL ở trang Data vào biến môi trường `FIREBASE_DB_URL` (dạng `...firebaseio.com` hoặc `...firebasedatabase.app`). URL mặc định trong code chỉ là đoán.
3. Rules: không cần sửa, vì Admin SDK bỏ qua Rules. Chỉ cần khi web đọc/ghi trực tiếp (Test mode hết hạn sau 30 ngày).
4. Dùng lại file khóa service account hiện có, đặt cạnh script.
5. Firestore (`devices`, `commands`, `events`) không bị ảnh hưởng.

## 3. Chạy

```bash
pip install firebase-admin opencv-python numpy requests

python ai_bridge_rtdb.py enroll "Nguyen Van Thanh" "Admin / Homeowner"   # 10 ảnh từ camera
python ai_bridge_rtdb.py enroll-dir "Tên" "Vai trò" thu_muc_anh          # hoặc từ thư mục ảnh
python ai_bridge_rtdb.py list
python ai_bridge_rtdb.py delete usr_xxxxxxxxxxxx
python ai_bridge_rtdb.py run                                             # nhận diện (nhấn q để thoát)
```

Cần cạnh script: `face_detection_yunet_2023mar.onnx`, `face_recognition_sface_2021dec.onnx`, file khóa Firebase.

Biến môi trường:

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `FIREBASE_DB_URL` | `https://doaniot-50505-default-rtdb.firebaseio.com` | URL Realtime Database |
| `FIREBASE_CREDENTIALS` | file `doaniot-50505-...json` cạnh script | Khóa service account |
| `ESP32_HOST` | IP DHCP báo bởi ESP32 | IP ESP32-S3-CAM; khi dùng app Flask chính được phát hiện từ heartbeat |
| `ESP32_API_KEY` | `doi-chuoi-nay` | Phải trùng `API_KEY` trong `.ino` |
| `ENABLE_DOOR` | `0` | `1` = gửi `/door?open=1&key=...` xuống ESP32 |
| `NO_GUI` | `0` | `1` = không mở cửa sổ camera |

## 4. Cấu trúc dữ liệu trên RTDB

```
smart_door/
  system_config/   sface_threshold, instant_unlock_threshold, esp32_ip, esp32_online
  door_control/    command (OPEN/LOCK), last_unlock_by, last_unlock_method, updated_at
  faces_db/<uid>/  name, role, status, avatar_b64, registered_at, last_unlatch,
                   centroid_vector, sample_vectors
  alerts_and_logs/ type (UNLOCK / INTRUDER_ALERT), person_name, confidence,
                   snapshot_b64, timestamp, is_read
```

## 5. Quy trình test

1. `enroll` một người, kiểm tra node `faces_db` trên Console.
2. `run` với `ENABLE_DOOR=0`, xem log `Cos` của bạn và của người thân.
3. Cos của bạn thường ≥ 0.55 thì ra `INSTANT`. Người thân phải luôn dưới 0.55, nếu không thì tăng `instant_unlock_threshold` lên khoảng 0.60 ngay trên Console.
4. Xóa node người đó trên Console, họ phải thành `UNKNOWN` ngay.
5. Khi ổn, `ENABLE_DOOR=1` để servo mở thật.

## 6. Lưu ý

- Sketch ESP32 không cần sửa: `/capture` và `/door` đã có, servo tự khóa sau 5 giây.
- Route đúng là `/door?open=1&key=API_KEY` (servo + LED, không có relay). `nhandien_instant.py` dùng `/door?state=open` là sai, đừng bật `ENABLE_DOOR` ở file đó.
- Camera chỉ cập nhật 1 ảnh mỗi giây (`CAMERA_CAPTURE_INTERVAL_MS 1000`), nên độ trễ tối đa khoảng 1 giây. Hạ xuống 500 ms chỉ khi camera ổn định.
- `app.py` dùng HOG + SVM, không chung dữ liệu với bản SFace này. Khi test thì tắt `recognition_worker` của `app.py` để không gửi lệnh mở cửa trùng.
- Nên đổi `API_KEY` (`doi-chuoi-nay`) và `DEVICE_TOKEN` (`123456`) trước khi dùng thật.
