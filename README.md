# Điều khiển HVAC thích ứng cho tòa nhà thông minh
Nhóm 3 · INT3405E

Dự án xây dựng bộ điều khiển hệ thống sưởi, thông gió và điều hòa (HVAC) nhằm giảm chi phí năng lượng và phát thải carbon trong khi duy trì nhiệt độ tiện nghi cho người sử dụng.

Mỗi 5 phút, bộ điều khiển nhận dữ liệu cảm biến, ước lượng trạng thái nhiệt của từng vùng và chọn lệnh vận hành thiết bị. Trên nền bộ điều khiển nguồn mở `nmindui V2`, nhóm bổ sung ba cơ chế chính: hạ áp quạt bảo toàn lưu lượng, lập lịch khởi động buổi sáng và dự báo nhu cầu sưởi trực tuyến để xét dừng sớm ở bước cuối ca.

Nhóm chọn **R38** làm phương án trình bày vì đạt **Kaggle Public 0,00948** (`scriptVersionId=382435368`), thấp nhất trong các lượt đã ghi nhận. Trên 5 kịch bản DEV-SMALL, R38 giảm loss trung bình **0,2683%** so với M46. Tuy nhiên, mốc đối chứng đơn giản hơn là **HOLD** đạt loss nhỉnh hơn R38 trên cùng tập dữ liệu (`0,01121533` so với `0,01121562`) và chưa được chấm riêng trên Kaggle Public. Kết quả hiện tại cho thấy lợi ích của cơ chế đóng ca có điều kiện; đóng góp riêng của Ridge trên tập ẩn cần thêm phép đo độc lập.

**Lưu ý về phiên bản notebook:** lượt đạt điểm Public `0,00948` dùng bản đóng gói trước refactor (SHA-256 `e2bee26a...`, lưu trong lịch sử Git tại `ada2f21` / `ff978e8`). Tệp [notebook/Team3_R38_HourlyHeat.ipynb](notebook/Team3_R38_HourlyHeat.ipynb) hiện tại là bản refactor còn 5 ô mã (SHA-256 `5472f8d9...`), đã đối chiếu khớp từng byte chuỗi lệnh trên mô phỏng cục bộ (xem [evidence/R38_KAGGLE.md](evidence/R38_KAGGLE.md)). Cần nộp lại bản này lên Kaggle nếu muốn mã băm trên bảng điểm trùng với mã nguồn hiện tại.

## Tổng hợp kết quả

Điểm Kaggle Public và kết quả cục bộ DEV-SMALL được tách riêng (càng thấp càng tốt; chi tiết ở [evidence/README.md](evidence/README.md)).

| Phiên bản | Lớp Python | Kaggle Public | DEV-SMALL (5 ca × 8.640 bước) | Trạng thái |
|---|---|---:|---:|---|
| **R38** | `HourlyHeatPolicy` | **0,00948** (`382435368`) | `0,01121562` (−0,2683% so M46) | Phương án trình bày |
| HOLD | `HourlyHeatPolicy(method="hold")` | Chưa nộp | `0,01121533` (−0,2709% so M46) | Đối chứng R38 |
| M46 | `AdaptiveDispatchPolicy(closing_enabled=False)` | 0,00949 (`381657489`) | `0,01124580` | Mốc so sánh R38 |
| M50 | `HeatedReleasePolicy` | 0,00951 | `0,01121112` (đợt R41/R42) | Mốc so sánh R41/R42 |
| R41 | `ThermalMPCPolicy` | 0,00951 (`382450228`) | `0,01121208` (−0,1343% so PHYS) | Nghiên cứu mở rộng |
| R42 | `TrustDecisionPolicy` | Không nộp | `0,01121212` (+0,00897% so M50) | Dừng vì vượt ngưỡng DEV-SMALL |

## Kiến trúc 3 tầng của bản nộp R38

1. **Learning (Học trực tuyến):** bộ quan sát cân bằng nhiệt từng vùng ([nmindui_original.py](team/hvac/nmindui_original.py)) và **Online Recursive Ridge** ([heat_forecast.py](team/hvac/heat_forecast.py)) dự báo tỷ lệ vùng cần sưởi trong 1 giờ tới từ nhãn trễ 12 bước.
2. **Uncertainty Estimation (Ước lượng bất định):** nhiễu đổi mới 1 bước (`innovation noise`) co giãn biên tiện nghi thích ứng và tạo kịch bản tải bất lợi cho lập lịch buổi sáng ([dispatch.py](team/hvac/dispatch.py)).
3. **Decision Making (Ra quyết định):** Scenario MPC buổi sáng, hạ áp bảo toàn lưu lượng (`trim_pressure`) và cổng đóng ca cuối buổi khi hai dự báo liên tiếp vượt 0,5.

Nhánh nghiên cứu mở rộng (**R41**: Huber-RLS + Contextual Hedge + phân vị pinball; **R42**: bộ chọn lệnh theo độ tin cậy) được trình bày chi tiết tại [team/README.md](team/README.md) và [evidence/README.md](evidence/README.md).

## Kiểm tra và chạy lại

Dùng Python 3.12 (qua [uv](https://docs.astral.sh/uv/) hoặc `.venv/bin/python`):

~~~bash
uv sync --frozen --python 3.12 --extra dev
uv run --frozen --extra dev python -m team_tools.package_notebook
uv run --frozen --extra dev python -m pytest -q
~~~

- **Chạy lại một ca mô phỏng** (mặc định 288 bước; thêm `--steps 8640` để chạy đủ 30 ngày):
  `uv run --frozen --extra dev python -m team_tools.replay --policy R38 --case building_train_1/fairbanks_1`
- **Chạy trên Kaggle:** tải [notebook/Team3_R38_HourlyHeat.ipynb](notebook/Team3_R38_HourlyHeat.ipynb), gắn bộ dữ liệu [NeurIPS 2026 Smart Buildings](https://www.kaggle.com/competitions/neurips-2026-smart-buildings), chọn **CPU** và tắt **Internet**.

## Cấu trúc thư mục

- `notebook/`: tệp nộp [Team3_R38_HourlyHeat.ipynb](notebook/Team3_R38_HourlyHeat.ipynb) (5 ô mã, khớp mã nguồn `team/hvac/`).
- `team/hvac/`: bộ điều khiển (`nmindui_original.py`, `dispatch.py`, `heat_forecast.py`, `heated_release.py`, `thermal_mpc.py`, `trust_decision.py`).
- `team_tools/`: đóng gói notebook (`package_notebook.py`), chạy lại một ca (`replay.py`), kiểm tra số liệu (`evidence_check.py`).
- `evidence/`: kết quả JSON và biên nhận đối chứng cho R38, R41 và R42.
- `tests/`: kiểm thử đơn vị, kiểm thử notebook và kiểm tra số liệu.
- `smart_buildings/`, `LICENSE`, `NOTICE`: mã nguồn và giấy phép gốc của starter kit (giữ nguyên).

[Kiến trúc mã](team/README.md) · [Số liệu thực nghiệm](evidence/README.md) · [Biên nhận Kaggle](evidence/R38_KAGGLE.md) · [Phân công & hỗ trợ AI](CONTRIBUTIONS.md) · [Nguồn & giấy phép](SOURCES.md) · [LICENSE](LICENSE) · [NOTICE](NOTICE)
