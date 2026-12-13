# Kế hoạch và báo cáo kiểm thử Smart Door

**Phiên bản hồ sơ:** 1.0  
**Ngày lập:** 29/11/2026  
**Phạm vi:** ESP32-S3-CAM, servo/LED, Flask, nhận diện khuôn mặt, Firebase và giao diện web.  
**Cách lập:** đối chiếu ảnh yêu cầu viết tay, mã nguồn và tài liệu Markdown hiện có trong dự án.

> **Trạng thái báo cáo:** Đây là kế hoạch kiểm thử kèm kiểm kê bằng chứng sẵn có. Chưa có phiên kiểm thử phần cứng trực tiếp trong lần lập hồ sơ này. Những dòng “có trong mã” chỉ xác nhận qua đọc mã, không có nghĩa chức năng đã PASS khi chạy thật. Không tự điền kết quả đo, ảnh hoặc video chưa thu được.

## 1. Mục tiêu và phạm vi

Tài liệu này chuyển yêu cầu đồ án thành các ca kiểm thử có điều kiện, bước thực hiện, kết quả mong đợi và nơi lưu bằng chứng. Phạm vi gồm:

- Phần cứng: cấu hình ESP32-S3-CAM, chân camera, servo, LED, cấp nguồn, nút/bàn phím nếu có, mô hình cửa và PCB.
- Phần mềm thiết bị: khởi động, Wi-Fi, chụp ảnh, trạng thái, điều khiển camera, servo và LED.
- Nhận diện: đăng ký ảnh khuôn mặt, phát hiện mặt, phân loại người quen/người lạ, cảnh báo, nhật ký và đánh giá SVM.
- Web/cloud: đăng nhập, dashboard, điều khiển camera/cửa, PIN, đăng ký/quản lý khuôn mặt, log, trạng thái Firebase và vận hành khi mất kết nối.

### 1.1. Các trạng thái dùng trong bảng

| Trạng thái | Ý nghĩa |
|---|---|
| **CHỜ TEST** | Chưa có phép thử thực tế và bằng chứng kèm theo. |
| **CODE CHECK** | Thấy luồng hoặc cấu hình trong mã nguồn; chưa chứng minh chạy được. |
| **CHƯA CÓ** | Không tìm thấy triển khai hoặc tài liệu/bằng chứng tương ứng trong project hiện tại. |
| **HISTORICAL DATA** | Số liệu đọc từ log/model có sẵn; không phải kết quả của một phiên test được kiểm soát. |
| **PASS / FAIL** | Chỉ dùng sau khi chạy ca test và đính kèm bằng chứng. |

## 2. Mô tả hệ thống đang kiểm thử

### 2.1. Luồng chính theo mã nguồn

```mermaid
flowchart LR
    U[Người dùng / trình duyệt] -->|Firebase Auth + API Flask| F[Flask trên máy tính]
    E[ESP32-S3-CAM] -->|HTTP JPEG /capture| F
    F --> D[YuNet phát hiện mặt]
    D --> H[HOG + Linear SVM]
    H -->|Kết quả / log / cảnh báo| F
    F -->|Firestore: trạng thái, sự kiện| C[Firebase]
    F -->|HTTP /door?open=...&key=...| E
    E --> S[Servo GPIO14]
    E --> L[LED GPIO2]
```

Ứng dụng Flask chính hiện dùng **HOG + Linear SVM**. Mã SFace/KNN trong `ai_bridge_rtdb.py` là luồng thử nghiệm riêng với Firebase Realtime Database, không phải luồng nhận diện chính của `app.py`. `app_train_test_esp32.py` cũng là công cụ kiểm thử riêng. Firmware hiện điều khiển **servo và LED**, không thấy relay được cấu hình.

Trong luồng hiện tại, người quen được hiển thị và ghi log; không thấy `recognition_worker()` tự gửi lệnh mở cửa khi nhận diện người quen. Mở cửa trong web đi qua nút điều khiển hoặc xác thực PIN. Nếu yêu cầu cuối cùng là “nhận diện đúng khuôn mặt thì tự mở cửa”, cần kiểm thử và phê duyệt riêng trước khi bật chức năng đó.

### 2.2. Thông số cấu hình trích từ mã nguồn

