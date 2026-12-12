# R26 | Phản hồi sau giờ mở cửa, 12/12/2026

R24 (44c51de) giảm loss Fairbanks 0,4642% nhưng tăng phạt tiện nghi 4,005e-6.
Gần 80% phần giảm trước 06h bị bù lại sau đó. Đây là tương quan theo giờ.
R25 (5ea964e, nhánh khác) tăng loss 1% so với R20 ở Fairbanks. Không gộp hai đối chứng.

- A kiểm tra từng phòng thuộc AHU. Trong giờ đầu chế độ tiện nghi, chỉ tính bước có người toàn nhà và số đọc hữu hạn. Một phòng dưới cận lạnh làm cả AHU ghi một bước lạnh. Không biết chính xác người ở phòng nào.
- B lưu D lần thực hoãn trước mở cửa, K bước lạnh. Sau một lần có hoãn và bị lạnh, trần lần sau là min(trần cũ, max(0,D−K)), ban đầu vô hạn. Ví dụ D=4 và K=2 còn tối đa hai lần. Sau 12 bước đủ dữ liệu có người và không lạnh, nới một lần. Reset khi đổi episode. Một veto chỉ tính khi R24 thực sự đề nghị hoãn ở cùng trạng thái.
- C giữ R04 cho lệnh bật, bơm và giờ làm việc. Trần chỉ có quyền từ chối hoãn. Trạng thái nhiệt khác vẫn có thể làm hành động sau này khác.

Giả thuyết là trần này giảm tình trạng thiếu nhiệt lặp lại. Trời đổi, nhiệt độ đo trễ hoặc lạnh vốn có từ R04 có thể khiến trần quá chặt. Đây là phản hồi thực nghiệm, không bảo đảm comfort.

## Kiểm chứng định trước

Một cặp Fairbanks dev_small R04/R26, 8640 bước mỗi bên, một worker, một luồng,
1800 s mỗi bên, tổng 3600 s, không retry. Cần receipt hợp lệ, không guarded,
có cả hoãn và veto, loss giảm ít nhất 0,1%, Δcomfort ≤ 1e−6. Báo cả cost và carbon.
Một cặp chỉ sàng lọc. Nếu đạt cần cùng nguồn R24 để tách riêng tác dụng của trần,
rồi đủ năm ca trước khi xem xét. Giữ R04. Không dùng holdout hoặc tự nộp.
Tham khảo R24_RESEARCH.md và PROVENANCE.json cho R22, nmindui V2 Apache-2.0.
Mã, kiểm thử và tài liệu có Codex hỗ trợ. Chưa có số giờ cá nhân.

## Kết quả 12/12 — dừng R26, giữ R04

[JSON đã kiểm](R26_RESULTS.json) · [Công cụ kiểm](../../../team_tools/audit_r26_pair.py).
Cùng nguồn bc60571, Fairbanks 2 × 8.640 bước. Driver SUCCEEDED_FULL_PAIR.
Nhãn INCONCLUSIVE trong report gốc dành cho kết luận toàn bộ tập.
Quyết định dưới đây chỉ áp dụng cho sàng lọc một ca. Không đổi ngưỡng.

| Trung bình mỗi bước | R04 | R26 | R26 trừ R04 |
|---|---:|---:|---:|
| Loss | 0,042348684 | 0,042345908 | −2,776e−6 |
| Phạt tiện nghi | 0,000715091 | 0,000722090 | +6,998e−6 |
| Chi phí có trọng số | 0,011950194 | 0,011946881 | −3,312e−6 |
| Carbon có trọng số | 0,029683399 | 0,029676937 | −6,462e−6 |

**A — Kiểm tra tín hiệu lạnh.** Từ 06h đến trước 07h, trong 228 mốc có người
toàn nhà, ít nhất một phòng lạnh dưới 294 K ở 155 mốc R04 và 163 mốc R26.
Tổng số cặp phòng–bước dưới ngưỡng tăng từ 2.209 lên 2.236. Đây là số đọc
trong log, không cho biết phòng nào có người. Cảm biến online có trễ.
Tín hiệu lạnh xuất hiện thường xuyên ngay cả khi không áp dụng trì hoãn.

**B — Kiểm tra tác động.** Có 157 lần xem xét, 61 lần thực hoãn, 35 lần
chặn đề nghị hoãn, 24 lần giảm trần và 0 lần nới. Không có bước guarded.
Một lần chặn khiến AHU khởi động nên không thể đếm nó như một bước điện
tiết kiệm được. Điều kiện nới yêu cầu đủ 12 bước có người liên tiếp mà
không phòng nào thuộc AHU bị lạnh. Cơ chế chỉ siết trong lần chạy này.
Chưa tách riêng tác động so với R24 vì không chạy R24 cùng nguồn.

**C — Kiểm tra toàn chu kỳ.** Các giá trị sau là tổng chênh lệch loss theo
giờ địa phương, gồm đầu khoảng và loại cuối khoảng.

| Khoảng giờ | Δloss tổng | Δphạt tiện nghi tổng |
|---|---:|---:|
| 03–06 | −0,664065 | 0 |
| 06–07 | +0,097357 | +0,074365 |
| 07–09 | +0,213671 | +0,007248 |
| 09–19 | +0,324657 | −0,021147 |
| 19–03 | +0,004398 | 0 |

Tổng thời gian bật giảm 57 bước AHU, đều thuộc 03–06h. Các khoảng còn lại
bù lại 96,39% lợi ích. Riêng 09–19h, chi phí và carbon tăng dù tiện nghi
tốt lên. Đây là phân rã theo giờ, không chứng minh nguyên nhân từ bơm hay
từng lần hoãn. Phần giảm loss ròng 0,00655% không đạt yêu cầu 0,1%.
Không dùng cặp này để suy diễn điểm Kaggle.

### Tái kiểm

Tại checkout sạch bc60571 có dữ liệu và thư mục kết quả gốc, chép riêng
team_tools/audit_r26_pair.py từ bản báo cáo vào cùng đường dẫn rồi chạy

```powershell
& $py -B -m team_tools.audit_r26_pair artifacts/nmindui-pressure/r26-fairbanks-20261212-01 artifacts/r26-recheck-01.json
```

Công cụ yêu cầu HEAD trùng mã chạy, kiểm lại pin của hai lượt, đối chiếu
thời tiết, số người, timestamp, tổng reward và AHU. Mã băm ahu_log.csv và
timeseries.csv được tạo khi phân tích, không được producer ký từ đầu.
Không đưa log thô lên Git. Notebook M46 chỉ lưu để tái lập.
