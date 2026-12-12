# R27/M47 trên năm khí hậu — 12/12/2026

**Giữ R04 làm chuẩn dự án và R20 làm mốc điểm công khai.** R27 tốt hơn
R04 về loss cả năm ca. So trực tiếp với R20, thay đổi ở bước đóng cửa
giúp ba ca và làm hai ca xấu đi. Không dùng kết quả này để dự báo điểm ẩn.

[Thiết kế đã khóa](R27_RESEARCH.md) · [Chỉ số và mã băm](R27_COMPARISON.json) ·
[Phân rã theo giờ](R27_PHASES.json) · [Công cụ chạy](../../../team_tools/run_r27_comparison.py) ·
[Kiểm tra hậu nghiệm](../../../team_tools/audit_r27_phases.py)

## Cách đo đóng góp

R04 là chuẩn giữ lưu lượng. R20 thêm cơ chế nới biên theo lịch sử tiện nghi.
R27 thêm quyết định kết thúc phục vụ trước giờ đóng cửa đúng một bước 5 phút.
Để tách hiệu quả bước mới, so R27 với R20. So với R04 đo cả hai thay đổi.
Tất cả đều có nguồn 0f00a65e89311c972f3b69aabf30f768f48384fa, cùng cấu hình
và môi trường, 8.640 bước mỗi lượt. 15 lượt độc lập với cặp sàng lọc.
Tối đa bốn evaluator đồng thời, mỗi evaluator một worker và một luồng.
Wall 2.120,969 giây, tổng CPU evaluator 8.072,25 giây. Không so với runtime
Kaggle. Không có fallback. Đã so khớp timestamp, thời tiết và số người.

Loss trung bình lần lượt là R04 **0,0113176054**, R20 **0,0112864108**,
R27 **0,0112608858**. Các cột giảm loss dùng 100 × (chuẩn − R27) / chuẩn.
Số âm nghĩa là R27 kém hơn. Δcomfort là R27 trừ chuẩn, đơn vị 10⁻⁶.
Mức tăng được phép tối đa là +1 trong bảng.

| Ca | Giảm so R04 | Giảm so R20 | Δcomfort so R04 | Δcomfort so R20 |
|---|---:|---:|---:|---:|
| Fairbanks | 0,4744% | 0,3944% | −84,040 | −89,611 |
| Denver | 0,6203% | −1,4338% | +2,510 | +63,545 |
| Phoenix | 0,9465% | −0,1847% | +2,561 | +2,228 |
| Atlanta | 0,5407% | 0,1525% | −0,788 | −1,457 |
| Singapore | 0,5024% | 0,1527% | −5,048 | −4,703 |

Tỉ lệ giảm của **mean loss** là 0,5012% so R04 và 0,2262% so R20.
Nếu loại Fairbanks để kiểm tra độ nhạy, bốn ca còn lại có mean R20
0,0035293454 và R27 0,0035391641, tức R27 tăng 0,2782%. Đây là phân tích
sau chạy, không thay bảng chính. Điểm tổng nhạy với ca có loss lớn.

## A/B/C học được gì?

**A — Phòng và nhiệt độ.** Ở Denver chiều 01/12 trong mô phỏng, có 57 mốc
toàn nhà có người và ít nhất một phòng dưới 292 K trên R27, so với 0 ở R20.
Nhiệt độ nhỏ nhất 290,894 K tại trường zone_66_temp, gần cận 291 K của
phòng được suy ra đã trống. Chưa biết người có ở phòng ấy hay bộ điều khiển
đã thực sự thả phòng. Không dùng tên phòng, ngày hoặc khí hậu để viết luật.

**B — Quyết định và kiểm chứng.** R27 kích hoạt 19, 19, 20, 20, 20 lần
theo thứ tự bảng. Số lệnh bật AHU ghi tại 19h giảm từ 603 xuống 0 so với
cả hai chuẩn. Số người tại các mốc này bằng 0. So với R20, chênh lệch
loss cộng dồn tại 19h là −1,45382, nhưng cả chu kỳ chỉ còn −1,10268.
Tổng mức tăng phạt tiện nghi tại Denver từ 13h đến trước 19h là 0,54915,
riêng chiều 01/12 là 0,54797. Ở Phoenix, phần tăng chính nằm trong 03–09h
(+0,02022), cần kiểm tra hồi nhiệt buổi sáng riêng.

**C — Hệ thống và nộp bài.** So với R20, trung bình phạt tiện nghi, chi phí
và carbon có trọng số đều giảm lần lượt khoảng 6,00, 7,90 và 11,63 × 10⁻⁶.
Hai ca vượt ngưỡng tiện nghi nên không promote. M47 giữ nguyên hash và chỉ
dùng thăm dò. Không tự nộp. Chưa có chứng cứ đạt 0,00938.

## Bước kiểm chứng tiếp

Ghi lại quyết định released, số lượt rời được ghi nhận, ước lượng nhiệt và
lệnh cấp nhiệt ngay trên R27 mà không đổi action. Kiểm tra có trùng sự kiện
lạnh kéo dài hay không. Nếu có, thử một quy tắc xác nhận phòng trống theo
độ tin cậy. Nếu không, kiểm tra giới hạn cấp nhiệt. Riêng Phoenix cần ghi
thời gian khởi động, trễ cảm biến và sai số nhiệt trước giờ mở cửa.
Không gộp hai thay đổi vào một đối chứng.

## Tái lập

Tại checkout 0f00a65 với dữ liệu chính thức, dùng prefix mới và giữ nguồn
đến khi hoàn thành. Để kiểm tra log cũ, chép riêng audit_r27_phases.py từ
nhánh báo cáo vào team_tools của checkout đó, giữ nguyên thư mục kết quả gốc.

```powershell
& $py -B -m team_tools.run_r27_comparison --prefix r27-triple-reproduction-01 --concurrent 4
& $py -B -m team_tools.audit_r27_phases artifacts/nmindui-pressure/r27-triple-reproduction-01 artifacts/r27-recheck-phases.json
```

Mã băm log nhiệt độ và AHU được ghi khi phân tích. Reward và các tệp
được ràng buộc ở lượt chạy được kiểm lại riêng. Không công khai dữ liệu thô.
Xem R27_RESEARCH.md và PROVENANCE.json về nguồn nmindui, CtrlX và giấy phép.
Codex hỗ trợ mã, phân tích và tài liệu. Chưa có số giờ người thực hiện.