| Hạng mục | Giá trị trong mã | Ghi chú kiểm thử |
|---|---:|---|
| Board/luồng camera | ESP32-S3-CAM, ảnh JPEG qua HTTP `/capture` | Cần đối chiếu đúng board/cảm biến đang lắp. |
| Độ phân giải camera | VGA | `FRAME_SIZE` trong firmware. |
| Chu kỳ lấy ảnh | 1000 ms | Mục tiêu xấp xỉ 1 ảnh/giây. |
| Chất lượng JPEG | 20 | Thực đo kích thước ảnh và độ rõ mặt. |
| Tuổi ảnh tối đa | 3000 ms | Ảnh cũ hơn được xem là không còn mới. |
| Chân servo | GPIO14 | Góc khóa 0°, mở 90°. |
| Thời gian mở tự khóa | 5000 ms | Đo thời gian từ lệnh mở tới khi servo về vị trí khóa. |
| Chân LED trạng thái cửa | GPIO2 | Sáng khi mở, tắt khi khóa theo firmware. |
| Báo trạng thái ESP32 | Mỗi 2000 ms (sau chỉnh sửa) | Flask coi offline sau 8 giây không nhận báo cáo; cần nạp lại firmware mới. |
| HOG | ảnh 128 × 128, grayscale + CLAHE; cell 8 × 8, 9 bins | Giữ đồng nhất giữa train và inference. |
| Bỏ phiếu nhận diện | 5 khung, cần ít nhất 4 phiếu | Xác nhận theo cấu hình hiện hành của module nhận diện. |
| Khóa sau nhập PIN sai | 3 lần, 30 giây | Theo cấu hình `app.py`. |
| Ngưỡng RSSI trên UI | -55 / -67 / -75 dBm | Các mốc hiển thị; phải đo tại vị trí triển khai. |

Các chân bus camera được khai báo riêng trong firmware (D0–D7, XCLK, PCLK, VSYNC, HREF, SCCB). Bảng chân đầy đủ cần được đối chiếu với đúng revision bo mạch trước khi đấu ngoại vi. Không tìm thấy mã quét bàn phím trong sketch hiện tại.

## 3. Kế hoạch kiểm thử

### 3.1. Trình tự và điều kiện an toàn

1. Chụp ảnh sơ đồ đấu dây, nhãn chân, nguồn cấp, servo/chốt và mô hình cửa trước khi cấp điện.
2. Thử camera/Wi-Fi trước; sau đó mới gắn tải servo. Dùng nguồn phù hợp cho servo và nối chung GND theo thiết kế mạch.
3. Giai đoạn kiểm tra API `/door`, tháo chốt thật hoặc đặt cơ cấu trên bàn thử; không để cửa đóng người/vật ở vùng kẹp.
4. Kiểm tra nút/bàn phím và mạch PCB chỉ khi đã có phần cứng tương ứng. Ghi rõ thiết bị đo, điện áp và sơ đồ chân thực tế.
5. Thử nhận diện với người đã đăng ký và người không đăng ký trong nhiều phiên, khoảng cách, hướng mặt và điều kiện sáng khác nhau.
6. Kiểm tra Firebase bằng tài khoản thử nghiệm; không đưa mật khẩu, token, API key hoặc service-account key vào ảnh chụp/báo cáo.
7. Mỗi ca lưu mã test, ngày giờ, người thực hiện, cấu hình/model, kết quả, số liệu và bằng chứng. Chỉ đánh dấu PASS khi có bằng chứng.

### 3.2. Danh sách ca kiểm thử

#### A. Phần cứng và firmware

