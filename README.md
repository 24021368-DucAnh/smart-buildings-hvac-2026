# Điều khiển HVAC thích ứng · Nhóm 3 · INT3405E

**Notebook học phần** · [R26C/M46 Recovery MPC](research_notebooks/Team3_R26_M46_20261212.ipynb) · [Lượt Kaggle 381657489](https://www.kaggle.com/code/dxngcm/team3-r26c-recovery-mpc-m46?scriptVersionId=381657489)

M46 và M36 cùng đạt mức Public 0,00949 theo ghi nhận của nhóm. Nhóm chọn M46 vì bộ điều khiển này bổ sung lập lịch phục hồi buổi sáng, đồng thời giữ mức điểm trên. [M50](research_notebooks/Team3_R30_M50_20261212.ipynb) là mốc tích hợp để đánh giá các thay đổi sau đó. Lựa chọn chấm cuối của cuộc thi được quản lý riêng trên Kaggle.

## Từ dự báo đến quyết định

[Hai notebook nghiên cứu](research_notebooks/) dùng chung mô hình cân bằng nhiệt của M50. R41 bổ sung hai tầng đầu. R42 bổ sung tầng thứ ba.

| Tầng | Dữ liệu và đầu ra | Mã nguồn |
|---|---|---|
| Học trực tuyến (Learning) | Cảm biến trả về số đo mới. Huber-RLS học phần dư của dự báo nhiệt độ từng vùng. Hedge kết hợp hai dự báo theo sai số quá khứ. | [R41](team/research/nmindui_20261209/conformal_thermal_mpc.py) |
| Ước lượng bất định (Uncertainty Estimation) | Phân vị sai số hai phía cập nhật theo mất mát pinball, tạo biên nóng và lạnh riêng. | [R41](team/research/nmindui_20261209/conformal_thermal_mpc.py) |
| Chọn lệnh (Decision Making) | So chi phí của hai lệnh bằng trọng số tin cậy. Từ chối thay đổi nếu độ lệch nhiệt xấu nhất tăng quá dung sai ở bất kỳ vùng nào. | [R42](team/research/nmindui_20261209/trust_decision.py) |

R42 trượt giới hạn mất mát so với M50 tại Denver. Nhóm dừng sau một vòng DEV-SMALL và giữ nguyên M46. [Kết quả theo khí hậu](evidence/README.md) · [Tiêu chí trước khi chạy](evidence/R42_PROTOCOL.md)

## Kiểm tra từ thư mục gốc

```bash
uv sync --frozen --python 3.12 --extra dev
uv run --frozen --extra dev python -m pytest -q
uv run --frozen --extra dev python -m team_tools.m50
uv run --frozen --extra dev python -m team_tools.notebooks
```

Kiểm thử đối chiếu SHA-256 của bốn notebook, từng tệp nguồn và thứ tự ô mã. Hai công cụ đóng gói dựng lại M50, R41 và R42. Để chạy trên Kaggle, nhập đúng notebook vào [cuộc thi](https://www.kaggle.com/competitions/neurips-2026-smart-buildings), chọn CPU, tắt Internet và gắn dữ liệu cuộc thi.

[Kiến trúc và ánh xạ mã](team/README.md) · [Lịch sử](team/DEVELOPMENT_LOG.md) · [Phân công và hỗ trợ AI](CONTRIBUTIONS.md) · [Nguồn](SOURCES.md) · [LICENSE](LICENSE) · [NOTICE](NOTICE)
