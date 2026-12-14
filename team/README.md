# Kiến trúc mã nguồn `team/hvac/`

[Notebook nộp học phần](../notebook/Team3_R38_HourlyHeat.ipynb) · [Số liệu thực nghiệm](../evidence/README.md)

## 1. Cây kế thừa

~~~mermaid
flowchart TD
    B["HeatBalanceDispatchPolicy<br/>(nmindui_original.py — mã nền Apache-2.0)"]
    D["AdaptiveDispatchPolicy<br/>(dispatch.py — R04 + R20 + R26C + R27)"]
    R38["HourlyHeatPolicy<br/>(heat_forecast.py — R38 Online Ridge)"]
    M50["HeatedReleasePolicy<br/>(heated_release.py — M50 lọc rời phòng)"]
    R41["ThermalMPCPolicy<br/>(thermal_mpc.py — R41 Huber-RLS + Hedge + Pinball)"]
    R42["TrustDecisionPolicy<br/>(trust_decision.py — R42 chọn lệnh theo độ tin cậy)"]

    B --> D
    D --> R38
    D --> M50
    M50 --> R41
    R41 --> R42
~~~

## 2. Cơ chế dự báo và đóng ca của R38

### Trực giác theo mốc thời gian

Khi tòa nhà đang phải sưởi ở phần lớn số vùng vào giờ cuối ca, ngừng cấp khí sớm 5 phút (lúc `18:55` thay vì `19:00`) cắt ngay điện quạt và gas sưởi ở bước cuối trong khi quán tính nhiệt của phòng giúp nhiệt độ không kịp tụt sâu trước giờ nghỉ. Dự báo trong R38 vì vậy là **tín hiệu về cơ hội tiết kiệm năng lượng**, không phải xác suất an toàn tiện nghi.

Ví dụ với ca kết thúc lúc `19:00`:
- Lúc **17:50** và **17:55**, bộ điều khiển phát hai dự báo về tỷ lệ vùng sưởi trung bình trong 1 giờ tiếp theo (`17:55–18:50` và `18:00–18:55`).
- Một giờ sau, tại **18:50** và **18:55**, nhãn thực tế đủ 12 bước nên hai dự báo cũ này mới được đem ra chấm sai số rồi dùng để xét đóng ca.
- Mốc đối chứng **HOLD** dùng đúng cùng mốc thời gian: lấy tỷ lệ vùng sưởi quan sát tại **17:50** và **17:55** (không phải tỷ lệ tức thời lúc `18:55`) rồi so với cùng ngưỡng `0,5`.
- Cổng đóng ca chỉ tắt AHU lúc `18:55` khi **cả hai giá trị ở `18:50` và `18:55` đều vượt `0,5`**, đồng thời `_apply_closing_step` trong [dispatch.py](hvac/dispatch.py) xác nhận nhịp đúng 5 phút và cờ sắp hết giờ làm việc (`comfort_mode_soon == 0`).

### Công thức học trực tuyến (`HeatForecaster`)

Tại bước $t$, gọi $h_t$ là tỷ lệ vùng có công suất dàn sưởi mô hình $Q_{i,t} > 1\,\mathrm{W}$ từ lệnh vừa thực hiện, và $y_t$ là trung bình của 12 bước kế tiếp:

$$
h_t = \frac{1}{Z}\sum_{i=1}^{Z}\mathbf{1}[Q_{i,t} > 1\,\mathrm{W}], \qquad y_t = \frac{1}{12}\sum_{j=1}^{12} h_{t+j}.
$$

Sáu đặc trưng đầu vào gồm hệ số chặn, $h_t$, mức thay đổi $h_t - h_{t-1}$, công suất sưởi trung bình mỗi vùng chia 5 kW, tỷ lệ vùng dưới ngưỡng lạnh và số người toàn nhà chia số vùng (hai tỷ số được chặn trên ở 1). Khi nhãn $y_t$ về đủ 12 bước, mô hình chấm dự báo đã phát trước rồi cập nhật Ridge đệ quy ($P=I$, $\theta=0$):

