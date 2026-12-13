# Luồng hoạt động hệ thống SmartDoor

## 1. Tổng quan

### Cấu hình máy và bo mạch đã điều chỉnh

- Laptop đang dùng Wi-Fi `TripT Gaming Zone`, IP hiện tại `192.168.1.27`. ESP32 lấy IP bằng DHCP và gửi IP thực của nó trong heartbeat; Flask tự phát hiện địa chỉ camera.
- Lần đầu sau khi nạp (hoặc khi không vào được mạng đã lưu), ESP32 phát Wi-Fi `SmartDoor-<đuôi MAC>` (mật khẩu `DoorSetup8`). Kết nối Wi-Fi này bằng điện thoại/laptop và vào `http://192.168.4.1:8080`: nhập SSID `TripT Gaming Zone`, mật khẩu Wi-Fi của mạng và IP laptop hiện thời (`192.168.1.27`). ESP32 lưu cấu hình trong NVS và khởi động lại. Không cần nhập mật khẩu vào mã nguồn.
- Mỗi lần chạy: laptop kết nối `TripT Gaming Zone`, chạy `CHAY_APP.bat` -> chọn `1`, mở `http://localhost:5000/login`. Trên thiết bị khác cùng mạng, dùng `http://<IPv4 laptop>:5000/login` (hiện tại `http://192.168.1.27:5000/login`). Flask lắng nghe `0.0.0.0:5000`, không cần mở cổng 5000 ra Internet/router. Nếu Windows Firewall chặn mạng LAN, cho phép Python nhận kết nối TCP 5000 từ subnet LAN đang dùng (không mở rộng cho Internet); quyền thay đổi Firewall có thể cần Administrator. Nếu laptop đổi IP, cập nhật mục IP Flask trong trang setup của ESP32.
- Đổi sang Wi-Fi chính khác: khi không thể vào mạng cũ, ESP32 tự phát lại AP setup; nhập SSID/mật khẩu mạng mới và IP mới của laptop. Nếu mạng cũ vẫn còn hoạt động, ngắt mạng cũ hoặc đổi tên/mật khẩu để ESP32 mở AP setup. Hai thiết bị phải cùng LAN và router không được bật client isolation. Sau khi ESP32 nhận mạng mới, mở `http://<IP ESP32>/status` từ laptop để kiểm tra thiết bị (không cần đăng nhập); đăng nhập Flask để xem camera.
- Nếu không thấy `SmartDoor-...`, xem Serial Monitor 115200 từ lúc reset: sau tối đa 20 giây phải có dòng `Wi-Fi setup AP: ... IP=192.168.4.1` hoặc `Wi-Fi setup AP FAILED`. Kết nối điện thoại vào AP rồi mở `http://192.168.4.1:8080/`; thiết bị cấu hình phải ở trong AP của ESP32, không phải mạng Wi-Fi nhà. Nếu PSRAM=0 hoặc camera khởi tạo lỗi, firmware vẫn giữ trang cấu hình mạng; camera có thể cần nguồn/PSRAM tương thích trước khi dùng.
- Nếu muốn trở lại Windows Mobile Hotspot `tt`, dùng menu `5` trong launcher để mở Settings, bật hotspot, nhập `tt` và IP adapter hotspot (đã thấy `192.168.137.1`) vào trang setup. Không cần cho laptop kết nối lại hotspot mà chính nó phát.
- Khi ESP32 kết nối hotspot `tt`, firmware dùng gateway DHCP (`192.168.137.1` trên máy hiện tại) làm địa chỉ Flask, kể cả khi NVS còn lưu IP Wi-Fi chính `192.168.1.27`. Flask vẫn phải đang chạy trên laptop ở cổng 5000.
- Pin firmware: servo GPIO1, LED đỏ GPIO45, LED xanh GPIO48, relay GPIO14. Mỗi lệnh `/door?open=1` đặt lại chu kỳ: relay HIGH ngay, sau 1 giây servo quay 90 độ, ở mốc 9 giây servo về 0 độ, ở mốc 10 giây relay LOW và tự khóa. Lệnh mở lặp khi đang mở cũng khởi động lại chu kỳ 10 giây và có thể giữ relay HIGH liên tục nếu gửi lệnh liên tiếp; `/door?open=0` khóa ngay. Relay LOW lúc khởi động. Chỉ nạp và thử khi xác nhận chốt chịu được thời gian cấp điện thực tế; cần nguồn riêng phù hợp cho chốt/servo và mạch bảo vệ phần cứng nếu firmware treo.
- LED đỏ và xanh rời loại thường đấu anode qua điện trở vào lần lượt GPIO45/GPIO48, cathode GND; firmware dùng HIGH bật, LOW tắt. GPIO48 còn nối WS2812 trên board nên không thể bảo đảm LED trên board hoàn toàn không bị ảnh hưởng nếu giữ chung chân. Servo PWM GPIO1 50 Hz được giữ liên tục (thay cho ngắt xung sau 700 ms); `/status` trả `servo_pwm` và góc PWM đã ra lệnh, không phải vị trí đo được. Nếu `/status` ghi `reset_reason=9` là brownout/sụt nguồn: ngừng thử mở cửa cho đến khi nguồn cấp ổn định; ngắt nguồn chốt/servo khi kiểm tra dây, nối GND chung, tránh cấp ngược vào GPIO.
- Flask `/api/door` và `/api/access/verify` chỉ báo mở thành công nếu ESP32 trả xác nhận `open`; heartbeat cập nhật lại trạng thái `locked` khi firmware tự khóa. Đây vẫn là trạng thái lệnh từ firmware, không phải cảm biến kiểm tra vị trí chốt thật.
- Nano keypad nối ESP32-S3 USB OTG qua FTDI 9600 baud: nhập 1-12 chữ số, `*` xóa, `#` gửi PIN tới Flask `POST /api/device/keypad` (header `X-Token`). ESP32 không tự mở khi nhận phím; Flask đối chiếu PIN hash trên Firestore, đúng mới gửi `/door` và cập nhật web. Sai 3 lần khóa thử 30 giây và chụp ảnh cảnh báo nếu có ảnh camera. PIN dở dang tự xóa sau 10 giây hoặc khi rút USB; không ghi PIN vào nhật ký. Cần Flask, Firebase và kết nối mạng hoạt động để bàn phím mở được cửa.
- PIN hiện tại cho cả web và bàn phím vật lý đã được đổi thành `1234` trong Firestore; `HOUSE_PASSWORD` chỉ là giá trị khởi tạo lần đầu nếu chưa có tài liệu PIN. Trạng thái USB/FTDI và số phím đã nhận (không lộ nội dung PIN) xem tại `http://<IP ESP32>/status` hoặc trang Control. Nếu `keypad_usb=true` nhưng `keypad_connected=false`, kiểm tra OTG VBUS, dây dữ liệu D+/D-, FTDI VID 0403 và tránh cấp nguồn ngược giữa hai mạch.
- `/status` còn có `keypad_disconnects`, `keypad_last_usb_status`, `keypad_usb_error` để chẩn đoán mất USB. Firmware thử lại khi lỗi truyền tạm thời; mất thiết bị thật cần cắm lại USB OTG. PIN không xuất hiện trong log.
- Arduino IDE nhận cáp nạp ESP32 qua `COM8` (CH343). COM8 chỉ dùng để nạp/debug, không phải địa chỉ giao tiếp giữa Flask và ESP32.
- Python trên laptop là 3.13; launcher `CHAY_APP.bat` dùng Python 3.10 trở lên và kiểm tra các thư viện cần cho ứng dụng trước khi chạy.

