# Team 3 • Điều khiển HVAC cho tòa nhà thông minh

[Cuộc thi](https://www.kaggle.com/competitions/neurips-2026-smart-buildings) · [Notebook M50](notebook/Team3_R30_M50_20261212.ipynb) · [Kiến trúc](team/README.md) · [Kết quả](evidence/README.md) · [Phân công](CONTRIBUTIONS.md) · [Nguồn](SOURCES.md)

Phiên bản học phần tập trung vào **R30/M50**. Bộ điều khiển ước lượng nhiệt độ vùng, chọn phương án cấp khí và sưởi, sau đó điều chỉnh áp suất. Khi tín hiệu rời phòng mơ hồ, lịch sử sưởi của chính vùng đó quyết định có tiếp tục bảo vệ mục tiêu nhiệt hay không.

| Vai trò | Phiên bản | Bằng chứng |
|---|---|---|
| Chuẩn đối chứng nội bộ | R04 | Giữ lưu lượng mô hình khi hạ áp suất |
| Mốc điểm công khai do nhóm ghi nhận | R20 EarnedMargin M36 | 0,00949 trên bảng công khai, khác phép đo DEV |
| Bản triển khai trong nhánh | R30/M50 | 25 lượt DEV, chưa xác nhận điểm Kaggle trong bộ hồ sơ này |

R30 giảm mean loss 0,6671% so với R20 trên DEV-SMALL. Phoenix vượt ngưỡng tiện nghi, còn Fairbanks tăng loss so với R28C. Quyết định theo giao thức vẫn là **KEEP_R04**. Chọn M50 để trình bày không thay đổi tiêu chí đã công bố.

## Kiểm tra nhanh

Từ thư mục gốc, dùng Python 3.12. Kiểm tra notebook chỉ cần thư viện chuẩn, không khởi chạy Kaggle.

```bash
python -m team_tools.m50
python -m team_tools.m50 --output artifacts/m50-copy
```

Lệnh thứ hai yêu cầu thư mục đầu ra mới. Công cụ ghép lại 11 module nguồn theo manifest, giữ phần khởi tạo và giao tiếp Kaggle, so khớp cả mã thực thi lẫn từng byte notebook. Xem [cấu trúc tệp](team/README.md).

Để kiểm thử trong môi trường cài từ khóa phụ thuộc của dự án:

```bash
uv sync --frozen --python 3.12 --extra dev
uv run --frozen --extra dev python -m pytest -q tests
```

## Đối chứng

Dùng checkout Git sạch, giữ nguyên các tệp kịch bản trong `smart_buildings/training_scenarios`. Cần đủ thời gian và dung lượng cho 25 lượt. Tên đợt chạy phải mới.

```bash
python -m team_tools.run_r30_comparison --prefix course-m50-01 --concurrent 4
python -m team_tools.audit_r30 artifacts/nmindui-pressure/course-m50-01 artifacts/course-m50-01-phases.json
```

Chạy trong môi trường đã kích hoạt. Lệnh audit yêu cầu log của chính đợt chạy và cùng commit. Nó đối chiếu cả hash reward R04/R20 lịch sử nên có thể báo khác trên môi trường khác. [Dữ liệu tổng hợp](evidence/) cho phép kiểm tra bảng đã công bố mà không phải chạy lại. Mã SHA của lần chạy mới sẽ khác mốc lưu trữ.

## Chạy trên Kaggle

Import đúng tệp trong `notebook/`, gắn dữ liệu cuộc thi, chọn CPU, tắt Internet. Notebook chạy policy qua giao diện chính thức. Nó không chạy 25 lượt DEV. Ghi riêng số phiên bản và điểm khi có kết quả chấm.

## Hồ sơ

- [Lịch sử mốc](team/DEVELOPMENT_LOG.md) và [bản đầy đủ trước khi sắp xếp](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/72293d4).
- [Chỉ mục kiểm chứng báo cáo](report/README.md). PDF do thành viên viết được quản lý riêng.
- Giấy phép và thông báo gốc tại [LICENSE](LICENSE) và [NOTICE](NOTICE). Có sử dụng Codex trong phát triển, kiểm thử và tài liệu, xem [phân công](CONTRIBUTIONS.md).
