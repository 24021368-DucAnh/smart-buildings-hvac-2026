# Điều khiển HVAC thích ứng theo kiến trúc 3 tầng · Nhóm 3 · INT3405E

**Bản nộp học phần:** [notebook/Team3_R38_HourlyHeat.ipynb](notebook/Team3_R38_HourlyHeat.ipynb) (`HourlyHeatPolicy`, 5 ô mã độc lập, tự chạy trên Kaggle CPU, tắt Internet).

- **Điểm Kaggle Public (`scriptVersionId=382435368`):** **0,00948** — thấp nhất trong các lượt đã ghi nhận của nhóm (so với M46 `0,00949`, M50 `0,00951`, R41 `0,00951`).
- **Đối chứng DEV-SMALL (5 khí hậu × 8.640 bước):** giảm mất mát trung bình **0,2683%** so với M46 (`0,01124580` → `0,01121562`), đạt ngưỡng từng ca và không phát sinh bước dự phòng.
- **Lưu ý phạm vi:** Trên DEV-SMALL, toàn bộ mức giảm so với M46 đến từ Fairbanks; mốc `HOLD` (giữ nguyên tỷ lệ sưởi hiện tại) đạt `0,01121533`. Vì vậy mức giảm 0,2683% phản ánh hiệu quả của toàn bộ cơ chế đóng ca có điều kiện.

## Kiến trúc 3 tầng

Hệ thống cập nhật trực tuyến mỗi 5 phút và đặt lại toàn bộ trạng thái khi sang episode mới. Bảng dưới tách rõ phần chạy trong bản nộp **R38** và nhánh nghiên cứu mở rộng **R41 / R42**.

| Tầng | Bản nộp học phần (`R38`) | Nhánh nghiên cứu mở rộng (`R41` / `R42`) |
|---|---|---|
| **1. Learning** (Học trực tuyến) | Bộ quan sát cân bằng nhiệt từng vùng kế thừa ([nmindui_original.py](team/hvac/nmindui_original.py)) + **Online Recursive Ridge** ([heat_forecast.py](team/hvac/heat_forecast.py)) dự báo tỷ lệ vùng sưởi trung bình 1 giờ tới từ nhãn trễ 12 bước (6 đặc trưng, chấm trước khi học). | **Online Huber-RLS + Contextual Hedge** ([thermal_mpc.py](team/hvac/thermal_mpc.py)) học phần dư nhiệt độ 1 bước theo vùng và tổ hợp theo ngữ cảnh với mô hình vật lý (giảm MAE 20,54%, RMSE 2,74% trên 2.502.806 mẫu vùng–bước). |
| **2. Uncertainty Estimation** (Ước lượng bất định) | Theo dõi nhiễu đổi mới 1 bước (`innovation noise`) để co giãn biên tiện nghi thích ứng ([dispatch.py](team/hvac/dispatch.py), `earned_margin`) và tạo hai kịch bản tải danh định / bất lợi cho MPC buổi sáng. | Phân vị sai số có hướng cập nhật trực tuyến theo **Pinball Loss** (`q_plus`, `q_minus` — phân vị thực nghiệm, không cam kết độ phủ conformal hữu hạn mẫu) và trọng số độ tin cậy theo sai số trễ làm trơn hàm mũ (`ForecastTrust`, [trust_decision.py](team/hvac/trust_decision.py)). |
| **3. Decision Making** (Ra quyết định) | **Scenario MPC** khởi động/phục hồi buổi sáng, hạ áp bảo toàn lưu lượng (`trim_pressure`) trong [dispatch.py](team/hvac/dispatch.py), và cổng đóng ca cuối buổi khi hai dự báo Ridge liên tiếp `> 0,5`. | Pre-cooling MPC trước mở cửa và quyết định dừng từng AHU cuối ca theo giá trị nhiệt động (`R41`); bộ chọn lệnh trọng số độ tin cậy có phủ quyết xấu nhất theo vùng (`R42` — đã kiểm chứng và chủ động dừng do trượt cổng DEV-SMALL). |

## Kết quả đã kiểm chứng

