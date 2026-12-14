# Phân công và phạm vi đóng góp

Nhóm gồm Cù Mạnh Dũng, Đỗ Trung Hiếu và Ngọ Bùi Đức Anh. Bảng dưới mô tả trách nhiệm kỹ thuật theo luồng công việc và tài khoản có dấu vết trong Git. Tài khoản commit không chứng minh một người tự viết mọi dòng hoặc thực hiện mọi thao tác.

| Vai | Phạm vi | Dấu vết để đối chiếu |
|---|---|---|
| A · Benn326 | Điều khiển van gió, van sưởi theo vùng, PI và đón đầu. Đối chiếu lưu lượng trên VAV khi thay đổi áp suất | [ZoneController](team/policy/zone_controller.py), 62b0dde, 56d2329, e2c9ae5 |
| B · 24021368-DucAnh | Dữ liệu và đánh giá, Ridge ngoại tuyến, theo dõi hành động AHU và bơm, đối chiếu theo ca | [Dự báo](team_tools/forecast.py), 429e234, [quy trình đánh giá chung](team_tools/run_r30_comparison.py) |
| C · manhdung1126 | Vận hành hệ thống cấp nhiệt, lựa chọn lịch phục hồi, phối hợp mở và đóng ca | [Recovery MPC](team/research/nmindui_20261209/recovery_mpc.py), [Service cycle](team/research/nmindui_20261209/service_cycle.py), [3597b26](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/commit/3597b26) |

## Phần phối hợp

R04 hạ áp dựa trên van mở lớn nhất trong các vùng do cùng một AHU phục vụ. [R38](team/research/nmindui_20261209/heat_forecast.py) giữ lịch phục hồi của R26C, học tỷ lệ vùng sưởi từ các lệnh đã phát và dùng dự báo để xét kết thúc ca. Nhóm so với M46 và HOLD trên cùng tập kịch bản. Phần mở rộng R41 và R42 nghiên cứu dự báo nhiệt độ và chọn lệnh theo độ tin cậy. Các kết quả thực nghiệm được báo cáo ở cấp nhóm.

## Phạm vi hỗ trợ AI

Nhóm dùng Codex để đọc mã và tài liệu, đề xuất giả thuyết, thiết kế đối chứng, tạo và sửa mã điều khiển, viết kiểm thử, chạy mô phỏng, tổng hợp số liệu, vẽ biểu đồ, đóng gói notebook và biên tập tài liệu. Phạm vi này bao gồm R38, R41 và R42. Thành viên nhóm cũng thực hiện một số lượt kiểm thử và gửi chấm trên Kaggle. Lịch sử Git không xác lập giờ công hay tỷ lệ mã tự viết của từng người.

Codex hỗ trợ soạn khung và ví dụ trình bày báo cáo. Nhóm chịu trách nhiệm rà soát báo cáo và xác nhận đóng góp của từng thành viên. Xem [nguồn và giấy phép](SOURCES.md).
