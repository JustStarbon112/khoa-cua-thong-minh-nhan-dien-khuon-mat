# Kiến trúc nhận diện một người quen và những người còn lại là người lạ bằng HOG + SVM

## 1. Mục tiêu

Xây dựng chức năng nhận diện cho hệ thống Smart Door sử dụng ESP32-S3-CAM OV3660 và Flask.

- Chỉ có **một người được đăng ký là người quen** (KNOWN).
- Tất cả những người không được đăng ký đều được xem là **người lạ** (UNKNOWN).
- ESP32-S3-CAM chụp ảnh và cung cấp ảnh JPEG; Flask xử lý ảnh và chạy mô hình nhận diện.
- Phương pháp phân loại chính: HOG + Binary SVM.
- Bổ sung ngưỡng từ chối nhận diện (threshold/rejection threshold) và bỏ phiếu nhiều khung hình để giảm kết quả dao động.

> Lưu ý: Đây là kiến trúc và kế hoạch triển khai đề xuất. Các số lượng ảnh, kích thước ảnh và tham số mô hình bên dưới là giá trị khởi đầu để thử nghiệm, không phải cấu hình đã được kiểm chứng trên bộ dữ liệu thực tế.

## 2. Kiến trúc tổng thể

```text
ESP32-S3-CAM OV3660
        |
        | JPEG qua HTTP GET /capture
        v
Flask nhận ảnh
        |
        v
Phát hiện khuôn mặt
(tim_mat / mat_lon_nhat)
        |
        v
Cắt và chuẩn hóa khuôn mặt
(cat_mat)
        |
        v
Trích xuất đặc trưng HOG
        |
        v
Binary SVM: KNOWN / UNKNOWN
        |
        v
Kiểm tra decision score với threshold
        |
        v
Bỏ phiếu qua nhiều khung hình
        |
        +---------------------+
        |                     |
        v                     v
      KNOWN                UNKNOWN
   Người quen             Người lạ
```

Cần phân biệt ba trạng thái đầu ra:

| Trạng thái | Ý nghĩa |
|---|---|
| `NO_FACE` | Không phát hiện được khuôn mặt hợp lệ trong ảnh. |
| `KNOWN` | Khuôn mặt được mô hình xác định là người đã đăng ký và vượt ngưỡng chấp nhận. |
| `UNKNOWN` | Có khuôn mặt nhưng không được chấp nhận là người đã đăng ký. |

Không được coi `NO_FACE` là `UNKNOWN`, vì hai trạng thái này có ý nghĩa khác nhau.

## 3. Thiết kế dataset

Mô hình chỉ có hai nhãn huấn luyện:

- `KNOWN`: ảnh của người được đăng ký.
- `UNKNOWN`: ảnh của nhiều người không được đăng ký.

Mặc dù chỉ có hai nhãn, nhóm UNKNOWN cần đa dạng người và điều kiện chụp. Không nên chỉ dùng ảnh của một người làm dữ liệu người lạ, vì mô hình có thể học đặc điểm riêng của người đó thay vì học khả năng phân biệt tổng quát.

### 3.1. Quy mô khởi đầu tham khảo

| Nhóm | Số người | Số ảnh mỗi người |
|---|---:|---:|
| KNOWN | 1 | 200–300 |
| UNKNOWN | 5–8 | 100–150 |

Số lượng trên chỉ là mức khởi đầu để tổ chức thí nghiệm. Cần kiểm tra chất lượng ảnh, độ đa dạng và kết quả validation để quyết định có cần thu thập thêm dữ liệu hay không.

### 3.2. Điều kiện thu thập ảnh

Nên có nhiều biến thể thực tế:

- Góc mặt: nhìn thẳng, nghiêng trái, nghiêng phải ở mức vừa phải.
- Ánh sáng: sáng, yếu và thay đổi hướng chiếu sáng.
- Khoảng cách: gần và xa trong phạm vi camera có thể phát hiện khuôn mặt ổn định.
- Phụ kiện thường gặp: kính hoặc không kính, nếu phù hợp với người được đăng ký.
- Nhiều phiên chụp khác nhau, không chỉ chụp liên tục trong một buổi.

Ưu tiên thu thập ảnh từ chính ESP32-S3-CAM để dữ liệu gần với điều kiện suy luận thực tế. Ảnh phải có khuôn mặt đủ rõ và được phát hiện/cắt theo cùng quy trình sẽ dùng khi chạy ứng dụng.

### 3.3. Cấu trúc thư mục đề xuất

