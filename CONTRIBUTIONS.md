# Phân công và phạm vi đóng góp

Nhóm gồm Cù Mạnh Dũng, Đỗ Trung Hiếu và Ngọ Bùi Đức Anh. Bảng dưới mô tả trách nhiệm kỹ thuật theo luồng công việc và tài khoản có dấu vết trong Git. Tài khoản commit không chứng minh một người tự viết mọi dòng hoặc thực hiện mọi thao tác.

| Vai | Phạm vi | Dấu vết để đối chiếu |
|---|---|---|
| A · Benn326 | Điều khiển van gió, van sưởi theo vùng, PI và đón đầu. Đối chiếu lưu lượng trên VAV khi thay đổi áp suất | [ZoneController](team/policy/zone_controller.py), 62b0dde, 56d2329, e2c9ae5 |
| B · 24021368-DucAnh | Dữ liệu và đánh giá, Ridge ngoại tuyến, theo dõi hành động AHU và bơm, đối chiếu theo ca | [Dự báo](team_tools/forecast.py), 429e234, [quy trình đánh giá chung](team_tools/run_r30_comparison.py) |
| C · manhdung1126 | Vận hành hệ thống cấp nhiệt, lựa chọn lịch phục hồi, phối hợp mở và đóng ca | [Recovery MPC](team/research/nmindui_20261209/recovery_mpc.py), [Service cycle](team/research/nmindui_20261209/service_cycle.py), [3597b26](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/commit/3597b26) |

## Phần phối hợp

R04 xuất phát từ ý tưởng giảm áp của thành viên nhóm. Bản tích hợp xét đồng thời độ mở của mọi vùng trên cùng AHU. R30 dùng lịch khởi động và đóng ca của R28C, đánh giá độ chắc chắn của lần rời phòng và kiểm tra lịch sử công suất sưởi trước khi giữ biên. So sánh R30 với R28C đo hiệu ứng của cả cụm thay đổi đó. Không quy kết chênh lệch cho một cá nhân.

## Phạm vi AI

Codex được sử dụng để đọc mã, phân tích tài liệu và log, đề xuất giả thuyết, thiết kế đối chứng, tạo và sửa mã điều khiển, viết kiểm thử, chạy một số thí nghiệm cục bộ, tổng hợp bằng chứng, đóng gói notebook và chuẩn hóa tài liệu. Các phiên bản có ghi nhận hỗ trợ AI được giữ nguyên chú thích. Một số lượt chạy Kaggle và kiểm thử được thành viên thực hiện, gửi kết quả để phân tích. Kho mã không xác lập tỷ lệ mã tự viết của từng người, giờ công hay việc từng thành viên đã duyệt toàn bộ thay đổi.

Codex cũng hỗ trợ lập khung và soạn ví dụ học cách trình bày báo cáo. Ví dụ đó được lưu riêng ngoài nhánh giao mã. Báo cáo chính thức và lời khai của từng thành viên cần do chính nhóm thực hiện theo yêu cầu môn học. Xem [nguồn và giấy phép](SOURCES.md).

## Phần nghiên cứu R41 và R42

Nhánh này lưu mô hình nhiệt học trực tuyến, bộ chọn lệnh, kiểm thử, công cụ đóng gói và các phép so sánh. Codex hỗ trợ cả việc xây dựng thuật toán, sinh mã, chạy mô phỏng và viết tài liệu. Phân công A/B/C ở trên mô tả các phần có dấu vết trong dự án gốc. Kết quả R41 và R42 được báo cáo ở cấp nhóm. Các tệp kiểm thử cho phép đối chiếu hành vi của mã, không xác lập tác giả cá nhân.