| ID | Chức năng / điều kiện | Cách thực hiện | Kết quả mong đợi | Kết quả hiện tại / bằng chứng |
|---|---|---|---|---|
| HW-01 | Đối chiếu board, camera và pinout; không cấp nguồn | So sơ đồ hãng/bo mạch thực tế với pin camera trong `.ino`; ghi model board và từng dây | Không trùng GPIO; không đấu nhầm nguồn/GND; có sơ đồ pinout được duyệt | **CHỜ TEST** — firmware có pin camera, nhưng chưa có biên bản đối chiếu bo thật. Ảnh: `evidence/HW-01_pinout.jpg`. |
| HW-02 | Khởi động lạnh, nguồn ổn định | Khởi động 10 lần với camera; sau đó thử lại khi servo được cấp nguồn riêng | Camera init thành công; không reset brownout; ghi số lần init lại, điện áp và dòng đỉnh | **CHỜ TEST** — chưa có số đo nguồn/Serial Monitor. |
| HW-03 | Bàn phím/nút nhập mã trên ESP | Kiểm tra ma trận phím, dây, GPIO và nhập đúng/sai trên board | Phím được đọc đúng, mã sai không mở khóa, mã đúng chỉ phát lệnh theo thiết kế | **CHƯA CÓ** — không thấy code keypad trong firmware hiện tại; cần xác nhận có gắn phần cứng ngoài hay chưa. |
| HW-04 | Mô hình cửa và PCB | Chụp tổng thể, kiểm tra PCB, đầu nối, cố định servo và cơ cấu chốt | Có mô hình lắp đặt an toàn và bản vẽ PCB/schematic khớp với board thật | **CHƯA CÓ** — chưa thấy file thiết kế PCB/schematic trong danh sách project. |
| FW-01 | Wi-Fi và báo trạng thái | Mở Serial Monitor; khởi động ESP32, theo dõi IP, RSSI, uptime và POST status | Kết nối đúng mạng; IP/Flask URL khớp; Flask nhận trạng thái trong chu kỳ cấu hình | **CODE CHECK** — firmware có HTTP status mỗi 5 giây; cần đo độ trễ/mất gói thực tế. |
| FW-02 | Chụp ảnh `/capture` | Gọi URL ESP32 nhiều lần trong ít nhất 2 phút; ghi HTTP status, kích thước JPEG, sequence, timestamp | Trả JPEG mới; sequence tăng; không cache ảnh cũ; không có lỗi giải mã kéo dài | **CODE CHECK** — endpoint `/capture` và header sequence/timestamp có trong firmware; chưa có log đo. |
| FW-03 | Ảnh hết hạn / camera tắt | Tắt camera qua `/cam?on=0`, rồi gọi `/capture`; bật lại và gọi lại | Khi tắt trả 503; sau bật camera có ảnh mới và phục hồi rõ ràng | **CODE CHECK** — nhánh 503 có trong firmware; cần xác nhận từ Flask UI. |
| FW-04 | Độ ổn định camera và bộ nhớ | Chạy camera liên tục ít nhất 30 phút; lưu `/status` mỗi phút | Không treo; ghi `cam_reinit`, free heap/PSRAM, frame bytes và số lần mất ảnh | **CHỜ TEST** — chưa có phép đo soak test. |
| FW-05 | Servo mở/khóa và LED | Trên bàn thử, gửi lệnh mở/khóa hợp lệ; quay video có đồng hồ | Servo tới 90° khi mở, về 0° khi khóa; LED đúng trạng thái; tự khóa sau khoảng 5 giây | **CODE CHECK** — mã đặt GPIO14/2, góc 0°/90°, 5000 ms; hành trình cơ khí chưa được xác nhận. |
| FW-06 | API cửa sai/thiếu key | Gọi `/door` không key, sai key, sau đó mới gọi với key thử hợp lệ | Sai/thiếu key trả 401 và không làm servo/LED đổi; key đúng điều khiển đúng trạng thái | **CODE CHECK** — firmware có kiểm tra key; test thực tế cần key thử, không ghi key vào hồ sơ. |
| FW-07 | Tự khóa sau mở | Mở cửa, đo thời gian tới khi chốt quay về | Thời gian gần 5000 ms, sai số ghi rõ; lệnh khóa thủ công có tác dụng ngay | **CHỜ TEST** — cần video và thời gian đo. |

#### B. Nhận diện, dữ liệu và model

