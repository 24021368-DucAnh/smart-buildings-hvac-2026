# Phân công và phạm vi đóng góp

Nhóm 3 gồm Cù Mạnh Dũng, Đỗ Trung Hiếu và Ngọ Bùi Đức Anh. Tài liệu này tách rõ ba phần: công việc của nhóm, mã nguồn mở kế thừa và phạm vi hỗ trợ của công cụ AI.

## 1. Phân công và đóng góp của nhóm

Bảng dưới mô tả trách nhiệm kỹ thuật theo luồng công việc và dấu vết Git tương ứng. Tài khoản commit không chứng minh một cá nhân tự viết toàn bộ từng dòng mã hoặc thực hiện mọi thao tác.

| Vai | Phạm vi kỹ thuật | Dấu vết đối chiếu |
|---|---|---|
| A · `Benn326` | Điều khiển van gió, van sưởi theo vùng, PI và đón đầu; đối chiếu lưu lượng VAV khi thay đổi áp suất | [ZoneController](team/policy/zone_controller.py), `62b0dde`, `56d2329`, `e2c9ae5` |
| B · `24021368-DucAnh` | Dữ liệu và khung đánh giá, Ridge ngoại tuyến theo nhóm tòa nhà tách biệt, theo dõi hành động AHU/bơm, đối chứng theo ca | [forecast.py](team_tools/forecast.py), `429e234`, [run_r30_comparison.py](team_tools/run_r30_comparison.py) |
| C · `manhdung1126` | Vận hành hệ thống cấp nhiệt, lựa chọn lịch phục hồi buổi sáng, phối hợp chu kỳ mở và đóng ca | [recovery_mpc.py](team/research/nmindui_20261209/recovery_mpc.py), [service_cycle.py](team/research/nmindui_20261209/service_cycle.py), [3597b26](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/commit/3597b26) |

**Phần phối hợp cấp nhóm:** R04 hạ áp dựa trên van mở lớn nhất trong các vùng thuộc cùng AHU. [R38](team/research/nmindui_20261209/heat_forecast.py) giữ lịch phục hồi của R26C, học tỷ lệ vùng sưởi từ lệnh đã phát và dùng dự báo trễ để xét kết thúc ca, đối chiếu trực tiếp với M46 và HOLD trên cùng kịch bản. Nhánh mở rộng R41 và R42 nghiên cứu dự báo phần dư nhiệt độ, phân vị sai số và bộ chọn lệnh theo độ tin cậy. Các kết quả thực nghiệm được báo cáo ở cấp nhóm.

## 2. Phần kế thừa nguồn mở

Nhóm không nhận mã nền nguồn mở là đóng góp của mình. Toàn bộ simulator và bộ đánh giá (`smart_buildings/`), bộ điều khiển gốc `nmindui V2` (`nmindui_original.py`), và ý tưởng earned margin từ `CtrlX` được ghi rõ phiên bản, giấy phép Apache-2.0 và phần chỉnh sửa tại [SOURCES.md](SOURCES.md), [LICENSE](LICENSE), [NOTICE](NOTICE).

## 3. Phạm vi hỗ trợ AI

Nhóm sử dụng các trợ lý lập trình AI (Codex và Antigravity) để đọc mã nguồn và tài liệu, đề xuất giả thuyết, thiết kế đối chứng, viết và rà soát mã điều khiển/công cụ kiểm tra, viết unit test, chạy mô phỏng cục bộ, tổng hợp số liệu, đóng gói notebook và biên tập tài liệu (bao gồm R38, R41 và R42). Thành viên nhóm trực tiếp kiểm duyệt phương án, chạy xác minh, gửi chấm trên Kaggle và chịu trách nhiệm cuối cùng về báo cáo cũng như nội dung bảo vệ.

Lịch sử Git không xác lập giờ công hay tỷ lệ mã tự viết của từng thành viên. Xem thêm [nguồn và giấy phép](SOURCES.md).
