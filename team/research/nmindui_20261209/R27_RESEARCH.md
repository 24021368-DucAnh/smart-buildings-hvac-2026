# R27 · Phòng nào cần sưởi sớm sau một đêm lạnh?

R20 cho cả tòa nhà cùng thời gian phục hồi. Tại Fairbanks có những phòng
lạnh lúc 03h nhưng kịp ấm trước khi có người. Nhóm thử dùng sai lệch các
buổi trước để chọn phòng cần sưởi gấp.

## Kiểm tra cách chọn phòng

Dùng timeseries.csv của từng lượt R20 trong [r20-full-20261211-01](R20_RESULTS.json).
Mỗi ca có 8.640 dòng. Bỏ ngày thiếu 03h hoặc 08h55 và ngày không quan sát
thấy người trong khoảng 06h–08h55. Mỗi phòng có nhãn bằng tổng max(294−T,0)
trên 36 mẫu cách nhau 5 phút. 294 K là mốc khảo sát cố định. Đây là chỉ báo
thiếu nhiệt, không phải comfort có trọng số của cuộc thi. Sau ba buổi đầu,
xếp phòng theo độ lạnh lúc 03h hoặc nhãn trung bình của các buổi đã qua.
Chọn ceil(N/10) phòng, ưu tiên thứ tự cột nếu hòa. Cuối cùng chia tổng nhãn
của các phòng đã chọn cho tổng nhãn của mọi phòng trên các ngày được dự báo.

| Ca | Buổi | Chọn | Tổng K·bước | Lạnh lúc 03h | Lịch sử |
|---|---:|---:|---:|---:|---:|
| Fairbanks | 16 | 4/39 | 1961,69 | 13,6% | 62,5% |
| Denver | 16 | 9/85 | 139,33 | 48,0% | 50,7% |
| Phoenix | 17 | 6/54 | 22,58 | 87,3% | 93,6% |
| Atlanta | 17 | 8/79 | 0 | — | — |
| Singapore | 16 | 4/36 | 0 | — | — |

Gần nửa thiếu nhiệt Fairbanks trong mẫu rơi vào 09/01. Lịch sử dự báo được
phòng hay lạnh trong log R20, chưa chứng minh sưởi sớm giúp giảm loss.

## Điều khiển

R27 kế thừa trực tiếp R20. Khi chạy, lấy cận dưới L từ metadata, giờ mở
cửa từ lịch và nhiệt độ từ cảm biến có trễ. Chỉ tích lũy buổi đủ 36 bước
liên tiếp trong giờ comfort có ít nhất một lần quan sát thấy người. Trong
lúc R20 khởi động, nếu tòa nhà còn trống và nước đủ nóng, xét nhóm đầu
theo tổng thiếu nhiệt quá khứ. Bỏ phòng không có thiếu nhiệt hoặc thiếu
thông số gió. Không gán mã phòng hay khí hậu.

Với mục tiêu T* = L + biên dự phòng, lưu lượng thiết kế F, tải trong phòng
Q và hệ số trao đổi H, công suất sưởi tối đa ước lượng là
P = 1,2 × 1006 × F × max(308,15 − T*, 0) W. Muốn giữ T* tại giờ mở cửa,
nhiệt độ khối vật liệu phải đạt M* = T* − (P + Q)/H. Ước lượng này lạc
quan vì công suất thực còn bị giới hạn bởi van, nước và áp suất.

Thử mọi thời gian tăng nhiệt d nguyên từ 1 đến số bước còn lại trừ 3.
Đặt T(k) = T(0) + (T* − T(0)) min(k/d, 1). Tính M(k) = 0,978 M(k−1)
+ 0,022 T(k) theo R20. Lấy d dài nhất đạt M* khi mở cửa. Nếu không có
nghiệm, ghi riêng lượt sưởi gấp và yêu cầu T* ngay. R20 vẫn chọn lệnh
thiết bị. Không bảo đảm đạt mục tiêu hay biết phòng nào có người.
storage_steps đếm bước nâng mục tiêu, không đo số lần đổi lệnh.

Tham khảo [mô hình hai trạng thái và giới hạn công suất](https://github.com/abdullahcengil/training-free-hvac-sb26/blob/8b0199b7d740f0bf8d9f96523c62676c12d8eef7/frozen/zonal_v16f.py)
(Apache-2.0, đọc ý tưởng). Phần xếp hạng và nghịch đảo viết mới. Nguồn
kế thừa theo [R20](R20_RESEARCH.md) và [nmindui](PROVENANCE.json).
Codex hỗ trợ phân tích, lập trình và kiểm tra. Chưa có giờ công cá nhân.

## Tiêu chí trước khi chạy

So trực tiếp R20/R27 ở Fairbanks trong 8.640 bước mỗi bên. Một worker,
tối đa 1.200 giây mỗi cặp. Xác minh nguồn và đầu vào, không lỗi dự phòng,
phải có nâng mục tiêu và khác biệt trên quỹ đạo thực. Yêu cầu giảm loss
ít nhất 0,1% và tăng phạt comfort có trọng số tối đa 1e-6. Nếu đạt mới
thử Denver, chênh loss tối đa +1e-7, cùng ngưỡng comfort. Hai ca không
đủ kết luận trên toàn DEV-SMALL. Giữ nguyên holdout và bản nộp chính.

    python -m team_tools.run_nmindui_r20 --storage --steps 8640 --scenario building_train_1/fairbanks_1 --experiment-prefix r27-fairbanks-20261212-01 --max-wall-seconds 1200

## R27C · Loại phương án tăng nhiệt tích trữ

Tên R27C dùng để phân biệt với [Closing Step của nhóm](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/8c26745).
[Đối chứng Fairbanks](R27C_RESULTS.json) ở a7527a6 mất 623,14 giây,
CPU tương ứng 288,93 s và 279,09 s. Mỗi bên có 8.640 bước, trong đó
2.964 bước có người. Khớp giờ, thời tiết và số người. Không có bước lỗi dự phòng.

| Loss mỗi bước | R20 | R27C | Thay đổi |
|---|---:|---:|---:|
| Tổng | 0,04231468 | 0,04231750 | +0,00666% |
| Comfort | 0,00072066 | 0,00072019 | −0,0651% |
| Chi phí | 0,01193855 | 0,01193938 | +0,00694% |
| Carbon | 0,02965548 | 0,02965793 | +0,00829% |

Mô hình tích lũy 19 buổi và kiểm tra 565 lần, chỉ nâng nhiệt độ mục tiêu
ở 15 bước. Trong 22 lượt phòng thay đổi, 12 lượt không tìm thấy lịch
khả thi. Lịch bật AHU giống R20, lưu lượng bắt đầu khác lúc 03h05 ngày
09/01. Tổng loss từ 03h đến trước 09h giảm 0,0111 nhưng các giờ còn lại
tăng 0,0354. Dù xác định được nhóm phòng hay lạnh, cách tăng nhiệt này
chưa mang lại lợi ích ròng. Không thử Denver và không nộp M47 Storage.
