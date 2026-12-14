# Mốc phát triển

| Giai đoạn | Mã Git | Kết quả hoặc quyết định |
|---|---|---|
| Bộ điều khiển ban đầu | 62b0dde, 56d2329, e2c9ae5 | Tách VAV, PI chống tích lũy bão hòa, đón đầu |
| Dự báo ngoại tuyến | 429e234 | Ridge trên các nhóm tòa nhà tách biệt |
| Tích hợp R01 | 3ed9a1a | Gắn bộ điều khiển nmindui V2 với vòng đời reset |
| R04 | 375cc6d | Bảo toàn lưu lượng mô hình. Giảm mean loss DEV 0,1214% so R01 |
| R05 | e38b916 | Chấm lại phương án sau khi giảm áp. Loss tăng 0,00542% so R04 |
| R20 | eda58cf | Ghi nhận cơ chế earned margin trong mã nguồn nhóm |
| R26C và R28C | 3597b26 trên nhánh đồng đội | Kết hợp phục hồi buổi sáng và kết thúc ca |
| R30 | 827b099, 72293d4 | Thêm bảo vệ theo tải sưởi, lưu notebook và kết quả 25 lượt |

Nhật ký chi tiết và các nhánh đã loại còn trong [lịch sử trước bản giao](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/72293d4/team/DEVELOPMENT_LOG.md). R31 ở [95f99c6](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/95f99c6) tăng mean loss 0,0348% so R30. R32 ở [3b2ffa3](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/3b2ffa3) dừng khi đã xác minh 9/20 lượt. Hai thử nghiệm sau M50 không có trong đường thực thi bản giao.

## 12/12/2026 • Nhánh học phần

Tách từ 72293d4. Chuyển notebook và bảng kết quả sang thư mục chuyên biệt. Thay bộ đóng gói nhiều phiên bản bằng team_tools/m50.py, gom các hàm đọc log vào measurements.py. So khớp lại notebook bằng SHA-256. Không thay mã 11 module, không đo benchmark mới, không suy ra thay đổi điểm. Codex hỗ trợ chuẩn hóa và kiểm thử. Thời gian công cá nhân chưa thống kê.

## Từ M46 đến các thử nghiệm học trực tuyến

| Mốc | Câu hỏi | Mã và số liệu |
|---|---|---|
| R26C/M46 | Tệp Recovery MPC nào tương ứng lượt Kaggle 381657489? | [Biên nhận 4c6c565](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/4c6c565/team/submission/MILESTONE_LOG.md) và [notebook gốc](../research_notebooks/Team3_R26_M46_20261212.ipynb) |
| R38 | Ridge trực tuyến và điều kiện dừng cuối ca | [Mã đóng gói 3d64da3](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/3d64da3), [đối chứng](../evidence/R38_COMPARISON.json), [Public 0,00948](../evidence/R38_KAGGLE.md) |
| R39–R40 | Dự báo tỷ lệ vùng sưởi trong giờ kế có đổi lệnh đóng ca? | [Thử nghiệm riêng c6af343](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/c6af343/evidence) |
| R41 | Học phần dư nhiệt theo vùng có giúp lập lịch? | [Phép tách thành phần ở c204160](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/c204160/team_tools), [kết quả](../evidence/R41_RESULTS.json) |
| R42 | Dùng độ tin cậy khi chọn lệnh có cải thiện so với M50? | [Mã e987e67](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/commit/e987e67), [giao thức f483e13](../evidence/R42_PROTOCOL.md) |

Mã R03 và R05 cùng bộ công cụ tại thời điểm đo được lưu trong [lịch sử](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/006641e/team/research/nmindui_20261209).
Các mã băm trong biên bản cũ áp dụng cho phiên bản ghi ở từng biên bản.

## 14/12/2026 · Chọn bản nộp

Nhóm chọn [R38](../notebook/Team3_R38_HourlyHeat.ipynb) sau khi có điểm Public. [Giao thức](../evidence/R38_PROTOCOL.md) ghi kế hoạch trước khi có điểm. Nhánh giao nộp giữ nguyên năm notebook đã đóng gói. Lệnh `python -m team_tools.notebooks` thay cho hai công cụ riêng `package_hourly` và `package_thermal41`.
