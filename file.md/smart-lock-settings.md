# Smart Lock – Trang Cài đặt (Settings)

Tài liệu mô tả trang `smart-lock-settings.html` của dashboard Smart Door (ESP32-S3-CAM + Flask + Firebase), các API trang này dùng, cấu hình liên quan trong `app.py`, và cách trang được dựng.

## 1. Tổng quan

- **File:** `smart-lock-settings.html` (một file duy nhất, khoảng 170 KB, CSS, font và icon đã nhúng sẵn).
- **Vị trí đặt:** thư mục `app desgin/` (đúng theo `TEMPLATES_DIR` trong `app.py`).
- **Đường dẫn web:** `/settings` (cần thêm route, xem mục 5).
- **Nguồn thiết kế:** giao diện sinh từ Google Stitch, sau đó rút gọn và nối với API thật. Các mục chưa có chức năng phía sau đã được bỏ (mục 8).

## 2. Các khối trên trang

| Khối | Nội dung | Nguồn dữ liệu |
|---|---|---|
| Tài khoản | Tên, email, nút Đăng xuất | Firebase Auth (`displayName`, `email`) |
| Mã PIN mở cửa | Đổi mã PIN: PIN hiện tại, PIN mới, nhập lại, ô "Hiện mã PIN" | `POST /api/access/change-password` |
| ESP32-S3-CAM | Kết nối, WiFi RSSI (kèm thanh tín hiệu và nhãn chất lượng), camera, thời gian chạy, cửa (theo lệnh gần nhất), Firebase, giờ cập nhật | `GET /api/state`, cập nhật mỗi 1 giây |
| Ngôn ngữ | Chuyển EN / VI (cũng có nút trên header) | `localStorage` khóa `smartdoor_lang`, mặc định `vi` |

Thanh bên chỉ có 3 mục: Dashboard (`/dashboard`), Lock Control (`/control`), Settings (`/settings`).

## 3. API và dữ liệu

Mọi request gửi kèm header `Authorization: Bearer <Firebase ID token>`.

### `GET /api/state`

Các trường trang này dùng:

| Trường | Ý nghĩa | Cách hiển thị |
|---|---|---|
| `online` | ESP32 còn gửi trạng thái trong 6 giây gần nhất (`OFFLINE_AFTER`) | Online / Offline, chấm màu ở header |
| `rssi` | RSSI WiFi do ESP32 gửi lên (dBm, số âm) | Giá trị, thanh tín hiệu, nhãn chất lượng |
| `uptime` | Thời gian chạy (giây) | `5s`, `1m 05s`, `1h 02m 05s`, `1d 1h 01m` |
| `door` | Lệnh cửa gần nhất do server gửi (`open` / `locked`) | Đã mở / Đang khóa |
| `firebase_status` | Trạng thái đồng bộ Firebase | Hiện nguyên văn |

Lưu ý: `door` là lệnh server đã gửi, không phải tín hiệu đọc từ chốt thật, nên nhãn trên trang ghi rõ "theo lệnh gần nhất".

### `POST /api/access/change-password`

Body JSON: `old_password`, `new_password`, `confirm_password`.

Kiểm tra phía trình duyệt trước khi gửi: PIN mới tối thiểu 4 ký tự, nhập lại phải khớp, phải khác PIN cũ. Server trả `message` và trang hiển thị nguyên văn. Các mã lỗi chính: `400` dữ liệu sai, `403` PIN hiện tại không đúng, `503` Firestore chưa sẵn sàng. PIN được băm bằng `generate_password_hash` và lưu ở Firestore `settings/access_control`.

### Phiên đăng nhập

- Dùng Firebase Web SDK 12.19.0 (`firebase-app.js`, `firebase-auth.js`) tải từ `gstatic.com`, cấu hình lấy từ `/static/firebase_config.js`.
- Khi có người dùng: ghi cookie `smartdoor_token` (ID token, 24 giờ) để server kiểm tra khi tải trang.
- Khi không có người dùng, hoặc `/api/state` trả `401`: xóa cookie và chuyển về `/login`.

