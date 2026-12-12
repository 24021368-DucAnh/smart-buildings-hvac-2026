# R29C · Giới hạn công suất sau một đợt vắng người dài

Trong log [R26C](R26C_RESULTS.json) ở Fairbanks, các ngày mô phỏng 09, 17
và 23/01 có tổng phạt tiện nghi khoảng 5,136 trên 6,179 của cả ca. Mỗi ngày
đó bắt đầu sau hơn 24 giờ không thấy người. Căn phòng có tổng thiếu nhiệt
lớn nhất sáng 09/01 đạt 264,84 K lúc 03h, 286,32 K lúc 06h và 290,90 K
lúc 09h. Vì vậy có cơ sở kiểm tra liệu giới hạn ba giờ có quá ngắn không.

[Read Between the Lines](https://github.com/Viet1004/neurips2026-smart-buildings-read-between-the-lines/blob/5ad8c941e1b47c5a8418595949a6adee4e52b196/policies/tuned_gated.py)
phân biệt đêm thường với kỳ nghỉ dài. Tác giả báo cáo 0,00943 cho cả hệ
thống đã tinh chỉnh. Nhóm chỉ tham khảo cách tách hai tình huống. Không
dùng mô hình, bảng xác suất hay mã điều khiển của họ. R29C kế thừa
[nmindui và R26C](R26_RESEARCH.md). Codex hỗ trợ thiết kế, lập trình,
đối chiếu và phân tích. Chưa có thông tin giờ công cá nhân.

## Phép thử mỗi năm phút

Sau 288 lần liên tục quan sát thấy tòa nhà trống, xét tối đa sáu giờ
trước lịch mở cửa. Tính riêng cho từng phòng xem nếu nghỉ thêm một bước
rồi sưởi ở công suất lớn nhất thì có kịp đạt T* = cận dưới + 0,06 K
trước giờ mở cửa 15 phút hay không. Không dùng ngày tháng, tên thành phố
hay số người tương lai. Sáu giờ là giới hạn khảo sát, chưa phải tối ưu.

Giả sử gió hồi đạt T*, nhiệt độ gió trộn S = 0,7 T* + 0,3 T_ngoài.
Giới hạn xả D = 308,15 K. Với F là lưu lượng thiết kế, hệ số cấp nhiệt
G = min(1,2 × 1006 × F, K_v × √20 × (350 − S)/(D − S)), đơn vị W/K.
K_v là hệ số coil của R20. Đây là ước lượng lạc quan với nước nóng
350 K và bơm 20 bar, không phải cam kết công suất của cả tòa nhà.

    T' = [T + g (G D + H M + Q)] / [1 + g (G + H)]
    M' = M + 0,022 (T' − M)

Dùng G = 0 ở bước chờ, sau đó dùng G ở trên. g, H, M, Q lần lượt là
hệ số đáp ứng, hệ số trao đổi, nhiệt độ khối vật liệu và tải nhiệt đã
ước lượng. Nếu dự báo vẫn thiếu nhiệt và phòng còn lạnh, yêu cầu T*
ngay. Bộ điều phối chọn áp suất, gió và nước theo trạng thái hiện tại.
Trước khi R26C bắt đầu, các phòng khác trên cùng AHU dùng cận thấp hơn
giữa giới hạn trên lúc nghỉ và nhiệt độ dự báo nếu không bật gió.
Nếu lệnh được chọn dự báo phòng bên cạnh thấp hơn cận này, bỏ phương án
bật sớm. Phép kiểm chỉ bảo vệ trong mô hình, trước lượng tử hóa lệnh. Chỉ thi hành lệnh
đầu tiên. Nếu không có phòng cần sưởi gấp, dùng đường điều khiển R26C.

Việc cộng thêm giờ sưởi có thể làm tăng chi phí hoặc phát thải nhiều hơn
khoản phạt tiết kiệm được. Nhiệt độ nước và gió cấp thực có thể thấp hơn
dự báo. Tải Q giữ cố định trong dự báo, không phản ánh mọi biến động sau đó.

## Đối chứng đăng ký trước

R26C/R29C tại Fairbanks, sau đó Denver nếu đạt. Mỗi cặp một worker,
8.640 bước mỗi nhánh, 1.200 giây tổng, không retry. Cần xác minh nguồn,
đầu vào, không lỗi dự phòng, có bật sớm và thay đổi thực tại Fairbanks,
loss giảm ít nhất 0,1%, comfort không tăng quá 1e−6. Denver kiểm tra
hồi quy với Δloss ≤ 1e−7 và cùng ngưỡng comfort. Báo cáo cả chi phí
trước 03h, các ngày sau kỳ nghỉ và tác động cả ca. Không mở holdout.

    python -m team_tools.run_nmindui_r24 --capacity --steps 8640 --scenario building_train_1/fairbanks_1 --experiment-prefix r29c-fairbanks-20261212-01 --max-wall-seconds 1200

## Dừng ở kiểm thử phần mềm ngày 12/12

Review phát hiện gió lạnh có thể làm giảm nhiệt độ dự báo của phòng
bên cạnh từ 290,00 xuống 288,99 K trong ví dụ tổng hợp. Đã thêm kiểm tra
phương án sau khi điều phối, bao gồm trường hợp thiếu công suất bù nhiệt.
66 test đạt, bản Git sạch có 11 test đạt, 1 test đóng gói đã chạy ở bộ chính.
Review tĩnh tại 11ee8cc xác nhận đúng mã nhúng. Gói c58c60d hết hiệu lực.
Đã dừng trước rollout theo yêu cầu của thành viên C. Không có bằng chứng
cải thiện điểm, không dùng số liệu R26C thay cho R29C.
