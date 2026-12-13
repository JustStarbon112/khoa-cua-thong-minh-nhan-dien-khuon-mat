# Đề xuất tối ưu firmware ESP32-S3-CAM

## 1. Mục tiêu

Tối ưu chương trình `esp32_cam_stream.ino` theo ba hướng:

1.  Giảm tải cho camera và bộ nhớ.
2.  Tăng độ ổn định khi thiết bị hoạt động lâu dài.
3.  Đơn giản hóa giao tiếp giữa ESP32-S3-CAM và Flask.

Phạm vi thiết kế: ESP32-S3-CAM chỉ chụp và cung cấp ảnh JPEG theo chu
kỳ. Không sử dụng video stream. Flask chủ động yêu cầu ảnh để xử lý nhận
diện khuôn mặt.

---
## 2. Giảm tải camera và bộ nhớ

### Các thay đổi đề xuất

-   Xóa chức năng MJPEG stream và endpoint `/stream`.
-   Xóa HTTP Server thứ hai trên port 81; chỉ giữ một HTTP Server trên
    port 80.
-   Xóa các thành phần chỉ phục vụ stream như `stream_handler()`,
    `streamBuf` và `STREAM_FPS`.
-   Giữ endpoint `/capture` để Flask lấy ảnh JPEG.
-   Giảm tần suất thu ảnh từ khoảng 10 ảnh/giây xuống khoảng 1 ảnh/giây.
-   Dùng một chu kỳ cấu hình, ví dụ `CAMERA_CAPTURE_INTERVAL_MS = 1000`.
-   Sau khi bỏ stream, chỉ cần giữ buffer `latest` và buffer sao chép
    `capBuf` cho việc trả ảnh.

### Cách hoạt động sau khi tối ưu

1.  Camera chụp ảnh theo chu kỳ.
2.  ESP32 lưu ảnh mới nhất vào `latest`.
3.  Khi Flask gọi `/capture`, ESP32 sao chép ảnh sang `capBuf`.
4.  ESP32 trả ảnh JPEG cho Flask.
5.  Flask xử lý ảnh và thực hiện nhận diện.

### Lợi ích

-   Giảm số HTTP Server và tài nguyên quản lý kết nối.
-   Không phải duy trì luồng video liên tục.
-   Giảm số lần camera thu nhận ảnh không cần thiết.
-   Bỏ được một buffer ảnh dành riêng cho stream.

**Cấu hình khởi đầu đề xuất:** camera cập nhật ảnh mỗi 1000 ms; Flask
yêu cầu ảnh khoảng mỗi 1200--1500 ms. Đây là giá trị để bắt đầu kiểm
thử, cần điều chỉnh theo tốc độ nhận diện và chất lượng mạng thực tế.

---
## 3. Tăng độ ổn định khi hoạt động

### 3.1. Quản lý dữ liệu ảnh

Tiếp tục sử dụng `frameMutex` để bảo vệ dữ liệu `latest` khi camera task
ghi ảnh và HTTP handler đọc ảnh.

Cần bảo đảm:

-   Camera task là nơi duy nhất gọi `esp_camera_fb_get()`.
-   Sau khi xử lý, framebuffer luôn được trả lại bằng
    `esp_camera_fb_return()`.
-   HTTP handler không truy cập trực tiếp framebuffer của camera.
-   Không giữ mutex trong lúc gửi ảnh qua mạng.
-   Việc đọc các thông tin như `latest.seq` và `latest.ts` cũng phải
    được đồng bộ phù hợp.

### 3.2. Kiểm soát bộ nhớ

-   Tiếp tục ưu tiên PSRAM để lưu dữ liệu ảnh nếu bo mạch hỗ trợ.
-   Đặt giới hạn tối đa cho kích thước ảnh JPEG và buffer.
-   Ghi nhận lỗi khi cấp phát bộ nhớ thất bại.
-   Theo dõi dung lượng heap và PSRAM còn trống.
-   Hạn chế cấp phát và giải phóng bộ nhớ liên tục.

### 3.3. Kiểm tra task và HTTP Server