```text
dataset/
├── KNOWN/
│   └── quan/
│       ├── session_01/
│       ├── session_02/
│       └── session_03/
│
└── UNKNOWN/
    ├── person_01/
    │   ├── session_01/
    │   └── session_02/
    ├── person_02/
    │   ├── session_01/
    │   └── session_02/
    ├── person_03/
    ├── person_04/
    ├── person_05/
    └── person_06/
```

Các thư mục `person_01`, `person_02`, ... dùng để quản lý nguồn ảnh. Khi huấn luyện, tất cả các thư mục này được gán chung nhãn `UNKNOWN`.

## 4. Chia tập Train, Validation và Test

Không nên chia ngẫu nhiên từng ảnh nếu nhiều ảnh đến từ cùng một video hoặc cùng một phiên chụp. Các khung hình liền kề có thể gần giống nhau, khiến ảnh tương tự xuất hiện ở cả train và test và làm kết quả đánh giá lạc quan giả tạo.

Nên chia theo phiên chụp và người:

### TRAIN

Dùng để huấn luyện SVM.

- KNOWN: một số phiên chụp của người được đăng ký.
- UNKNOWN: ảnh của một nhóm người lạ trong tập dữ liệu.

### VALIDATION

Dùng để chọn tham số mô hình và ngưỡng từ chối.

- KNOWN: phiên chụp khác với các phiên trong TRAIN.
- UNKNOWN: có người đã xuất hiện trong TRAIN ở phiên khác và/hoặc người chưa xuất hiện trong TRAIN.

### TEST

Chỉ dùng để đánh giá cuối cùng sau khi đã khóa cấu hình và ngưỡng.

- KNOWN: phiên chụp độc lập, không dùng trong TRAIN/VALIDATION.
- UNKNOWN: nên có người chưa xuất hiện trong TRAIN để kiểm tra khả năng từ chối khuôn mặt mới.

Việc chia theo người cần được thực hiện cẩn thận: nếu muốn đo khả năng từ chối người hoàn toàn mới, phải giữ riêng một số người UNKNOWN khỏi TRAIN. Nếu cùng một người xuất hiện ở mọi tập, kết quả chỉ phản ánh khả năng nhận diện lại người đã thấy, không chứng minh khả năng tổng quát với người mới.

## 5. Quy trình tiền xử lý và trích xuất HOG

### Bước 1: Phát hiện và chọn khuôn mặt

Có thể tái sử dụng các hàm đang có trong `khuon_mat.py`:

- `tim_mat()`: phát hiện các khuôn mặt trong ảnh.
- `mat_lon_nhat()`: chọn khuôn mặt lớn nhất nếu hệ thống chỉ xử lý một khuôn mặt mỗi lần.
- `cat_mat()`: cắt vùng khuôn mặt.

Cần kiểm tra lại cách các hàm này trả về tọa độ và cách xử lý trường hợp không tìm thấy mặt trước khi tích hợp.

### Bước 2: Chuẩn hóa khuôn mặt

Quy trình tiền xử lý phải giống nhau giữa lúc huấn luyện và lúc nhận diện:

1. Cắt khuôn mặt theo cùng quy tắc.
2. Chuyển về grayscale nếu cấu hình HOG đang sử dụng ảnh xám.
3. Resize về kích thước cố định.
4. Áp dụng cùng cách chuẩn hóa pixel nếu có.

Có thể thử kích thước 64 × 64 pixel làm điểm bắt đầu, nhưng phải đối chiếu với cấu hình đang có trong `dac_trung.py`. Không tự ý đổi kích thước hoặc tham số HOG chỉ ở một phía.

### Bước 3: Trích xuất HOG

```text
Ảnh khuôn mặt đã chuẩn hóa
          |
          v
Tính gradient
          |
          v
Chia cell và block
          |
          v
Tính histogram hướng gradient
          |
          v
Vector đặc trưng HOG
```

Tất cả ảnh cần dùng cùng một cấu hình HOG, bao gồm kích thước ảnh, cell size, block size, block stride, số bins và cách chuẩn hóa block.

## 6. Huấn luyện Binary SVM

### 6.1. Mã hóa nhãn

```python
KNOWN = 1
UNKNOWN = 0
```

### 6.2. Mô hình khởi đầu

Có thể bắt đầu thử nghiệm với `LinearSVC`:

```python
from sklearn.svm import LinearSVC

model = LinearSVC(
    C=1.0,
    class_weight="balanced",
    random_state=42,
    max_iter=10000
)

model.fit(X_train, y_train)
```