| ID | Chức năng / điều kiện | Cách thực hiện | Kết quả mong đợi | Kết quả hiện tại / bằng chứng |
|---|---|---|---|---|
| AI-01 | Camera hiển thị và phát hiện mặt | Đăng nhập dashboard, bật camera; thử một mặt ở gần/xa, nhiều mặt và không có mặt | Ảnh mới hiển thị; khung bao đúng; không có mặt thì không giữ kết luận cũ | **CODE CHECK** — app lấy `/capture`, gọi YuNet và hiển thị; cần ghi FPS/độ trễ thực. |
| AI-02 | Người quen | Dùng người có ảnh trong `dataset/KNOWN`; chụp tối thiểu 20 lượt ở các phiên khác nhau | Nhãn người quen ổn định; ghi số đúng/sai, score SVM và điều kiện sáng/khoảng cách | **HISTORICAL DATA** — log hiện có kết quả quen; chưa phải mẫu thử có nhãn chuẩn. |
| AI-03 | Người lạ | Dùng người không có trong `KNOWN`, gồm nhiều người/phiên và thay đổi ánh sáng | Không tự mở cửa; cảnh báo người lạ; lưu log/ảnh theo tần suất cấu hình | **HISTORICAL DATA** — có 375 dòng kết quả `la` và 259 ảnh trong `log/nguoi_la`; không chứng minh độ chính xác nếu chưa gán nhãn thật. |
| AI-04 | Bỏ phiếu giữa các khung | Đưa mặt vào/ra nhanh và quan sát chuyển trạng thái; ghi các kết quả từng khung nếu có | Kết luận chỉ sau đủ 5 khung và có ít nhất 4 phiếu trùng; mất mặt thì xóa lịch sử | **CODE CHECK** — cấu hình bỏ phiếu 5/4 có trong module; chưa có video kiểm chứng. |
| AI-05 | Đăng ký khuôn mặt trên web | Đăng nhập, tạo profile, chụp ảnh qua camera, đổi tên/xóa profile | Ảnh lưu đúng `dataset/KNOWN/<profile>`; danh sách UI và dữ liệu đồng bộ | **CODE CHECK** — các route `/api/faces*` có trong app; cần xác nhận luồng UI và dữ liệu lưu. |
| AI-06 | Nhận diện khuôn mặt tự mở cửa | Đưa người KNOWN tới camera khi không thao tác nút/PIN | Chỉ mở nếu tính năng tự mở được phê duyệt và bật rõ ràng; ghi lệnh/servo | **CHƯA CÓ trong luồng app chính** — `recognition_worker()` hiện hiển thị/ghi log; không thấy gửi lệnh `/door` khi gặp KNOWN. Không tính đây là lỗi nếu yêu cầu chỉ là nhận diện/cảnh báo. |
| AI-07 | Huấn luyện và đánh giá HOG + SVM | Dùng tập đã chuẩn hóa crop; chạy train; lưu số lượng từng lớp, skip list, Validation/Test, confusion matrix, FAR/FRR | Không dùng ảnh toàn khung hình chưa crop; test tách độc lập theo người/phiên; threshold inference trùng threshold đánh giá | **CHỜ TEST** — có `train_svm.py` và model; chưa có báo cáo lần chạy kèm revision dataset. |
| AI-08 | Dataset / split | Kiểm tra nhãn và nhóm người/phiên; xác nhận không rò rỉ cùng burst qua train/validation/test | Ảnh gần trùng không nằm ở nhiều split; test độc lập đủ đa dạng | **HISTORICAL INVENTORY** — dataset có 504 ảnh KNOWN/2 thư mục người và 231 ảnh UNKNOWN/9 thư mục người; cần xác nhận nội dung và phiên chụp trước khi gọi là test độc lập. |
| AI-09 | Chuyển SVM/CNN/KNN | Nếu kiểm thử riêng `nhan_dien.py`/bridge, nạp từng model, ghi tên model và kết quả cùng một bộ ảnh | Đúng file/tiền xử lý/threshold của model; kết quả mỗi model được ghi riêng | **CHỜ TEST** — có các artifact SVM, CNN, KNN-SFace; app chính vẫn theo kiến trúc HOG + SVM. Không trộn kết quả các model. |

#### C. Web, xác thực và cloud

