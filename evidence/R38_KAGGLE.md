# Biên nhận Kaggle Public · R38

Ngày 14/12/2026, nhóm chọn **R38 Hourly Heat Ridge** làm bản nộp INT3405E. Điểm Public được ghi nhận từ bảng Kaggle Submissions sau khi chấm hoàn tất (trạng thái `Succeeded`).

| Phiên bản | `scriptVersionId` | Kaggle Public |
|---|---|---:|
| [R38](https://www.kaggle.com/code/dxngcm/team3-r38-hourly-heat-ridge?scriptVersionId=382435368) | `382435368` | **0,00948** |
| [R26C/M46](https://www.kaggle.com/code/dxngcm/team3-r26c-recovery-mpc-m46?scriptVersionId=381657489) | `381657489` | 0,00949 |
| R33B | `382397286` | 0,00949 |
| R30/M50 | Chưa ghi mã phiên bản\* | 0,00951 |
| [R41](https://www.kaggle.com/code/dxngcm/team3-r41-online-thermal-mpc?scriptVersionId=382450228) | `382450228` | 0,00951 |

Điểm Public của R38 thấp hơn M46 một đơn vị ở chữ số thập phân thứ năm. Bảng này không có lượt chấm riêng của `HOLD`, nên chưa tách riêng đóng góp của Ridge trên tập ẩn.

## Nhận diện notebook nộp

- **Bản đã chấm `0,00948` (`382435368`):** SHA-256 tệp `e2bee26a45baa67bedd4b948c43d2d2e02f217ae5f5f5bd198f82d11d2a269f0` (lưu trong lịch sử Git tại commit `ada2f21`).
- **Bản refactor gọn để nộp học phần ([notebook/Team3_R38_HourlyHeat.ipynb](../notebook/Team3_R38_HourlyHeat.ipynb)):** cắt bỏ hoàn toàn mã thử nghiệm chết (`R02`, CEM tắt của `R22`, `_delay` bị ghi đè của `R24`) còn 5 ô mã độc lập, CPU only, Internet tắt, lớp `HourlyHeatPolicy`.
  - SHA-256 tệp: `3edfca9b4c901e43c0497bba611ee2340b522fd191eb3360ae96bc6da29d5415`
  - SHA-256 các ô mã theo thứ tự: `be45d32cda2ddebdd7ae9acfffb4d59b7203834628d93ce9345996e8c9b3bdfb`
  - Đã kiểm chứng trên mô phỏng cho chuỗi hành động khớp bit 100% (`same_actions: true`, `delta_loss: 0.0`) với bản `382435368`.

\* Ảnh lưu trữ bảng Kaggle Submissions cho R30/M50 không hiển thị `scriptVersionId`.
