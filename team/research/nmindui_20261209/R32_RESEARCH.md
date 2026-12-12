# R32 / R32T — Tách nới biên và siết biên so với R30

## Câu hỏi trước thử nghiệm

[R31](R31_RESEARCH.md) có mean loss cao hơn R30 khoảng 0,0348%. Khi cùng một
phòng vừa cần siết biên lạnh vừa có thể nới biên nóng, tác động riêng là gì?
A lấy khoảng mục tiêu [L,H] của R30 và đề xuất [l,h] của R31 trên **cùng
trạng thái hiện tại**, rồi áp dụng một trong bốn quy tắc.

| Bản | Biên dưới | Biên trên | Vai trò |
|---|---|---|---|
| R30 | L | H | Đối chứng trực tiếp |
| R31 | l | h | Cả hai |
| R32 / M52 | min(L,l) | max(H,h) | Chỉ nới |
| R32T / M52T | max(L,l) | min(H,h) | Chỉ siết |

B kiểm tra số lần kích hoạt từng hướng. Tương tác bằng loss R31 − R32 − R32T
+ R30 trên mỗi ca. Số âm nghĩa là phối hợp giảm loss nhiều hơn phép cộng
hai hiệu ứng riêng. Mỗi policy có quỹ đạo riêng sau hành động đầu tiên khác
nhau. Không cộng điểm public hoặc ngoại suy trên tập ẩn. C giữ nguyên logic
quạt, bơm, lịch đóng mở và đóng gói hai bản tách rời. reserve_enabled=False
khôi phục R30. Không đổi mặc định R04.

## Tiêu chí đã khóa

20 lượt DEV-SMALL tại cùng SHA. 5 ca × 4 policy × 8.640 bước, không retry,
ba evaluator độc lập mỗi lượt một luồng, 1.800 s/lượt, tổng 10.800 s.
Với từng ứng viên so R30, yêu cầu giảm mean loss ≥0,1%, từng ca Δloss
≤1e−7, Δcomfort ≤1e−6, có tác động đúng hướng và không lần nào theo hướng
bị tắt. Không fallback. Đạt mới xét so với R04/R20. Không mở holdout.

```powershell
& $py -B -m team_tools.run_r32_comparison --prefix r32-five-20261212-01 --concurrent 3
```

Nguồn cha 95f99c6, nmindui V2 theo PROVENANCE.json và CtrlX
https://github.com/MorS1337/sb26-stop-heating (Apache-2.0). Codex hỗ trợ
thiết kế, lập trình, kiểm chứng và tài liệu. Giờ công chưa ghi nhận.
