
## 11. Quy trình train và test nhận diện khuôn mặt

### 11.1. Mục tiêu

Hệ thống cần phân biệt hai tình huống ở mức kiểm soát truy cập: **khuôn mặt thuộc một người đã đăng ký (KNOWN)** và **khuôn mặt không thuộc danh sách đăng ký (UNKNOWN)**. Trong lúc huấn luyện, mỗi người KNOWN vẫn có tên/lớp riêng để model học danh tính; khi kiểm tra truy cập, các lớp người đã đăng ký được gộp thành quyết định KNOWN.

Luồng đang dùng trong `train_svm.py` và Flask chính là **YuNet + SFace + SVM RBF**. Đây không phải HOG. Các hàm HOG còn trong `dac_trung.py` là phần cũ/tiện ích, không phải đặc trưng được dùng bởi pipeline SVM hiện tại.

### 11.2. Chuẩn bị dữ liệu

1. Thu ảnh khuôn mặt và lưu theo cấu trúc `dataset/KNOWN/<tên_người>/...` và `dataset/UNKNOWN/<nhóm_người_lạ>/...`.
2. Có thể chụp ảnh từ ESP32 bằng script `chup_dataset`; script phát hiện và lưu crop khuôn mặt. Các ảnh nguồn khác có thể được chuẩn bị bằng công cụ crop tương ứng.
3. Script huấn luyện bỏ ảnh trùng nội dung bằng mã MD5 và bỏ qua ảnh không đọc được hoặc không trích được vector khuôn mặt.
4. Cần có cả KNOWN lẫn UNKNOWN. UNKNOWN nên gồm nhiều người và phiên thu thập khác nhau để đánh giá khả năng từ chối người lạ, thay vì chỉ dùng một người làm UNKNOWN.

### 11.3. Trích xuất đặc trưng và huấn luyện

- `trich_vector()` trong `dac_trung.py` dùng YuNet tìm/căn chỉnh khuôn mặt rồi SFace tạo embedding 128 chiều, chuẩn hóa L2.
- `train_svm.py` huấn luyện pipeline `StandardScaler` + `SVC` kernel RBF, `C=2.0`, `gamma="scale"`, cân bằng trọng số lớp và bật xác suất.
- Model dự đoán lớp người. Mỗi người KNOWN có centroid embedding riêng được tính từ dữ liệu train.
- Khi dự đoán, kết quả chỉ được chấp nhận nếu lớp dự đoán không phải UNKNOWN, độ tin cậy SVM đạt ngưỡng và cosine similarity với centroid của người đó đạt ngưỡng. Nếu thiếu điều kiện, kết quả bị hạ xuống UNKNOWN.

### 11.4. Chia Train / Validation / Test

Script chia **theo nhóm phiên chụp**, không chia ngẫu nhiên từng ảnh riêng lẻ. Ảnh cùng một phiên được giữ trong cùng một tập để hạn chế việc những ảnh gần như giống nhau xuất hiện đồng thời ở train và test.

- Nếu tên ảnh có timestamp, khoảng cách lớn hơn 1.800 giây được xem là phiên mới.
- Nếu một người chỉ có một phiên, script chia danh sách ảnh thành tối đa ba khối liên tiếp làm nhóm thay thế.
- Mỗi lớp cần ít nhất ba nhóm để có nhóm train, validation và test.
- Khi có nhiều nhóm, tỷ lệ mục tiêu xấp xỉ **70% train, 15% validation, 15% test**; cách chia có seed cố định 42 để có thể lặp lại.
- Chỉ tập train được dùng để fit model và tính centroid trong lượt đánh giá. Validation dùng chọn ngưỡng. Test được giữ riêng để đánh giá cuối.

### 11.5. Chọn ngưỡng và đánh giá

Trên validation, script thử nhiều ngưỡng xác suất SVM và cosine similarity. Mục tiêu FAR cấu hình là **không quá 1%**. Trong các ngưỡng đạt mục tiêu FAR, script ưu tiên ngưỡng có FRR thấp hơn. Ngưỡng được chọn sau đó dùng để đánh giá validation và test độc lập.