Hệ thống hiện có ba thành phần chính:

- **ESP32-S3-CAM:** chụp ảnh, cung cấp ảnh qua HTTP, gửi trạng thái thiết bị và điều khiển servo/relay/LED cửa.
- **Máy tính chạy Flask (`app.py`):** lấy ảnh từ ESP32, nhận diện khuôn mặt, phục vụ dashboard và chuyển lệnh đến thiết bị.
- **Firebase:** Firebase Authentication quản lý đăng nhập; Cloud Firestore lưu hồ sơ, sự kiện, trạng thái thiết bị và mã PIN đã băm.

Dataset, model nhận diện và ảnh/log cục bộ được lưu trên máy tính. ESP32 và máy tính cần kết nối được với nhau trong mạng nội bộ. Flask cần chạy để nhận diện, phục vụ giao diện và chuyển lệnh cửa.

## 2. Sơ đồ luồng

```mermaid
flowchart LR
    U[Người dùng / trình duyệt] -->|Firebase Authentication| W[Dashboard web]
    W <-->|API có xác thực| F[Flask trên máy tính]
    E[ESP32-S3-CAM] -->|JPEG qua HTTP /capture| F
    E -->|Heartbeat mỗi 2 giây| F
    F --> Y[YuNet phát hiện khuôn mặt]
    Y --> S[SFace tạo vector đặc trưng]
    S --> M[SVM phân loại]
    M --> F
    F -->|Trạng thái và sự kiện| C[Cloud Firestore]
    C -->|Lệnh camera từ xa| F
    F -->|HTTP /door| E
    E --> H[Servo, relay và LED cửa]
```

## 3. Luồng khởi động

