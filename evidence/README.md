# Kết quả thực nghiệm

Mất mát $L$ là âm tổng phần thưởng chia cho 8.640 bước mô phỏng (30 ngày × 288 bước/ngày), gồm ba thành phần có trọng số $L = C + E + B$ (tiện nghi, năng lượng, carbon; càng thấp càng tốt). Mỗi ca có trọng số bằng nhau; $\Delta > 0$ nghĩa là ứng viên kém hơn mốc so sánh. Ngưỡng từng ca dùng chung cho các đợt: $\Delta L \le 10^{-7}$, $\Delta C \le 10^{-6}$ và không có bước dự phòng (`guarded == 0`).

---

## 1. R38 · Phương án trình bày (Online Recursive Ridge)

[Số liệu 21 lượt](R38_COMPARISON.json) · [Chi tiết ca Denver](R38_DENVER.json) · [Biên nhận Kaggle Public](R38_KAGGLE.md)

**Thiết kế thực nghiệm và phạm vi dữ liệu:** giả thuyết R38 được xây dựng sau khi xem thống kê độ mở sưởi buổi tối của 7 ca M46 và kết quả các thử nghiệm R28C/R33B — đây là nghiên cứu thăm dò, không phải kiểm định mù. Năm kịch bản DEV-SMALL đã được dùng trong quá trình phát triển và không chạm vào tập holdout. Bảy lượt mốc M46 được dùng lại từ đợt R34 sau khi xác minh khớp mã nguồn, cấu hình, chuỗi thời gian, thời tiết và số người (`revision` của M46 trong JSON là `null`); không cộng gộp số liệu giữa các đợt đo khác nhau.

Đối chứng ghép cặp giữa **M46** (phục hồi buổi sáng, không đóng ca), **R38** (Ridge trực tuyến) và **HOLD** (thay dự báo Ridge bằng tỷ lệ sưởi quan sát tại thời điểm phát dự báo — 17:50 và 17:55 — với cùng ngưỡng 0,5):

| DEV-SMALL (8.640 bước/ca) | M46 | R38 | HOLD | Số lần đóng sớm R38 / HOLD |
|---|---:|---:|---:|---:|
| Fairbanks | `0,04211282` | `0,04196196` | `0,04196196` | 19 / 19 |
| Denver | `0,00358180` | `0,00358180` | `0,00358031` | 0 / 1 |
| Phoenix | `0,00117912` | `0,00117912` | `0,00117912` | 0 / 0 |
| Atlanta | `0,00400691` | `0,00400691` | `0,00400691` | 0 / 0 |
| Singapore | `0,00534832` | `0,00534832` | `0,00534832` | 0 / 0 |
| **Trung bình** | **`0,01124580`** | **`0,01121562`** | **`0,01121533`** | |

- **Vòng kín:** R38 giảm **0,2683%** so với M46 và đạt ngưỡng ở cả 5 ca; HOLD giảm **0,2709%**. Tại Denver, hai phương án có **một quyết định đóng ca khác nhau** (tối 01/12/2023: Ridge dự báo 0,4769 và 0,4770 nên giữ 9 AHU chạy, HOLD cho 0,5059 nên tắt cả 9), kéo theo **hai bước có số AHU hoạt động khác nhau** trong log gồm bước `7643` (`2023-12-01T19:00:00`) và bước `8343` (`2023-12-04T05:20:00`, xem [R38_DENVER.json](R38_DENVER.json)).
- **Chất lượng dự báo (trên 14.765 mẫu của quỹ đạo R38):** Ridge đạt MAE `0,013889` và RMSE `0,035535`; HOLD đạt MAE `0,007625` và RMSE `0,028015`. Trên 105 dự báo tại thời điểm đóng ca (`18:55`), Ridge sai phía ngưỡng `0,5` đúng 1 lần, HOLD không sai lần nào.
- **Hai ca bổ sung (`building_train_8`: Fairbanks & Denver, 6.226 bước có người):** M46 đạt `0,01172753`; R38 và HOLD cùng đạt `0,01169688` (giảm **0,2614%**). Hai ca này báo riêng.

---

## 2. R41 · Học phần dư nhiệt và phân vị trực tuyến