Các chỉ số script in ra:

| Chỉ số | Ý nghĩa trong bài toán này |
|---|---|
| Accuracy | Tỷ lệ dự đoán KNOWN/UNKNOWN đúng trên toàn bộ mẫu |
| Precision (KNOWN) | Trong các mẫu được nhận là KNOWN, tỷ lệ thực sự thuộc KNOWN |
| Recall (KNOWN) | Trong các mẫu KNOWN thật, tỷ lệ được nhận ra |
| F1-score | Trung bình điều hòa giữa precision và recall |
| FAR | Tỷ lệ UNKNOWN bị nhận nhầm thành KNOWN; đây là lỗi đáng chú ý với khóa cửa |
| FRR | Tỷ lệ KNOWN bị từ chối thành UNKNOWN |
| Confusion matrix | Số mẫu UNKNOWN/KNOWN dự đoán đúng và nhầm theo từng hướng |

Không nên chỉ báo cáo accuracy. Cần nêu FAR và FRR cùng số lượng mẫu của từng lớp, vì dữ liệu lệch lớp có thể làm accuracy trông cao dù model vẫn chấp nhận nhầm người lạ.

### 11.6. Tạo model để chạy thật

Sau khi in kết quả test, script fit lại model và centroid trên toàn bộ dữ liệu đã trích xuất, rồi lưu bundle vào `models/mat_svm.joblib`. Bundle bao gồm classifier, tên lớp, centroid, nhãn UNKNOWN và các ngưỡng đã chọn. Flask chính nạp bundle này lúc khởi động.

Lệnh huấn luyện:

```bash
python train_svm.py
```

Model KNN tại `models/mat_knn_sface.npz` là một lựa chọn riêng, được tạo bởi script KNN tương ứng. `models/mat_cnn.pth` cũng là artifact khác; Flask chính hiện không nạp model CNN hay KNN.

### 11.7. Test nhận diện khi chạy hệ thống

Trong vận hành, Flask lấy ảnh JPEG từ ESP32, tìm khuôn mặt lớn nhất, trích SFace vector và áp dụng classifier/ngưỡng đã lưu. Module `nhan_dien.py` yêu cầu 3 khung hình trong bộ bỏ phiếu cùng thống nhất trước khi đưa ra kết quả ổn định. Người quen/người lạ được hiển thị và ghi nhận; nhận diện KNOWN hiện **không tự gửi lệnh mở cửa**.

Khi kiểm thử thực tế nên giữ riêng các phiên hoặc người không dùng lúc train, rồi thử nhiều điều kiện sáng, khoảng cách, góc mặt và camera. Ghi lại model, phiên bản dataset, ngưỡng, số mẫu, confusion matrix, FAR, FRR và log/ảnh minh chứng. Đánh giá offline trên tập test và kiểm thử camera thời gian thực là hai phần khác nhau; cần báo cáo cả hai.

### 11.8. Trạng thái kết quả hiện có

Mã nguồn có đầy đủ bước chia tập, chọn ngưỡng và tính chỉ số. Tuy nhiên, trong hồ sơ hiện có chưa thấy báo cáo kết quả train/test độc lập đã lưu kèm confusion matrix và số mẫu theo từng tập. Các file model có sẵn chứng minh đã có artifact được tạo, nhưng không thay thế được kết quả đánh giá hoặc bằng chứng kiểm thử thực tế. Vì vậy không ghi một con số độ chính xác/FAR/FRR cụ thể khi chưa có log lần chạy tương ứng.

### 11.9. Đoạn trình bày ngắn

