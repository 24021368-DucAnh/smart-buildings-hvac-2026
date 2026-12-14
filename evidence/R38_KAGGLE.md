# Biên nhận Kaggle Public · R38

Ngày 14/12/2026, nhóm chọn **R38 Hourly Heat Ridge** làm phương án trình bày cho INT3405E. Điểm Public được ghi nhận từ bảng Kaggle Submissions sau khi chấm hoàn tất (trạng thái `Succeeded`).

| Phiên bản | `scriptVersionId` | Kaggle Public |
|---|---|---:|
| [R38](https://www.kaggle.com/code/dxngcm/team3-r38-hourly-heat-ridge?scriptVersionId=382435368) | `382435368` | **0,00948** |
| [R26C/M46](https://www.kaggle.com/code/dxngcm/team3-r26c-recovery-mpc-m46?scriptVersionId=381657489) | `381657489` | 0,00949 |
| R33B | `382397286` | 0,00949 |
| R30/M50 | Chưa ghi mã phiên bản\* | 0,00951 |
| [R41](https://www.kaggle.com/code/dxngcm/team3-r41-online-thermal-mpc?scriptVersionId=382450228) | `382450228` | 0,00951 |

Điểm Public của R38 thấp hơn M46 một đơn vị ở chữ số thập phân thứ năm. Bảng này chưa có lượt chấm riêng của `HOLD`, nên chưa tách riêng đóng góp của Ridge trên tập ẩn.

## Đối chiếu giữa bản đã chấm và bản refactor

- **Bản đã chấm `0,00948` (`scriptVersionId=382435368`, 12 ô mã):** SHA-256 tệp `e2bee26a45baa67bedd4b948c43d2d2e02f217ae5f5f5bd198f82d11d2a269f0` (lưu tại commit `ada2f21` / `ff978e8`).
- **Bản nộp học phần hiện tại ([notebook/Team3_R38_HourlyHeat.ipynb](../notebook/Team3_R38_HourlyHeat.ipynb), 5 ô mã — Bản 400):** bỏ các nhánh không thực thi (`R02`, CEM tắt của `R22`, `_delay` của `R24`, tham số `reserve = 0` trong `_stage`) cùng các bộ đếm `experiment_diagnostics()` chỉ dùng cho kiểm thử cục bộ; bổ sung tiêu đề Markdown tiếng Việt và ghi rõ nguồn kế thừa, CPU only, Internet tắt, lớp `HourlyHeatPolicy`.
  - SHA-256 tệp: `9c9ac80c90b73b0ecbcfbfcbad4b51d561e679c87e4d8dbb61de159fefc80128`
  - SHA-256 các ô mã theo thứ tự: `5485c72248f157d9f4e80475833424f59f02186b578bbb8f7b7223b92d2d3e36`
  - **Phạm vi đối chiếu hiện tại:** đã kiểm chứng giữ nguyên 100% mã nguồn nền `nmindui_original.py` (`43c20dde...`) và trùng khớp chuỗi lệnh với `team/hvac/HourlyHeatPolicy` qua bộ kiểm thử `tests/test_notebook.py` (cùng đối chiếu 43.200 bước trên năm kịch bản DEV-SMALL được báo cáo tại Phụ lục A của báo cáo học phần). Bản nộp 5 ô chưa chạy trực tiếp lại trên tập ẩn Kaggle.

\* Ảnh lưu trữ bảng Kaggle Submissions cho R30/M50 không hiển thị `scriptVersionId`.