$$
u = Px,\quad K = \frac{u}{1 + x^\top u},\quad \theta \leftarrow \theta + K(y - x^\top \theta),\quad P \leftarrow P - Ku^\top.
$$

Điều kiện cần đủ 60 nhãn khởi động và hai dự báo liên tiếp vượt 0,5 được khóa bằng kiểm thử ở [test_heat_forecast.py](../tests/test_heat_forecast.py).

## 3. Ánh xạ 5 ô mã của notebook nộp

[notebook/Team3_R38_HourlyHeat.ipynb](../notebook/Team3_R38_HourlyHeat.ipynb) (bản nộp chốt 5 ô mã, rút gọn các bộ đếm `experiment_diagnostics()` so với `team/hvac/` và giữ nguyên logic điều khiển) được kiểm tra tính toàn vẹn bằng `python -m team_tools.package_notebook`:

| Ô mã | ID | Mã nguồn | Nhiệm vụ |
|---:|---|---|---|
| 1 | `bootstrap` | — | Giới hạn 1 luồng BLAS/Numba và tìm thư mục dữ liệu Kaggle |
| 2 | `upstream` | [nmindui_original.py](hvac/nmindui_original.py) | Bộ quan sát nhiệt độ, nhận dạng tải và khung mã hóa lệnh |
| 3 | `dispatch` | [dispatch.py](hvac/dispatch.py) | Hạ áp bảo toàn lưu lượng, earned margin, Scenario MPC buổi sáng, cổng đóng ca |
| 4 | `heat-forecast` | [heat_forecast.py](hvac/heat_forecast.py) | Online Recursive Ridge và điều kiện bật cổng đóng ca |
| 5 | `official-server` | — | Lớp `SubmissionPolicy(HourlyHeatPolicy, Policy)` gọi inference server Kaggle |

## 4. Nhánh nghiên cứu mở rộng (R41 và R42)

- **[heated_release.py](hvac/heated_release.py) (`HeatedReleasePolicy`, M50):** chặn việc nới mục tiêu cho vùng mới đánh dấu trống khi điểm đổi mới còn mơ hồ và dàn sưởi vừa hoạt động liên tục 4 bước.
- **[thermal_mpc.py](hvac/thermal_mpc.py) (`ThermalMPCPolicy`, R41):** học phần dư nhiệt độ 1 bước theo vùng bằng Online Huber-RLS + Contextual Hedge, cập nhật phân vị một phía bằng mất mát pinball (phân vị thực nghiệm, không cam kết độ phủ conformal hữu hạn mẫu), thử nghiệm pre-cooling MPC và dừng từng AHU cuối ca theo giá trị nhiệt động.
- **[trust_decision.py](hvac/trust_decision.py) (`TrustDecisionPolicy`, R42):** so sánh trực tiếp lệnh M50 và R41 trên cùng trạng thái với trọng số sai số trễ làm trơn hàm mũ (`ForecastTrust`) và phủ quyết xấu nhất theo vùng.

## 5. Giới hạn kỹ thuật đã biết

- **R38:** khi thiếu cảm biến nhiệt độ, `heat_forecast.py` xóa hàng đợi dự báo còn `earned_margin` vẫn dùng nhiệt độ dự phòng `self.seen` từ lớp nền; chỉ số `tick = round(hour * 12)` giả định ca làm việc ban ngày không vắt qua 00:00.
- **R41 và R42:** `_update_learner` và `ForecastTrust.observe` giả định nhịp cố định 5 phút của bộ mô phỏng (`ml_transitions == trust_labels == 8.638`); nếu triển khai trên cảm biến thực cần thêm kiểm tra khoảng nhảy thời gian.
- **R42:** `_accept` đánh giá rủi ro trên mục tiêu ramp 1 bước tại `t = 0` thay vì tiện nghi tại giờ mở cửa như rollout nhiều bước của R41 — đây là nguyên nhân khiến R42 từ chối cả 8 đề xuất hoãn làm mát ở Atlanta. Ngoài ra `closing_steps` đếm số mốc đóng theo lịch, còn số AHU thực sự tắt nằm ở `coast_closed_ahus`.
