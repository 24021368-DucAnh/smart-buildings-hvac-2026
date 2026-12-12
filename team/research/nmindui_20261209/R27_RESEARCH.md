# R27/M47 — Đồng bộ điều khiển với giờ kết thúc dịch vụ

Ngày 12/12/2026. Giữ R04 làm chuẩn dự án. So sánh trực tiếp R20 → R27
để tách một thay đổi khỏi cơ chế earned margin. R20 hiện dùng cùng mã margin
với nhánh r20-earned-margin nhưng pressure_trim có tách hàm ở nhánh này.
Không lấy trực tiếp điểm hay receipt từ nhánh khác làm đối chứng.

## Cơ sở

Trong log R04, tổng loss tại mốc 19h lần lượt xấp xỉ 0,993 / 0,068 / 0,026 /
0,164 / 0,198 ở Fairbanks, Denver, Phoenix, Atlanta, Singapore. Không có người
ở mốc này trong năm log. Dữ liệu từ r26-fairbanks-20261212-01 và
r23fast-{denver,phoenix,atlanta,singapore}-20261212-01, mỗi lượt arm 001.
Đây là lượng loss quan sát được, không phải mức có thể tiết kiệm chắc chắn.
Environment.step gửi lệnh rồi mới wait_time và ghi reward. Có thể còn tác động
tới người ở phút cuối hoặc năng lượng phải bù hôm sau.

## Thay đổi

- A dùng đường điều khiển OFF có sẵn để ghi đúng dòng khí và nhiệt thực cấp.
- B kiểm tra giờ từ sin/cos, hai bước đang phục vụ cách nhau 5 phút, giờ kết
  thúc từ metadata và cờ comfort_mode_soon bằng 0. Cờ này nhìn trước một giờ,
  chỉ để kiểm tra chéo. Chỉ đổi engaged tại đúng một bước trước giờ kết thúc.
- C giữ quy tắc van và bơm của R20, không ép trực tiếp tensor đầu ra.
  Không dùng ID, ngày cụ thể, số người tương lai hay log khi suy luận.

## Sàng lọc đã chọn trước

Một cặp Fairbanks 8640 bước R20/R27, 1 worker 1 luồng, tối đa 1800 giây
mỗi lượt và 3600 giây tổng, không retry. Yêu cầu receipt hợp lệ, không guarded,
có closing_steps, số lần bật AHU tại mốc đóng cửa giảm, loss giảm ≥0,1%
và Δcomfort ≤1e-6 so với R20. Tách riêng 19h, trước 19h và sáng hôm sau.
Nếu đạt, cần khẳng định trên các ca còn lại và đối chiếu R04 trước khi promote.
Không suy ra điểm Kaggle. Giữ ngưỡng comfort gốc của R04 dù R20 từng vượt.
Mã và phân tích có Codex hỗ trợ, chưa xác định giờ công. Nguồn R20 từ nhóm,
thích nghi CtrlX https://github.com/MorS1337/sb26-stop-heating và nmindui
V2 (xem PROVENANCE.json, Apache-2.0). Không thay simulator.

## Kết quả ngày 12/12, Fairbanks

[JSON đã đối chiếu](R27_RESULTS.json) · [Công cụ kiểm](../../../team_tools/audit_r27_pair.py).
Hai lượt 8.640 bước từ cùng nguồn 8c26745, không retry, không guarded,
cùng timestamp, thời tiết và số người. SUCCEEDED_FULL_PAIR, chưa có full suite.
Driver giữ INCONCLUSIVE cho quyết định tổng thể. Đạt cả năm điều kiện sàng lọc.

| Bình quân mỗi bước | R20 | R27 | R27 trừ R20 |
|---|---:|---:|---:|
| Loss | 0,042314673 | 0,042147773 | −0,000166900 |
| Phạt tiện nghi | 0,000720662 | 0,000631051 | −0,000089611 |
| Chi phí có trọng số | 0,011938544 | 0,011908795 | −0,000029749 |
| Carbon có trọng số | 0,029655467 | 0,029607926 | −0,000047540 |

**A** kiểm tra dòng khí và nhiệt bằng 0 tại lệnh OFF trong unit test.
**B** ghi 19 lần kích hoạt, số lệnh AHU bật tại 19h giảm từ 76 xuống 0.
Mốc đầu tiên khác trong log là 19h ngày 03/01 của mô phỏng.
**C** kiểm tra tổng chu kỳ, không lấy riêng lợi ích lúc đóng cửa.

| Giờ log, gồm cả hai đầu | Δloss cộng dồn | Δphạt tiện nghi cộng dồn |
|---|---:|---:|
| 18h55 | +0,01358 | −0,00009 |
| 19h00 | −1,00389 | 0 |
| 19h05–02h55 | −0,00562 | 0 |
| 03h00–08h55 | −1,36134 | −0,74537 |
| 09h00–18h50 | +0,91525 | −0,02877 |

Phần tiện nghi cải thiện chủ yếu vào buổi sáng. Không thể kết luận tắt sớm
làm phòng ấm hơn. Trạng thái nhiệt, quan sát và bộ học thích nghi cùng thay đổi.
Ngày 09/01 trong mô phỏng còn tăng tổng phạt tiện nghi 0,01855. Những mốc
này chỉ dùng để đọc kết quả. Không suy ra hiệu quả theo từng ngày hay điểm ẩn.
Cần kiểm các khí hậu còn lại và R04 cùng nguồn trước khi xét thay mặc định.

## Tái kiểm và đóng gói

Ở checkout sạch 8c26745 có dữ liệu thí nghiệm, chép riêng team_tools/audit_r27_pair.py
từ commit báo cáo. Chạy với log gốc và đường dẫn đầu ra mới.

```powershell
& $py -B -m team_tools.audit_r27_pair artifacts/nmindui-pressure/r27-fairbanks-20261212-01 artifacts/r27-recheck-01.json
```

Reward và receipt được đối chiếu theo mã băm. Mã băm log AHU và nhiệt độ
được tính ở thời điểm phân tích. Notebook giữ nguyên bản đóng gói trước khi chạy.
Control SHA-256 3472c9fd00fe968284882d623defe4b034e9e2b2769aab320dd425371c6dd4ad.
Notebook SHA-256 36470424d68e2c4c3a5e10b440c4762ca9bf00294b42ca8b4da441b619c01aec.

## Xác nhận đa khí hậu, thiết kế trước khi chạy

M47 giữ nguyên. Đối chứng ba bên cùng nguồn, gồm R04 chuẩn dự án, R20
cha trực tiếp và R27. Không tái sử dụng cặp sàng lọc. Đủ 5 ca DEV-SMALL
× 3 policy × 8.640 bước. Đã đo cặp đơn khoảng 343 s mỗi lượt Fairbanks.
Tối đa 4 tiến trình evaluator độc lập, mỗi evaluator 1 worker và 1 luồng,
registry riêng, 1800 s mỗi lượt, 10800 s toàn bộ, không retry.
Điều kiện xét tiếp với từng chuẩn là mean loss giảm ít nhất 0,1%, mọi ca
Δloss ≤ 1e−7, Δcomfort ≤ 1e−6, không có fallback, R27 kích hoạt trên cả
năm ca. Đọc thêm lệnh bật, chi phí, carbon và log đúng mốc đóng cửa.
Chỉ xét review khi qua cả hai chuẩn. Không thay lựa chọn Kaggle.
