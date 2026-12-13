# BÁO CÁO CHI TIẾT SỬA LỖI UI/UX VÀ LUỒNG XÁC THỰC SMARTDOOR

**Dự án:** Hệ thống Khóa cửa Thông minh SmartDoor IoT Access Hub (ESP32-S3 + HOG/SVM + Firebase)  
**Ngày hoàn thành:** 24/11/2026  
**Thư mục làm việc:** `e:\đồ án iot\filecode\chỉnh sửa`  
**File báo cáo:** `Bao_cao_sua_loi_UI_UX_va_Xac_thuc.md`

---

## 1. TỔNG QUAN YÊU CẦU & HIỆN TRẠNG TRƯỚC KHI SỬA

Giao diện giám sát và điều khiển SmartDoor trên Dashboard Flask gặp 4 nhóm vấn đề quan trọng cần giải quyết triệt để:
1. **Bất đồng bộ thông tin người dùng & Thiếu Menu thả xuống:**
   - Tên người dùng và định dạng avatar không khớp giữa khu vực chào mừng bên trái và menu góc trên bên phải header.
   - Chưa có menu thả xuống tương tác khi nhấp vào tên/avatar ở cả 2 khu vực, thiếu nút Đăng xuất trực quan.
2. **Lỗi luồng Đăng nhập / Đăng ký (Sign-up / Login Flow):**
   - Người dùng chưa đăng nhập khi truy cập thẳng vào Dashboard (`/` hoặc `/dashboard`) vẫn hiển thị nguyên mẫu mockup mà không bị chặn chuyển hướng về `/login`.
   - Khi đã có token Firebase lưu trong trình duyệt, người dùng bị chuyển hướng vòng tròn hoặc không thể vào được trang Đăng ký tài khoản mới (`/signup`).
3. **Nhật ký Hoạt động (Activity Log) không chạy thời gian thực:**
   - Hoạt động chỉ cập nhật khi người dùng phát lệnh hoặc bị trống hoàn toàn khi mới mở trang.
   - Thiếu cơ chế lắng nghe sự kiện đẩy (Real-time push) từ Firestore.
4. **Nút chuyển đổi ngôn ngữ (EN/VI) và Chuông thông báo (Notification Bell) chưa đồng bộ:**
   - Cụm nút gạt `EN` / `VI` trên header không có sự kiện và không liên kết với menu chọn ngôn ngữ ở subheader.
   - Chuông thông báo hiển thị số cố định (mockup = 1), không phản ánh các sự kiện nhận diện AI thời gian thực (đặc biệt khi có người quen vào nhà hoặc người lạ xuất hiện).

---

## 2. CHI TIẾT CÁC CÔNG VIỆC ĐÃ HOÀN THÀNH

### 2.1. Đồng bộ Icon + Tên người dùng & Xây dựng Menu thả xuống (Dropdown Menu)

- **Đồng bộ hóa nhận diện người dùng:**
  - Cả góc trên bên phải thanh Header (`#header-user-name`) và khu vực chào mừng chính bên trái (`#user-display-name`) đều thống nhất hiển thị tên: **Nguyễn Vũ Thanh** (đồng thời cập nhật linh hoạt theo thuộc tính `displayName` của tài khoản Firebase khi đăng nhập).
  - Định dạng Avatar được chuẩn hóa dùng hình tròn nền xanh Primary với biểu tượng `#i-person` đồng nhất ở cả 2 vị trí.
