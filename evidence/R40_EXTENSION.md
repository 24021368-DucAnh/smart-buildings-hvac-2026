# Đối chiếu ngoài 7 ca đã xem

Khóa thuật toán R38, R39, R40 (trọng số chung và theo ngữ cảnh). Chạy
M46 trên 23 cặp huấn luyện còn lại của smart_buildings/training_set.yaml,
loại đúng 5 ca DEV-SMALL và 2 ca train_8 đã dùng. Không dùng dữ liệu
giữ kín. Đây là những cặp mới với phép thử này, có thể trùng tòa nhà hoặc
khí hậu đã gặp. Không gọi là tập kiểm định độc lập theo tòa nhà.

Mỗi cặp 8.640 bước, tối đa 4 tiến trình mô phỏng. Mỗi episode khởi tạo lại.
Không dùng đầu ra dự báo để đổi hành động. So sánh MAE, RMSE gộp theo
mẫu của từng phương pháp với giữ nguyên trên cùng quỹ đạo. Báo thêm
lát cắt 18:55 và số phiếu khác. So sánh chính là R40 theo ngữ cảnh với
giữ nguyên trên toàn bộ mẫu. Báo cả số ca tốt hơn, bằng và kém hơn.
Không chọn lại biến thể theo kết quả của 23 cặp. Không suy điểm Kaggle.
