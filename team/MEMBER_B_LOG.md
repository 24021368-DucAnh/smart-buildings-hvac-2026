# Nhật ký công việc của Member B

## Ngày 29/11–01/12/2026 · Kiểm ComposerV3

- Đọc bản ComposerV3 từ gói bàn giao ngày 29/11 và so với Stage1 V2 trên cùng cấu hình mô phỏng. Năm ca DEV-SMALL đều đủ 8.640 bước. Loss trung bình giảm từ 0,04496 xuống 0,04138. Hai ca generated-dev Atlanta và Fairbanks cũng có loss thấp hơn V2.
- Rà riêng thiết bị trung tâm. Ở ca Fairbanks generated-dev, bỏ trần áp suất sưởi làm loss giảm nhẹ nhưng chi phí năng lượng và carbon tăng. Phòng 104 bị lạnh liên tục trong thời gian ngắn hơn, song tổng độ-giờ thiếu nhiệt cả ca tăng. Nhóm giữ cấu hình ComposerV3 gốc cho bản thử.
- So notebook với mã ComposerV3 trên 8.640 quan sát ở mỗi ca Fairbanks và Phoenix. Lệnh rời rạc và liên tục khớp từng byte. [Bảng đối chứng và nguồn](B08_HANDOFF.md).

## Ngày 02–06/12/2026 · Thử HeatTrim ở Fairbanks

- Dùng log từng phòng để kiểm lúc gió cấp làm lạnh và lúc van reheat không bù đủ. Từ log VAV_20 và VAV_27, phát hiện mẫu nhiệt độ đến chậm và mô hình dự báo phòng nguội quá ít sau khi giảm sưởi.
- Kiểm tín hiệu chênh lệch giữa hai lệnh nhiệt trên log PID-water và Stage1 V2. Sai số dự báo giảm rõ ở các lượt cắt sưởi. Khi đưa vào lượt điều khiển 24 giờ, bản chỉ hiệu chỉnh lúc cắt sưởi đạt loss 0,06650712 và regret 7,19677.
- Thử thêm mức bù tối đa 1,5 kW khi một phòng thiếu nhiệt liên tiếp. Loss giảm tiếp xuống 0,06582833 và regret còn 6,82077. VAV_39 ấm hơn sau trưa nhưng vẫn dưới 294 K cả 60 bước. Hai chỉ số vẫn vượt ngưỡng đã chốt nên dừng pilot. [Các lượt chạy và cách đối chiếu](HVAC_THERMAL_EXPERIMENTS.md).

## Ngày 06/12/2026 · Chuẩn bị notebook ComposerV3

- Đặt tên bản chạy là **Team 3 · ComposerV3** và lưu [notebook](submission/Team3_ComposerV3.ipynb) trong thư mục `team/submission/`. Sửa lời dẫn, chia mục theo dữ liệu đầu vào, bộ điều khiển nền, ComposerV3 và máy chấm. Giữ nguyên sáu ô Python đã kiểm trước đó.
- Đọc lại [notebook nghiên cứu B](../notebooks/B_research.ipynb) và viết lại phần diễn giải B01–B05 cho dễ theo dõi. Các ô tính và dữ liệu đi kèm giữ nguyên.
- Rà tên tệp và tham chiếu Git. Các nhánh `codex/...` thuộc quá trình rà và bàn giao trước. Bản cập nhật này dùng nhánh local `feature/B-composer-v3`, theo dạng `feature/B-...` nhóm đã dùng. Các tham chiếu cũ còn cần để tìm lại nguồn và kết quả chạy.
- Stage1 V2 có điểm Public 0,04832 theo ảnh nhóm đã lưu. ComposerV3 là bản để nộp thử, chưa có điểm Kaggle và còn chờ C rà phần thiết bị trung tâm. Bản HeatTrim gần nhất chưa đạt cổng local.

## Phần việc và nguồn

Member B đặt phạm vi thí nghiệm, chốt đối chứng và điều kiện dừng. Codex hỗ trợ viết công cụ kiểm, chạy local, đối chiếu số liệu và biên tập notebook. PID-water và mô phỏng lấy từ starter kit. Stage1 dùng phần điều khiển vùng của A. ComposerV3 lấy từ gói bàn giao Gemini ngày 29/11. Chi tiết nguồn và giấy phép ở [hồ sơ checkpoint](submission/CHECKPOINTS.md). Thời gian máy nằm trong từng biên nhận. Giờ làm của từng thành viên vẫn chờ nhật ký cá nhân.
