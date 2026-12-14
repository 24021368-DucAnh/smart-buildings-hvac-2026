# R41 | Học sai số nhiệt từng vùng và kiểm tra quyết định AHU

14/12/2026. Bản thử nghiệm `97610a2` (khắc phục lỗi khởi tạo ở bản nháp `4a4939d` và tắt bước đóng R27 toàn cục trước khi R41 quyết định riêng cho từng AHU), không sửa mã nền M50. Trợ lý AI (Codex) hỗ trợ rà soát, sửa, viết phép thử, chạy, phân tích và đóng gói.

## Câu hỏi và phép đối chiếu

Trên 5 ca DEV-SMALL đã dùng nhiều lần, mỗi ca đủ 8.640 bước, chạy riêng
M46, M50, PHYS và R41. PHYS giữ cùng hình học, R30 bảo vệ lúc rời phòng,
phương trình năng lượng và MPC làm mát. Tắt phần học mới, giữ bộ quan sát
thích ứng kế thừa. R41 dùng cả hiệu chỉnh Huber-RLS theo vùng, tổ hợp Hedge,
phân vị một phía và thành phần ước lượng thất thoát. Chế độ học trong
MPC sưởi buổi sáng mặc định tắt. So R41 với PHYS đo cả cụm ML bổ sung.
M46 là mốc nộp cũ, M50 là nền kế thừa. Không trộn kết quả lịch sử.

Dự báo một bước trên quỹ đạo R41. Chấm trước khi học, bỏ 96 chuyển tiếp
đầu. So MAE và RMSE nhiệt độ theo mẫu vùng-bước với giữ nguyên, vật lý
và RLS riêng. Báo cả độ phủ thực tế hai phía và từng phía. Hai mức 90%
một phía không tạo khoảng hai phía 90%. Đây là phân vị cập nhật trực
tuyến bằng mất mát pinball, không có cam kết độ phủ conformal hữu hạn mẫu.
Sai số đánh giá dùng giá trị đầy đủ, tách khỏi phần giới hạn khi học.

Kiểm tra khớp thời gian, thời tiết, số người, mã băm tệp và số bước. Báo
riêng thay đổi hành động, số lần hoãn làm mát, số AHU tắt ở bước cuối,
mất mát tổng L và phạt tiện nghi C. Với mỗi mốc, kiểm tra ΔL ≤ 10⁻⁷ và
ΔC ≤ 10⁻⁶ từng ca, không chấp nhận bước dự phòng. Ưu tiên giảm trung bình
ít nhất 0,1% so M46, cần có lợi ích so PHYS mới quy cho phần học mới.
Kaggle là lượt thăm dò riêng. Không thay lượt chấm cuối hay mở holdout.