`C=1.0` là giá trị khởi đầu, không phải giá trị tối ưu đã được xác định. Nên thử một số giá trị C trên TRAIN và chọn dựa trên VALIDATION. `class_weight="balanced"` hữu ích khi số lượng mẫu hai lớp không cân bằng, nhưng vẫn cần theo dõi số lượng mẫu và chỉ số từng lớp.

### 6.3. Đầu ra của SVM

Với cách mã hóa `UNKNOWN = 0`, `KNOWN = 1`, `decision_function()` trả về điểm có dấu: điểm lớn hơn hướng về lớp KNOWN và điểm nhỏ hơn hướng về lớp UNKNOWN.

```python
score = model.decision_function(X)
```

Điểm này không phải xác suất. Không được diễn giải `score = 0.95` thành xác suất đúng 95%.

## 7. Ngưỡng từ chối nhận diện (threshold)

Không nên sử dụng kết quả `predict()` mặc định như quyết định cuối cùng mà không đánh giá khả năng nhận nhầm. Có thể dùng decision score và chọn ngưỡng `T` trên VALIDATION:

\[
Result =
\begin{cases}
KNOWN, & score \ge T \\
UNKNOWN, & score < T
\end{cases}
\]

Trong đó:

- `score`: điểm từ `decision_function()`.
- `T`: ngưỡng được chọn dựa trên kết quả VALIDATION và mức chấp nhận rủi ro của hệ thống.

Ví dụ minh họa (không phải ngưỡng khuyến nghị cố định):

| Khuôn mặt | Điểm SVM | Ngưỡng T | Kết quả |
|---|---:|---:|---|
| Người được đăng ký | 1.25 | 0.40 | KNOWN |
| Người lạ A | -0.65 | 0.40 | UNKNOWN |
| Người lạ B | 0.12 | 0.40 | UNKNOWN |
| Người lạ C | 0.55 | 0.40 | KNOWN (nhận nhầm) |

Ví dụ cho thấy ngưỡng không tự động loại bỏ mọi lỗi. Cần đánh giá nhiều ngưỡng trên VALIDATION, xem FAR và FRR, sau đó chọn một ngưỡng phù hợp. Không điều chỉnh ngưỡng dựa trên TEST; TEST chỉ dùng để báo cáo kết quả cuối cùng.

## 8. Bỏ phiếu nhiều khung hình

Sau khi mô hình và threshold được đánh giá, có thể sử dụng cửa sổ 5 khung hình để giảm kết quả dao động.

Ví dụ:

| Khung hình | Kết quả |
|---|---|
| 1 | KNOWN |
| 2 | KNOWN |
| 3 | UNKNOWN |
| 4 | KNOWN |
| 5 | KNOWN |

Có thể yêu cầu ít nhất 4/5 khung hình là KNOWN mới đưa ra kết quả KNOWN. Có thể kết hợp thêm trung vị decision score của các khung hình và yêu cầu trung vị vượt threshold.

Các lưu ý:

- Khi không phát hiện mặt, cần xử lý riêng trạng thái `NO_FACE`.
- Khi camera mất kết nối hoặc ảnh không hợp lệ, không được coi đó là kết quả người lạ.
- Khi đổi sang một khuôn mặt mới hoặc mất mặt trong một khoảng thời gian, cần xóa/reset lịch sử vote phù hợp để tránh kết quả của người trước ảnh hưởng người sau.
- Bỏ phiếu không thể sửa lỗi phân loại có hệ thống. Nếu SVM liên tục phân loại người lạ thành KNOWN, cần cải thiện dữ liệu, đặc trưng hoặc mô hình trước.

## 9. Chỉ số đánh giá

Với hệ thống khóa cửa, cần đặc biệt chú ý tỷ lệ người lạ bị nhận nhầm thành người quen.

### False Acceptance Rate (FAR)

\[
FAR = \frac{\text{Số lượt người lạ bị nhận nhầm thành KNOWN}}
{\text{Tổng số lượt kiểm thử người lạ}}
\]

### False Rejection Rate (FRR)

\[
FRR = \frac{\text{Số lượt người quen bị từ chối}}
{\text{Tổng số lượt kiểm thử người quen}}
\]

- FAR thấp thể hiện hệ thống ít chấp nhận nhầm người lạ.
- FRR thấp thể hiện hệ thống ít từ chối nhầm người được đăng ký.