> “Phần nhận diện được huấn luyện theo pipeline YuNet, SFace và SVM. Ảnh được phát hiện và căn chỉnh khuôn mặt, sau đó SFace chuyển thành vector đặc trưng 128 chiều. SVM học các lớp người đã đăng ký và lớp UNKNOWN. Dữ liệu được chia theo phiên chụp thành train, validation và test để tránh ảnh gần trùng lọt sang nhiều tập. Train dùng để học model, validation dùng chọn ngưỡng SVM/cosine với mục tiêu FAR không quá 1%, còn test được giữ độc lập để đo accuracy, precision, recall, F1, FAR, FRR và confusion matrix. Sau khi đánh giá, model triển khai được fit lại trên toàn bộ dữ liệu và lưu cho Flask. Khi chạy thật, hệ thống bỏ phiếu trên ba khung hình; kết quả nhận diện hiện chỉ ghi nhận người quen/người lạ, chưa tự mở cửa.”

## 12. Đánh giá kết quả train/test và thực nghiệm

### 12.1. Kết quả được cung cấp

| Model | Validation | Test | Nhận xét ban đầu |
|---|---|---|---|
| SVM RBF | Accuracy 64,52%; Precision 1,00; Recall 0,3529; FAR 0%; FRR 64,71% | Accuracy 100%, nhưng test chỉ có **1 KNOWN và 28 UNKNOWN** | Kết quả validation yếu ở khả năng nhận người đã đăng ký. Test 100% không đủ mẫu KNOWN để kết luận model tốt. |
| KNN cosine, K=5 | FAR 0% và FRR 0% trên **14 UNKNOWN, 75 KNOWN** | Accuracy 99,04%; FAR 0,75%; FRR 1,35% trên **134 UNKNOWN, 74 KNOWN** | Số liệu nhìn tốt hơn, nhưng cách chia KNOWN theo từng ảnh làm các ảnh cùng người/phiên có thể lọt vào cả train và test, khiến kết quả bị lạc quan. |

SVM test có ma trận `[[28, 0], [0, 1]]`. Một KNOWN được nhận đúng không đại diện cho hiệu năng trên nhiều người/phiên. Đặc biệt, validation đã từ chối 11/17 mẫu KNOWN (FRR 64,71%); đây là dấu hiệu rõ rằng model chưa ổn định để triển khai mở cửa tự động.

KNN test có ma trận `[[133, 1], [1, 73]]`. FAR 0,75% là 1 trường hợp UNKNOWN trong 134 mẫu; FRR 1,35% là 1 trường hợp KNOWN trong 74 mẫu. Đây là kết quả tốt trên bộ test đã chạy, nhưng chưa phải bằng chứng đủ mạnh cho hiệu năng ngoài thực tế vì split KNOWN ngẫu nhiên theo ảnh chứ không theo phiên. Validation FAR 0/14 UNKNOWN cũng còn ít để khẳng định mức FAR thấp.

### 12.2. Vì sao test cao nhưng thực nghiệm có thể khác

