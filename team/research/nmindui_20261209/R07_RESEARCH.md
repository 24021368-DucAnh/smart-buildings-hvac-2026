# Nghiên cứu hot-water reset và review R07 — 2026-12-11

## Kết luận

Có cơ sở thay quy tắc `pressure > 9 bar -> 350 K trong 36 bước` bằng nhiệt độ theo coil cần nhiều nước nóng nhất, kèm giảm chậm. Đây là giả thuyết điều khiển cần paired whole-system benchmark, chưa phải kết luận cải thiện. Không sửa repo, không benchmark trong subtask này.

Hai kết luận đã xác minh:

1. **Pump OFF không tắt burner.** HWS `set_action` chỉ truyền run command đến pump; `Boiler.apply_heat_draw` không kiểm run status, và simulator vẫn gọi mỗi bước. Kiểm tra đối tượng thực: pump OFF, Q_coil=0, setpoint350K, nhiệt độ ban đầu332K, dt300s => pump0W, burner52,481.28092369127W, nước334.5K. Bằng chứng `local micro-check receipt (not published)`. Đây là micro-check vật lý, không phải episode benchmark.
2. **Không dùng max-valve>95% đơn độc làm tín hiệu boost.** Controller chọn p=1.03 max(want)^2 rồi v=want/sqrt(p); khi chưa chạm20bar, van lớn nhất luôn1/sqrt(1.03)=0.985329... dù tải nhỏ. Critical valve ở đây phải được hiểu cùng áp suất, coil duty và thiếu nhiệt.

## Bốn nguồn primary đã đọc trực tiếp

Ngày truy cập: 2026-12-11. Các URL dưới đây trả HTTP200 và đã tải về local source captures. Link `latest`/`master` là nguồn thay đổi theo thời gian; báo cáo ghi nhận nội dung đọc lần này, không khẳng định bản tiêu chuẩn chính thức đầy đủ.

### 1. LBNL Modelica Buildings: G36 AHU SetPoints, PlantRequests và SupplyTemperature

https://simulationresearch.lbl.gov/modelica/releases/latest/help/Buildings_Controls_OBC_ASHRAE_G36_AHUs_MultiZone_VAV_SetPoints.html

Phần `PlantRequests` nêu triển khai ASHRAE G36 May2020 §5.16.16: hot-water reset request dùng sai lệch supply-air temperature tồn tại5phút để phát2/3requests; van>95% phát1request đến khi van<85%. Request bật plant có hysteresis khác:95%/10%. Các ngưỡng sai lệch8°C/17°C trong nguồn là cho **AHU hot-water coil**, không được chép thẳng sang VAV/zone comfort.

Phần `SupplyTemperature`: reset SAT theo outdoor và zone requests; range thiết kế, khí hậu và fan-energy tradeoff phải được commissioning. Nguồn nói hạ outdoor reset range có thể giảm fan energy. Ý nghĩa ở đây: reset nước phải phối hợp AHU SAT, airflow, reheat và comfort; riêng số request/độ mở van không đủ đánh giá năng lượng.

### 2. LBNL Modelica Buildings: G36 Generic TrimAndRespond

https://raw.githubusercontent.com/lbl-srg/modelica-buildings/master/Buildings/Controls/OBC/ASHRAE/G36/Generic/TrimAndRespond.mo

Nguồn triển khai G36 §5.1.14.3. Với trim âm/respond dương:

`SP_next = clip(SP + trim + min(maxResponse, response*max(R-I,0)), SPmin, SPmax)`.

Chỉ hoạt động sau device-on delay; khi deviceOFF setpoint về initial; các trị trim/respond/samplePeriod phải tune để ổn định. R07 giảm0.5K mỗi5phút là **asymmetric rate limiter**, không phải hysteresis95/85% hoặc G36 đầy đủ. Có thể học nguyên lý phản ứng nhanh khi thiếu nhiệt, giảm chậm để tránh dao động, nhưng số0.5K là tham số thử nghiệm chứ không phải số từ nguồn này.

### 3. LBNL Modelica Buildings: Fluid Actuators Valves

https://simulationresearch.lbl.gov/modelica/releases/latest/help/Buildings_Fluid_Actuators_Valves.html

Nguồn phân biệt linear/equal-percentage/pressure-independent valves; có `dpValve_nominal`, `dpFixed_nominal` và flow coefficient `k=m_flow/sqrt(dp)` của resistance. Với pressure-dependent valve: flow tỷ lệ characteristic(y)*sqrt(dp); không thể suy flow trực tiếp từ valve opening nếu không biết pressure và characteristic.