Tách riêng điểm **Kaggle Public** và kết quả cục bộ **DEV-SMALL** (càng thấp càng tốt; chi tiết từng ca ở [evidence/README.md](evidence/README.md) và [evidence/R38_KAGGLE.md](evidence/R38_KAGGLE.md)).

| Phiên bản | Lớp Python | Kaggle Public | DEV-SMALL mean loss (5 ca × 8.640 bước) | Quyết định |
|---|---|---:|---:|---|
| **R38** | `HourlyHeatPolicy` | **0,00948** (`382435368`) | `0,01121562` (−0,2683% so M46) | **Bản nộp học phần** |
| M46 | `AdaptiveDispatchPolicy(closing_enabled=False)` | 0,00949 (`381657489`) | `0,01124580` (mốc đối chiếu R38) | Mốc so sánh |
| M50 | `HeatedReleasePolicy` | 0,00951 | `0,01121112` (đợt R41/R42) | Mốc so sánh |
| R41 | `ThermalMPCPolicy` | 0,00951 (`382450228`) | `0,01121208` (−0,1343% so PHYS) | Nghiên cứu 3 tầng |
| R42 | `TrustDecisionPolicy` | Không gửi chấm | `0,01121212` (+0,00897% so M50) | **Dừng tại cổng DEV-SMALL** |

## Cấu trúc kho mã nguồn

- `notebook/Team3_R38_HourlyHeat.ipynb`: notebook duy nhất mang đi nộp, sinh trực tiếp từ `team/hvac/` và kiểm tra khớp mã băm.
- `team/hvac/`: toàn bộ bộ điều khiển theo cây kế thừa đơn ([team/README.md](team/README.md)):
  - `nmindui_original.py` (+ `LICENSE`, `NOTICE`, `PROVENANCE.json`): mã nền Apache-2.0 giữ nguyên.
  - `dispatch.py`: hạ áp bảo toàn lưu lượng, earned margin, Scenario MPC buổi sáng và cổng đóng ca.
  - `heat_forecast.py`: mô hình Online Recursive Ridge của R38.
  - `heated_release.py`, `thermal_mpc.py`, `trust_decision.py`: nhánh đối chiếu M50, R41 và R42.
- `team_tools/`: 3 công cụ gọn cho đóng gói notebook (`package_notebook.py`), chạy lại một ca mô phỏng (`replay.py`) và kiểm tra JSON bằng chứng (`evidence_check.py`).
- `evidence/`: bảng tổng hợp và số liệu JSON đã kiểm chứng của R38, R41 và R42.
- `tests/`: kiểm thử tự động cho từng tầng điều khiển, notebook và số liệu `evidence/`.
- `smart_buildings/`, `LICENSE`, `NOTICE`: mã nguồn và giấy phép gốc của starter kit (giữ nguyên).

## Kiểm tra và nộp bài

Dùng Python 3.12 (qua [uv](https://docs.astral.sh/uv/) hoặc `.venv/bin/python`):

~~~bash
uv sync --frozen --python 3.12 --extra dev
uv run --frozen --extra dev python -m team_tools.package_notebook
uv run --frozen --extra dev python -m pytest -q
~~~

- **Chạy lại một ca mô phỏng** (mặc định 288 bước; thêm `--steps 8640` để đối chiếu đầy đủ với `evidence/`):
  `uv run --frozen --extra dev python -m team_tools.replay --policy R38 --case building_train_1/fairbanks_1`
- **Nộp lên Kaggle:** tải lên [notebook/Team3_R38_HourlyHeat.ipynb](notebook/Team3_R38_HourlyHeat.ipynb), gắn bộ dữ liệu [NeurIPS 2026 Smart Buildings](https://www.kaggle.com/competitions/neurips-2026-smart-buildings), chọn **CPU** và tắt **Internet**.

[Kiến trúc mã](team/README.md) · [Số liệu thực nghiệm](evidence/README.md) · [Biên nhận Kaggle](evidence/R38_KAGGLE.md) · [Phân công & hỗ trợ AI](CONTRIBUTIONS.md) · [Nguồn & giấy phép](SOURCES.md) · [LICENSE](LICENSE) · [NOTICE](NOTICE)
