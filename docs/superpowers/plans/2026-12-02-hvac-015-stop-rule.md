# Điều kiện dừng cho mục tiêu Kaggle 0,015

## Đầu ra cuối

Kết thúc bằng một trong hai kết luận. **Đề xuất dùng một lượt nộp** nếu có một
policy đã khóa source, đạt mọi kiểm tra dưới đây và notebook chạy lại khớp
policy đã đo. **Chưa có ứng viên đủ bằng chứng** khi chạm ngưỡng dừng sớm hoặc
hết ngân sách kiểm chứng. Khi đó bàn giao bản tốt nhất, bảng điểm, nguyên nhân
không đạt và phần chưa kiểm. Không tự mở vòng thử thứ ba.

## Tính ngược từ điểm đích

- Public Score hiện có là 0,04832. Để đạt 0,015 cần giảm **68,96%**.
- Stage1 V2 đã có DEV-SMALL full **0,04495711** và Public **0,04832**.
  Tỷ lệ Public/DEV là **1,0748**. Nếu dùng đúng tỷ lệ này, ngưỡng DEV tương ứng
  là **0,01396**. Đây là một checkpoint lịch sử, chưa đủ để ước lượng xác suất.
- Đặt ngưỡng đề xuất nộp ở **0,01250** trên từng bộ mô phỏng đầy đủ bên dưới.
  Dự phòng **20%** theo công thức `0,01250 × 1,20 = 0,01500`.
  20% là khoảng đệm ra quyết định, không phải khoảng tin cậy.
- Điểm mỗi ca là trị tuyệt đối của reward trung bình trên đúng 8.640 bước.
  Điểm bộ ca là trung bình đều theo ca. Không ghép các cửa sổ ngắn với điểm
  full hoặc gán ngưỡng 0,015 cho mọi ca riêng lẻ.

## Hai cổng trong cùng một vòng

### 1. Cổng pilot, dùng ngân sách đang được phép

Chỉ xét hai biến thể đã có source: **bù thiếu nhiệt kéo dài** và **tối ưu một
xung nhiệt theo hai mốc đo**. Giữ Unified làm đối chứng. Hệ số theo tường ngoài
và hạ nhiệt độ ban đêm đã được thử và không mở lại trong vòng này.

1. Mỗi biến thể có tối đa hai lượt, với các đối chứng đã có được tái sử dụng
   nếu hash input, timestamp và occupancy khớp. Thử cửa sổ Fairbanks 288 bước
   và generated-dev Fairbanks 144 bước. Qua bước này nếu giảm **ít nhất 5%**
   loss ở Fairbanks 24 giờ và **không làm tăng** loss ở generated-dev lạnh.
   Hai ngày generated-dev không được so chéo nếu start khác nhau. Bù thiếu nhiệt
   là ứng viên đầu tiên vì đã có cặp đối chứng. Chỉ thử xung nhiệt nếu ứng viên
   này trượt bước 1.
2. Chọn tối đa **một** biến thể qua bước 1 để chạy bảy cửa sổ đã khai báo
   trong các pilot Unified. Trung bình đều trên bảy cửa sổ phải **≤0,015** và
   mỗi cửa sổ phải không tệ hơn V2 đã đối chiếu. Đây chỉ là điều kiện đáng dùng
   thời gian cho kiểm chứng dài.
3. **Dừng sớm** ngay khi cả hai biến thể trượt bước 1 hoặc ứng viên duy nhất
   trượt bước 2. Có thể dừng bước 2 ngay khi một ca xấu hơn V2 hoặc tổng loss
   các cửa sổ đã chạy vượt **0,10500**. Ngân sách tối đa: **11 lượt ứng viên mới, 25 phút wall,
   một worker**, giới hạn nào đến trước. Tính cả lượt ứng viên đã bắt đầu
   trong cổng này. Không tính các lượt đối chứng hoàn tất trước khi chốt luật.

### 2. Cổng đề xuất nộp, sau khi được phép benchmark dài

Khóa đúng **một** policy và mọi tham số trước khi xem điểm. Dùng:

- **DEV-SMALL:** năm ca cố định của nhóm, 8.640 bước mỗi ca. Dùng lại bằng chứng
  V2 nếu source, evaluator, input, metrics và đủ bước khớp.
