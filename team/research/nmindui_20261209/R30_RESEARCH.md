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

## Kết quả tại 827b099

25/25 lượt, 216.000 bước, 0 lần chạy lại. Wall 3.588,078 s, tổng CPU các lượt 13.437,047 s. [Kết quả](R30_COMPARISON.json) và [phân tích theo ngày](R30_PHASES.json) đã đối chiếu với log. Hash thành phần reward R04 và R20 trùng cả năm ca của phép so R27. Để kiểm lại, dùng mã audit của commit tài liệu dưới dạng module artifacts.audit_r30 tại checkout 827b099 và thư mục log nguyên gốc.

| Chính sách | Mean loss | R30 giảm tương đối |
|---|---:|---:|
| R04 | 0,0113176054 | 0,9409% |
| R20 | 0,0112864108 | 0,6671% |
| R26C | 0,0112457588 | 0,3080% |
| R28C | 0,0112233949 | 0,1094% |
| R30 | 0,0112111189 | — |

| Ca | Giảm loss so R20 | Δcomfort × 10⁶ so R20 | Giảm loss so R28C | Số bước-vùng bảo vệ |
|---|---:|---:|---:|---:|
| Fairbanks | 0,8323% | −87,268 | −0,00127% | 103 |
| Denver | 0,3375% | +0,138 | 1,7043% | 62 |
| Phoenix | −0,1773% | +2,223 | 0% | 0 |
| Atlanta | 0,1525% | −1,457 | 0% | 0 |
| Singapore | 0,1527% | −4,703 | 0% | 0 |

**KEEP_R04**. Phoenix vượt ngưỡng comfort +1 so R04 (+2,556), R20 và R26C, đồng thời tăng loss so R20 và R26C. Fairbanks tăng loss 5,323×10⁻⁷ so R28C. Không thay mặc định. M50 chỉ thăm dò, chưa xác minh Kaggle.

Bỏ Fairbanks, mean loss bốn ca còn lại giảm 0,1720% so R20. Đóng góp riêng của B thể hiện khi so trực tiếp với R28C. Denver chỉ chặn một lần nhưng giữ được 62 bước. Trong 29 ngày đủ 288 bước, bỏ ngày hiệu quả nhất thì lợi ích cộng dồn ở Denver giảm từ 0,53489 còn 0,00187. Chưa đủ để khẳng định khả năng tổng quát.

Tại Phoenix, bộ lọc bỏ qua ba lần bảo vệ và cho cùng loss với R28C. So với R26C, phần đóng ca tiết kiệm 0,02560 đơn vị loss tích lũy nhưng buổi sáng và ban ngày tăng tổng 0,04448. Tiếp theo A kiểm tra trạng thái nhiệt trước đóng ca, B đo mức thiếu tiện nghi sáng hôm sau, C thử điều kiện cho phép đóng sớm và đối chứng với R26C. Đây là giả thuyết cần kiểm tra, chưa có bằng chứng nhân quả.