1. **Tập test SVM mất cân bằng nghiêm trọng.** Chỉ có một mẫu KNOWN nên accuracy 100% chủ yếu nói rằng 28 ảnh UNKNOWN được từ chối đúng; nó không kiểm tra đáng tin cậy khả năng nhận người nhà.
2. **KNN có nguy cơ rò rỉ giữa train và test ở lớp KNOWN.** `train_knn.py` chia ngẫu nhiên từng ảnh KNOWN. Ảnh chụp liên tiếp hoặc cùng một phiên có thể gần như giống nhau và xuất hiện ở cả hai phía. Model vì thế có thể đạt điểm cao offline nhưng kém với góc mặt/ánh sáng/khoảng cách mới.
3. **Validation KNN có ít UNKNOWN.** Không có false accept trên 14 ảnh là đáng khích lệ nhưng chưa đủ để bảo đảm an toàn; một ảnh nhầm đã tương đương FAR 7,14% trên tập nhỏ này.
4. **Hai nhánh train dùng cách xử lý ảnh khác nhau.** `train_svm.py` dùng chung `trich_vector()` trong `dac_trung.py` với lúc chạy SVM. `train_knn.py` tự phát hiện/căn chỉnh trên ảnh nguồn và không thêm viền cho crop nhỏ như `trich_vector()` khi chạy thật. Chênh lệch cách crop, kích thước mặt và căn chỉnh có thể làm embedding train/test không giống embedding realtime.
5. **Điều kiện hình ảnh thực tế khác dữ liệu train.** Ảnh chụp trong nhà có thể mờ, thiếu sáng, ngược sáng, lệch góc, phản sáng trên kính hoặc khuôn mặt quá gần camera. Các yếu tố này làm YuNet chọn box khác hoặc SFace tạo vector kém ổn định.
6. **Điểm trên cửa sổ không cùng thang đo giữa model.** SVM đang hiển thị cosine similarity tới centroid; KNN hiển thị `1 - cosine distance` trung bình của các láng giềng gần nhất. Vì vậy các số như 0,76 và 0,60 không thể so sánh trực tiếp.
7. **File KNN có khả năng không phải artifact vừa huấn luyện.** Log người dùng ghi model được lưu tại `E:\đồ án iot\filecode\models\mat_knn_sface.npz`, trong khi `nhan_dien.py` nạp từ `E:\đồ án iot\filecode\chỉnh sửa\models\mat_knn_sface.npz`. Do `train_knn.py` đặt `ROOT_DIR` bằng thư mục cha của project, đường dẫn đầu ra hiện lệch khỏi thư mục model mà app đang đọc. Model KNN đang dùng trong ảnh có thể là bản cũ. Cần so sánh timestamp/hash hoặc sửa cấu hình đường dẫn rồi train lại đúng vị trí trước khi đánh giá KNN realtime.
8. **Ảnh thực nghiệm được gửi chỉ thể hiện người `vu` được báo KNOWN.** Đây là một ca nhận đúng nếu `vu` là người đã đăng ký; hai ảnh không cho biết hệ thống xử lý người lạ ra sao. Cần test riêng người chưa đăng ký để xác định có false accept hay không.

### 12.3. Kết luận hiện tại

Chưa thể kết luận “KNN tốt hơn SVM” hoặc “hệ thống nhận diện chính xác 99–100%” từ các số liệu này. SVM hiện có validation FRR rất cao và test KNOWN chỉ một mẫu. KNN có kết quả test hứa hẹn nhưng split KNOWN có nguy cơ rò rỉ, đồng thời model vừa train và model được runtime nạp có thể nằm ở hai đường dẫn khác nhau. Ảnh thực nghiệm cho thấy cả hai nhánh nhận được một người KNOWN trong khung hình; chưa phải phép thử đủ để đối chiếu độ chính xác tổng thể.

### 12.4. Cách kiểm tra lại để so sánh công bằng

- Dùng cùng một tập dữ liệu và cùng quy tắc split cho SVM/KNN; giữ nguyên tập test, không dùng test để chọn threshold.
- Tách KNOWN theo phiên chụp, không theo ảnh. Nếu muốn đo khả năng tổng quát tới người đã đăng ký, mọi ảnh của cùng một phiên phải nằm hoàn toàn ở một split.
- Đảm bảo mỗi split có đủ KNOWN và UNKNOWN; báo cáo số người, số phiên và số ảnh sau khi trích xuất thành công.
- Dùng chung một hàm phát hiện/crop/alignment/embedding cho train và realtime, hoặc chứng minh hai pipeline tương đương.
- Sửa đường dẫn đầu ra của `train_knn.py` để khớp với `nhan_dien.py`; sau khi train, xác nhận log nạp đúng file bằng đường dẫn tuyệt đối và thời gian tạo.
- Thử trên camera với nhiều lượt độc lập: người đăng ký qua nhiều phiên/ánh sáng/góc khác nhau và nhiều người chưa đăng ký. Ghi nhãn thật từng lượt và lập confusion matrix, FAR, FRR.
- Không bật tự mở cửa dựa trên nhận diện cho tới khi false accept được đo trên test độc lập đủ lớn và được xác nhận qua thực nghiệm.
