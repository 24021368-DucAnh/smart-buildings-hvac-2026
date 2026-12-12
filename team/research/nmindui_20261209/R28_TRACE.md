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
