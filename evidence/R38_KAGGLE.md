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
- **Bản refactor hiện tại ([notebook/Team3_R38_HourlyHeat.ipynb](../notebook/Team3_R38_HourlyHeat.ipynb), 5 ô mã):** bỏ các nhánh không thực thi (`R02`, CEM tắt của `R22`, `_delay` của `R24`, tham số `reserve = 0` trong `_stage`), CPU only, Internet tắt, lớp `HourlyHeatPolicy`.
  - SHA-256 tệp: `5472f8d9f10ff0e075bccc9f7152f038e6076e9cb2c618182445e871cef8dcf1`
  - SHA-256 các ô mã theo thứ tự: `17ed33e200a79a182c5736f48e05fa96fdf90069221aff76fed5c38018211a5c`
  - **Phạm vi đối chiếu hiện tại:** đã kiểm chứng khớp từng byte chuỗi lệnh với bản `382435368` trên mô phỏng Fairbanks 8.640 bước (`same_actions: true`, `delta_loss: 0.0`) và các lượt đối chứng cục bộ (Fairbanks/Atlanta 288 bước, kiểm thử giả lập). Bản refactor chưa chạy trực tiếp lại trên tập ẩn Kaggle.

\* Ảnh lưu trữ bảng Kaggle Submissions cho R30/M50 không hiển thị `scriptVersionId`.