-   Kiểm tra kết quả tạo FreeRTOS task.
-   Kiểm tra kết quả khởi động HTTP Server.
-   Kiểm tra kết quả đăng ký từng endpoint.
-   Ghi log rõ ràng khi một thành phần khởi tạo thất bại.
-   Theo dõi mức stack còn trống của các task trong quá trình kiểm thử.

### 3.4. Cải thiện phục hồi lỗi

-   Phân biệt lỗi lấy ảnh, lỗi định dạng ảnh, lỗi cấp phát bộ nhớ và lỗi
    mutex.
-   Nếu camera gặp lỗi liên tiếp, thực hiện khởi tạo lại theo cơ chế có
    thời gian chờ.
-   Nếu Flask tạm thời không hoạt động, ESP32 tiếp tục vận hành và thử
    gửi trạng thái lại ở chu kỳ sau.
-   Nếu Wi-Fi mất kết nối, tiếp tục thử kết nối lại; không nên khởi động
    lại ESP32 chỉ vì mất mạng.
-   Duy trì các chức năng tại chỗ cần thiết khi mất kết nối mạng.

### Lợi ích

-   Hạn chế lỗi truy cập dữ liệu đồng thời.
-   Giảm nguy cơ cạn hoặc phân mảnh bộ nhớ.
-   Dễ xác định nguyên nhân khi camera hoặc mạng gặp sự cố.
-   Tăng khả năng hoạt động liên tục của thiết bị.

---
## 4. Đơn giản hóa giao tiếp giữa ESP32 và Flask

### 4.1. Chỉ sử dụng một HTTP Server

Tất cả endpoint được đăng ký trên cùng HTTP Server, port 80:

| Endpoint | Chức năng |
|---|---|
| `/capture` | Trả ảnh JPEG mới nhất |
| `/status` | Cung cấp trạng thái thiết bị |
| `/cam` | Bật hoặc tắt hoạt động camera |
| `/door` | Điều khiển servo cửa |
| `/led` | Điều khiển LED |

Không còn endpoint `/stream` và không còn port 81.

### 4.2. Flask chủ động lấy ảnh theo chu kỳ

Luồng giao tiếp:

``` text
Flask chờ đến chu kỳ lấy ảnh
          |
          v
Gửi GET /capture đến ESP32
          |
          v
ESP32 kiểm tra camera và ảnh hiện có
          |
          v
Trả ảnh JPEG
          |
          v
Flask giải mã và xử lý ảnh
          |
          v
Thực hiện nhận diện khuôn mặt
          |
          v
Chờ chu kỳ tiếp theo
```

Flask nên đặt timeout cho yêu cầu HTTP. Nếu request thất bại, ghi nhận
lỗi và thử lại ở chu kỳ tiếp theo, tránh gửi yêu cầu liên tục với tần
suất quá cao.

### 4.3. Kiểm soát ảnh mới

Mỗi ảnh được lưu nên có:

-   `seq`: số thứ tự khung hình.
-   `ts`: thời điểm ảnh được cập nhật.

ESP32 có thể trả hai thông tin này trong HTTP header, ví dụ:

``` text
X-Frame-Seq: 125
X-Frame-Timestamp: 125000
```

Flask dùng `seq` để phát hiện ảnh trùng và dùng timestamp để đánh giá độ
mới của ảnh.

Ở giai đoạn đầu, chỉ cần Flask polling phù hợp với chu kỳ camera và kiểm
tra sequence. Chưa cần xây dựng cơ chế chờ ảnh mới phức tạp.

### 4.4. Giữ riêng việc gửi trạng thái thiết bị

`statusTask` tiếp tục gửi thông tin trạng thái lên Flask theo chu kỳ, ví
dụ mỗi 2 giây.

Cần phân biệt hai luồng:

-   Flask gọi `/capture` để lấy ảnh từ ESP32.
-   ESP32 gửi trạng thái lên Flask bằng HTTP POST.

Không cần gửi dữ liệu ảnh trong gói JSON trạng thái.

### Lợi ích

-   Chỉ còn một địa chỉ HTTP Server để quản lý.
-   Luồng lấy ảnh rõ ràng, dễ kiểm tra.
-   Flask chủ động quyết định thời điểm nhận ảnh.
-   Dễ theo dõi ảnh trùng, ảnh cũ và lỗi request.

