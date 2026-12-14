# Kiến trúc mã nguồn `team/hvac/`

[Notebook nộp học phần](../notebook/Team3_R38_HourlyHeat.ipynb) · [Số liệu thực nghiệm](../evidence/README.md)

## 1. Cây kế thừa đơn

Toàn bộ bộ điều khiển được tổ chức thành một cây kế thừa đơn sạch (không đa kế thừa, không còn mã thử nghiệm chết):

~~~mermaid
flowchart TD
    B["HeatBalanceDispatchPolicy<br/>(nmindui_original.py — nền Apache-2.0)"]
    D["AdaptiveDispatchPolicy<br/>(dispatch.py — R04 + R20 + R26C + R27)"]
    R38["HourlyHeatPolicy ★ Bản nộp<br/>(heat_forecast.py — R38 Online Ridge)"]
    M50["HeatedReleasePolicy<br/>(heated_release.py — M50 lọc rời phòng)"]
    R41["ThermalMPCPolicy<br/>(thermal_mpc.py — R41 Huber-RLS + Hedge + Pinball)"]
    R42["TrustDecisionPolicy<br/>(trust_decision.py — R42 chọn lệnh theo độ tin cậy)"]

    B --> D
    D --> R38
    D --> M50
    M50 --> R41
    R41 --> R42
~~~

## 2. Luồng quyết định của bản nộp R38

Mỗi bước 5 phút trong [heat_forecast.py](hvac/heat_forecast.py):

1. **Tầng 1 — Learning (`HeatForecaster`):** tính tỷ lệ vùng có công suất sưởi mô hình $Q_{i,t} > 1\,\mathrm{W}$ từ lệnh vừa thực hiện:
   $$h_t = \frac{1}{Z}\sum_{i=1}^{Z}\mathbf{1}[Q_{i,t} > 1\,\mathrm{W}], \qquad y_t = \frac{1}{12}\sum_{j=1}^{12} h_{t+j}.$$
   Sau đủ 12 bước (nhãn $y_t$ hoàn tất), chấm dự báo cũ trước khi cập nhật 6 hệ số Ridge đệ quy ($P=I, \theta=0$):
   $$u = Px,\quad K = \frac{u}{1 + x^\top u},\quad \theta \leftarrow \theta + K(y - x^\top \theta),\quad P \leftarrow P - Ku^\top.$$
   Sáu đặc trưng đầu vào gồm hệ số chặn, $h_t$, độ biến thiên $h_t - h_{t-1}$, công suất sưởi trung bình mỗi vùng chia 5 kW, tỷ lệ vùng dưới ngưỡng lạnh và mật độ người trên mỗi vùng (hai tỷ số được chặn trên ở 1).
2. **Tầng 2 — Uncertainty (`dispatch.py`):** dùng nhiễu đổi mới 1 bước (`innovation noise`) của bộ quan sát nền để điều chỉnh biên tiện nghi thích ứng (`earned_margin`) và sinh kịch bản tải bất lợi `load - stress` cho bài toán phục hồi buổi sáng.
3. **Tầng 3 — Decision (`dispatch.py` + `heat_forecast.py`):**
   - Buổi sáng trước giờ mở cửa: Scenario MPC so sánh các độ trễ khởi động trên 2 kịch bản tải trong `opening + 36` bước.
   - Trong ca: `trim_pressure` hạ áp tĩnh AHU tới mức van lớn nhất chạm 1,0 để giảm điện quạt mà giữ nguyên lưu lượng từng vùng.
   - Cuối ca (19:00): chỉ ngừng phục vụ ở bước 18:55 khi **hai dự báo liên tiếp** phát lúc 17:50 và 17:55 đều vượt `0,5` (`heat_forecast.py` bật `closing_enabled` theo từng bước, còn `_apply_closing_step` trong `dispatch.py` chỉ ghi `previous_minute` ở 18:50 và yêu cầu nhịp đúng 5 phút tới 18:55; đã khóa bằng kiểm thử ở [test_heat_forecast.py](../tests/test_heat_forecast.py)).

## 3. Ánh xạ 5 ô mã của notebook nộp

[notebook/Team3_R38_HourlyHeat.ipynb](../notebook/Team3_R38_HourlyHeat.ipynb) được đóng gói tự động bằng `python -m team_tools.package_notebook`:

| Ô mã | ID | Mã nguồn | Nhiệm vụ |
|---:|---|---|---|
| 1 | `bootstrap` | — | Giới hạn 1 luồng BLAS/Numba và tìm thư mục dữ liệu Kaggle |
| 2 | `upstream` | [nmindui_original.py](hvac/nmindui_original.py) | Bộ quan sát nhiệt độ, nhận dạng tải và khung mã hóa lệnh |
| 3 | `dispatch` | [dispatch.py](hvac/dispatch.py) | Hạ áp bảo toàn lưu lượng, earned margin, Scenario MPC buổi sáng, cổng đóng ca |
| 4 | `heat-forecast` | [heat_forecast.py](hvac/heat_forecast.py) | Online Recursive Ridge và điều kiện bật cổng đóng ca |
| 5 | `official-server` | — | Lớp `SubmissionPolicy(HourlyHeatPolicy, Policy)` gọi inference server Kaggle |

## 4. Giới hạn kỹ thuật đã biết

- **R38:** khi thiếu cảm biến nhiệt độ, `heat_forecast.py` xóa hàng đợi dự báo còn `earned_margin` vẫn dùng nhiệt độ dự phòng `self.seen` từ lớp nền; chỉ số `tick = round(hour * 12)` giả định ca vận hành ban ngày không vắt qua 00:00.
- **R41 và R42:** `_update_learner` và `ForecastTrust.observe` giả định nhịp cố định 5 phút của bộ mô phỏng (`ml_transitions == trust_labels == 8.638`); nếu triển khai trên cảm biến thực cần thêm kiểm tra khoảng nhảy thời gian.
- **R42:** `_accept` kiểm tra rủi ro theo mục tiêu ramp 1 bước tại `t = 0` thay vì tiện nghi tại giờ mở cửa như rollout nhiều bước của R41 — đây là nguyên nhân trực tiếp khiến R42 từ chối cả 8 đề xuất hoãn làm mát tại Atlanta. Ngoài ra `closing_steps` đếm số mốc đóng theo lịch, còn số AHU thực sự tắt nằm ở `coast_closed_ahus`.