[Kết quả ghép cặp](R41_RESULTS.json) · [Tách thành phần làm mát](R41_COOLING.json) · [Phân tích Phoenix](R41_PHOENIX.json) · [Kaggle `382450228`](https://www.kaggle.com/code/dxngcm/team3-r41-online-thermal-mpc?scriptVersionId=382450228)

- **Dự báo nhiệt độ 1 bước (chấm trước khi học, bỏ 96 bước đầu, 2.502.806 mẫu vùng–bước):** tổ hợp Huber-RLS + Contextual Hedge giảm MAE **20,54%** (`0,007201 K` → `0,005722 K`) và giảm RMSE **2,74%** (`0,026855 K` → `0,026120 K`) so với mô hình vật lý. Hai phân vị một phía cập nhật bằng pinball loss đạt độ phủ thực nghiệm 97,08% (không có cam kết độ phủ conformal hữu hạn mẫu).
- **Điều khiển vòng kín (DEV-SMALL):** `M46 = 0,01124580`, `PHYS = 0,01122715`, `R41 = 0,01121208` (−0,1343% so PHYS; Singapore đóng góp 85,85% mức giảm), `M50 = 0,01121112`.

---

## 3. R42 · Bộ chọn lệnh theo độ tin cậy (kết quả âm)

[Biên bản 20 lượt](R42_RESULTS.json)

Chạy mới toàn bộ 4 nhánh (`R04`, `M50`, `R41`, `R42`) trên 5 ca DEV-SMALL (172.800 bước, 15.264 bước có người mỗi nhánh, 0 fallback, mỗi ca R42 có 8.638 nhãn trễ hợp lệ):

| Khí hậu | R04 | M50 | R41 | R42 | $\Delta L$ so M50 ($\times 10^6$) | $\Delta C$ so M50 ($\times 10^6$) |
|---|---:|---:|---:|---:|---:|---:|
| Fairbanks | `0,0423460517` | `0,0419624911` | `0,0419624911` | `0,0419624911` | `0` | `0` |
| Denver | `0,0036570168` | `0,0035708506` | `0,0035740990` | `0,0035738852` | `+3,0346` | `−0,0616` |
| Phoenix | `0,0011926619` | `0,0011812851` | `0,0011833125` | `0,0011832795` | `+1,9944` | `−0,8847` |
| Atlanta | `0,0040225501` | `0,0040008022` | `0,0040003193` | `0,0040008022` | `0` | `0` |
| Singapore | `0,0053671235` | `0,0053401582` | `0,0053401582` | `0,0053401582` | `0` | `0` |
| **Trung bình** | **`0,0113170808`** | **`0,0112111174`** | **`0,0112120760`** | **`0,0112121232`** | | |

- **Quyết định:** dừng R42 và không nộp Kaggle vì vượt ngưỡng DEV-SMALL. Mất mát trung bình giảm 0,9274% so với R04 nhưng **tăng +0,00897%** so với M50 và **+0,00042%** so với R41. Denver và Phoenix vượt giới hạn $\Delta L$ so M50; Phoenix vượt $\Delta C$ so R04 (`+1,671 × 10⁻⁶ > 10⁻⁶`).
- **Phân tích nguyên nhân:**
  - Tại Denver (72/84 lần) và Phoenix (111/112 lần), R42 giữ AHU chạy cuối ca giúp giảm phạt tiện nghi nhưng mức tăng chi phí điện/gas và carbon lớn hơn.
  - Tại Atlanta, R42 từ chối cả **8/8** đề xuất hoãn làm mát (trùng hoàn toàn M50, mất mức giảm `0,483 × 10⁻⁶` của R41) vì `_accept()` trong `trust_decision.py` kiểm tra phủ quyết theo mục tiêu ramp 1 bước tại `t = 0` thay vì tiện nghi tại giờ mở cửa như rollout nhiều bước của R41.
  - Tại Fairbanks và Singapore, R42 trùng mã băm hành động với M50 và R41.

---

## 4. Chạy lại một ca mô phỏng

~~~bash
uv run --frozen --extra dev python -m team_tools.replay --policy R38 --case building_train_1/fairbanks_1 --steps 8640
~~~

Hỗ trợ `--policy` trong `{R38, HOLD, M46, M50, PHYS, R41, R42}` và `--steps` là `288` hoặc `8640`. Kết quả tách riêng `closing_steps` (cổng R27/R38) và `coast_closed_ahus` (dừng từng AHU của R41/R42), đồng thời ghi `reference_available` (`true`/`false`) khi chạy đủ 8.640 bước. Các biên bản lịch sử R04–R30 vẫn được lưu trên nhánh `release/course-submission`.
