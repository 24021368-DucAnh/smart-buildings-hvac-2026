# Điều khiển HVAC thích ứng · Nhóm 3 · INT3405E

**Bản nộp học phần là [R38 Hourly Heat Ridge](notebook/Team3_R38_HourlyHeat.ipynb).** Nhóm chọn R38 vì đạt **0,00948** trên [Kaggle Public](https://www.kaggle.com/code/dxngcm/team3-r38-hourly-heat-ridge?scriptVersionId=382435368), thấp nhất trong các lượt nhóm đã ghi nhận. Trên năm ca DEV-SMALL, R38 giảm mất mát trung bình 0,2683% so với M46 và đạt giới hạn từng ca.

## R38 học gì?

Mỗi 5 phút, mô hình Ridge dự báo tỷ lệ trung bình các vùng được sưởi lại trong giờ tiếp theo. Khi đủ 12 bước, mô hình chấm dự báo cũ rồi cập nhật sáu hệ số. Đến cuối ca, hai dự báo liên tiếp trên 0,5 cho phép bộ điều khiển xét dừng sớm 5 phút. Lịch phục hồi buổi sáng vẫn do R26C/M46 quyết định.

[Đọc mã theo 12 ô notebook](team/README.md) · [Kết quả và đối chứng](evidence/README.md) · [Biên nhận R38](evidence/R38_KAGGLE.md)

**Giới hạn của kết quả.** Trên DEV-SMALL, toàn bộ mức giảm so với M46 đến từ Fairbanks. Khi thay Ridge bằng cách giữ nguyên tỷ lệ sưởi hiện tại (HOLD), mất mát trung bình còn thấp hơn R38 một chút. Mức giảm 0,2683% đo hiệu quả của cả phương án đóng ca.

## Kiểm tra từ thư mục gốc

Dùng Python 3.12 và [uv](https://docs.astral.sh/uv/). Ba lệnh dưới đây cài môi trường, kiểm tra notebook và chạy bộ kiểm thử.

~~~bash
uv sync --frozen --python 3.12 --extra dev
uv run --frozen --extra dev python -m team_tools.notebooks
uv run --frozen --extra dev python -m pytest -q
~~~

Để xuất riêng R38, thêm `--output artifacts/r38-copy` vào lệnh kiểm tra notebook. Thư mục đích phải mới. Để thử 288 bước tại Fairbanks, chạy `uv run --frozen --extra dev python -m team_tools.run_r38`. Xem [cách chạy đủ một ca](evidence/README.md#chay-lai).

Trên [Kaggle](https://www.kaggle.com/competitions/neurips-2026-smart-buildings), nhập tệp duy nhất trong `notebook/`, gắn dữ liệu cuộc thi, chọn CPU và tắt Internet. [Các notebook đối chiếu](research_notebooks/) gồm M46, M50, R41 và R42.

[Lịch sử](team/DEVELOPMENT_LOG.md) · [Phân công và hỗ trợ AI](CONTRIBUTIONS.md) · [Nguồn](SOURCES.md) · [LICENSE](LICENSE) · [NOTICE](NOTICE)