1. Chạy `python app.py` trên máy tính.
2. Flask kiểm tra model SVM tại `models/mat_svm.joblib`. Nếu chưa có model, ứng dụng dừng và cần huấn luyện bằng `train_svm.py`.
3. Flask khởi tạo Firebase Admin SDK. Nếu Firebase không sẵn sàng, tiến trình Flask vẫn có thể khởi động, nhưng các API yêu cầu xác thực Firebase không hoạt động bình thường.
4. Flask chạy tiến trình nhận diện nền, sau đó mở web server ở cổng 5000.
5. ESP32 khởi tạo camera, kết nối Wi-Fi, mở các endpoint HTTP và gửi trạng thái về Flask.
6. Người dùng mở `/login`, đăng nhập hoặc đăng ký bằng Firebase Authentication rồi vào dashboard.

## 4. Luồng camera và nhận diện

1. Firmware chụp ảnh JPEG mới khoảng mỗi 1000 ms và cung cấp ảnh tại `http://<ESP32>/capture`. Khi không có PSRAM, ưu tiên QVGA (320x240), dự phòng QQVGA nếu camera không khởi tạo được; tốc độ hiển thị còn phụ thuộc Wi-Fi, model và phần cứng. Cấu hình 1 giây là bản giảm tải ESP32, cần nạp lại firmware để có hiệu lực.
2. Tiến trình nền trong `app.py` tải ảnh qua `CAM_URL`.
3. YuNet phát hiện khuôn mặt; hệ thống chọn khuôn mặt lớn nhất trong ảnh.
4. SFace trích vector đặc trưng 128 chiều. Model SVM phân loại người đã đăng ký hoặc người lạ, kết hợp độ tin cậy và độ tương đồng cosine.
5. Kết quả được ổn định bằng bỏ phiếu trên 3 khung hình liên tiếp.
6. Flask cập nhật trạng thái nhận diện, vẽ nhãn lên ảnh và phục vụ ảnh/trạng thái cho dashboard qua `/api/cam` và `/api/state`.
7. Kết quả nhận diện được ghi vào log cục bộ. Khi phát hiện người lạ, ảnh được lưu cục bộ theo cấu hình trong `nhan_dien.py`.

**Nhận diện khuôn mặt có thể tự mở cửa sau 3 khung hình mới nhất trí là người quen** nếu ESP32 online và báo đang khóa. Chỉ thử mở một lần cho mỗi lần khuôn mặt xuất hiện, tối thiểu 15 giây giữa các lần; không gia hạn lệnh đang mở. Hệ thống chưa có chống giả mạo ảnh/video, nên không dùng nhận diện mặt đơn lẻ để bảo vệ cửa thực tế.

## 5. Luồng trạng thái thiết bị và điều khiển camera

- ESP32 gửi `POST /api/device/status` cho Flask mỗi 2 giây, kèm trạng thái camera, cửa, RSSI Wi-Fi và uptime. Request dùng header `X-Token` để xác thực thiết bị.
- Flask ghi nhận thời điểm heartbeat gần nhất; thiết bị được xem là offline nếu quá 8 giây không có heartbeat.
- Dashboard gửi lệnh bật/tắt camera đến `POST /api/command`. ESP32 nhận trạng thái mong muốn trong phản hồi heartbeat kế tiếp.
- Lệnh camera từ xa có thể được tạo trong Firestore `commands`; Flask nhận lệnh, cập nhật trạng thái mong muốn và ESP32 áp dụng ở heartbeat tiếp theo.
- Trạng thái thiết bị và kết quả nhận diện được đồng bộ lên `devices/esp32s3`; các sự kiện quan trọng được ghi vào `events` khi Firestore sẵn sàng.

## 6. Luồng mở và khóa cửa

### Mở cửa bằng PIN

1. Người dùng đăng nhập Firebase trên web và nhập PIN.
2. Flask đọc PIN hash từ Firestore tại `settings/access_control` và so sánh với PIN nhập vào.
3. Nếu đúng, Flask gửi lệnh mở cửa đến ESP32 qua `GET /door?open=1&key=...`.
4. ESP32 xác thực API key, bật relay HIGH và LED xanh, sau 1 giây servo quay tới 90 độ.
5. Sau 8 giây servo ở 90 độ (mốc 9 giây), servo về 0 độ; mốc 10 giây relay LOW, tắt LED xanh và bật LED đỏ.

PIN sai được đếm theo địa chỉ IP. Sau 3 lần sai, hệ thống khóa thử trong 30 giây, lưu ảnh cảnh báo cục bộ nếu camera có ảnh và ghi sự kiện lên Firestore nếu kết nối được.

### Điều khiển cửa trên dashboard

