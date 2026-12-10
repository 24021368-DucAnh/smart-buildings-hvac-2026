# R04 — Giảm áp suất AHU và giữ lưu lượng từng zone

## Vì sao có thể giảm áp?

R01 chọn chế độ chạy, nhiệt độ gió cấp, tỷ lệ hồi gió, áp suất, độ mở damper
và tải reheat. R04 lấy phương án R01 đã chọn cho từng AHU. Khi có thể hạ
áp suất, R04 mở thêm damper của **mọi VAV thuộc AHU đó**, kể cả VAV
của zone hiện chỉ cần thông gió. [Mã R04](pressure_trim.py) · [Điều khiển R01](nmindui_original.py)

Gọi `P` là áp suất (Pa), `dᵢ` là độ mở trong [0, 1] và `Fmaxᵢ` là lưu lượng
định mức của VAV thứ `i`. Mô hình VAV cho lưu lượng trước giới hạn
`Fᵢ = dᵢ × Fmaxᵢ × √(P/Pdesignᵢ)`. Để giữ `Fᵢ` ở áp suất mới `P′`, chọn
`dᵢ′ = dᵢ × √(P/P′)`. Thay vào công thức, hai căn áp suất rút gọn và
`Fᵢ′ = Fᵢ` cho từng VAV. Vì `dᵢ′ ≤ 1`, áp suất phải thỏa
`P′ ≥ P × dᵢ²` với mọi `i`. VAV mở lớn nhất quyết định ngưỡng này.
Với `P > 200 Pa`, R04 chọn `P′ = max(200 Pa, P × max(d)²)`.
[Phương trình VAV](../../../smart_buildings/smart_control/simulator/vav.py#L265)

Ví dụ `800 Pa, [0.2, 0.5] → 200 Pa, [0.4, 1.0]`. Với áp suất thiết kế
2.000 Pa và lưu lượng định mức lần lượt là 2 và 1 m³/s, mỗi VAV vẫn yêu cầu
cùng lượng gió sau khi giảm áp.

| VAV | Damper R01 → R04 | Lưu lượng trước giới hạn, cả hai phương án |
| --- | --- | --- |
| 1 | 0,20 → 0,40 | 0,253 m³/s |
| 2 | 0,50 → 1,00 | 0,316 m³/s |

## Lưu lượng cấp, hồi gió và reheat

- **Lưu lượng cấp thực trong simulator.** VAV lấy nhu cầu
  `Uᵢ = max(Fᵢ, 10⁻⁵ m³/s)`. AHU có lưu lượng tối đa `C` và cấp cho
  mọi VAV cùng một tỷ lệ `α = min(1, C/ΣUᵢ)` khi tổng nhu cầu dương.
  Vì từng `Uᵢ` giữ nguyên, `α` và lưu lượng thực `α × Uᵢ` cũng giữ nguyên,
  ngay cả khi AHU chạm trần. Nếu AHU trong ví dụ chỉ cấp được 0,30 m³/s,
  hai VAV lần lượt nhận 0,133 và 0,167 m³/s trong cả hai phương án. Khi
  một VAV phục vụ nhiều phòng, nó chia gió theo diện tích phòng. [Giới hạn lưu lượng và phân bổ theo phòng](../../../smart_buildings/smart_control/simulator/simulator_flexible_floor_plan.py#L344)
- **Hồi gió và quạt.** Với cùng nhiệt độ phòng đầu bước, nhiệt độ hồi là
  trung bình theo lưu lượng của các VAV đang cấp gió. Hệ số `α` chung
  triệt tiêu trong trung bình có trọng số. Khi thiếu dòng để trộn, simulator
  dùng phương án dự phòng theo diện tích nếu có phòng. Tỷ lệ hồi `r`
  và lệnh nhiệt độ gió cấp giữ nguyên, nên nhiệt độ gió hỗn hợp và gió
  cấp giữ nguyên ở cùng nhiệt độ ngoài trời. Với tổng lưu lượng thực `F`
  và hiệu suất quạt `η`, công suất quạt cấp và thải cộng lại là
  `(2 − r) × F × P/η`. Trong ví dụ, công suất quạt còn một phần tư
  ở cùng lưu lượng. [Hồi gió](../../../smart_buildings/smart_control/simulator/simulator_flexible_floor_plan.py#L692) · [AHU và quạt](../../../smart_buildings/smart_control/simulator/air_handler.py#L257)
- **Reheat và điều khiển nước.** R04 chỉ thay hai trường trong phương án
  dispatch, `pressure` của AHU và `damper` của VAV. Các giá trị
  `conductance`, `supply` và `coil` giữ theo R01. Do đó lệnh bơm, nhiệt độ
  đặt nước, van reheat và bản ghi dùng để dự báo nhiệt đều giữ theo R01.
  Trong simulator, công suất reheat phụ thuộc vào lưu lượng gió thực,
  lưu lượng nước qua van và nhiệt độ gió/nước vào coil, có giới hạn nhiệt
  độ xả. Giữ các đầu vào đó thì cùng một trạng thái đầu bước cho cùng
  nhiệt lượng reheat. [Phương án R01 và lệnh nước](nmindui_original.py#L529) · [Mô hình reheat](../../../smart_buildings/smart_control/simulator/vav.py#L308)

## Điều kiện và kiểm tra

- R04 bỏ qua AHU tắt, áp suất đã ở hoặc dưới 200 Pa, và nhóm đã có
  damper mở hết. Khi tắt cờ, điều khiển đi theo R01. Reset xóa bộ đếm
  R04 và action dự phòng theo cơ chế R01. [Điều kiện và reset](pressure_trim.py)
- Đẳng thức trên dùng áp suất và độ mở sau khi chấp hành. Ở năm ca
  DEV-SMALL, sàn AHU 200 Pa và sàn damper 0,10 khớp với R01/R04.
  Dấu phẩy động `float32`, giải chuẩn hóa và kẹp ở sàn/trần thiết bị
  có thể tạo sai số. Bộ test hiện có giải mã action với dung sai
  `rtol=2e-6, atol=1e-8 m³/s` trên fixture. Sàn cao hơn hoặc dải
  actuator hẹp hơn cần được kiểm riêng vì có thể làm lệch lưu lượng.
  `max_flow_relative_error` đo sai số trước mã hóa. `modeled_fan_Wh_*`
  dùng lưu lượng trước giới hạn trong phương án native để ước tính điện quạt. Chuỗi nhiệt độ, comfort và điểm số thuộc bằng chứng
  đối chứng cả kỳ. [Test action](../../../tests/test_nmindui_pressure_trim.py) · [Bộ ca](../../../configs/benchmark_manifest.yaml)
- Chứng minh đã đối chiếu tĩnh với mã nguồn. Test mới về chạm trần lưu
  lượng và reheat hoạt động mang trạng thái **NOT RUN**. Lệnh chạy từ thư
  mục gốc, trong môi trường Python của dự án.

```powershell
python -m pytest -q tests/test_nmindui_pressure_trim.py tests/test_r04_flow_system_invariants.py
```

R01 kế thừa observer, nhận dạng online và dispatch từ nmindui V2
(revision Kaggle `376604497`, Apache-2.0), với wrapper reset của Team 3.
Ý tưởng giảm áp từ teammate ở `ac3e07c`. Phần Team 3 là giữ lưu lượng mọi
VAV, đóng gói phép biến đổi có cờ độc lập và kiểm tra action đã mã hóa.
R04 áp dụng cơ chế reset áp suất tĩnh đã có trong HVAC. Việc hiện thực,
viết test và soạn tài liệu có AI hỗ trợ. Giờ công và mức độ tự viết của từng thành viên chưa có xác nhận.
[Nguồn và giấy phép](PROVENANCE.json) · [Phương án teammate](PLAN_SELECTION_20261210.md)
