# R30/M50 — Giữ tiện nghi khi tín hiệu rời phòng nhiễu và còn tải sưởi

R28 chặn đúng một lần nới ở Denver, nhưng cũng chặn ba lần tại Phoenix khiến
loss tăng. Trong bốn bước trước các lần này, công suất sưởi mô hình Denver là
2,43–2,62 kW, Phoenix bằng 0. Đây là giả thuyết sau khi xem dữ liệu, không
dùng mã phòng, thành phố, thời điểm hay thông tin tương lai để điều khiển.

A dùng công suất sưởi đã cấp theo mô hình của từng vùng trong bốn lệnh trước.
B lấy tiêu chí tín hiệu rời trừ nền nhiễu của R28 (xem R28_TRACE.md). Chỉ giữ
biên khi cả bốn lệnh đều cấp trên 1 W, cùng ngưỡng hoạt động của bơm gốc.
Giữ đến khi cờ thả gốc bị xóa. C dùng nguyên mã recovery_mpc.py và
service_cycle.py của nhánh đồng đội 3597b26, bật cùng lịch R27. Tắt
confidence phải khôi phục hành động R28C. Không đổi policy mặc định.

## Thiết kế trước khi chạy

25 lượt DEV-SMALL, 5 ca × 8.640 bước × 5 bản. R04 chuẩn, R20 mốc public,
R26C thêm MPC, R28C thêm đóng ca, R30 thêm bảo vệ phòng. Đo chênh lệch
R30 với từng bản, đặc biệt với R28C để tách phần tăng thêm. Để xét review,
mean loss phải giảm ≥0,1% so R04 và R20, không tăng so R26C/R28C. Mỗi ca so
từng bản Δloss ≤1e−7 và Δcomfort ≤1e−6, có ít nhất một lần bảo vệ toàn tập,
không fallback, đủ receipt. Không mở holdout. Thời gian tối đa 1.800 s mỗi
lượt, tổng 10.800 s. Tối đa bốn evaluator độc lập một luồng, không retry.
Chạy từ checkout sạch, prefix mới với Python 3.12.

```powershell
& $py -B -m team_tools.run_r30_comparison --prefix r30-five-20261212-01 --concurrent 4
```

Nguồn nhóm từ 3597b26 và 5d866e4, kế thừa nmindui V2 (PROVENANCE.json),
CtrlX https://github.com/MorS1337/sb26-stop-heating (Apache-2.0). Codex hỗ
trợ mã, thử nghiệm và tài liệu, không suy ra giờ người làm. Đây là nghiên cứu
trên DEV đã xem. Chưa xác nhận khả năng tổng quát hoặc điểm Kaggle.