| ID | Chức năng / điều kiện | Cách thực hiện | Kết quả mong đợi | Kết quả hiện tại / bằng chứng |
|---|---|---|---|---|
| WEB-01 | Đăng nhập/đăng xuất Firebase Auth | Thử đăng nhập đúng/sai; đăng xuất; truy cập route dashboard khi chưa đăng nhập | Đúng vào dashboard; sai có thông báo; route bảo vệ chuyển về login; logout xóa phiên | **CODE CHECK** — tài liệu UI/auth mô tả luồng; chưa có ảnh/chụp Network thực tế. |
| WEB-02 | Giao diện dashboard và responsive | Mở Chrome/Edge desktop và màn hình hẹp; kiểm tra trạng thái, camera, thông báo, menu | Không tràn/cắt nội dung; ngôn ngữ EN/VI và menu hoạt động | **CHỜ TEST** — báo cáo UI trước ghi tính năng đã tích hợp nhưng chưa đính kèm bằng chứng trong hồ sơ này. |
| WEB-03 | Điều khiển camera từ web | Nhấn bật/tắt; theo dõi lệnh Firebase/Flask, ESP32, ảnh `/api/cam` | Trạng thái đổi trong thời gian mục tiêu; camera tắt báo rõ; bật lại tự phục hồi | **CODE CHECK** — `/api/command`, Firestore listener và `/cam` có trong thiết kế; cần chạy xuyên suốt cloud-LAN. |
| WEB-04 | Mở/khóa cửa thủ công từ web | Tài khoản hợp lệ POST mở/khóa; thử khi ESP32 online và offline | Online: servo nhận lệnh; offline: lỗi được báo rõ, giao diện không khẳng định trạng thái vật lý đã đổi | **CODE CHECK / RỦI RO** — `/api/door` có; dashboard ghi trạng thái theo lệnh gần nhất, không có công tắc phản hồi vị trí chốt. |
| WEB-05 | PIN đúng | Nhập PIN đúng trên control; đối chiếu HTTP status, access log và chuyển động servo | Server xác thực hash, gửi lệnh mở, log sự kiện; chỉ báo mở thành công khi ESP32 xác nhận | **CODE CHECK / RỦI RO** — app gọi lệnh mở sau PIN đúng nhưng cần kiểm tra cách xử lý khi HTTP tới ESP32 thất bại (xem DEF-02). |
| WEB-06 | PIN sai và khóa tạm | Nhập sai 1, 2, 3 lần; thử lại trước/sau 30 giây; camera đang sẵn sàng và đang tắt | Trả số lượt còn; tới lần 3 khóa 30 giây, tạo log và chụp ảnh nếu camera sẵn sàng | **CODE CHECK** — logic có trong app; chưa có nhật ký HTTP/video thực tế. |
| WEB-07 | Đổi PIN | Thử PIN hiện tại sai, xác nhận lệch, PIN ngắn, trùng PIN cũ, rồi đổi hợp lệ | Mã lỗi đúng; hash cập nhật; PIN cũ bị từ chối và PIN mới được xác nhận | **CODE CHECK** — route `/api/access/change-password`; cần thử Firebase thật trên tài khoản test. |
| WEB-08 | Chặn endpoint không xác thực | Gọi API door, PIN, face, state bằng token thiếu/hết hạn/sai | API trả 401/403; không có lệnh xuống ESP32 hoặc thay đổi dữ liệu | **CODE CHECK** — endpoint có kiểm tra Firebase user; cần xác minh quyền Firestore và trường hợp token thu hồi. |
| WEB-09 | Đồng bộ Firestore/Auth | Khởi động Flask khi có/không có credentials; xem `devices`, `events`, `users`, access logs | Thiếu cấu hình không làm server sập; có cấu hình thì ghi đúng sự kiện/trạng thái, không lưu PIN rõ | **CODE CHECK** — `init_firebase` xử lý lỗi; cần xác nhận console và Security Rules trên project test. |
| WEB-10 | Mất ESP32 / Flask / Internet | Ngắt từng kết nối; theo dõi dashboard và khôi phục | Trạng thái offline/ảnh lỗi rõ; thao tác cửa không bị báo thành công giả; khôi phục không cần khởi động lại thủ công | **CHỜ TEST** — logic timeout có trong mã/tài liệu; chưa có số đo thời gian phục hồi. |
| WEB-11 | Log, cảnh báo và export | Tạo người lạ, mở cửa, PIN sai; xem lịch sử và tải CSV | Sự kiện có timestamp, loại đúng, export mở được bằng Excel UTF-8 | **CODE CHECK / HISTORICAL DATA** — log CSV cục bộ có sẵn; luồng Firestore/UI cần ghi bằng chứng riêng. |
| WEB-12 | Điều khiển cửa online qua cloud | Gửi lệnh từ tài khoản hợp lệ khi laptop, Firebase và ESP32 cùng online; thử khi một thành phần offline | Cloud command → Flask → ESP32 đúng một lần; có trạng thái nhận/hoàn tất hoặc lỗi rõ | **CODE CHECK** — Firestore command listener được mô tả; cần test đường truyền thật và xác nhận không gửi lặp. |

