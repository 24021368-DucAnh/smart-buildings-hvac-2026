# R28 — Chẩn đoán trước khi sửa điều khiển

Theo R27_COMPARISON.md, log không lưu quyết định thả từng phòng. Chạy lại
R20 và R27 ở Denver và Phoenix với 8.640 bước mỗi lượt, tối đa 4 evaluator
độc lập, mỗi evaluator một worker và một luồng. 1.800 giây mỗi lượt,
2.400 giây tổng, không retry. Lưu trace cục bộ, so từng action với một
instance không gắn trace trên cùng quan sát, đối chiếu reward với R27 cũ.
Mỗi tệp trace được gắn mã băm trong diagnostics trước khi kiểm receipt.
Không dùng dữ liệu ẩn hoặc thông tin tương lai. Không đánh giá policy mới.
Không suy luận danh tính phòng từ thứ tự cột, không suy luận số người của
từng phòng từ tổng toàn nhà. Mã và phân tích có Codex hỗ trợ. Giờ công
chưa biết. Xem PROVENANCE.json và R27_RESEARCH.md về nmindui và CtrlX.

## Quan sát đã xác minh

[JSON](R28_TRACE.json) · [Mã đọc trace](../../../team_tools/report_r28_trace.py).
Nguồn e75fe28, 34.560 bước, không lệch action với bản gốc chạy song song
trên cùng đầu vào. Bốn CSV reward trùng SHA-256 với lượt 0f00a65. Đã ghép
thứ tự VAV với cột nhiệt độ bằng dữ liệu từng phòng, kiểm lại mọi cặp mốc
liên tiếp, sai số dưới 0,000016 K. Thời điểm quyết định sớm hơn timestamp
ghi reward một bước. Không quy trực tiếp phạt toàn nhà cho một phòng.

### Denver, ngày 01/12 mô phỏng

Cột 66 là VAV_7, không phải phòng thứ 66 trong mảng điều khiển. Cả R20 và
R27 ghi nhận 1 lần rời tại 13h10. Lúc 13h45, thay đổi tổng số người dùng để
xét là 157→153 ở sự kiện trước và 131→126 ở sự kiện này. R20 bỏ qua toàn bộ
sự kiện thứ hai do một tín hiệu khác (cột 83) thuộc khoảng mơ hồ (0,45; 0,62).
R27 không có tín hiệu mơ hồ, ghi nhận lần thứ hai cho VAV_7, đạt sức chứa ước
lượng 2. Cờ released bật, cận dưới từ khoảng 294 K xuống 291 K, nhiệt dự kiến
về 0 W ngay lúc đó. Đã xác nhận quyết định thả phòng. Không có nhãn người
thực của phòng để khẳng định việc suy ra phòng trống là sai.

### Phoenix, ngày 13/12 mô phỏng

Cột 15 là VAV_23. Cả hai bật AHU đầu tiên trong 3 giờ trước mở cửa lúc
05h30. Tại 06h, R27 ước lượng 294,517 K, cấp theo mô hình 763 W, so với
294,258 K và 1.594 W ở R20. Lúc quyết định 06h10, cảm biến đọc 293,644 K
và 294,015 K tương ứng. Cần nghiên cứu riêng sai số quanh chuyển chế độ,
chưa có bằng chứng cho giả thuyết R27 khởi động muộn ở sự kiện này.

### Đề xuất R28, hình thành sau khi xem log

Tại thời điểm cờ released chuyển từ 0 sang 1, lấy điểm rời đã chuẩn hóa
trừ trung vị độ lớn của 4 tín hiệu liền trước cùng phòng. Nếu phần còn lại
không vượt ngưỡng mơ hồ 0,45 có sẵn thì giữ biên phục vụ. Đây là kiểm tra
độ nhiễu thực nghiệm, không phải xác suất. Tại Denver R27, 0,804 − 0,589
= 0,215. Trên log tĩnh, chặn 1/42 sự kiện R27 Denver, trùng VAV_7 và
57 mốc lạnh. Tại Phoenix chặn 3/306. Không suy ra lợi ích khi chưa chạy lại.
Các địa chỉ, ngày và số thứ tự cột chỉ phục vụ phân tích.

## Sàng lọc R28/M48 trước khi chạy

Thử đúng quy tắc trên tại từng phòng, chỉ xét lần đầu chuyển cờ released.
Giữ sổ đếm gốc và che cờ khi tính mục tiêu đến khi cờ gốc tắt. Thiếu 4
mẫu hợp lệ thì giữ R27. Không sửa lịch, observer, bơm hay bộ học.
Hai ca Denver và Phoenix so R27 với R28, 8.640 bước/lượt, một worker/luồng
mỗi lượt, tối đa hai cặp đồng thời, 1.800 giây mỗi lượt, 3.600 giây mỗi cặp,
không retry. Cần đúng nguồn, có kích hoạt, không fallback, gain trung bình
≥0,1%, mỗi ca Δloss ≤1e−7 và Δcomfort ≤1e−6 so R27. Nếu trượt, không tích hợp.
Đây là hai ca dùng để phát hiện vấn đề, không phải tập độc lập. Phải kiểm
đa khí hậu với R04 và R20 nếu đạt, chưa tự nộp Kaggle.

## Kết quả — STOP_R28

[Đối chứng](R28_RESULTS.json) 5d866e4, 8.640 bước mỗi lượt. R27 lặp lại
trùng mã băm reward với so sánh ba bên. Denver giảm 1,70383% so với R27.
Số mốc có phòng dưới 292 K chiều 01/12 khi toàn nhà có người từ 57 về 0.
Chặn một quyết định, bảo vệ 62 bước phòng. Δcomfort −6,33679e−5.
Phoenix chặn ba lần, bảo vệ 181 bước phòng. Δcomfort +1,63133e−8
nhưng Δloss +9,5684e−7 vượt mức 1e−7. Mean hai ca giảm 1,2660%, vẫn dừng.

Đối chiếu trace R27 trước khi thiết kế tiếp cho thấy ở Denver, bốn bước
trước sự kiện có công suất sưởi ước lượng 2,43–2,62 kW. Ba sự kiện tại
Phoenix đều có 0 W trong bốn bước trước. Chỉ bảo vệ phòng đang cần sưởi
là giả thuyết sau khi xem log. Chưa chứng minh tổng quát.

Nhánh đồng đội 3597b26 giữ nguyên closing_step.py từ R27 và recovery_mpc.py
từ c40715d. R28C thất bại Denver với Δcomfort +6,3420e−5 so với R26C.
Cùng ngày và gần cùng biên độ với R27 trên R20, không chứng minh cùng
quyết định thả phòng. Cần kiểm trên nhánh ghép riêng, giữ nguồn kế thừa.