## 4. Hiển thị RSSI theo thời gian thực

| RSSI (dBm) | Mức | Số thanh | Màu |
|---|---|---|---|
| ≥ -55 | Xuất sắc | 4 | Xanh lá `#006c49` |
| ≥ -67 | Tốt | 3 | Xanh lá |
| ≥ -75 | Trung bình | 2 | Cam `#b45309` |
| thấp hơn | Yếu | 1 | Đỏ `#af101e` |

- Ngưỡng -67 dBm được chọn vì đủ ổn để truyền hình ảnh camera.
- Thiết bị offline: hiện `-`, không giữ giá trị cũ (server vẫn nhớ RSSI lần cuối). Mất kết nối tới server Flask: hiện "Mất kết nối server".
- Chu kỳ lấy dữ liệu 1 giây, không gửi chồng request nếu server trả chậm, và lấy lại ngay khi quay lại tab.
- RSSI trên trang lấy từ `/api/state`; trình duyệt poll mỗi 1 giây và phản hồi API đặt `Cache-Control: no-store`. Firestore snapshot chỉ cập nhật các trường cloud, không ghi đè RSSI đang đọc trực tiếp từ Flask.
- Firmware gửi `POST /api/device/status` kèm `"rssi": WiFi.RSSI()` mỗi 2 giây. Flask đánh dấu thiết bị offline nếu không nhận heartbeat trong 8 giây.
- Firestore ghi trạng thái thiết bị tối đa mỗi 10 giây để tránh tạo lượt ghi cloud ở tần suất quá cao; dashboard LAN vẫn đọc RSSI trực tiếp từ Flask.
- Cùng logic này đã được áp dụng cho ô WiFi trên `smart-lock-dashboard.html`. Nguyên nhân lỗi cũ ở đó: ô hiển thị là chữ cứng, không có `id` để JS cập nhật.

## 5. Tích hợp vào `app.py`

Thêm route cạnh `/control`:

```python
@app.get("/settings")
def settings_page():
    if not is_authenticated_request():
        resp = redirect("/login")
        resp.delete_cookie("smartdoor_token")
        return resp
    return render_template("smart-lock-settings.html")
```

Nên đổi link "Settings" trong menu của dashboard từ `/control#settings-card` sang `/settings`.

## 6. Cấu hình mặc định trong `app.py` cần chú ý

| Biến | Giá trị mặc định | Ghi chú |
|---|---|---|
| `HOUSE_PASSWORD` | `1234` | PIN khởi tạo lần đầu (giá trị mặc định trong code là `1234`). PIN hiện hành lưu dưới dạng hash trong Firestore và dùng chung cho web/bàn phím vật lý. Nên đổi PIN sau khi demo. |
| `DEVICE_TOKEN` | `123456` | Phải trùng với firmware (header `X-Token`). Nên đổi |
| `ESP32_API_KEY` | `doi-chuoi-nay` | Khóa gọi `/door` trên ESP32. Nên đổi |
| `CAM_URL` / `ESP32_HOST` | IP DHCP báo bởi ESP32 | ESP32 gửi IP qua heartbeat; Flask tự đặt URL camera. Khi dùng hotspot Windows, host Flask thường là `192.168.137.1` |
| `OFFLINE_AFTER` | 6 giây | Quá thời gian này không nhận trạng thái thì coi là offline |
| `FIREBASE_STATUS_INTERVAL` | 10 giây | Chu kỳ ghi trạng thái lên Firestore |
| `MAX_PASSWORD_ATTEMPTS` | 3 | Số lần nhập sai PIN trước khi khóa |
| `PASSWORD_LOCK_SECONDS` | 30 | Thời gian khóa sau khi nhập sai đủ lần |
| `FIREBASE_CREDENTIALS` | file `doaniot-...json` cạnh app | Có thể ghi đè bằng biến môi trường |

Lưu ý bảo mật: endpoint `/api/access/verify` có giới hạn số lần thử (theo IP), còn `/api/access/change-password` chưa có giới hạn tương tự. Nếu muốn chặt hơn, nên thêm bộ đếm cho endpoint này.

