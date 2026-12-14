# R42 · Giao thức so sánh trước khi chạy

Một vòng trên năm ca DEV-SMALL đã dùng để phát triển. Mỗi ca chạy lại R04,
M50, R41 và R42 từ đầu trong 8.640 bước, tối đa bốn tiến trình. R04 là
mốc bổ sung để xét điều kiện gửi chấm. Không chỉnh tham số sau khi xem kết quả.

## Giả thuyết và cách chọn lệnh

M50 đóng theo lịch và không hoãn làm mát bằng MPC. R41 có thể giữ AHU chạy
cuối ca hoặc hoãn làm mát trước giờ mở cửa. Chỉ xét khi hai phương án này
khác nhau trên cùng trạng thái quan sát. Phục hồi sưởi giữ nguyên R26C.
Tắt tầng quyết định trả lại R41. Bật tầng quyết định dùng M50 làm mặc định.

Mỗi vùng lưu hai sai số tuyệt đối làm trơn theo thời gian, cho cân bằng
nhiệt và cho dự báo tổ hợp R41 đã phát ở bước trước. Khi nhãn về,
$E_j \leftarrow 0{,}95 E_j + 0{,}05 |T-\hat T_j|$ và
$w_j \propto \exp(-20 E_j)$. Khởi tạo bằng 0, xóa lịch sử tin cậy
khi đứt chuỗi. Chờ đủ 96 nhãn liên tục. Hệ số quên theo nhịp cập nhật
nhiễu của mô hình nền. Với chênh lệch 0,05 K, tỷ số hai trọng số bằng e.
Đây là lựa chọn thiết kế, chưa tối ưu trên tập kiểm định.

Với mỗi lệnh và mỗi mô hình, lấy độ lệch lớn nhất ở hai đầu khoảng nhiệt
so với dải mục tiêu hiện tại của từng vùng. Vật lý dùng biên nhiễu đối xứng.
R41 dùng hai phân vị thích ứng. Từ chối đề xuất nếu độ lệch xấu nhất trên
hai mô hình của bất kỳ vùng nào tăng quá 10⁻⁸ K. So công suất quy đổi từ
R22 cộng 30.000 W/K nhân tổng độ lệch có trọng số theo mô hình và vùng.
Chỉ chọn R41 nếu chi phí thấp hơn trên 10⁻⁶ W. Đây là tiêu chí cục bộ một
bước sau khi R41 lập lịch, không bảo đảm tối ưu cho cả tháng.

## Điều kiện gửi Kaggle

- Đủ 20 lượt, khớp thời gian, thời tiết, số người, mã băm nguồn, cấu hình và log.
  Không có bước dự phòng hoặc dữ liệu học lỗi. Kiểm tra notebook và toàn bộ tests.
- R42 phải có mất mát trung bình thấp hơn cả M50 và R04. So với từng mốc này
  ở từng ca, ΔL ≤ 10⁻⁷ và ΔC ≤ 10⁻⁶. Δ là R42 trừ mốc, C là phạt tiện nghi có trọng số.
  Các giới hạn kế thừa phép thử R41. Báo riêng chênh lệch với R41.
- Hòa M50 không tính là cải thiện. Nếu trượt, giữ kết quả âm và dừng.
  Không đổi lượt Kaggle được chọn, không dùng DEV-FULL hoặc holdout.