- **Xây dựng Dropdown Menu kép nhất quán:**
  - Khi nhấp chuột vào cụm Avatar + Tên (ở góc trên phải `#top-user-btn` hoặc khu vực chào mừng `#left-user-btn`), hệ thống sẽ mở menu thả xuống được thiết kế nổi bật:
    - **Thẻ định danh tài khoản:** Hiển thị Avatar, Họ tên đầy đủ, Email và Huy hiệu chức vụ (`Admin / Homeowner` hoặc `Quản trị viên / Chủ nhà`).
    - **Lối tắt chức năng nhanh:**
      - *Điều khiển khóa* (chuyển đến `/control`).
      - *Cài đặt hệ thống* (chuyển đến `/control#settings-card`).
      - *Xem lịch sử* (cuộn mượt mà đến `#activity-log`).
    - **Nút Đăng xuất an toàn (`.app-logout-btn`):** Yêu cầu xác nhận người dùng, xóa bỏ cookie phiên làm việc, gọi `signOut(auth)` của Firebase và chuyển hướng về trang `/login`.
  - Bổ sung cơ chế tự động đóng dropdown menu khi người dùng nhấp chuột ra ngoài màn hình.
  - Cập nhật menu người dùng trên cả trang điều khiển [smart-lock-control.html](file:///e:/đồ%20án%20iot/filecode/chỉnh%20sửa/app%20desgin/smart-lock-control.html).

---

### 2.2. Khắc phục toàn diện luồng Đăng nhập & Đăng ký (Sign-up / Login Flow)

- **Bảo vệ Route ở tầng Server Flask ([app.py](file:///e:/đồ%20án%20iot/filecode/chỉnh%20sửa/app.py)):**
  - Viết hàm `get_request_token()` và `is_authenticated_request()` kiểm tra token từ HTTP Header (`Authorization: Bearer`) và Cookie an toàn (`smartdoor_token`).
  - Các route giao diện chính (`GET /`, `GET /dashboard`, `GET /control`, `GET /lock-control`) tự động kiểm tra phiên xác thực:
    - Nếu chưa có token hợp lệ: Lập tức thực hiện **HTTP 302 Redirect về `/login`**.
    - Loại bỏ hoàn toàn tình trạng người lạ truy cập trái phép xem dữ liệu giao diện mà không đăng nhập.
- **Tối ưu hóa trang Đăng nhập ([smart-lock-login.html](file:///e:/đồ%20án%20iot/filecode/chỉnh%20sửa/app%20desgin/smart-lock-login.html)):**
  - Sau khi xác thực thành công qua `signInWithEmailAndPassword`, hệ thống tự động ghi Cookie `smartdoor_token` có hiệu lực 24 giờ với cờ `SameSite=Lax`.
  - Sau đó gọi `/api/auth/profile` để đồng bộ thông tin rồi mới chuyển hướng vào Dashboard.
  - Nếu đã có phiên đăng nhập cũ, giao diện hiển thị thông báo email hiện tại kèm nút **"Đăng xuất"** để đổi tài khoản dễ dàng mà không bị chuyển hướng cưỡng bức.
- **Cho phép truy cập trang Đăng ký ([smart-lock-signup.html](file:///e:/đồ%20án%20iot/filecode/chỉnh%20sửa/app%20desgin/smart-lock-signup.html)):**
  - Gỡ bỏ vòng lặp redirect để người dùng luôn có thể mở trang `/signup` tạo tài khoản mới.
  - Tích hợp ghi cookie xác thực `smartdoor_token` ngay khi tạo tài khoản thành công qua `createUserWithEmailAndPassword`, đồng bộ họ tên lên Firestore và chuyển hướng vào Dashboard.

---

### 2.3. Nhật ký Hoạt động thời gian thực (Real-time Activity Log)

- **Lắng nghe sự kiện Firestore thời gian thực:**
  - Viết hàm `watchActivityLogs()` sử dụng Firebase SDK `onSnapshot(query(collection(db, "events"), orderBy("created_at", "desc"), limit(20)))` trong [smart-lock-dashboard.html](file:///e:/đồ%20án%20iot/filecode/chỉnh%20sửa/app%20desgin/smart-lock-dashboard.html).
  - Ngay khi có bất kỳ sự kiện nào được ghi nhận từ phần cứng ESP32 hoặc thuật toán nhận diện khuôn mặt AI, nhật ký sẽ tự động hiển thị tức thì trên giao diện mà không cần reload trang hay phát lệnh mới.
- **Đồng bộ hóa sự kiện từ Backend ([app.py](file:///e:/đồ%20án%20iot/filecode/chỉnh%20sửa/app.py)):**
  - Nâng cấp hàm `add_log(msg)` tự động lưu trường `time` và `message` lên Firestore collection `events`.
  - Cập nhật luồng AI nhận diện `recognition_worker`:
    - Người quen: Ghi nhận `"Nhận diện: NGƯỜI QUEN ([Tên])"`.
    - Người lạ: Ghi nhận `"CẢNH BÁO: Phát hiện NGƯỜI LẠ trước cửa"`.
  - Khởi tạo thông điệp khởi động hệ thống ngay khi server Flask chạy (`Khởi động hệ thống Smart Door giám sát ESP32-S3`) giúp nhật ký không bao giờ bị trống rỗng.
- **Giữ nguyên chuẩn định dạng và huy hiệu:**
  - **Success (Xanh lục):** Cho các sự kiện nhận diện người quen thành công, mở khóa cửa, xác thực mã PIN.
  - **Alert (Đỏ):** Cho các sự kiện phát hiện người lạ, nhập sai PIN, khóa bàn phím khẩn cấp.
  - **Sync (Xanh dương):** Cho các sự kiện kết nối ESP32 Online, đồng bộ Firebase, khởi động hệ thống.
  - **Info (Xám):** Cho các thông tin trạng thái khác.

---

### 2.4. Đồng bộ chuyển đổi ngôn ngữ (EN/VI) & Chuông thông báo (Notification Bell)

- **Đồng bộ cụm nút ngôn ngữ EN/VI:**
  - Gắn sự kiện `setLanguage('en')` và `setLanguage('vi')` vào cụm nút gạt EN/VI trên Header (`#lang-btn-en`, `#lang-btn-vi`), kết nối đồng thời với menu dropdown chọn ngôn ngữ ở subheader.
  - Khi chuyển đổi ngôn ngữ:
    - Cập nhật ngay style nổi bật (active) cho nút được chọn.
    - Dịch tự động toàn bộ văn bản có thuộc tính `[data-i18n]`.
    - Cập nhật phụ đề trạng thái khóa (`Locked` / `Đang khóa`), trạng thái kết nối (`Online` / `Đang kết nối`).
    - Dịch tức thời toàn bộ nội dung danh sách thông báo sang ngôn ngữ tương ứng.
- **Chuông thông báo thông minh & Thời gian thực:**
  - Bổ sung menu thả xuống danh sách thông báo (`#notif-menu`) kích hoạt khi bấm vào chuông `#notif-btn`.
  - Tự động đếm và cập nhật số lượng thông báo chưa đọc vào huy hiệu tròn (`#notif-badge`) và pill đếm (`#notif-count-pill`).
  - Tích hợp hàm `handleRecogNotification(recog)` tự động sinh thông báo khi camera phát hiện khuôn mặt:
    - **Người quen:** Tiêu đề *"Người quen vào nhà"* / *"Known Person Arrived"*, mô tả *"Đã nhận diện: [Tên]"*.
    - **Người lạ:** Tiêu đề *"CẢNH BÁO: Người lạ trước cửa!"* / *"ALERT: Stranger Detected!"*, mô tả *"Phát hiện khuôn mặt chưa đăng ký trước cửa"*.
    - **Mở khóa cửa / Thiết bị:** Thông báo mở khóa cửa từ xa, thiết bị ESP32 sẵn sàng.
  - Nút **"Đánh dấu đã đọc / Mark all as read"** cho phép xóa huy hiệu số lượng chưa đọc nhanh chóng.

---

## 3. DANH SÁCH CÁC FILE ĐÃ THỰC HIỆN CHỈNH SỬA

| STT | Đường dẫn file | Nội dung thay đổi chính |
|:---:|:---|:---|
| 1 | [app.py](file:///e:/đồ%20án%20iot/filecode/chỉnh%20sửa/app.py) | - Thêm hàm `get_request_token()` và `is_authenticated_request()` đọc cookie `smartdoor_token` & header Bearer.<br>- Thêm cơ chế chuyển hướng (Redirect `/login`) khi chưa đăng nhập cho `/`, `/dashboard`, `/control`.<br>- Tối ưu hóa `add_log()` và sự kiện cảnh báo nhận diện người lạ.<br>- Khởi tạo nhật ký hệ thống ban đầu. |
| 2 | [app desgin/smart-lock-dashboard.html](file:///e:/đồ%20án%20iot/filecode/chỉnh%20sửa/app%20desgin/smart-lock-dashboard.html) | - Chuẩn hóa tên "Nguyễn Vũ Thanh" và avatar người dùng ở cả 2 vị trí.<br>- Xây dựng 2 dropdown menu (trên header và khu vực chào mừng) có tùy chọn Đăng xuất.<br>- Tích hợp Firestore `onSnapshot` nhận diện sự kiện thời gian thực cho Activity Log.<br>- Đồng bộ nút chuyển ngôn ngữ EN/VI trên Header và Subheader.<br>- Xây dựng chuông thông báo & popup hiển thị cảnh báo người quen/người lạ theo ngôn ngữ. |
| 3 | [app desgin/smart-lock-control.html](file:///e:/đồ%20án%20iot/filecode/chỉnh%20sửa/app%20desgin/smart-lock-control.html) | - Đồng bộ Header với tên người dùng nhất quán.<br>- Thêm dropdown menu người dùng kèm nút Đăng xuất an toàn.<br>- Đồng bộ hóa lưu trữ cookie `smartdoor_token` khi đăng nhập/đăng xuất. |
| 4 | [app desgin/smart-lock-login.html](file:///e:/đồ%20án%20iot/filecode/chỉnh%20sửa/app%20desgin/smart-lock-login.html) | - Ghi cookie `smartdoor_token` ngay khi đăng nhập thành công.<br>- Thêm nút Đăng xuất/chuyển tài khoản khi trang phát hiện tài khoản đã đăng nhập từ trước.<br>- Ngăn chặn việc redirect vô tận. |
| 5 | [app desgin/smart-lock-signup.html](file:///e:/đồ%20án%20iot/filecode/chỉnh%20sửa/app%20desgin/smart-lock-signup.html) | - Cho phép người dùng truy cập form tạo tài khoản mới tự do.<br>- Ghi cookie `smartdoor_token` sau khi tạo tài khoản và chuyển hướng vào Dashboard. |

---

## 4. HƯỚNG DẪN KIỂM THỬ THỰC TẾ

1. **Khởi chạy Server Flask:**
   ```bash
   python app.py
   ```
2. **Kiểm tra luồng bảo vệ truy cập:**
   - Mở cửa sổ ẩn danh (Incognito) và truy cập: `http://localhost:5000/` hoặc `http://192.168.1.27:5000/`.
   - **Kết quả kỳ vọng:** Trình duyệt lập tức chuyển hướng (Redirect 302) đến `http://localhost:5000/login`.
3. **Kiểm tra Đăng ký & Đăng nhập:**
   - Bấm liên kết *"Sign up"* hoặc truy cập `/signup` để tạo tài khoản mới.
   - Điền thông tin và bấm Đăng ký. Sau khi thành công, hệ thống tự động đưa bạn vào Dashboard.
4. **Kiểm tra Dropdown Menu người dùng:**
   - Nhấp vào cụm tên "Nguyễn Vũ Thanh" ở thanh Header góc trên bên phải hoặc ở khu vực chào mừng bên trái.
   - **Kết quả kỳ vọng:** Menu thả xuống mở ra mượt mà, hiển thị đúng thông tin tài khoản, các lối tắt và nút Đăng xuất.
5. **Kiểm tra Đồng bộ ngôn ngữ & Chuông thông báo:**
   - Bấm nút `EN` hoặc `VI` trên thanh Header: Giao diện chuyển đổi ngôn ngữ tức thì.
   - Bấm vào Chuông thông báo ở Header: Danh sách thông báo mở ra, các thông báo người quen/người lạ được dịch tương ứng theo tiếng Anh hoặc tiếng Việt. Bấm *"Đánh dấu đã đọc"* để xóa huy hiệu.
6. **Kiểm tra Nhật ký thời gian thực:**
   - Khi camera nhận diện khuôn mặt hoặc khi bấm nút Điều khiển khóa / Bật tắt camera, Activity Log trên Dashboard tự động nhảy dòng sự kiện mới kèm nhãn thời gian và huy hiệu phân loại tương ứng mà không cần F5 tải lại trang.