- **Generated DEV độc lập với chỉnh tham số:** building_0502 và building_0504,
  mỗi tòa đủ năm weather strip khai báo trong manifest. V2 và ứng viên dùng
  đúng cùng evaluator và input. Hai tòa này chưa dùng để chọn biến thể.
  Holdout riêng của nhóm vẫn đóng.

Qua cổng nếu thỏa đồng thời:

1. Mean DEV-SMALL **≤0,01250** và mean 10 ca generated **≤0,01250**.
2. Mean riêng của **mỗi tòa generated ≤0,01500**. Mean riêng theo từng khí
   hậu trên hai tòa **không xấu hơn V2**. Điều này tránh để toàn bộ gain đến từ
   một tòa duy nhất hoặc đánh đổi khí hậu lạnh lấy phép trung bình.
3. Có đủ 8.640 bước/lượt, exact membership, action hợp lệ, notebook nguồn rõ,
   replay khớp action, kiểm reset và chạy thử với giao diện nộp. Kiểm giới hạn
   runtime hiện hành từ nguồn chính thức trước khi đề xuất. Ghi rõ mức bằng
   chứng cho nhóm A/C review. Điểm Kaggle vẫn chỉ được xác nhận sau khi chấm.

**Dừng** nếu vượt ngân sách **25 lượt full mới hoặc 10 giờ wall**, nếu một
kiểm tra runtime/hợp đồng bắt buộc trượt, hoặc khi có thể chứng minh tổng loss
đã chạy vượt ngân sách của bộ ca. Ngân sách tổng loss là **0,06250** cho 5 ca
shipped và **0,12500** cho 10 ca generated. Kết quả những ca chưa chạy có loss
không âm, nên chạy thêm không thể cứu một tổng đã vượt ngưỡng. Nếu cổng pilot
qua mà benchmark dài vẫn chưa được phép, dừng ở bản đã khóa và bảng bằng
chứng để người dùng quyết định có cấp ngân sách kiểm chứng không.

## So ngay với kết quả hiện tại

| Đại lượng | Giá trị | Cách dùng |
| --- | ---: | --- |
| Unified, 5 cửa sổ 144 bước | 0,01663 | Chẩn đoán, chưa phải điểm full |
| Unified, 2 cửa sổ generated-dev 144 bước | 0,03036 | Cho thấy khoảng cách của pilot khi đổi tòa |
| Fairbanks 144 bước nếu bốn ca kia giữ nguyên, để mean pilot 5 ca đạt 0,015 | ≤0,03900 | Unified đang 0,04715, cần giảm thêm 17,28% ở ca này |
| Fairbanks 144 bước nếu bốn ca kia giữ nguyên, để mean pilot 5 ca đạt 0,0125 | ≤0,02650 | Minh họa khoảng đệm; đây không phải ngưỡng full riêng ca |

Hai pilot bù thiếu nhiệt đã khởi chạy trước khi chốt quy tắc này và hiện đã
hoàn tất. Fairbanks 24 giờ giảm loss **0,07519 → 0,06819 (−9,31%)**. Ca
generated-dev lạnh ngày 28/03 giảm **0,04457 → 0,03716 (−16,62%)**. Hai cặp
đã đối chiếu hash CSV, timestamp và occupancy. Bù thiếu nhiệt qua bước 1.
Bản xung nhiệt có kiểm thử thành phần và được giữ ngoài vòng này.
Chưa mở bước 2, benchmark dài,
holdout, merge hoặc submit. Những giới hạn pilot và kiểm chứng dài ở trên là
đề xuất ra quyết định, không thay điểm đích và không phải điều khoản Kaggle.

## Kết quả áp dụng

Đã chạy cổng với đúng bản bù thiếu nhiệt và dừng sau 4/7 cửa sổ.
Tổng loss 0,11097339 > 0,10500, cổng trả `STOP_IMPOSSIBLE_MEAN`.
Xem [bản bàn giao cuối vòng](2026-12-02-hvac-015-handoff.md). Kết luận
chưa đủ bằng chứng để nộp và không mở thêm vòng tự động.
