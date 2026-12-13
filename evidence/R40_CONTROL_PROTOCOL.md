# R40 | Đối chiếu hành động ở sát ngưỡng

Phép thử thăm dò bổ sung sau khi thấy hai phiếu khác nhau tại
building_train_7/fairbanks_7 trong phần phát lại 23 cặp. Không thay đổi
phép thử dự báo đã khóa. Tại hai thời điểm, giữ nguyên cho tỷ lệ đúng 0,5,
còn R40 cho tỷ lệ cao hơn. Cả hai dùng điều kiện nghiêm ngặt > 0,5.
Đây là ca được chọn sau khi xem dự báo, nên không suy rộng cho tập 23 cặp.

Chạy từ đầu 8.640 bước trên cùng ca cho M46, R38, HOLD và R40 theo ngữ cảnh.
Kiểm tra mã băm hành động M46 trùng ca đã thu, đầu vào, thời tiết, số người,
các mốc thời gian và bước dự phòng. So sánh chính là R40 với HOLD, chỉ thay
dự báo tại cùng cổng. So thêm với M46 và R38. Báo L, C, E, B, số lần dừng,
số lệnh AHU khác và ngưỡng ΔL ≤ 1e−7, ΔC ≤ 1e−6. Không gộp với DEV-SMALL.
Không quyết định thay bản nộp dựa trên một ca này. AI hỗ trợ lập trình và đánh giá.
