# R39 | Dự báo phần thay đổi của nhu cầu sưởi

Thử nghiệm dự báo, 14/12/2026. Đã xem kết quả R38, bao gồm hai ca train_8.
Các ca này là dữ liệu phát triển. Không coi là kiểm định mù. Không sửa R38
trong lúc đang chạy. AI hỗ trợ thiết kế, lập trình và kiểm tra.

## Câu hỏi

R38 học trực tiếp tỷ lệ vùng sưởi. Trên quỹ đạo R38, ở nhiều đoạn tỷ lệ
gần như đứng yên. MAE trên 5 ca của mô hình là 0,013889 so với 0,007625
khi giữ nguyên. Có thể học riêng thay đổi quanh mốc giữ nguyên không?

## Phép thử

Dùng cùng quan sát, nhãn trễ 12 bước và điều kiện chấm như R38, phát lại
7 log M46 đã kiểm tra mã băm. Chấm 5 ca DEV riêng, 2 ca mở rộng riêng.
So với giữ nguyên và Ridge R38 trên đúng những mẫu đó. Trước khi cập nhật,
mỗi mô hình chỉ được thấy các nhãn đã tới. Xóa lịch sử ngắn khi đứt nhịp.
Học y(t) − h(t) bằng Ridge đệ quy, phạt hệ số với λ = 1. Đầu vào gồm
thay đổi h ở các độ trễ 1, 3, 6 và 12 bước, cùng biến thiên công suất trung bình
và tỷ lệ vùng lạnh. Không hệ số chặn để giữ nguyên khi trạng thái ổn định.
Tách giai đoạn đầu ca (12 bước đầu) vì hệ thống đang chuyển chế độ.

Ưu tiên giảm cả MAE và RMSE trên 5 ca so với giữ nguyên, báo cả lát cắt
kết thúc lúc 18:55 và số quyết định khác. Không suy ra tác động điều khiển
từ phát lại. Chỉ cân nhắc chạy vòng kín khi đề xuất cuối ca khác một
phương án đã đo. Không nộp lại nếu mọi quyết định đều trùng.