### 3.3. Phiếu ghi kết quả cho từng ca

Sao chép phiếu này cho mỗi lần chạy. Không ghi mật khẩu, token, API key hay dữ liệu cá nhân nhạy cảm vào ảnh/video.

| Trường | Giá trị |
|---|---|
| Test ID / phiên bản phần mềm |  |
| Ngày giờ / người thực hiện |  |
| ESP32 board revision / nguồn cấp |  |
| Firmware / Flask / model / dataset |  |
| Mạng, khoảng cách, ánh sáng, người thử |  |
| Bước chạy và điều kiện đầu vào |  |
| Kết quả mong đợi |  |
| Kết quả thực tế / HTTP status / số đo |  |
| PASS / FAIL / BLOCKED |  |
| Tệp ảnh, video, Serial log, Flask log |  |
| Mô tả lỗi và mã issue |  |

## 4. Số liệu và bằng chứng hiện có

### 4.1. Kiểm kê artifact tại ngày lập báo cáo

| Nguồn | Số liệu đọc được | Cách diễn giải |
|---|---|---|
| `dataset/KNOWN` | 504 ảnh, 2 thư mục người trực tiếp dưới lớp KNOWN | Kiểm kê file hiện tại; chưa kiểm tra chất lượng/độ trùng. |
| `dataset/UNKNOWN` | 231 ảnh, 9 thư mục người trực tiếp dưới lớp UNKNOWN | Kiểm kê file hiện tại; chưa xác nhận tất cả là người độc lập. |
| `log/nhat_ky.csv` | 765 dòng dữ liệu, từ 21/11/2026 18:41:32 đến 28/11/2026 22:31:49; `quen` 390, `la` 375 | Nhật ký vận hành đã lưu, không có ground truth nên không tính accuracy/FAR/FRR. |
| Cột `do_tin` trong log | `quen`: min -0.027, trung bình 0.757, max 1.733; `la`: min -0.831, trung bình 0.366, max 1.229 | Đây là điểm decision của SVM, không phải xác suất. Log có thể gồm nhiều lần chạy/model; không dùng thay báo cáo validation/test. |
| `log/nguoi_la/` | 259 ảnh | Ảnh sự kiện cũ; cần rà soát quyền riêng tư và gán nhãn trước khi dùng làm bộ test. |
| `models/` | Có artifact `mat_svm.joblib`, `mat_cnn.pth`, `mat_knn_sface.npz` | Có file model không đồng nghĩa đã được đánh giá/chấp thuận triển khai. |
| Bằng chứng phần cứng | Chưa đính kèm ảnh lắp mạch, video servo, ảnh PCB hoặc Serial log đo kiểm trong hồ sơ | Thu bổ sung theo tên quy ước ở phần 4.2. |

### 4.2. Quy ước lưu ảnh/video/log chứng minh

Tạo thư mục `evidence/` rồi lưu theo Test ID, ví dụ:

```text
evidence/
  HW-01_pinout.jpg
  FW-02_capture_headers.png
  FW-05_servo_open_lock.mp4
  AI-02_known_session01.mp4
  AI-03_unknown_alert.png
  WEB-05_pin_success_network.png
  WEB-06_lockout_30s.mp4
  WEB-09_firestore_event.png
  logs/serial_2026-11-29.txt
  logs/flask_2026-11-29.txt
  results/test_run_2026-11-29.csv
```

Trong ảnh chụp màn hình, che email/token và mọi thông tin bí mật. Video servo cần cho thấy trạng thái trước/sau và đồng hồ hoặc timestamp để tính thời gian mở. Mỗi file trong `evidence/` phải được tham chiếu từ phiếu test tương ứng.

## 5. Lỗi, rủi ro và hướng xử lý

Các mục dưới đây được tìm thấy khi rà mã/tài liệu; đây là phát hiện tĩnh, chưa phải sự cố đã tái hiện trên thiết bị.

