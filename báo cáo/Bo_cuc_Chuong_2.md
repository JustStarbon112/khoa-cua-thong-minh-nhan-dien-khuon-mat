# CHƯƠNG 2: TỔNG QUAN GIẢI PHÁP CÔNG NGHỆ

Đoạn dẫn ngắn giới thiệu nội dung chương.

## 2.1. Tổng quan về hệ thống khóa cửa thông minh
- 2.1.1. Khái niệm hệ thống khóa cửa thông minh — trích dẫn [2], [4]
- 2.1.2. Ứng dụng IoT trong hệ thống kiểm soát ra vào — [2], [5], [6], [9]
- 2.1.3. Các phương thức xác thực người dùng — Bảng 2.1; [1], [2], [3]
- 2.1.4. Mô hình khóa cửa sử dụng nhận diện khuôn mặt và mật mã — Hình 2.1, Bảng 2.2; [7]

## 2.2. Tổng quan về công nghệ IoT
- 2.2.1. Khái niệm Internet of Things
- 2.2.2. Kiến trúc cơ bản của hệ thống IoT — Hình 2.2; [8], [9]
- 2.2.3. Giao thức truyền thông Wi-Fi — [10]
- 2.2.4. Giao thức HTTP trong giao tiếp thiết bị và máy chủ — [11]

## 2.3. Tổng quan về phần cứng
- 2.3.1. Vi điều khiển ESP32-S3 CAM — [12]
- 2.3.2. Module camera OV2640 — [13]
- 2.3.3. Cảm biến phát hiện chuyển động PIR (nếu sử dụng)
- 2.3.4. Bàn phím nhập mật mã
- 2.3.5. Module Relay
- 2.3.6. Khóa điện
- 2.3.7. LED hiển thị trạng thái (có ví dụ tính điện trở hạn dòng)

## 2.4. Tổng quan về công nghệ nhận diện khuôn mặt
- 2.4.1. Khái niệm xử lý ảnh và thị giác máy tính
- 2.4.2. Nguyên lý phát hiện khuôn mặt — Bảng 2.3; [14], [15]
- 2.4.3. Nguyên lý trích xuất đặc trưng khuôn mặt — [16], [17]
- 2.4.4. Phương pháp so sánh và xác thực khuôn mặt — công thức (2.1)–(2.4)
- 2.4.5. Các yếu tố ảnh hưởng đến độ chính xác nhận diện — [8]

## 2.5. Tổng quan về công nghệ phần mềm
- 2.5.1. Ngôn ngữ lập trình Python
- 2.5.2. Thư viện OpenCV và công nghệ nhận diện khuôn mặt được lựa chọn (YuNet + SFace) — [18]
- 2.5.3. Framework Flask xây dựng Web Server — Bảng 2.4; [19]
- 2.5.4. Cơ sở dữ liệu SQLite — [20]
- 2.5.5. HTML, CSS và JavaScript

## 2.6. Tổng kết chương
- Bảng 2.5: Tổng hợp công nghệ lựa chọn và vai trò trong hệ thống

## Tài liệu tham khảo của Chương 2
- [10]–[20], nối tiếp [1]–[9] của Chương 1

---

## Danh mục hình, bảng, công thức

| Mã | Nội dung | Nằm ở mục |
|----|----------|-----------|
| Hình 2.1 | Lưu đồ xác thực kết hợp khuôn mặt và mật mã | 2.1.4 |
| Hình 2.2 | Kiến trúc ba tầng của hệ thống khóa cửa thông minh | 2.2.2 |
| Bảng 2.1 | So sánh một số phương thức xác thực trong khóa cửa điện tử | 2.1.3 |
| Bảng 2.2 | Các tình huống xác thực và quyết định của hệ thống | 2.1.4 |
| Bảng 2.3 | So sánh Haar Cascade và YuNet trong phát hiện khuôn mặt | 2.4.2 |
| Bảng 2.4 | Các điểm cuối dự kiến của máy chủ Flask | 2.5.3 |
| Bảng 2.5 | Tổng hợp công nghệ lựa chọn và vai trò trong hệ thống | 2.6 |
| (2.1) | Độ tương đồng cosine | 2.4.4 |
| (2.2)–(2.4) | FAR, FRR, độ chính xác | 2.4.4 |

## Lưu ý khi thay mục

1. **Số bảng, hình, công thức:** bỏ hoặc thêm mục có bảng/hình thì đánh lại số các mục phía sau.
2. **Số trích dẫn [n]:** bỏ một nguồn thì các số [n] sau nó đổi theo; dấu nối [a]–[b] chỉ dùng cho các số liền nhau.
3. **Bảng 2.5 (mục 2.6):** tóm tắt cả chương, phải cập nhật theo các mục đã đổi.
4. **Mục 2.4.2, 2.4.3, 2.5.2:** phụ thuộc nhau; đổi công nghệ nhận diện thì sửa cả ba.