Cần báo cáo cả FAR và FRR, không chỉ báo cáo accuracy. Nên đánh giá cả kết quả từng khung hình và kết quả sau bỏ phiếu theo phiên kiểm thử.

## 10. Phân công nhiệm vụ cho các file Python

| File | Nhiệm vụ dự kiến |
|---|---|
| `khuon_mat.py` | Phát hiện, chọn và cắt khuôn mặt. |
| `dac_trung.py` | Chuẩn hóa ảnh và trích xuất HOG. |
| `train_svm.py` | Đọc dataset, chia tập, trích xuất đặc trưng, huấn luyện SVM, chọn threshold và lưu model/cấu hình. |
| `nhan_dien.py` | Nạp model, trích xuất đặc trưng cho ảnh mới, tính decision score, áp dụng threshold và trả kết quả. |
| `app_train.py` | Lấy ảnh từ ESP32, gọi nhận diện, hiển thị trạng thái và ghi nhật ký. |

Luồng dữ liệu tổng quát:

```text
DATASET
   |
   v
khuon_mat.py
   |
   v
dac_trung.py
   |
   v
train_svm.py
   |
   +-------> model_svm.pkl
   |
   +-------> threshold và cấu hình tiền xử lý/HOG
                   |
                   v
              nhan_dien.py
                   |
                   v
               app_train.py
                   |
                   v
                DASHBOARD
```

Model và threshold phải được lưu đồng bộ. Khi nạp model, `nhan_dien.py` cần dùng đúng cấu hình HOG và tiền xử lý đã dùng lúc huấn luyện.

## 11. Thứ tự triển khai

1. **Kiểm tra dataset hiện tại:** xác định cấu trúc thư mục, số ảnh, nhãn, chất lượng ảnh và nguồn/phiên chụp.
2. **Kiểm tra `khuon_mat.py` và `dac_trung.py`:** xác nhận quy trình phát hiện, cắt, resize và HOG giống nhau giữa train và inference.
3. **Xây dựng lại `train_svm.py`:** tạo hai lớp KNOWN/UNKNOWN, chia tập theo phiên/người, huấn luyện và chọn threshold bằng VALIDATION.
4. **Xây dựng lại `nhan_dien.py`:** trả về `NO_FACE`, `KNOWN` hoặc `UNKNOWN`, kèm decision score để kiểm tra.
5. **Tích hợp vào `app_train.py`:** hiển thị kết quả, điểm SVM, trạng thái camera và nhật ký.
6. **Kiểm thử độc lập:** thử người được đăng ký ở nhiều điều kiện và nhiều người chưa xuất hiện trong TRAIN.
7. **Đánh giá trên TEST:** báo cáo FAR, FRR, accuracy và kết quả sau bỏ phiếu.

## 12. Giới hạn và lưu ý an toàn

- HOG + SVM là phương pháp phân loại dựa trên đặc trưng hình ảnh; không đảm bảo nhận diện chính xác mọi người trong mọi điều kiện.
- Mô hình Binary SVM với UNKNOWN được huấn luyện từ một tập người lạ hữu hạn không thể đảm bảo từ chối mọi người chưa từng gặp.
- Threshold cần được đánh giá trên dữ liệu độc lập; không có một giá trị threshold phổ quát phù hợp cho mọi dataset.
- Bỏ phiếu nhiều khung hình tăng độ ổn định nhưng không thay thế việc đánh giá mô hình.
- Hệ thống này chưa phải cơ chế chống giả mạo (liveness detection). Ảnh in hoặc video có thể gây rủi ro nếu không bổ sung kiểm tra sống.
- Không nên chỉ dựa vào kết quả HOG + SVM để điều khiển khóa cửa thật khi chưa kiểm thử an toàn. Cần cơ chế xác thực bổ sung và phương án vận hành an toàn khi camera, mạng hoặc ứng dụng gặp lỗi.

## 13. Tài liệu/code cần kiểm tra trước khi chỉnh sửa

Trước khi viết lại các file, cần đối chiếu phiên bản đang chạy thực tế của:

- `train_svm.py`
- `nhan_dien.py`
- `dac_trung.py`
- `khuon_mat.py`
- Cấu trúc thư mục dataset và file model hiện tại.

Không nên tự ý thay đổi kích thước ảnh, thông số HOG, cách chọn khuôn mặt hoặc định dạng model trước khi kiểm tra code hiện tại. Mục tiêu là giữ lại những phần đang hoạt động và chỉ sửa các thành phần cần thiết để phân biệt KNOWN/UNKNOWN đáng tin cậy hơn.