| ID | Phát hiện | Nguyên nhân / ảnh hưởng | Cách xử lý đề xuất | Trạng thái |
|---|---|---|---|---|
| DEF-01 | Chưa thấy xử lý bàn phím trong firmware | Chưa có quét ma trận phím/đọc input trong sketch; yêu cầu bàn phím chưa được chứng minh | Chốt loại keypad và pinout; kiểm tra xung đột với bus camera/GPIO servo; bổ sung driver và debounce; xác nhận PIN ở server hoặc thiết kế xác thực rõ ràng; thêm test đúng/sai/mất dây | Chưa sửa |
| DEF-02 | PIN đúng có thể được báo “mở cửa” dù ESP32 không nhận lệnh | `/api/access/verify` gọi `send_door_command_to_esp32()` nhưng không kiểm tra kết quả trước khi trả success | Chỉ trả trạng thái đã gửi/đã xác nhận phù hợp; nếu request lỗi thì trả lỗi, ghi event thất bại và không cập nhật UI thành mở | Chưa sửa |
| DEF-03 | Trạng thái cửa web không phản ánh cảm biến chốt thật | Firmware hiện báo lệnh/trạng thái camera; không thấy cảm biến vị trí chốt cửa gửi về Flask | Gắn công tắc hành trình/cảm biến nếu cần xác nhận vật lý; nếu chưa có thì ghi nhãn UI là “lệnh gần nhất”, không gọi là trạng thái thực | Chưa sửa |
| DEF-04 | Nhận diện khuôn mặt chưa tự mở cửa trong app chính | Luồng nhận diện hiện phân loại, ghi log/cảnh báo; không thấy gọi API mở cửa khi KNOWN | Làm rõ yêu cầu đồ án. Nếu cần tự mở, đặt chính sách bảo vệ (ngưỡng, xác nhận nhiều khung, timeout, PIN dự phòng), chỉ bật sau khi đạt chỉ tiêu FAR/FRR và thử trên bộ test độc lập | Chưa sửa |
| DEF-05 | Chưa có bằng chứng PCB/mô hình ngoại vi | Project hiện không có tệp sơ đồ PCB/schematic được tham chiếu trong hồ sơ | Bổ sung sơ đồ chân, nguồn, bảo vệ ngược cực/quá dòng, điểm nối GND và bản vẽ PCB; đối chiếu với mạch thực tế | Chờ thiết kế |
| DEF-06 | Bí mật mạng/điều khiển được khai báo trong mã firmware | Nếu chia sẻ repo/firmware, thông tin truy cập có thể bị lộ; không đưa giá trị bí mật vào báo cáo | Đưa cấu hình riêng vào file không commit hoặc secrets của môi trường build; thay/thu hồi thông tin đã bị chia sẻ; không chụp credential trong bằng chứng | Cần xử lý trước khi triển khai thật |
| DEF-07 | HOG/SVM, CNN và KNN-SFace là các luồng/model khác nhau | Dataset, tiền xử lý, score và threshold không tương đương; so sánh trực tiếp có thể sai | Mỗi lần test ghi rõ model, file checkpoint, version dataset, threshold và quy trình crop; báo cáo riêng từng model | Cần áp dụng trong báo cáo kết quả |

## 6. Điều chỉnh hệ thống và tiêu chí sau tối ưu

### 6.1. Cấu hình nền cần giữ khi chạy baseline

Để kết quả so sánh có ý nghĩa, lần baseline đầu tiên nên giữ nguyên các thông số đã có trong mã:

- Không đổi `C`, HOG descriptor hoặc Linear SVM trong cùng lượt đánh giá.
- Dùng cùng quy trình phát hiện/cắt mặt ở train và inference; với ảnh toàn cảnh, chỉ tạo đặc trưng sau khi phát hiện/cắt thành công. Ghi riêng ảnh bị bỏ qua.
- Tách train/validation/test theo người hoặc phiên chụp; không để các frame gần trùng xuất hiện ở nhiều tập.
- Dùng cùng threshold lưu trong model khi chạy inference. Ghi score SVM là decision score, không gọi là xác suất.
- Giữ camera khoảng 1 ảnh/giây, VGA, JPEG quality 20 và khung ảnh tối đa 300 KB đến khi đo được nhu cầu tối ưu.
- Giữ thời gian mở cửa 5 giây trong baseline; đo sai số thực tế trước khi thay đổi.

### 6.2. Chỉ tiêu đề xuất để nghiệm thu

Các ngưỡng dưới đây là mục tiêu đề xuất để nhóm điền/chốt, chưa phải kết quả hiện có:

