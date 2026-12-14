# Điều khiển HVAC thích ứng theo kiến trúc 3 tầng · Nhóm 3 · INT3405E

**Bản nộp học phần:** [notebook/Team3_R38_HourlyHeat.ipynb](notebook/Team3_R38_HourlyHeat.ipynb) (`Team3HeatForecastPolicy`, SHA-256 `e2bee26a45baa67bedd4b948c43d2d2e02f217ae5f5f5bd198f82d11d2a269f0`). Bản nộp đạt **0,00948** trên [Kaggle Public](https://www.kaggle.com/code/dxngcm/team3-r38-hourly-heat-ridge?scriptVersionId=382435368) (thấp nhất trong các lượt đã ghi nhận) và giảm mất mát trung bình **0,2683%** so với M46 trên 5 ca DEV-SMALL, đạt ngưỡng từng ca.

**Giới hạn phạm vi:** Trên DEV-SMALL, toàn bộ mức giảm của R38 so với M46 đến từ Fairbanks; mốc `HOLD` (giữ nguyên tỷ lệ sưởi hiện tại) đạt `0,01121533` so với `0,01121562` của R38. Do đó mức giảm 0,2683% đo hiệu quả chung của phương án đóng ca, không tách riêng đóng góp của Ridge trên tập cục bộ.

## Kiến trúc 3 tầng

Hệ thống tách rõ ba tầng xử lý trực tuyến theo từng bước 5 phút, đặt lại toàn bộ trạng thái khi sang episode mới. Bảng dưới phân biệt phần chạy trong bản nộp **R38** và nhánh nghiên cứu mở rộng **R41 / R42** (lưu riêng trong `research_notebooks/`).

| Tầng | Bản nộp học phần (`R38`) | Nhánh nghiên cứu mở rộng (`R41` / `R42`) |
|---|---|---|
| **1. Learning** (Học trực tuyến) | Bộ quan sát nhiệt độ vùng và nhận dạng tải nhiệt kế thừa ([nmindui_original.py](team/research/nmindui_20261209/nmindui_original.py), `R04`) + **Online Recursive Ridge** ([heat_forecast.py](team/research/nmindui_20261209/heat_forecast.py)) dự báo tỷ lệ vùng sưởi trung bình 1 giờ tới (6 đặc trưng, nhãn trễ 12 bước, chấm trước khi học). | **Online Huber-RLS + Contextual Hedge** ([conformal_thermal_mpc.py](team/research/nmindui_20261209/conformal_thermal_mpc.py)) học phần dư nhiệt độ 1 bước theo từng vùng và tổ hợp theo ngữ cảnh với mô hình cân bằng nhiệt (giảm MAE 20,54%, RMSE 2,74% trên 2.502.806 mẫu vùng–bước). |
| **2. Uncertainty Estimation** (Ước lượng bất định) | Ước lượng nhiễu đổi mới một bước (`innovation noise`) để co giãn biên tiện nghi thích ứng ([earned_margin.py](team/research/nmindui_20261209/earned_margin.py), `R20`) và xây dựng 2 kịch bản tải danh định / bất lợi (`load` vs `load - stress`, `R26C`). | Phân vị sai số có hướng cập nhật trực tuyến theo **Pinball Loss** (`q_plus`, `q_minus` — phân vị thực nghiệm, không cam kết độ phủ conformal hữu hạn mẫu) và trọng số độ tin cậy theo sai số trễ làm trơn hàm mũ (`ForecastTrust`, [trust_decision.py](team/research/nmindui_20261209/trust_decision.py)). |
| **3. Decision Making** (Ra quyết định điều khiển) | **Scenario MPC** phục hồi và khởi động buổi sáng ([recovery_mpc.py](team/research/nmindui_20261209/recovery_mpc.py), `R26C`), cổng đóng ca cuối buổi khi hai dự báo Ridge liên tiếp `> 0,5` (`R38` + [closing_step.py](team/research/nmindui_20261209/closing_step.py)), và hạ áp bảo toàn lưu lượng ([pressure_trim.py](team/research/nmindui_20261209/pressure_trim.py), `R04`). | Pre-cooling MPC trước giờ mở cửa và quyết định dừng từng AHU cuối ca theo giá trị nhiệt động (`R41`); bộ chọn lệnh trọng số độ tin cậy có phủ quyết xấu nhất theo vùng (`R42` — đã kiểm chứng đối chứng và chủ động dừng do trượt cổng DEV-SMALL). |

## Tổng hợp kết quả đã kiểm chứng

Các số liệu Kaggle Public và DEV-SMALL được tách riêng (càng thấp càng tốt; chi tiết từng ca ở [evidence/README.md](evidence/README.md) và [evidence/R38_KAGGLE.md](evidence/R38_KAGGLE.md)).

| Phiên bản | Notebook | Kaggle Public | DEV-SMALL mean loss (5 ca × 8.640 bước) | Trạng thái |
|---|---|---:|---:|---|
| **R38** | [notebook/Team3_R38_HourlyHeat.ipynb](notebook/Team3_R38_HourlyHeat.ipynb) | **0,00948** (`382435368`) | `0,01121562` (−0,2683% so M46) | **Bản nộp học phần** |
| M46 (`R26C`) | [Team3_R26_M46_20261212.ipynb](research_notebooks/Team3_R26_M46_20261212.ipynb) | 0,00949 (`381657489`) | `0,01124580` (mốc đối chiếu R38) | Lưu đối chiếu |
| M50 (`R30`) | [Team3_R30_M50_20261212.ipynb](research_notebooks/Team3_R30_M50_20261212.ipynb) | 0,00951 | `0,01121112` (đợt R41/R42) | Lưu đối chiếu |
| R41 | [Team3_R41_ThermalMPC.ipynb](research_notebooks/Team3_R41_ThermalMPC.ipynb) | 0,00951 (`382450228`) | `0,01121208` (−0,1343% so PHYS) | Nghiên cứu mở rộng |
| R42 | [Team3_R42_TrustDecision.ipynb](research_notebooks/Team3_R42_TrustDecision.ipynb) | Không gửi chấm | `0,01121212` (+0,00897% so M50) | **Dừng tại cổng DEV-SMALL** |

## Cấu trúc kho mã nguồn

- `notebook/`: tệp nộp duy nhất cho học phần (`Team3_R38_HourlyHeat.ipynb`).
- `research_notebooks/`: 4 notebook đối chiếu (`M46`, `M50`, `R41`, `R42`), khớp SHA-256 với mã nguồn.
- `team/`: mã bộ điều khiển theo chuỗi kế thừa ([team/README.md](team/README.md)) và lịch sử phát triển ([team/DEVELOPMENT_LOG.md](team/DEVELOPMENT_LOG.md)).
- `evidence/`: giao thức và tệp JSON kết quả đã kiểm chứng cho từng đợt đối chứng ([evidence/README.md](evidence/README.md)).
- `team_tools/` và `tests/`: công cụ đóng gói/đối chiếu mã băm notebook, kiểm tra đối chứng và bộ kiểm thử tự động (`pytest`).
- `smart_buildings/`, `LICENSE`, `NOTICE`: mã nguồn gốc và giấy phép của starter kit (giữ nguyên).

## Kiểm tra và tái lập

Dùng Python 3.12 và [uv](https://docs.astral.sh/uv/) từ thư mục gốc (hoặc `.venv/bin/python` nếu môi trường đã cài sẵn):

~~~bash
uv sync --frozen --python 3.12 --extra dev
uv run --frozen --extra dev python -m team_tools.notebooks
uv run --frozen --extra dev python -m pytest -q
~~~

- Xuất riêng bản sao R38 đã xác minh mã băm: thêm `--output artifacts/r38-copy` (thư mục đích phải chưa tồn tại).
- Chạy thử 288 bước tại Fairbanks: `uv run --frozen --extra dev python -m team_tools.run_r38` (xem [hướng dẫn chạy đủ 8.640 bước](evidence/README.md#chay-lai)).
- Trên [Kaggle](https://www.kaggle.com/competitions/neurips-2026-smart-buildings): nhập tệp duy nhất trong `notebook/`, gắn dữ liệu cuộc thi, chọn CPU và tắt Internet.

[Đọc mã theo 12 ô notebook](team/README.md) · [Kết quả thực nghiệm](evidence/README.md) · [Biên nhận Kaggle R38](evidence/R38_KAGGLE.md) · [Phân công và hỗ trợ AI](CONTRIBUTIONS.md) · [Nguồn và giấy phép](SOURCES.md) · [LICENSE](LICENSE) · [NOTICE](NOTICE)