Valve authority theo định nghĩa kỹ thuật là tỷ lệ pressure drop trên valve ở điểm thiết kế so với pressure drop valve+phần nhánh cố định; đó khác với “critical valve” là nhánh hiện cần head/temperature cao nhất. Không có cảm biến đủ để ước lượng valve authority thực trong controller này. Simulator dùng linear Kv và common header resistance; tránh suy ra valve authority thực tế từ98.5% opening. Công thức authority là diễn giải vật lý, trang nguồn trên cung cấp các tham số pressure-drop, không trực tiếp xác nhận authority của simulator.

### 4. EnergyPlus Engineering Reference24.2: Boilers

https://bigladdersoftware.com/epx/docs/24-2/engineering-reference/boilers.html

`PLR=BoilerLoad/BoilerNomCapacity`, `FuelUsed=BoilerLoad/(NominalThermalEfficiency*BoilerEfficiencyCurveOutput)`; curve có thể phụ thuộc PLR và nước vào/ra. Nếu không có curve thì efficiency không đổi.

**Giới hạn áp dụng:** boiler hiện tại của repo không có condensing-efficiency curve. Không được tuyên bố “nước thấp hơn làm hiệu suất burner tốt hơn” trong benchmark này. Các đường tác động thực: standing loss, năng lượng charge/discharge tank, pump pressure/flow, khả năng coil và quyết định AHU/reheat. Đặc biệt max burner rate được tính gồm chính coil draw+loss cộng tốc độ tăng nước; đây không phải nominal-capacity boiler thực tế kiểu EnergyPlus.

## Công thức đã đối chiếu simulator

Ký hiệu T_w nước, S_i không khí vào coil, G_i=rho_air cp_air airflow_i (W/K), p(bar), v_i∈[0,1], a=rho_water cp_water Kv/3600=125.4 W/K/sqrt(bar) với Kv0.108m³/h.

Nếu header_resistance=0:

`Q_i = min(a sqrt(p) v_i max(T_w-S_i,0), G_i max(T_w-S_i,0), G_i max(308.15-S_i,0))`.

Trong vùng không chạm discharge/effectiveness cap, từ desired heat Q_i:

`want_i=Q_i/[a*(T_w-S_i)]`, `p_req=1.03*(max want_i)^2`, `v_i=want_i/sqrt(p_req)`.

Vì vậy inverse theo p_ref9bar đúng là:

`T_req = max_i[S_i + sqrt(1.03)*Q_i/(a*sqrt(9))]`.

Nếu có common header resistance r, HWS dùng `flow_total = Kv_sum sqrt(p/(1+Kv_sum²*r))/3600`. Công thức trên chưa tính header loss; đã tìm không thấy khai báo header_resistance trong training_scenarios gin hiện tại, mặc định constructor0.0. Không suy rộng sang hidden config chưa kiểm chứng.

Boiler energy balance:

`C=rho_water cp_water V`; `Q_need=C*(SP-T)/dt+Q_coil+Q_loss`; `Q_burner=clip(Q_need,0,Q_coil+Q_loss+C*heating_rate/60)`; `T_next=T+dt*(Q_burner-Q_coil-Q_loss)/C`.

C mặc định6.27MJ/K với V1.5m³. Tăng332→350K tích thêm112.86MJ=31.35kWh nhiệt; đây là phép tính lượng trữ, không phải tất cả bị mất. Với heating_rate0.5K/phút,300s/bước, mức tăng tối đa2.5K/bước;36bước=3giờ. Khi SP thấp hơn nước thực, không có active cooling: nước giảm theo heat draw+loss.

## Implementation after review

R07 now caps requested coil duty by the terminal discharge capacity before
computing water temperature. This preserves demand above the current-water
capacity while discarding the portion that hotter water cannot deliver.
The controller counts discharge-limited plans.

During active heating, requested temperature rises immediately and decreases
by at most 0.5 K per five-minute decision. With no heating request, the target
returns immediately to 310 K. This stops requesting additional tank charging;
actual water cools only through heat draw and standing loss. The original
observer still uses the observed water temperature. There is no claim of
closed-loop stability or guaranteed comfort. Parameters (9 bar reference,
0.5 K reserve and 0.5 K active downward step) require paired evaluation.

The early M17 smoke and interrupted full run precede these corrections.
Their gains cannot be attributed to the corrected M18 controller.

## Verification scope

The four linked primary sources motivate the reset and physics assumptions.
The OFF micro-check used real repo objects and confirmed that pump OFF can
coexist with a positive burner heat rate. It does not establish full-episode
savings. Only the paired official-evaluator receipts can establish local
performance. The known comparison roster is development data, not holdout.