| Chỉ tiêu | Cách đo | Mục tiêu đề xuất / cách quyết định |
|---|---|---|
| Tỷ lệ lấy ảnh camera | Số sequence mới / thời gian chạy | Xấp xỉ 1 ảnh/giây; ghi số frame lỗi và frame cũ. |
| Độ trễ nhận diện | Timestamp ảnh đến Flask → kết quả hiển thị | Ghi median, P95; nhóm chốt giới hạn phù hợp demo. |
| Nhận diện người quen/người lạ | Confusion matrix trên test độc lập | Báo FAR/FRR; không nghiệm thu dựa riêng accuracy. |
| False Accept Rate | Người lạ bị cho là KNOWN / tổng lượt người lạ | Đặt giới hạn theo mức an toàn cửa; không mở tự động nếu chưa đạt. |
| Thời gian servo | Thời gian từ lệnh đến mở/khóa | Đo tối thiểu 20 chu kỳ; báo trung bình, min/max và lỗi kẹt. |
| Khả năng phục hồi | Thời gian sau khi Wi-Fi/ESP32/Flask trở lại | Ghi thời gian online lại và số thao tác tay cần thiết. |
| PIN lockout | Nhập sai 3 lần và đo khóa | Khóa đủ 30 giây; không thể mở cửa trong thời gian khóa. |

### 6.3. Luồng hoạt động sau khi xác nhận

```mermaid
sequenceDiagram
    participant U as Người dùng
    participant W as Web / Flask
    participant C as ESP32-S3-CAM
    participant AI as YuNet + HOG/SVM
    participant DB as Firestore
    U->>W: Đăng nhập Firebase
    C->>W: POST trạng thái thiết bị
    W->>C: GET /capture
    C-->>W: JPEG mới
    W->>AI: Phát hiện, crop, phân loại
    AI-->>W: KNOWN / UNKNOWN + score
    W->>DB: Ghi sự kiện cần thiết
    U->>W: Mở cửa hoặc gửi PIN
    W->>C: GET /door?open=...&key=...
    C-->>W: open / locked hoặc lỗi HTTP
    W-->>U: Hiển thị kết quả đã xác nhận theo phản hồi
```

Sơ đồ này mô tả luồng hiện có/định hướng kiểm thử. Tự mở cửa chỉ thêm vào sơ đồ triển khai sau khi có yêu cầu được chốt và chính sách an toàn được duyệt.

## 7. Tiêu chí hoàn tất bộ kiểm thử

- Tất cả ca trong phạm vi được gán **PASS**, **FAIL** hoặc **BLOCKED**, không để trống trạng thái.
- Mỗi PASS có ảnh/video/log hoặc số đo truy xuất được bằng Test ID.
- Các lỗi DEF-01 đến DEF-07 có người phụ trách, mức độ, ngày xử lý và ca retest.
- Báo cáo nhận diện có confusion matrix, FAR/FRR theo từng model và test độc lập.
- Báo cáo phần cứng có pinout, nguồn, PCB/mô hình thực tế và kết quả servo/keypad nếu các phần đó nằm trong yêu cầu nghiệm thu.
- Không kết luận cửa đã mở vật lý chỉ từ trạng thái `door` trên dashboard nếu chưa có cảm biến phản hồi.

## 8. Tài liệu và mã nguồn đối chiếu

- Ảnh yêu cầu đồ án do người dùng cung cấp trong hội thoại.
- `Kien_truc_SmartDoor_Phuong_an_A.md` — kiến trúc chính, Flask + HOG/SVM + Firestore.
- `Kien_truc_HOG_SVM_nguoi_quen_nguoi_la.md` — dataset, split, threshold, FAR/FRR.
- `De_xuat_toi_uu_firmware_ESP32-S3-CAM_da_sua.md` — camera, bộ nhớ và phục hồi firmware.
- `Bao_cao_tich_hop_App_Design.md`, `Bao_cao_sua_loi_UI_UX_va_Xac_thuc.md` — UI, Auth, API và kịch bản tích hợp.
- `smart-lock-settings.md`, `test_firebase_rtdb.md` — cài đặt, Firebase và luồng thử nghiệm SFace riêng.
- `app.py`, `auth.py`, `nhan_dien.py`, `train_svm.py`, `dac_trung.py`, `khuon_mat.py`, `ESP32_S3_CAM_optimized/ESP32_S3_CAM_optimized.ino`.

