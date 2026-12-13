# Kiến trúc Smart Door – Phương án A

**Trạng thái:** Đã thống nhất  
**Định hướng:** Giữ xử lý nhận diện khuôn mặt trên máy tính; sử dụng Firebase cho tài khoản, dữ liệu giám sát và điều khiển từ xa.

## 1. Quyết định quan trọng về các file Python

Cần phân biệt rõ mục đích của hai ứng dụng:

| File | Vai trò | Hướng xử lý |
|---|---|---|
| `app_train_test_esp32.py` | Chương trình kiểm thử nhận diện khuôn mặt với ESP32-S3-CAM | Chỉ dùng để test nhận diện. Không tích hợp Firebase vào file này và không dùng nó làm ứng dụng Flask chính. |
| Ứng dụng Flask chính (ví dụ file `app.py` đang dùng cho hệ thống) | Ứng dụng Smart Door chính: dashboard, xác thực, nhận trạng thái thiết bị, điều khiển và xử lý các chức năng hệ thống | Đây mới là nơi tích hợp Firebase và đồng bộ dữ liệu lên Firebase. |

**Lưu ý bắt buộc khi chỉnh sửa:** Không gộp vai trò của hai file. Không lấy `app_train_test_esp32.py` làm nền tảng để xây dựng ứng dụng Firebase. Chỉ tham khảo phần xử lý nhận diện hoặc phần lấy ảnh đã kiểm thử khi thực sự cần đưa chức năng đó vào ứng dụng Flask chính.

## 2. Kiến trúc tổng thể – Phương án A

- ESP32-S3-CAM chụp ảnh và cung cấp ảnh qua endpoint `/capture` trên mạng nội bộ.
- Ứng dụng Flask chính chạy trên laptop nhận ảnh từ ESP32, thực hiện phát hiện khuôn mặt và nhận diện bằng HOG + SVM.
- Dataset, ảnh huấn luyện, ảnh xử lý, model đã huấn luyện và các ảnh lưu cục bộ tiếp tục nằm trên laptop.
- Ứng dụng Flask chính sử dụng Firebase Admin SDK để đồng bộ dữ liệu cần thiết lên Cloud Firestore.
- Firebase Authentication quản lý tài khoản đăng nhập.
- Dashboard có thể đọc dữ liệu từ Firebase để theo dõi trạng thái hệ thống từ xa và gửi lệnh điều khiển theo luồng đã triển khai.

### Sơ đồ luồng dữ liệu

```text
ESP32-S3-CAM
     |
     | HTTP /capture (mạng LAN)
     v
Ứng dụng Flask chính trên laptop
     |
     +----> HOG + SVM
     |        |
     |        +----> Dataset / model / ảnh lưu cục bộ
     |
     +----> Firebase Admin SDK
                |
                v
           Cloud Firestore
                ^
                |
       Dashboard / người dùng
       (đăng nhập Firebase)
```

`app_train_test_esp32.py` là chương trình kiểm thử độc lập, không nằm trong luồng triển khai Firebase chính ở sơ đồ trên.

## 3. Thành phần lưu trữ

### Lưu trên laptop

- Dataset khuôn mặt và ảnh huấn luyện.
- Model HOG + SVM đã huấn luyện.
- Mã nguồn xử lý ảnh, phát hiện và nhận diện khuôn mặt.
- Ảnh chụp, ảnh người lạ và ảnh cảnh báo theo cấu hình hiện tại.
- Ứng dụng Flask chính và các log cục bộ cần thiết.

### Lưu trên Firebase

Có thể dùng Cloud Firestore cho dữ liệu dạng trạng thái và sự kiện:

- `devices/esp32s3`: trạng thái online/offline, trạng thái camera, RSSI, uptime, kết quả nhận diện gần nhất và thời điểm cập nhật.
- `events/{eventId}`: các sự kiện quan trọng như phát hiện người lạ, cảnh báo, nhập PIN sai hoặc thay đổi trạng thái thiết bị.
- `users/{uid}`: thông tin hồ sơ tài khoản cần thiết, gắn với UID của Firebase Authentication.
- `settings/access_control`: cấu hình kiểm soát truy cập; chỉ lưu mã PIN đã băm, không lưu PIN dạng văn bản thuần.
- Lệnh điều khiển camera/thiết bị: thống nhất một cấu trúc dữ liệu Firestore khi triển khai, tránh tạo nhiều nơi lưu lệnh trùng lặp.

Không lưu ảnh JPEG dạng Base64 trong Firestore. Ở giai đoạn hiện tại, ảnh tiếp tục lưu cục bộ trên laptop; chưa cần triển khai Firebase Storage.

## 4. Luồng hoạt động

### 4.1. Nhận diện khuôn mặt

1. ESP32-S3-CAM chụp ảnh và cung cấp ảnh mới qua `/capture`.
2. Flask chính lấy ảnh theo chu kỳ phù hợp.
3. Flask xử lý ảnh bằng các module nhận diện hiện có và model HOG + SVM.
4. Kết quả được hiển thị trên dashboard.
5. Flask chỉ đồng bộ trạng thái hoặc sự kiện cần thiết lên Firestore; không ghi dữ liệu cho từng khung hình nếu không cần thiết.

