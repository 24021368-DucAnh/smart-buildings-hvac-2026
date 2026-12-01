# Rà kỹ thuật thiết bị trung tâm ComposerV3 — 30/11/2026

Giữ đúng source ComposerV3 đã benchmark và các thiết lập V2 chính, B05/B06 OFF, holdout đóng. Hai ca lấy từ DEV-SMALL. Mỗi cặp tái hiện cùng trạng thái ban đầu, thay đúng kênh lệnh được thử trong một bước và dùng chung lệnh trong hai bước tiếp theo. Không dùng dữ liệu vật lý bên trong simulator làm đầu vào policy.

| Kiểm tra | Đo được | Đánh giá |
| --- | --- | --- |
| Trần áp suất khi sưởi, Fairbanks AHU 1 bước 288 | 2.000 → 960 Pa. Tổng gió AHU 3,500 → 2,425 m³/s. Ba phòng mở reheat đều giảm 30,72% lưu lượng và lạnh hơn 1,17–1,24 K sau 5 phút, 0,17–0,22 K sau 15 phút. Lưu lượng nước bước đầu giống nhau. | Có đánh đổi ở tải lạnh cục bộ dù regret Fairbanks cả tháng giảm. Chưa có mức lưu lượng tối thiểu theo phòng được nhóm duyệt để kết luận đủ gió. |
| Bật lại bơm, Phoenix bước 370 | Setpoint về 20 bar trong bước bật, nhưng lưu lượng nước bằng 0 ở cả hai nhánh và nhiệt độ phòng giống nhau. | Setpoint tức thời chưa chứng minh có lưu lượng. Trong probe riêng với reheat cưỡng bức, bật ngay tạo 0,08050 L/s trong bước đầu. Trễ một bước giữ lưu lượng ở 0 rồi đạt 0,08050 L/s sau khi bật. Phòng chênh 3,124 K sau 5 phút và 0,744 K sau 15 phút. |
| SAT guard, Phoenix AHU 2 bước 363 | Tạo đồng thời lệnh làm mát và reheat, so SAT chuẩn hóa −0,35 với −0,70, các lệnh khác giống nhau. Lưu lượng AHU và nước khớp. Sau 5 phút 10 phòng đều ấm hơn, từ 0,016 đến 0,621 K. Chênh lớn nhất còn 0,178 K sau 15 phút. | Guard giảm làm lạnh toàn AHU. Đây là thử phản ứng có kích hoạt cưỡng bức. Hiệu quả tổng hợp khi gặp kích hoạt tự nhiên vẫn chưa đo. |

Mô hình bơm trả trực tiếp differential-pressure setpoint khi chạy, bằng 0 khi OFF. Vì vậy không suy được độ trễ cơ học từ tín hiệu áp suất này. Mức 0,08050 L/s và nhiệt độ trên đây là số đo mô phỏng của một cấu hình cưỡng bức, không đại diện cho mọi lần bật lại.

Kết luận kỹ thuật: giữ nguyên ComposerV3 như một ứng viên thử nghiệm. Chưa dùng các probe cục bộ để thay V2, suy điểm Kaggle hoặc ký G2. Fairbanks và Phoenix lần lượt 111,69 và 275,99 giây wall cho nhóm probe chính, CPU 104,41 và 265,75 giây. Probe bơm bổ sung không có phép đo CPU riêng. Rà kỹ thuật local có Codex hỗ trợ. Xác nhận của C vẫn chờ.