## 7. Công cụ và thư viện dùng để dựng trang

| Thành phần | Dùng để | Ghi chú |
|---|---|---|
| Google Stitch | Sinh giao diện gốc | Bản gốc gọi CDN nên không chạy offline |
| Tailwind CSS 3.x (CLI) | Biên dịch CSS | Dùng lại bảng màu, khoảng cách, cỡ chữ của Stitch; không dùng plugin |
| `@fontsource/inter` | Font nội dung | Độ đậm 400, 500, 600 |
| `@fontsource/plus-jakarta-sans` | Font tiêu đề | Độ đậm 400, 600 |
| `fonttools` + `brotli` (`pyftsubset`) | Cắt font Latin cơ bản | Bộ ký tự tiếng Việt giữ nguyên, nhúng bằng `unicode-range` |
| SVG nhúng (kiểu Lucide) | Icon | Thay Material Symbols, dùng `<symbol>` + `<use>` |
| Firebase JS SDK 12.19.0 | Đăng nhập | Tải từ `gstatic.com`, nên phần đăng nhập vẫn cần internet |
| Python 3, Node.js, npm | Chạy quy trình dựng | |

Quy trình dựng lại (các script dựng nằm ở thư mục làm việc tạm, chưa đưa vào gói bàn giao):

1. Cài `tailwindcss@3`, `@fontsource/inter`, `@fontsource/plus-jakarta-sans` bằng npm; cài `fonttools`, `brotli` bằng pip.
2. Cắt font bản Latin với `pyftsubset` (Basic Latin, Latin-1, `–`, `—`, `’`, `•`, `…`), giữ nguyên bản Vietnamese.
3. Biên dịch CSS: `npx tailwindcss -c <config> -i <input.css> -o <out.css> --minify`, với cấu hình theme lấy từ Stitch.
4. Chuyển font sang base64 `@font-face` và chèn cùng CSS vào thẻ `<style>` của file HTML.
5. Kiểm tra không còn link ngoài ngoài hai file Firebase SDK.

## 8. Những mục của bản Stitch đã bỏ

| Mục bỏ | Lý do |
|---|---|
| 2FA / TOTP, "Sign Out All" | Chưa có chức năng phía sau, nhãn "2FA Active" dễ gây hiểu nhầm |
| Check OTA Update, Firmware v2.4.1 | Chưa có OTA |
| Độ phân giải, FPS | Chưa có API điều khiển |
| Ngưỡng nhận diện | Chưa nối với phần nhận diện; nhãn "MobileFaceNet" sai (dự án dùng HOG + SVM) |
| Thông báo (toggle), còi hú | Chưa có |
| Số điện thoại, ảnh đại diện, "Hardware Verified Biometrics" | Chưa có dữ liệu thật |
| Ảnh camera giả, SSID `..._5G`, "RTSP" | Sai với hệ thống thật (ESP32 chỉ có WiFi 2.4 GHz, ảnh lấy qua HTTP `/capture`) |
| Ngày giờ, múi giờ, vùng miền | Chưa có chức năng |

## 9. Đã kiểm tra gì

- Đã kiểm tra cú pháp script, và mọi `id` mà script dùng đều có trên trang.
- Đã chạy thử riêng các hàm: định dạng thời gian chạy, đọc RSSI, phân mức tín hiệu.
- **Chưa** chạy thử cùng Flask, Firebase và ESP32 thật.

## 10. Hạn chế và việc còn lại

- Dashboard hiện chưa đọc lựa chọn ngôn ngữ đã lưu (mặc định tiếng Việt), nên hai trang chưa dùng chung ngôn ngữ.
- Trang không còn tự quản lý ngưỡng nhận diện, độ phân giải, OTA, thông báo. Nếu cần các mục này, phải bổ sung API trên `app.py` và firmware trước rồi mới thêm lại vào giao diện.
- "Mở cửa online" hiện gọi thẳng IP nội bộ của ESP32. Muốn điều khiển từ ngoài mạng, server phải truy cập được ESP32 (cùng mạng, VPN hoặc đi qua Firebase).