### 4.2. Đồng bộ Firebase

1. Flask chính khởi tạo Firebase Admin SDK bằng service account được lưu an toàn trên laptop.
2. Khi trạng thái thiết bị thay đổi hoặc đến chu kỳ đồng bộ, Flask cập nhật tài liệu thiết bị trên Firestore.
3. Khi có sự kiện quan trọng, Flask tạo bản ghi trong collection `events`.
4. Dashboard đăng nhập bằng Firebase Authentication và đọc dữ liệu được phép đọc theo Security Rules.

### 4.3. Điều khiển từ xa

Khi triển khai điều khiển từ xa qua Firebase:

1. Dashboard ghi lệnh vào vị trí dữ liệu điều khiển đã thống nhất trên Firestore.
2. Flask chính trên laptop nhận lệnh từ Firestore.
3. Flask chuyển tiếp lệnh đến ESP32 qua mạng LAN bằng giao tiếp hiện có.
4. ESP32 thực hiện lệnh và gửi trạng thái phản hồi về Flask.
5. Flask cập nhật trạng thái mới lên Firestore.

Luồng này phụ thuộc vào việc laptop đang bật, Flask đang chạy, có Internet để truy cập Firebase và vẫn kết nối được với ESP32 qua mạng nội bộ.

## 5. Phạm vi triển khai theo từng giai đoạn

### Giai đoạn 1 – Giữ nguyên phần nhận diện đã kiểm thử

- Không chỉnh sửa mục đích của `app_train_test_esp32.py`.
- Không thay đổi firmware ESP32 nếu chưa có lỗi hoặc yêu cầu cụ thể.
- Giữ nguyên model và dataset trên laptop.
- Xác nhận ứng dụng Flask chính đang chạy ổn định với endpoint `/capture`.

### Giai đoạn 2 – Tích hợp Firebase vào ứng dụng Flask chính

- Xác định chính xác file Flask chính đang được sử dụng.
- Tích hợp Firebase Admin SDK vào file Flask chính.
- Đồng bộ trạng thái thiết bị lên `devices/esp32s3`.
- Ghi các sự kiện quan trọng vào `events`.
- Kết nối chức năng tài khoản với Firebase Authentication.
- Giữ phần nhận diện và các module AI hiện có; chỉ chỉnh phần cần thiết để nối kết quả nhận diện với ứng dụng chính.

### Giai đoạn 3 – Dashboard và điều khiển từ xa

- Cho dashboard đọc trạng thái từ Firestore.
- Thiết lập Security Rules phù hợp với người dùng đã đăng nhập.
- Triển khai luồng gửi lệnh từ dashboard qua Firestore, Flask rồi đến ESP32.
- Kiểm thử trường hợp laptop hoặc ESP32 mất kết nối.

## 6. Các lưu ý bảo mật và vận hành

- Không đưa file service account JSON hoặc private key lên GitHub, website hoặc mã JavaScript phía trình duyệt.
- Nếu service account key từng bị chia sẻ công khai hoặc tải lên nơi không đáng tin cậy, cần thu hồi key đó trong Google Cloud Console và tạo key mới.
- Không lưu mật khẩu người dùng hoặc PIN dạng văn bản thuần trong Firestore.
- Không sử dụng token mặc định hoặc mật khẩu mặc định khi triển khai thực tế; cần đặt giá trị bí mật qua biến môi trường.
- Firestore Security Rules phải giới hạn quyền đọc/ghi theo người dùng và vai trò. Không xem việc ẩn nút trên giao diện là biện pháp bảo mật.
- Máy tính chạy Flask phải bật và có kết nối Internet thì mới duy trì được nhận diện, đồng bộ cloud và trung chuyển lệnh từ xa.
- Không ghi từng frame hoặc cập nhật Firestore quá dày; ưu tiên cập nhật theo chu kỳ và khi có thay đổi quan trọng.

## 7. Nguyên tắc khi tiếp tục chỉnh sửa mã nguồn

1. Luôn xác định đúng **ứng dụng Flask chính** trước khi sửa chức năng Firebase.
2. `app_train_test_esp32.py` chỉ phục vụ kiểm thử nhận diện; không sửa nó thành ứng dụng chính.
3. Không tự ý đổi endpoint, chu kỳ lấy ảnh, tên module hoặc cấu trúc model khi chưa kiểm tra mã nguồn hiện tại.
4. Khi hướng dẫn sửa code, cần chỉ rõ file, vị trí và đoạn cần thay thế; ưu tiên từng bước nhỏ.
5. Trước khi sửa, đọc đúng file người dùng cung cấp và đối chiếu với cấu trúc đang chạy; không suy đoán tên file hoặc nội dung chưa được kiểm tra.

---

**Kết luận:** Theo Phương án A, AI HOG + SVM và dữ liệu ảnh tiếp tục chạy/lưu trên laptop. Firebase được tích hợp vào **ứng dụng Flask chính** để quản lý tài khoản, trạng thái, sự kiện và dữ liệu điều khiển. `app_train_test_esp32.py` vẫn là công cụ test nhận diện riêng, không phải ứng dụng để đẩy dữ liệu lên Firebase.