---
## 5. Cấu hình khởi đầu đề xuất

| Tham số | Giá trị khởi đầu | Ghi chú |
|---|---:|---|
| Số HTTP Server | 1 | Port 80 |
| Video stream | Không sử dụng | Xóa hoàn toàn |
| Chu kỳ camera | 1000 ms | Mục tiêu 1 ảnh/giây |
| Chu kỳ Flask polling | 1200--1500 ms | Điều chỉnh sau kiểm thử |
| Độ phân giải | VGA | Giữ để đánh giá chất lượng nhận diện |
| JPEG quality | 15 | Giữ cấu hình ban đầu |
| Framebuffer count | 2 | Có thể thử 1 để so sánh bộ nhớ |
| Framebuffer location | PSRAM | Nếu bo mạch hỗ trợ |
| Buffer HTTP | `capBuf` | Không còn `streamBuf` |
| Chu kỳ gửi trạng thái | 2000 ms | Có thể giữ ban đầu |

Các giá trị trên là cấu hình khởi đầu, chưa phải kết quả tối ưu đã được
xác nhận bằng thực nghiệm.

---
## 6. Thứ tự triển khai

Nên thay đổi theo từng giai đoạn để dễ kiểm tra và tìm lỗi.

### Giai đoạn 1 -- Bỏ stream và gộp HTTP Server

-   Xóa server port 81.
-   Xóa `/stream`, `stream_handler()` và `streamBuf`.
-   Giữ các endpoint còn lại trên port 80.
-   Biên dịch và kiểm tra từng endpoint.

**Kết quả cần đạt:** Thiết bị hoạt động với một HTTP Server và vẫn lấy
được ảnh qua `/capture`.

### Giai đoạn 2 -- Giảm tần suất camera

-   Đổi cấu hình FPS thành chu kỳ chụp ảnh.
-   Bắt đầu với chu kỳ 1000 ms.
-   Kiểm tra ảnh JPEG và sequence.
-   Theo dõi heap và PSRAM.

**Kết quả cần đạt:** Camera cập nhật ảnh theo chu kỳ, không phát sinh
lỗi bộ nhớ hoặc framebuffer.

### Giai đoạn 3 -- Hoàn thiện giao tiếp Flask

-   Flask gọi `/capture` theo chu kỳ.
-   Thiết lập timeout và xử lý lỗi request.
-   Kiểm tra sequence để phát hiện ảnh trùng.
-   Duy trì việc gửi trạng thái thiết bị qua `statusTask`.

**Kết quả cần đạt:** Flask lấy và xử lý ảnh ổn định theo chu kỳ đã chọn.

### Giai đoạn 4 -- Kiểm thử hoạt động dài hạn

Chạy thử liên tục từ 8--24 giờ và ghi nhận:

-   Số lần lấy ảnh thành công và thất bại.
-   Thời gian phản hồi `/capture`.
-   Kích thước JPEG.
-   Heap và PSRAM còn trống thấp nhất.
-   Số lần camera khởi tạo lại.
-   Số lần Wi-Fi mất kết nối và kết nối lại.
-   Số lần ESP32 khởi động lại.
-   Số ảnh trùng sequence.

---
## 7. Kết luận

Firmware nên được tối ưu theo ba hướng chính:

1.  **Giảm tải camera và bộ nhớ:** Bỏ video stream, chỉ giữ một HTTP
    Server và giảm tần suất thu ảnh xuống khoảng một ảnh mỗi giây.
2.  **Tăng độ ổn định:** Hoàn thiện đồng bộ dữ liệu, quản lý PSRAM, kiểm
    tra task và cải thiện cơ chế phục hồi camera/Wi-Fi.
3.  **Đơn giản hóa giao tiếp:** Flask chủ động gọi `/capture` theo chu
    kỳ; ESP32 trả ảnh JPEG và tiếp tục gửi trạng thái thiết bị qua
    `statusTask`.

Nên triển khai lần lượt từng giai đoạn, biên dịch và kiểm thử sau mỗi
thay đổi. Chỉ kết luận hệ thống đã ổn định sau khi có kết quả đo và thử
nghiệm chạy liên tục trên bo mạch thực tế.
