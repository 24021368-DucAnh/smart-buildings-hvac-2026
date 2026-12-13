# R40 | Chọn mô hình theo sai số quá khứ

Sau khi xem R39 trên 7 ca M46, giữ nguyên nhãn, phép chia và thời điểm
chấm của R39. Đây là phân tích thăm dò. So sánh hai chuyên gia dự báo
là giữ nguyên và R39. Dùng trọng số mũ theo tổng sai số tuyệt đối, hệ số
10 khi tỷ lệ nằm trong [0,1]. Trọng số ban đầu bằng nhau. Học riêng giờ
đầu và các giờ sau, theo tỷ lệ sưởi tại thời điểm phát dự báo (dưới hoặc
trên 0,5). Đối chiếu một biến thể dùng chung trọng số cho mọi ngữ cảnh.
Chỉ cập nhật sau 12 bước khi có nhãn, không mang trọng số qua episode.

Phép thử chính là MAE và RMSE của 5 ca DEV so với giữ nguyên. Nêu riêng
kết quả 2 ca mở rộng và số phiếu cuối ca khác nhau. Thay đổi dự báo phải
được phân biệt với thay đổi hành động. AI hỗ trợ thiết kế, mã và phân tích.
