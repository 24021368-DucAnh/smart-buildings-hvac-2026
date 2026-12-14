# R38 | Học nhu cầu sưởi để xét bước cuối ca

14/12/2026. Nền 006641e, giữ M46 và M50. Giả thuyết thăm dò sau khi xem thống kê
độ mở sưởi ở hai thời điểm buổi tối của bảy ca M46 và kết quả R28C/R33B.
Không phải kiểm định mù. Không thay đổi tập holdout hay lựa chọn chấm cuối.

Trong ca phục vụ, h(t) là tỷ lệ vùng mà lệnh đang có tác dụng có công suất
dàn sưởi tính theo mô hình trên 1 W. Dự báo trung bình h(t+1)..h(t+12)
bằng Ridge trực tuyến trên 6 đặc trưng. Khi nhãn đến, chấm dự báo cũ trước
khi cập nhật hệ số. Không dùng hành động đang chuẩn bị phát hay thời tiết tương lai.
Đặt lại mô hình mỗi episode. Xóa cửa sổ khi đứt nhịp, ngoài lịch, thiếu số đo.
Sau 60 nhãn, dùng dự báo đã phát trước 12 bước. Cho phép R27 xem xét ngừng
phục vụ ở bước cuối khi dự báo trên 0,5 ở hai lần liên tiếp. R27 vẫn kiểm
tra đồng hồ, lịch và cờ sắp đổi chế độ. Không can thiệp các bước khác.
Đây là tín hiệu về cơ hội giảm sưởi, không phải xác suất an toàn tiện nghi.
Mốc kiểm tra bổ sung dùng h(t) tại thời điểm phát dự báo với cùng ngưỡng.

Đối chiếu MAE, RMSE, số lần quyết định khác nhau và hiệu quả vòng kín riêng.
Đợt DEV-SMALL 5 ca đủ 8640 bước, thêm hai ca train_8 báo riêng.
Dùng lại lượt M46 từ nghiên cứu R34 khi khớp mã gốc, đầu vào và log, kiểm
cặp theo thời gian, số người và thời tiết. Không cộng kết quả giữa các đợt.
Công bố cả trường hợp không kích hoạt và trường hợp trùng luật.
Ưu tiên ứng viên có thay đổi hành động, không có fallback, giảm mean loss
ít nhất 0,1% ở năm ca và ΔL ≤ 1e−7, ΔC ≤ 1e−6 mỗi ca. Đánh giá riêng
hai ca mở rộng. Thử Kaggle không phải quyết định thay M46.
AI hỗ trợ giả thuyết, mã, phép thử, đóng gói và phân tích. Nguồn nền ở SOURCES.md.
