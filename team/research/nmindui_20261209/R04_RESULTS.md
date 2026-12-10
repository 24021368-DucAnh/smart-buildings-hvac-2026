# Kết quả sơ bộ R04 trên DEV-SMALL

Notebook Kaggle CPU của run `r04-3a8eeaa4eb06` hiển thị mean loss giảm từ
**0.01133136** (R01) xuống **0.01131761** (R04), tương đương khoảng **0.121%**
tính từ hai số đã làm tròn. Loss hiển thị giảm nhẹ ở cả năm ca. Fairbanks
chiếm phần lớn mức giảm. Kiểm độc lập các tệp gốc của run đang **PENDING**.

## So sánh trên năm ca

Đối chứng dùng năm cặp tòa nhà và thời tiết cố định của DEV-SMALL. Notebook
báo chế độ full, 8.640 bước mỗi lượt, với cùng ca cho R01 và R04. Loss của
mỗi ca là trị tuyệt đối của tổng reward chia số bước. Mean lấy trung bình
đều năm ca. Δ loss bằng R04 trừ R01, nên số âm thể hiện loss giảm.
[Manifest](../../../configs/benchmark_manifest.yaml) ·
[Protocol và ngưỡng xét duyệt](../../../docs/superpowers/specs/2026-12-10-nmindui-pressure-trim-design.md)

| Kịch bản | Loss R01 | Loss R04 | Δ loss (R04 − R01) |
| --- | ---: | ---: | ---: |
| building_train_1/fairbanks_1 | 0.04241208 | 0.04234868 | -0.00006340 |
| building_train_2/denver_8 | 0.00366090 | 0.00365701 | -0.00000390 |
| building_train_4/phoenix_8 | 0.00119374 | 0.00119266 | -0.00000108 |
| building_train_5/atlanta_6 | 0.00402286 | 0.00402255 | -0.00000031 |
| building_train_7/singapore_6 | 0.00536720 | 0.00536712 | -0.00000008 |

Bảng chép các giá trị notebook hiển thị đến tám chữ số thập phân. Notebook
làm tròn loss của hai policy và delta riêng. Chẳng hạn, hiệu của hai loss
hiển thị ở Denver là -0.00000389, còn notebook in delta -0.00000390. Tính
trên tổng độ lớn của năm delta đã làm tròn, Fairbanks chiếm khoảng **92%**
mức giảm. Singapore chỉ giảm **0.00000008** theo số hiển thị.

![Biểu đồ delta loss từ notebook. Thanh Fairbanks dài nhất, các thanh còn lại sát mốc 0.](R04_DISPLAYED_LOSS_DELTA.png)

Biểu đồ lấy nguyên từ output đã render trong notebook. Dùng bảng để đọc
giá trị của các ca có thanh rất ngắn.

## Can thiệp và đóng góp

R01 kế thừa observer, nhận dạng online và dispatch của **nmindui**
(SmartBuildingbynmindui v2, Apache-2.0). Thành viên nhóm đề xuất hạ áp suất
AHU. Nhóm phát triển ràng buộc giữ lưu lượng của **mọi zone**, kể cả zone
inactive, và bổ sung module bật/tắt, kiểm tra action sau encoding và
protocol đối chứng theo cặp. Codex hỗ trợ review, triển khai, kiểm thử,
đóng gói và soạn bản tổng hợp này. Giờ công của A, B và C cùng phần mỗi
người trực tiếp viết còn chưa được ghi nhận.
[Nguồn và giấy phép](PROVENANCE.json) · [Đề xuất đã chọn](PLAN_SELECTION_20261210.md)

Khi AHU đang bật và damper còn dư hành trình, R04 giảm áp suất và mở thêm
damper tương ứng. Vì lưu lượng mô hình của một zone tỉ lệ với độ mở damper
nhân căn bậc hai của áp suất, hai điều chỉnh bù cho nhau. Cùng một plan
R01, phép trim chỉ sửa áp suất AHU và damper, còn các lệnh plant, nhiệt độ
cấp, hồi lưu và bật/tắt lấy từ plan R01. Ở cùng lưu lượng, áp suất thấp
hơn làm giảm công suất quạt theo mô hình. Phép tính này giải thích mục
tiêu của can thiệp. Bảng loss cho thấy kết quả tổng hợp quan sát được
trên năm ca DEV-SMALL. [Thiết kế và giới hạn](../../../docs/superpowers/specs/2026-12-10-nmindui-pressure-trim-design.md)

## Bằng chứng còn chờ kiểm

| Hạng mục | Trạng thái |
| --- | --- |
| Kết quả full và đề nghị của driver | Notebook hiển thị `VERIFIED_FULL` và `ELIGIBLE_FOR_REVIEW`. Đề nghị này thuộc bước xét duyệt kỹ thuật. Quyết định phát hành của nhóm còn chờ. |
| Weighted comfort, cost và carbon loss từng lượt | **PENDING**. Chờ đối soát từng thành phần và kiểm ngưỡng comfort từ tệp gốc. |
| Receipt của 10 lượt, thời gian thực và CPU time | **PENDING**. Chờ xác nhận đủ 5 cặp × 8.640 bước, reward hữu hạn, số lượt guard/fallback và số lần trim thực tế. |
| SHA-256 và nguồn của dữ liệu run | **PENDING**. Chờ đối chiếu summary, ZIP, receipt, pins của source/config/packages và đầu vào kịch bản. |

Bước kiểm tiếp theo dùng `r04-summary.json` và `r04-results.zip` của chính
run này để đối chiếu loss đủ độ chính xác, các thành phần và điều kiện xét
duyệt đã chốt. Kết luận hiện tại giới hạn ở năm ca phát triển cố định.
Đánh giá leaderboard, kiểm định ý nghĩa thống kê và tuyên bố về mô hình ML
mới nằm ngoài phạm vi kết quả này.
[Trạng thái run](R04_KAGGLE_STATUS.md) · [Cách lấy tệp của run](../../KAGGLE_R04_CPU_GUIDE.md)

Nguồn số là output của notebook đã chạy do người dùng cung cấp, SHA-256
`67f4998b781af72cb0687d75c1268f3469184bfecd98d806e87e02e0e98e7eb4`.
[Các giá trị hiển thị ở dạng JSON](R04_RESULTS.json)