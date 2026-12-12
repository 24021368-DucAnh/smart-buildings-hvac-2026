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