Dashboard cũng có thể gọi `POST /api/door` để mở hoặc khóa. Flask yêu cầu tài khoản Firebase đã đăng nhập rồi gửi lệnh tới ESP32.

### Mở cửa bằng bàn phím Nano

Nhập PIN trên bàn phím 4x4, bấm `#` để gửi; `*` xóa PIN đang nhập. Chỉ bộ USB-serial FTDI (VID 0403) ở cổng OTG được hỗ trợ. Web hiển thị trạng thái cửa từ heartbeat ESP32 và nhật ký xác thực bàn phím, không hiển thị ký tự PIN vật lý.

**Lưu ý:** route điều khiển trực tiếp này chỉ yêu cầu đăng nhập Firebase; nó không yêu cầu xác nhận PIN. Trạng thái cửa trên dashboard được đồng bộ qua heartbeat khi ESP32 online, không phải cảm biến xác nhận vị trí chốt thật.

## 7. Đăng ký khuôn mặt và huấn luyện

- `chup_dataset` lấy ảnh từ camera, phát hiện và lưu crop vào `dataset/KNOWN/<tên>` hoặc `dataset/UNKNOWN/<tên>`.
- Trang quản lý khuôn mặt của Flask cũng có thể tạo hồ sơ, chụp ảnh mẫu, đổi tên và xóa hồ sơ trong `dataset/KNOWN`.
- Với hồ sơ mới, chụp 3-8 ảnh rõ nét ở các góc và điều kiện sáng khác nhau; ảnh mờ, mặt nhỏ, có nhiều người hoặc ảnh trùng gần như hoàn toàn bị từ chối. Flask so đặc trưng SFace của hồ sơ chưa có trong SVM khi SVM báo người lạ, nên có thể nhận diện bước đầu mà không cần huấn luyện lại. Ít mẫu không bảo đảm độ chính xác hoặc chống giả mạo; phải kiểm thử người lạ trước khi dùng cho an ninh.
- `train_svm.py` dùng ảnh dữ liệu để tạo model. Sau khi cập nhật dữ liệu, cần huấn luyện lại để model SVM nhận diện được mẫu mới.
- `train_knn.py` và `models/mat_knn_sface.npz` phục vụ hướng nhận diện KNN riêng; ứng dụng Flask chính hiện nạp SVM.

## 8. Firebase và lưu trữ

| Dữ liệu | Nơi lưu |
|---|---|
| Tài khoản đăng nhập | Firebase Authentication |
| Hồ sơ người dùng | Cloud Firestore `users` |
| Trạng thái thiết bị | Cloud Firestore `devices/esp32s3` |
| Sự kiện hệ thống | Cloud Firestore `events`; một số log/ảnh vẫn ở máy tính |
| PIN mở cửa | Cloud Firestore `settings/access_control`, lưu dạng hash |
| Ảnh dataset và model | Máy tính chạy Flask |
| Ảnh người lạ/cảnh báo và CSV log | Thư mục `log/` trên máy tính |

Ứng dụng chính dùng **Cloud Firestore**. Tài liệu về Firebase Realtime Database và script kiểm thử nhận diện riêng không phải luồng đang được `app.py` sử dụng.

## 9. Vai trò các tệp chính

- `app.py`: Flask chính, API, xác thực, dashboard, nhận diện nền, PIN và tích hợp Firestore.
- `ESP32_S3_CAM_optimized/ESP32_S3_CAM_optimized.ino`: firmware camera, Wi-Fi, heartbeat, HTTP, servo và LED.
- `khuon_mat.py`: lấy ảnh camera, phát hiện/cắt khuôn mặt và lưu ảnh.
- `dac_trung.py`: trích vector khuôn mặt SFace; còn giữ một số hàm HOG cũ không phải luồng chính hiện tại.
- `nhan_dien.py`: nạp model, phân loại SVM/KNN, bỏ phiếu và ghi log.
- `train_svm.py`, `train_knn.py`: huấn luyện và đánh giá model.
- `auth.py`, `static/firebase_config.js`: giao diện đăng nhập và cấu hình Firebase phía trình duyệt.
- `app desgin/`: các trang HTML của dashboard, điều khiển, cài đặt, lịch sử và quản lý khuôn mặt.
- `app_train_test_esp32.py`: ứng dụng kiểm thử độc lập, không phải ứng dụng Flask chính.

## 10. Giới hạn khi diễn giải

Tài liệu này mô tả luồng thấy trong mã nguồn. Chưa chạy kiểm thử phần cứng trong lần rà soát này, nên các thông số như thời gian servo, độ ổn định Wi-Fi và độ chính xác nhận diện cần được xác nhận trên thiết bị thực tế.
