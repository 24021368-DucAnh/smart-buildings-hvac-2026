# Cập nhật: R04 đã audit VERIFIED

Đủ10arm, mọi gateđạt, meanlossgiảm0.1213676536%.
[Bằng chứng](R04_VERIFIED_RESULTS.json) · [Kết luận](R04_RESULTS.md).
Các log/PENDING dưới đây là lịch sử trước khi nhận gói và chạy audit.

# Kết quả Kaggle do user cung cấp — chờ kiểm artifact

Run: `r04-3a8eeaa4eb06`. Nguồn bằng chứng hiện có: log notebook user chép vào
chat10/12/2026, chưa có r04-summary.json hoặc r04-results.zip để audit độc lập.
Không dùng số đã làm tròn này thay bộ kết quả chính thức từng ca.

| Mốc log | Nội dung |
|---|---|
|75.0s|full,8640steps/arm, bắt đầu driver|
|9850.9s|VERIFIED_FULL|
|9851.1s|Mean loss R01=0.01133136;R04=0.01131761|
|9851.1s|Driver recommendation:ELIGIBLE_FOR_REVIEW|

Giảm mean loss xấp xỉ0.121% từ số hiển thị đã làm tròn. Đây là DEV-SMALL,
không phải điểm leaderboard hoặc bằng chứng thuật toán ML mới. Nhãn eligible
của driver cho biết gates được báo đạt, chưa thay technical/human release review.

Việc tiếp theo: B tải summary và ZIP hiện có; A kiểm flow/guard/reset evidence;
C lập bảng5ca comfort/cost/carbon, xác minh đủ10arm và source/runtime/configpins,
viết kết luận cùng hạn chế. Không mở thêm benchmark chỉ để đợi review.
Trước khi có artifacts, không gán số từng ca hoặc precision cao hơn log.
Main chứa code nghiên cứu và kế hoạch, controller/default/notebookR01 giữ nguyên.


## Notebook output đã kiểm tra

User đã cung cấp notebook chạy xong. Đã đọc output cả5ca, không có error output.
Notebook SHA256: `67f4998b781af72cb0687d75c1268f3469184bfecd98d806e87e02e0e98e7eb4`.
Các số dưới đây đúng precision hiển thị8chữ số; không suy giá trị raw nhiều chữ số hơn.

| Kịch bản | Loss R01 | Loss R04 | Δ loss (R04 − R01) |
| --- | ---: | ---: | ---: |
| building_train_1/fairbanks_1 | 0.04241208 | 0.04234868 | -0.00006340 |
| building_train_2/denver_8 | 0.00366090 | 0.00365701 | -0.00000390 |
| building_train_4/phoenix_8 | 0.00119374 | 0.00119266 | -0.00000108 |
| building_train_5/atlanta_6 | 0.00402286 | 0.00402255 | -0.00000031 |
| building_train_7/singapore_6 | 0.00536720 | 0.00536712 | -0.00000008 |

Cả5ca đều có delta loss âm theo output notebook. Mean và nhãn eligibility khớp
log đã gửi. Chưa có summary/ZIP để kiểm cost/carbon/comfort chi tiết, hash receipt
và runtime/provenance độc lập. Không commit notebook user chạy hoặc URL output riêng tư.
