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

## Kết luận sau đối chứng tại bc514da

**KEEP_R04. Không ưu tiên nộp M51.** Mean loss R30 là 0,0112111189 và R31 là
0,0112150171, tăng 0,0348%. Ngưỡng tiện nghi so R30 đạt cả năm ca nhưng
ngưỡng loss theo ca và mức giảm trung bình đều trượt. Giữ nguyên M50.

| Ca | Mức giảm loss so R30 | Δcomfort × 10⁶ | Δcost × 10⁶ | Δcarbon × 10⁶ |
|---|---:|---:|---:|---:|
| Fairbanks | −0,04137% | +0,4745 | +4,9525 | +11,9327 |
| Denver | +0,00861% | +0,1750 | −0,1707 | −0,3119 |
| Phoenix | +0,19676% | −1,2159 | −1,2464 | +0,1380 |
| Atlanta | +0,01625% | +0,0375 | −0,5588 | −0,1289 |
| Singapore | −0,10137% | +0,3894 | +4,1037 | +0,9204 |

Các cột Δ bằng R31 trừ R30 trên thành phần có trọng số. Đối chiếu gián tiếp
với R20 qua R30 đã tái lập, Phoenix còn tăng khoảng 1,007 × 10⁻⁶ comfort,
sát nhưng vẫn quá ngưỡng 1 × 10⁻⁶.

- Fairbanks tiết kiệm 0,37725 loss tích lũy từ 03–06h nhưng tăng 0,52685 từ
  06–19h. Riêng carbon giải thích khoảng 69% mức tăng ròng cả ca.
- Singapore tăng 0,08102 từ 09–19h. Trong đó phần chi phí tăng 0,06560.
- Phoenix giảm 0,01020 phạt tiện nghi từ 06–07h. Trong 29 ngày đủ 288 bước,
  bỏ ngày tốt nhất làm lợi ích tổng giảm từ 0,02040 còn 0,00067.

Chênh lệch theo giờ mô tả hai quỹ đạo điều khiển. Không thể quy riêng thay đổi
cho một lệnh tại giờ đó. Thử nghiệm kế tiếp cần tách phần siết khỏi phần nới
và so với R30. Không dùng tên khí hậu làm điều kiện bật tắt.

[Đối chứng](R31_COMPARISON.json) · [Phân rã](R31_PHASES.json) ·
[Notebook lưu trữ](../../submission/experimental/Team3_R31_M51_20261212.ipynb).
Wall 2.384,781 s, tổng CPU 8.949,859 s. 86.400 bước, không fallback hoặc
retry. Toàn bộ chuỗi reward R30 trùng hash gốc. Đã kiểm timestamp, thời tiết,
số người và tổng thành phần. Muốn audit lại cần thư mục log gốc ở checkout
bc514da, sao chép team_tools/audit_r31.py vào artifacts/audit_r31.py rồi chạy
`python -B -m artifacts.audit_r31 artifacts/nmindui-pressure/r31-five-20261212-01 artifacts/phases-new.json`.
Trạng thái NOT_RUN trong manifest là thời điểm đóng gói trước khi đo.
