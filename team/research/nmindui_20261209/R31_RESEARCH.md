# R31 / M51 — Tách biên dưới và biên trên theo sai số từng vùng

R30 tại 827b099 giảm loss DEV so R20 nhưng Phoenix tăng phạt tiện nghi.
So R26C, riêng 06:05 ngày 13/12 mô phỏng chênh +0,014226 trên chênh ròng
cả ca khoảng +0,01921. Khoảng 74% là tỷ lệ trên chênh ròng có bù trừ.
Mốc thời gian này dùng để chẩn đoán. Không dùng trong policy. Tách riêng
câu hỏi về tín hiệu sai số, giữ lịch đóng ca R30 để tránh đổi hai biến.

A giữ tối đa 12 sai số nhiệt độ đã quan sát trong ca hiện tại, e = đo − dự báo
của bộ quan sát. Mỗi vùng có biên lạnh clip(0,02 − min e, 0,02, 0,50)
và nóng clip(0,02 + max e, 0,02, 0,50) theo K. 0,02 là phần biên tối thiểu
còn lại của R20. Sai số âm lớn làm tăng bảo vệ phía lạnh.
B chỉ nới khi đủ 12 mẫu, tích đủ 0,04 K tín dụng theo R20 và cả đo lẫn
ước lượng đều trong vùng tiện nghi. Trước đó chỉ được siết biên. Phòng đã
thả giữ nguyên mục tiêu. C dùng chuỗi R30 từ khởi động đến đóng ca và bơm,
đóng gói policy riêng. Tắt reserve_enabled để về R30. Không đổi mặc định.

## Tiêu chí khóa trước thử

DEV-SMALL 5 ca, R30/R31 cùng nguồn, mỗi lượt 8.640 bước, 4 evaluator độc lập
mỗi lượt một luồng, 1.800 s/lượt, tổng 10.800 s, không retry, không mở holdout.
Chỉ xét đối chiếu tiếp với R04 và R20 nếu mean loss giảm ≥0,1% so R30,
mỗi ca Δloss ≤1e−7, Δcomfort ≤1e−6, có cả nới và siết, không fallback.
Kiểm hiệu ứng cả cơ chế, chưa tách tác dụng siết và nới bằng thử nghiệm riêng.

```powershell
& $py -B -m team_tools.run_r31_comparison --prefix r31-five-20261212-01 --concurrent 4
```

Kế thừa [R30](R30_RESEARCH.md), nmindui V2 theo PROVENANCE.json và CtrlX
https://github.com/MorS1337/sb26-stop-heating (Apache-2.0). Codex hỗ trợ thiết kế,
mã, đo và tài liệu. Giờ công chưa ghi nhận. Chưa đánh giá độc lập hoặc chấm Kaggle.
