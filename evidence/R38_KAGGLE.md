# Biên nhận Kaggle Public · R38

Ngày 14/12/2026, nhóm chọn **R38 Hourly Heat Ridge** làm phương án trình bày cho INT3405E2. Điểm Public được ghi nhận từ bảng Kaggle Submissions sau khi chấm hoàn tất (trạng thái `Succeeded`).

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
- **Bản nộp học phần hiện tại ([notebook/R38_HourlyHeat.ipynb](../notebook/R38_HourlyHeat.ipynb), 5 ô mã — Bản 400):** bỏ các nhánh không thực thi (`R02`, CEM tắt của `R22`, `_delay` của `R24`, tham số `reserve = 0` trong `_stage`) cùng các bộ đếm `experiment_diagnostics()` chỉ dùng cho kiểm thử cục bộ; bổ sung tiêu đề Markdown tiếng Việt và ghi rõ nguồn kế thừa, CPU only, Internet tắt, lớp `HourlyHeatPolicy`.
  - SHA-256 tệp: `a684850002ca287a42658c30ce55d07aa48c435358df605b960f13de7b174878`
  - SHA-256 các ô mã theo thứ tự: `21a6498e7de3e8b299900718f5d30278168ba4b018d7a29bd87909e7a07f7abf`
  - **So với bản 5 ô ở `11d3a7b`**, tên tệp, nội dung giới thiệu, chú thích và định danh chính sách đã được chuẩn hóa. Quy tắc phát lệnh và mã nền nmindui được giữ nguyên.
  - **Phạm vi kiểm chứng** · `tests/test_notebook.py` so sánh notebook với mã nguồn trên hai chuỗi quan sát giả lập, mỗi chuỗi 120 bước. Phép kiểm riêng giữa bản 12 ô và bản 5 ô cũng cho lệnh giống nhau ở 240 bước này. Chưa có đối chiếu hai notebook trên toàn bộ 43.200 bước DEV-SMALL. Bản 5 ô chưa được chấm riêng trên tập ẩn.

\* Ảnh lưu trữ bảng Kaggle Submissions cho R30/M50 không hiển thị `scriptVersionId`.
