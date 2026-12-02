# C04 — Plant Audit và lựa chọn hướng C05

Ngày thực hiện: **01/12/2026**. Owner: Member C. Trạng thái: hoàn thành audit tài liệu/dữ liệu hiện có, **chờ người dùng review và chọn C05**.

Source đang đọc: `101033c46aeb72a358b24c7f59071daea2604068`. Base vẫn là official `PIDWaterResetPolicy`, tham số mặc định; `configs/base_lock.yaml` giữ nguyên mốc định danh lịch sử `e5363a0`. Đã so các file official được sử dụng trong audit với upstream `1fb75606d12e016463fbc63de704967c5b2bf9d5`: không khác nội dung. Không đồng nhất HEAD hiện tại với SHA của những lượt chạy cũ.

C04 thực hiện đủ năm bước đã duyệt: mapping actuator, vật lý/đơn vị/giới hạn, phân tích loss hiện có, handoff B–C, xếp hạng tối đa ba giả thuyết. Không thay code, fit model, chạy simulator/holdout hoặc thao tác ghi Git/Kaggle. Thuật toán và mô hình vật lý được kế thừa từ starter kit theo Apache-2.0; LICENSE/NOTICE được giữ nguyên.

## 1. Kết luận nghiên cứu

**Đề nghị chọn H1: điều chỉnh áp suất AHU theo nhu cầu và giới hạn lưu lượng, tách khỏi công thức áp suất theo độ lớn PID.** Đây là ưu tiên nghiên cứu có điều kiện, chưa có bằng chứng H1 giảm loss hoặc tốt nhất trong simulation. Hai lựa chọn còn lại là H2 phối hợp nhiệt độ gió–gió hồi và H3 reset áp suất nước. Chưa chọn thay người dùng, chưa triển khai C05.

Lý do ưu tiên: Base gắn nhiệt độ gió và áp suất vào cùng effort `u`; trong khi AHU chỉ làm lạnh, dòng khí bị giới hạn công suất, và điện quạt phụ thuộc cả lưu lượng lẫn áp suất. Điều chỉnh áp suất có thể tác động cả năng lượng lẫn lượng nhiệt tới phòng. H1 giữ nguyên nhiệt độ gió, nước và van A trong lần thử đầu để dễ xác định tác động.

Bằng chứng không đủ để khẳng định riêng quạt là nguyên nhân lớn nhất. DEV-SMALL Base có Comfort/Energy/Carbon chiếm **45,33% / 23,75% / 30,92%** loss. Fairbanks đóng góp lớn, nhưng chỉ là một cặp building/weather; không đưa tên scenario, khí hậu hoặc ID tòa nhà vào policy.

Hai điều kiện trước C05 dùng áp suất: có mapping slot được đối chiếu cho môi trường thử; có quyết định B–C về mức đặt khi B bật thiết bị sau C. Schema metadata hiện chưa đủ để chứng minh tên mọi pressure slot trên mọi tòa nhà chưa thấy. Thiếu một điều kiện thì chưa bật candidate áp suất.

## 2. Cách đọc bằng chứng

| Nhãn | Ý nghĩa trong C04 |
|---|---|
| VERIFIED FROM SOURCE | Đọc code/config tại SHA nêu trên; gồm phép suy ra đại số và kiểm tra tĩnh có ghi rõ. Chứng minh hành vi mô hình, không chứng minh hiệu quả điều khiển. |
| VERIFIED FROM EXPERIMENT — lịch sử | Kết quả chạy trước đây được lưu trong CSV/JSON; hôm nay kiểm lại số học/độ dài/tính nhất quán. Receipt hoặc producer snapshot còn thiếu phải được ghi riêng. Không có thí nghiệm mới trong C04. |
| HYPOTHESIS | Cơ chế/thuật toán dự kiến cần paired comparison để kiểm chứng. Điểm heuristic cũng thuộc nhóm này. |
| UNKNOWN | Dữ liệu hoặc interface chưa đủ để kết luận. |

Nguồn được đánh số [S1]–[S16] ở cuối tài liệu. Các số loss là official metric tính trên tập local đã nêu, không phải Kaggle hidden score. Không suy giờ lao động từ thời gian chương trình hoặc Git history.

## 3. Luồng lệnh điều khiển của C

Trực giác: A giống người chỉnh vòi gió/van nước ở từng phòng; C chỉnh điều kiện cấp chung của AHU và hệ nước; B quyết định thiết bị có chạy hay không. Cấp nóng hơn hoặc đẩy mạnh hơn chưa chắc làm phòng tốt hơn, vì còn phụ thuộc van, khí ngoài trời, độ trễ nước và các giới hạn vật lý.

Luồng quan trọng:

`obs_t + metadata → Base → A sửa van → C sửa plant setpoints → B sửa bật/tắt → Validator → hybrid merge → normalizer → device setters → simulator cập nhật dòng khí/coil/tank → obs_(t+1), reward_t`

- `obs_t`: dữ liệu đã quan sát được, gồm sensor và một số giá trị lệnh/readback. Không chứa mọi công suất hoặc tham số vật lý nội bộ.
- Requested setpoint: mức đặt mong muốn, ví dụ áp suất 100 Pa.
- Normalized action: cách mã hóa requested setpoint trong `[-1,1]`; ví dụ 100 Pa trong khoảng 0–2000 Pa tương ứng `a=-0.9`.
- Actual response: khi AHU ON, floor 200 Pa làm áp suất hiệu dụng thành 200 Pa; còn nhiệt tới phòng phụ thuộc lưu lượng và reheat. Giá trị action không phải nhiệt/điện thực được giao.
- Bản quan sát sau bước còn phải đọc đúng semantics: có sensor trong source chỉ trả lại mức đặt; tên chứa `sensor` chưa đủ chứng minh đó là đại lượng vật lý độc lập.

ML: C04 chưa huấn luyện mô hình. Đóng góp hiện tại là phân tích hệ thống, objective, giới hạn đo và thiết kế thí nghiệm. C05 có thể là feedback control với tham số được chọn bằng validation; không gọi việc chỉnh vài ngưỡng là đã huấn luyện mô hình ML. Predictor ΔT của B hiện là bằng chứng dự báo offline, chưa chứng minh causal response khi thay actuator. Các channel ít biến thiên làm việc học ảnh hưởng action càng khó.

## 4. Năm nhóm actuator: đơn vị, mapping và normalization

VERIFIED FROM SOURCE: đọc tĩnh đủ **30 config train công khai**; cả 30 có cùng khoảng dưới đây. Đối chiếu thêm data dictionary runtime lịch sử của hai building train 1 và 8. Không khởi tạo environment để tạo metadata mới. [S1,S2,S10,S11]

Công thức tổng quát dùng bounds từ metadata, không chép khoảng của building mẫu vào controller:

`x_native = x_min + (a-a_min)/(a_max-a_min) * (x_max-x_min)`.

Với `a_min=-1, a_max=1`, thành `x_min + (a+1)/2*(x_max-x_min)`. Phép ngược dùng khi tính lệnh ở đơn vị vật lý. `BoundedActionNormalizer.setpoint_value()` không tự clip; có tolerance 1e-5 ở biên. Validator của nhóm kiểm chặt theo action spec; không dựa vào tolerance để vượt biên.

| Nhóm C | Field thực | Nhóm metadata | Native range trong 30 config | Ví dụ `a=0` | Giới hạn/tác động thực |
|---|---|---|---|---|---|
| Nhiệt độ gió cấp | `ahu_i_supply_air_temperature_setpoint` | `temp_indices` | 285–305 K | 295 K ≈ 21,85°C | AHU chỉ làm lạnh; không tự nâng khí hỗn hợp lạnh lên 295 K. |
| Áp suất gió | `ahu_i_supply_air_static_pressure_setpoint` | phần đã xác minh của `pressure_indices` | 0–2000 Pa | 1000 Pa | ON có floor 200 Pa; OFF pressure getter bằng 0; lưu lượng có thêm cap AHU. |
| Tỷ lệ gió hồi | `ahu_i_recirculation_percentage_command` | `recirculation_indices` | 0–1, không phải 0–100 | 0,5 = 50% | Setter clamp tối đa 0,7 trong cấu hình hiện có; ít nhất 30% gió ngoài khi chạy. |
| Nhiệt độ nước | `supply_water_temperature_setpoint` | `water_indices` | 310–350 K | 330 K ≈ 56,85°C | Nhiệt bồn/sensor có độ trễ; setpoint mới không làm nước đổi tức thì. |
| Áp suất nước | `differential_pressure_setpoint` | phần HWS đã xác minh của `pressure_indices` | 0–20 **bar** | 10 bar | Không nhầm Pa với bar. Bơm OFF ⇒ áp hiệu dụng/flow bằng 0 dù stored setpoint dương. |

`0` trong continuous action là giữa khoảng, **không phải OFF**. Bật/tắt là discrete `{0,1}` của B. 1 bar = 100.000 Pa. Nhiệt Kelvin chuyển sang Celsius bằng `T_C=T_K-273.15`; chênh lệch 1 K = 1°C.

### 4.1 Mapping pressure: đã xác minh tới đâu?

`evaluate.get_action_indices()` giữ thứ tự continuous, bỏ run commands, nhưng gom cả field không nhận diện vào `pressure_indices`. Vì vậy danh sách này không tự chứng minh quyền ghi áp suất. [S1]

Đối chiếu exact `(device, field)` trong `HybridActionEnvironment.device_action_tuples` của config cho DEV-SMALL:

| Scenario | K từ config | Static-pressure continuous slots | HWS pressure slot |
|---|---:|---|---:|
| train_1/fairbanks_1 | 4 | 1,4,7,10 | 13 |
| train_2/denver_8 | 9 | 1,4,7,10,13,16,19,22,25 | 28 |
| train_4/phoenix_8 | 6 | 1,4,7,10,13,16 | 19 |
| train_5/atlanta_6 | 8 | 1,4,7,10,13,16,19,22 | 25 |
| train_7/singapore_6 | 4 | 1,4,7,10 | 13 |

Đây là **bảng kiểm chứng các layout cụ thể**, không phải constants để đưa vào policy. Trong 30 config đã đọc, zone fields được append sau plant và không có field plant lạ. Dictionary lịch sử train 1/8 khớp mapping tĩnh. Chưa chạy kiểm tra runtime cho ba scenario DEV-SMALL còn lại trên bản hiện tại.

`create_building_meta_data()` cung cấp role lists, observation names, normalizer map và AHU–zone topology, nhưng không xuất đầy đủ ordered action-name map. Normalizer map là theo tên, không phải binding tên↔slot. Không thể chỉ nhìn độ dài K+1 hoặc giả định slot cuối là HWS để bảo đảm identity trên layout chưa thấy. Cần owner/packaging xác nhận ordered binding từ interface hợp lệ trước khi truyền `verified_pressure_indices`; nếu API ẩn không cung cấp, giữ áp suất Base cho layout chưa xác minh. Không dùng config nội bộ, simulator object hoặc building ID làm inference feature. C04 không tự sửa metadata API, Composer hay quyền ghi. [S1,S14]

### 4.2 Observation không dùng cùng normalization với action

`z=(x-μ)/σ`, phục hồi `x=zσ+μ`. Lookup observation normalizer là **exact measurement name**, không tự match suffix như một số docstring gợi ý. [S2]

- Zone temperature trong config mẫu: μ=295 K, σ=5 K. `z=-0.2` ⇒ 294 K ≈ 20,85°C.
- Các tên AHU có prefix `ahu_i_...` không match generic normalizer keys hiện tại: dictionary lịch sử cho thấy nhiệt độ/áp suất/gió hồi AHU là native identity. Không lấy action normalization để giải mã chúng.
- HWS pressure **setpoint observation** dùng μ=10 bar, σ=6 bar; pressure **sensor** identity. Cùng áp suất 20 bar có thể được biểu diễn `z≈1.6667` ở setpoint và `20` ở sensor.
- HWS water setpoint/sensor hiện identity: key cấu hình `supply_water_setpoint` khác field thực `supply_water_temperature_setpoint`. Zone heating/cooling setpoint sensors cũng identity trong dữ liệu đã kiểm.
- Controller mới phải lấy mean/std theo field thực và kiểm tra finite/σ, không mở rộng giả định của hai dictionary sang mọi môi trường ẩn.

## 5. Vật lý và các vùng không còn thêm tác động

### 5.1 Gió cấp, gió hồi và điện quạt

VERIFIED FROM SOURCE [S3,S4,S9]:

`T_mix = r*T_return + (1-r)*T_outdoor`.

Khi AHU ON: `T_air = min(T_mix, T_SAT_requested)`; OFF thì trả `T_mix`, đồng thời flow getter của AHU bằng 0. Chỉ có nhánh làm lạnh. `supply_air_temperature_sensor` lại trả **requested setpoint**, không phải `T_air` sau mixing. `ahu_log` cũng không thay thế được đo thực: tracker tính một mean nhiệt độ chung rồi gọi lại hàm supply, khác mixed-return riêng mỗi AHU trong solver.

Ví dụ tính toán, không phải simulation: `T_return=295 K`, `T_outdoor=273 K`, `r=0.7` ⇒ `T_mix=288.4 K`. Đặt SAT 295 K hay 305 K đều cho khí vào VAV 288,4 K khi ON. Tăng SAT tiếp không sưởi thêm; muốn thêm nhiệt phải xét hệ nước/reheat hoặc giảm đưa khí lạnh, trong quyền cho phép.

VAV yêu cầu khí:

`q_i_req = max(d_i*q_i_design*sqrt(p_air/p_design), 1e-5)` [m³/s].

`q_i_actual = q_i_req * min(1, Q_AHU_max/sum(q_req))`.

Khi ON, `p_air=max(p_requested,p_floor)`; floor hiện 200 Pa, design pressure mặc định 2000 Pa. Damper effective được floor hiện 0,1 sau update. Các tham số nội bộ giúp giải thích source, không tự đưa chúng vào feature inference. Ngưỡng và bounds ở candidate phải dựa trên contract/telemetry hợp lệ hoặc giả định source-wide được review riêng.

`P_supply=Q*p/η`, `P_exhaust=Q*(1-r)*p/η`; tổng `P_fans=(2-r)*Q*p/η` [W]. Cooling electrical magnitude `P_AC=ρ_air*c_air*Q*max(T_mix-T_SAT,0)/COP`. Source dùng COP default 3,5; reward lấy abs của cooling rate. Không thêm công thức quạt cube-law như một mô hình riêng mà source không có.

Suy ra đại số có điều kiện: nếu dampers, return mix và các hệ số giữ nguyên, chưa chạm AHU cap/floor, `Q∝sqrt(p)` ⇒ `P_fans∝p^(3/2)`. Hạ p từ 1000 xuống 500 Pa cho flow ≈70,7% và fan power ≈35,4%. Đây không phải dự báo tổng điện/loss vì comfort, van và water demand sẽ phản hồi.

Khi toàn AHU đã cap flow, cùng giảm p vừa đủ để vẫn cap có thể giữ actual flow phân phối không đổi và giảm fan power tuyến tính theo p. Rời cap thì flow giảm; policy không biết điểm đó trước chỉ từ pressure. Sensor speed/flow và lịch sử phản hồi có thể hỗ trợ H1, nhưng không thay được kiểm chứng.

### 5.2 Hệ nước và reheat

VERIFIED FROM SOURCE [S4,S5,S6,S9]: đặt `k_i=valve_i*Kv_i`, `Ksum=sum(k_i)`, R là header resistance:

`Q_water = Ksum * sqrt(p_bar/(1+Ksum²*R)) / 3600` [m³/s].

`Q_water_i = Q_water*k_i/Ksum`, bằng 0 nếu Ksum=0. Chia **3600** vì Kv relation cho m³/h. `P_pump=Q_water*100000*p_bar/η` [W]. Train config hiện không override R ⇒ default 0. Source pump dùng g=9,8 m/s²; differential head 6 m trong config cho 0,588 bar lúc khởi tạo, khác áp suất Base thường yêu cầu 20 bar khi active.

Gọi `C_air=ρ_air*c_air*q_air` và `C_water=ρ_water*c_water*q_water_i`, đơn vị W/K. Coil:

`e0=min(1,C_water/C_air)`;

khi nước nóng hơn khí và khí vào dưới trần discharge: `e=min(e0,(T_discharge_max-T_air)/(T_water_actual-T_air))`;

`T_discharge=T_air+e*(T_water_actual-T_air)`;

`Q_reheat=e*C_air*(T_water_actual-T_air)` [W].

Default discharge cap 308,15 K (35°C). Nếu khí vào đã trên trần, coil không thể làm lạnh khí; source cho e=0 ở nhánh sưởi đó. Không gọi mọi nhiệt độ discharge là luôn ≤35°C trong mọi trường hợp.

Trước saturation, tăng áp/van tăng water flow và nhiệt. Khi `e0=1` hoặc chạm discharge cap, tăng áp nước thêm không tăng nhiệt tại airflow và nhiệt nước giữ nguyên; điện bơm vẫn tăng. Tăng nhiệt nước sau discharge cap cũng có thể không tăng discharge. Trong miền không saturation, hạ p20→10 bar làm water flow còn 70,7%, điện bơm còn 35,4% ở van cố định; thiếu nhiệt có thể tăng mạnh nên chưa kết luận tiết kiệm tổng.

Nước thực không bằng setpoint ngay. Boiler active train dùng energy balance: `C_tank=ρ_w*c_w*V`; `C_tank*ΔT/Δt=Q_burner-Q_coils-Q_loss`. Burner chọn nhiệt để đuổi setpoint trong giới hạn tốc độ net heating, đồng thời bù draw/loss. `heating_rate=.5 K/min` là tốc độ tăng nhiệt net cho config, **không phải burner cố định chỉ có 52,25 kW**: max_rate trong code còn phụ thuộc draw. `cooling_rate=.1` thuộc nhánh legacy follower, không dùng cho energy-balance mode hiện tại. Hạ setpoint không khiến bồn nóng nguội tức thì.

Boiler loss qua vỏ tăng theo chênh `T_tank-T_ambient`. Source không có ignition/startup wear penalty trong reward này; không gán số lần bật/tắt thành tiền bảo trì chưa đo.

### 5.3 Các plateau/saturation cần nhớ

| Vùng | Tiếp tục đổi action nào không thêm tác dụng tương ứng? | Lưu ý |
|---|---|---|
| AHU ON, requested p ≤200 Pa trong config hiện có | `a_p` từ −1 tới −0,8 cho cùng pressure floor | OFF có hành vi khác; không dùng floor như quyền bypass B. |
| Recirculation requested ≥0,7 | `a_r≥0.4` đều clamp về r=0,7 | Đổi 0,8→1 trong action không tăng giữ nhiệt. |
| `T_SAT ≥ T_mix` | Tăng SAT không tăng nhiệt khí vào VAV | SAT sensor vẫn thay đổi theo setpoint; dễ hiểu nhầm. |
| AHU flow đã cap, dampers cố định | Tăng p không tăng tổng actual flow | Fan điện có thể vẫn tăng. |
| Coil effectiveness/discharge đã cap | Tăng nước/áp/van có thể không tăng reheat | Tăng airflow có thể đổi giới hạn; không coi các actuator độc lập. |
| Bơm OFF hoặc tổng van nước 0 | Tăng p khi OFF không tạo circulation hiện tại; van đều 0 thì flow vẫn 0 | Stored p có tác dụng ngay khi B bật. Nhiệt bồn/gas vẫn cần xét riêng. |
| Nhiệt bồn đang lag setpoint | Tăng setpoint chưa tạo ngay nhiệt nước cao hơn | Đây là giới hạn động, không phải plateau tĩnh vĩnh viễn. |

AHU OFF: measured AHU flow bằng 0, nhưng VAV có floor số học `1e-5` m³/s trong nhánh tính demand. Vì vậy không chứng minh nhiệt/coil tuyệt đối 0 ở mọi đường solver chỉ bằng cờ OFF. Không khai thác sai khác số học này làm thuật toán.

## 6. Base đang làm gì và các coupling cần kiểm soát

VERIFIED FROM SOURCE [S7]: PID-water đi qua `PIDPolicy → PIDWorstZonePolicy → PIDEconomizerPolicy → PIDProportionalReheatPolicy → PIDWaterResetPolicy`. Tuy tên lớp có WorstZone và hỗ trợ sensor band, mặc định thực tế **`USE_WORST_ZONE=False`, `USE_SENSOR_BAND=False`**. AHU dùng mean nhiệt zone và band dựng từ lịch; không tự khẳng định Base đã dùng band sensor riêng hoặc worst-zone feedback.

- Sai số e dương khi mean zone lạnh, âm khi nóng, 0 khi trong band. `u=clip(kp*e+ki*I+kd*Δe,-1,1)`; defaults kp=.5, ki=.02, kd=.1, integral limit10. I cộng theo mỗi bước; code không nhân Δt, nên gains gắn với thời bước đang dùng.
- SAT normalized bằng u, native hiện `295+10u` K. Pressure normalized `2|u|-1`, native `2000|u|` Pa rồi floor ON. AHU tắt nếu mean error=0, dù có thể có phòng nóng/lạnh triệt tiêu nhau.
- Damper theo độ lệch từng zone, proportional reheat full ở shortfall 2 K. Đây là phần A được phép thay; C không sửa van.
- Recirculation mặc định command 1 ⇒ actual cap 0,7; khi cooling và ngoài trời lạnh hơn, economizer xét lợi ích chiller so với exhaust fan rồi trộn gió theo target. Cơ chế này đã có, không nhận là ý tưởng C mới.
- HWS pressure command +1=20 bar và pump ON khi có bất kỳ AHU active, kể cả chỉ cooling. Water temperature ban đầu nóng khi có AHU heating; sau đó reset theo mean shortfall và lower-quartile heating effort: `f=clip(max(shortfall/4, quantile_0.25(max(u,0)))+I_water,0,1)`, `Twater_sp=310+40f` K. Integral gain nước mặc định0; không đề xuất “thêm integrator” như chưa ai xét.

| Coupling | Hệ quả thiết kế | Ranh giới trách nhiệm |
|---|---|---|
| SAT ↔ static pressure | Cùng u nhưng SAT là cooling ceiling, p quyết định flow; nhiệt sai/lag có thể khiến p cao không cần thiết. Nếu C sửa p, water reset Base vẫn suy authority từ u cũ, không từ p thực mới. | C; thử từng actuator trước, không gọi lại Base để tính lại u. |
| SAT ↔ recirculation | r đổi Tmix và exhaust bill; SAT chỉ tác động khi dưới Tmix. Economizer Base dùng mean Treturn và constants của shipped ranges; actual return trong solver theo flow. | C, dùng proxy hợp lệ và gắn uncertainty; không lấy mixed return nội bộ làm feature. |
| SAT ↔ VAV reheat | Làm gió lạnh thêm có thể tăng nhu cầu đun lại; tăng SAT không giúp nếu Tmix vốn lạnh hơn. Không đồng nhất simultaneous cooling/reheat với luôn lãng phí vì khác zone có nhu cầu khác nhau. | C thay plant; A thay van/damper. |
| Water temperature ↔ water pressure | Cả hai thay coil authority, nhưng temperature có lag; không trim cả hai mạnh cùng lúc. | C; H3 giữ Tw Base để isolate p. |
| Water pressure ↔ valve demand | Van cao có thể thiếu nước, nhưng cũng có thể do airflow, cold inlet hoặc saturation; van full không đủ chẩn đoán thiếu áp. Header resistance có thể ghép các nhánh. | C pressure; A valves; cần trace cả hai. |
| Plant setpoints ↔ B scheduling | C hiện nhận discrete của Base trước B; không biết final ON/OFF cùng bước. Khởi động với mức đặt standby có thể thiếu flow/nhiệt. | B chọn ON/OFF; C chuẩn bị setpoints, A chuẩn bị zone demand. |

UNKNOWN từ dữ liệu hiện có: tần suất từng saturation, mức simultaneous cooling/reheat, tỷ trọng điện quạt so bơm/AC và tác động riêng của water reset. Code cho cơ chế, chưa cho biết cơ chế nào chi phối run.

## 7. Phân tích loss từ kết quả hiện có

### 7.1 Objective: tối ưu gì?

VERIFIED FROM SOURCE [S8,S12]: zone deviation `d=max(0,Tzone-Tcool,Theat-Tzone)`; với w=5 K trong config hiện tại:

`q(d)=d/w` nếu d≤w; `q(d)=1+((d-w)/w)^2` nếu d>w.

Ví dụ tính toán: lệch 1 K ⇒ q=.2; 5 K ⇒1; 10 K ⇒2. Không cap ở1. Productivity được trọng số theo occupancy từng zone. Không có người thì comfort term bằng 0, nhưng energy/carbon vẫn bị tính.

`r_t=(wP*nP-wE*nE-wC*nC)/(wP+wE+wC)` với weights hiện `.6,.2,.2`; nP≤0. nE là tỷ lệ chi phí tiền điện+gas so chi phí ứng với reference max rates; nC tương tự carbon. Đây không phải raw kWh/USD/kg và reference max rates không phải hard cap thiết bị. Giá điện thay theo thời gian; đổi thời điểm tiêu thụ cũng có thể đổi loss dù kWh bằng nhau.

`loss_s=abs(sum(r_t))/8640`; `loss_suite=mean_s(loss_s)` với mỗi cặp building/weather cân bằng nhau. Không chia cho baseline và không lấy mean theo khí hậu. Khi reward luôn không dương, loss tách thành weighted Comfort + Energy + Carbon. Thử ngắn 288 bước không đủ để tính metric full.

### 7.2 DEV-SMALL: số được tính lại

VERIFIED FROM EXPERIMENT — lịch sử: `DEV_SMALL_RESULTS.json` có đủ 15 identity=5 scenario×3 policy. SHA producer được ghi là `3dd6b3a...`; code nguồn/manifest lịch sử không tự đổi sang HEAD hiện tại. Chỉ kiểm lại export và số học, chưa nhận lại raw receipts/config snapshots của B. 7 entries ghi producer_bound, 8 legacy observed_at_assembly_legacy. [S10]

| Scenario | pid | Base pid_water | member_a | A − Base |
|---|---:|---:|---:|---:|
| train_1/fairbanks_1 | 0.15774564 | 0.30178389 | 0.14705493 | −0.15472896 |
| train_2/denver_8 | 0.07360701 | 0.04130806 | 0.04384493 | +0.00253687 |
| train_4/phoenix_8 | 0.03041518 | 0.03024052 | 0.03108700 | +0.00084648 |
| train_5/atlanta_6 | 0.04131255 | 0.03035139 | 0.02184355 | −0.00850785 |
| train_7/singapore_6 | 0.04428376 | 0.03480091 | 0.02688770 | −0.00791322 |
| **Mean đều 5 case** | **0.06947283** | **0.08769696** | **0.05414362** | **−0.03355333** |

Base tốt hơn pid ở4/5 case nhưng mean kém vì Fairbanks. Fairbanks chiếm68,82% tổng Base loss suite; không xóa hoặc giảm trọng số case này. Mỗi weather chỉ gắn một building trong DEV-SMALL, nên chưa tách được ảnh hưởng khí hậu và hình học.

| Policy | Mean contribution Comfort | Energy Cost | Carbon | Tỷ lệ Comfort / Energy / Carbon |
|---|---:|---:|---:|---|
| Base | 0.03975415 | 0.02082395 | 0.02711885 | 45,33% /23,75% /30,92% |
| member_a | 0.03888255 | 0.00732661 | 0.00793446 | 71,81% /13,53% /14,65% |

Ý nghĩa: phần plant có cơ hội tác động energy/carbon, nhưng khi A đã hoạt động, tỷ trọng comfort còn lại lớn hơn. Không giả định gain của C cộng tuyến tính với gain A; phải thử `Base+A` so `Base+A+C` sau khi module A được bàn giao đúng interface.

### 7.3 Nguyên nhân theo scenario: biết gì và chưa biết gì?

Các contribution dưới đây là **weighted reward-units tổng 8640 bước**, không raw tiền hoặc kg:

| Base scenario | Comfort | Energy | Carbon | Điều được phép kết luận |
|---|---:|---:|---:|---|
| Fairbanks | 807.010354 | 710.057290 | 1090.345147 | Energy+Carbon≈69,05%; có stress cả comfort và chi phí. Chưa biết riêng fan/pump/boiler. |
| Denver | 301.849822 | 24.368600 | 30.683202 | Comfort≈84,58%; tiết kiệm thêm điện mà giảm nhiệt có thể phản tác dụng. |
| Phoenix | 247.784753 | 10.230142 | 3.263221 | Comfort≈94,84%; không ưu tiên cắt plant đồng loạt chỉ vì ở case lạnh có chi phí cao. |
| Atlanta | 172.487553 | 68.123306 | 21.625186 | Có cả comfort và chi phí; cần tránh làm xấu một trong hai. |
| Singapore | 188.246836 | 86.815407 | 25.617647 | Có cơ hội air-side cooling/flow; chưa có trace causal. |

Fairbanks A giảm loss tổng1336,858179 reward-units; comfort chỉ giảm 3,382292, còn energy/carbon giảm 538,063493/795,412395, tức **99,747% phần giảm** đến từ hai term chi phí. Không suy ra A “sưởi ấm tốt hơn rất nhiều” từ tổng score. Denver/Phoenix A giảm energy/carbon nhưng comfort tăng nhiều hơn, nên tổng loss xấu hơn Base. Đây là cảnh báo thiết kế guardrail cho C, không quy lỗi cho cá nhân.

### 7.4 Trace Fairbanks hiện có: kiểm tra được gì?

Ba CSV `timeseries`, `reward_components`, `ahu_log` có đủ 8640 dòng, số finite, timestamp unique cách300 s và khớp nhau. Reward sum −2607,412790940667 khớp summary. Áp công thức hiện tại, sai khác mỗi bước tối đa9,54e−8; kiểm 15 export components có residual tổng lớn nhất1,23e−6 do precision. Đây là kiểm dữ liệu cũ, không phải chạy lại Base.

- 2964 bước building có tổng occupancy>0; 5676 bước bằng 0. Energy+Carbon tại bước không người là784,743998 weighted units, **30,10% toàn loss run**. UNKNOWN bao nhiêu là tránh được: có preheat, nhiệt tích trữ và comfort tương lai. Không dùng occupancy=0 làm lệnh tắt ngay.
- Ngoài trời trong log từ−42 tới 1,1°C, median−21,975°C. Có zone samples lạnh, khoảng 8,68–25,58°C trong những thời điểm building có người. Đây là tất cả zone, không chỉ zone đang có người; không tính tỷ lệ comfort violation chính thức từ các samples đó.
- AHU0/1/2/3 ON khoảng 54,12/80,84/71,67/57,96% toàn run; cờ đổi trạng thái1581/653/1043/1397 lần. Có cycling trong trace, chưa chứng minh cycling gây loss hoặc có chi phí khởi động riêng.
- Log flow đạt 20m³/s ở AHU0/1/3; source config mẫu cũng cap20. Đây là dấu hiệu nên khảo sát flow cap, chưa chứng minh pressure cao gây cap vì thiếu pressure/damper cùng bước và producer config binding.
- Không có requested action arrays, pressure trace, recirculation actuator, water supply/return, pump power, valve/damper từng zone, per-zone occupancy/band. **UNKNOWN** tỷ trọng loss do thiếu nhiệt, thiếu flow, overcool/reheat hoặc boiler/pump cụ thể.
- AHU log supply là logger estimate dùng mean zone chung; AHU supply sensor là setpoint; cả hai không tự chứng minh actual supply stream riêng từng AHU. [S3,S13]

Cần B bàn giao immutable receipts, producer summaries/config/manifest/source/dependency snapshots và trajectories tương ứng; ưu tiên matched Base/A Fairbanks, rồi Denver/Phoenix. B03/B04 có báo cáo corpus nhưng NPZ gốc không hiện có tại checkout. Diagnostic raw nên ghi actual telemetry được API cho phép cùng request; nguồn nội bộ chỉ dùng phân tích offline riêng, không trở thành inference features. Không tạo thêm occupancy query có thể tiêu thụ RNG và đổi trajectory.

### 7.5 Mốc Fairbanks cũ không cùng điều kiện số học mô phỏng

`baseline_returns.json` shipped ghi Base −1828,9035575342423 ⇒0,21167865, khác C/B lịch sử −2607,412790940667 ⇒0,30178389. Chênh loss 0,09010524 không phải kết quả thuật toán C.

VERIFIED FROM SOURCE/history: baseline reference giữ từ revision cũ; simulator sau đó có thay energy balance/mixing/tracker occupancy. Báo cáo B `benchmark_checks.json` ghi tái hiện đúng shipped reference tại SHA cũ `3bb6c32...` với8640 bước; raw reproduction receipts không có ở checkout. UNKNOWN ảnh hưởng riêng từng thay đổi. Không coi mismatch là bằng chứng Base vừa regression ở code C, không tune để khớp số shipped cũ. [S15]

Local C summary có số trùng B nhưng hash khác producer summary B; không thay receipt B bằng file C. Ngày chạy/SHA của local C run chưa được ghi. Các kiểm tra hiện tại không khôi phục được provenance đã thiếu.

## 8. Phối hợp giữa B và C

VERIFIED FROM SOURCE: Composer giữ Base→A→C→B, context hiện chỉ có flags. C nhận discrete của Base, chưa có intent final của B; chưa có module scheduling B thật trong checkout. Test foundation dùng module giả, không chứng minh handoff controller thực. [S14]

| Tình huống | Tác động vật lý từ source | Việc cần thống nhất |
|---|---|---|
| Base tắt mọi AHU/HWS, C giữ nguyên, B bật máy | Base đã đặt SAT285 K, air pressure 0 Pa, water310 K/0 bar. AHU ON nhận floor200 Pa; pump ON nhưng p0 thì circulation0. Có thể khởi động với mức đặt không đáp ứng heat demand. | C chuẩn bị mức đặt theo nhu cầu quan sát được; B không sửa continuous. Không hard-code tuple này thành startup tối ưu. |
| C nhìn Base OFF nên bỏ qua update, B pre-start | C bỏ lỡ đúng bước B bật; sensor run ở obs_t còn là trạng thái bước trước. | Không dùng Base discrete như final B intent. Chọn contract standby/setpoint phù hợp hoặc đề xuất operating intent được nhóm duyệt. |
| C tăng p/T nhưng B giữ OFF | Stored setpoints chưa tạo flow; khi bật có thể tác động đột ngột. | Freeze/decay state và rate limit; reset episode, tránh windup/chasing khi không có authority. |
| B tắt HWS | Pump effective p/flow bằng 0, nhưng Boiler.apply_heat_draw không gate run_command, có thể vẫn đốt bù tank loss/đuổi Tsp. | Không kết luận HWS OFF đồng nghĩa gas0. C water setpoint còn có thể ảnh hưởng tank; cần trace trước chính sách standby. |
| B tắt một AHU, HWS phục vụ AHU khác | Valve demand ở phòng OFF và numerical flow floor vẫn có thể xuất hiện trong source. | Phân nhóm zone theo topology; không suy mọi valve demand là usable heat demand. A/B/C cùng đối chiếu. |

Nguồn count dễ dùng nhầm: HWS `heating_request_count` tăng khi add_demand cho mọi VAV, kể cả flow_factor0; AHU `cooling_request_count` cũng tăng theo add_demand flow dương, không chứng minh nhu cầu cooling thật. Dùng nhiệt zone và van/flow hợp lệ thay vì coi tên count là nhãn thermal demand.

Hướng hợp tác đề xuất, chưa triển khai: C tính demand từ obs/A action ở mọi bước, chuẩn bị continuous an toàn cho trạng thái B có thể chọn; B giữ discrete ownership. Nếu thuật toán cần biết chính xác kế hoạch bật cùng bước, nhóm phải duyệt Change Request cho read-only operating intent từ dữ liệu hợp lệ; không nhét dữ liệu tương lai vào ctx, đổi order hoặc để B ghi continuous. Trong C05 đầu tiên có thể giữ B OFF để isolate C, nhưng vẫn cần xét startup do Base scheduling.

Runner: đăng ký `composed` cần chạy trong process evaluator thực; thêm registry ở process cha không tự truyền qua `run_batch` subprocess. B review wrapper và compatibility với `compare_bases` thay exact bootstrap string. C04 chỉ ghi bàn giao, không sửa runner hoặc tạo wrapper. A còn cần copy/reset/action_slots/factory đúng interface trước tích hợp thật. [S14]

## 9. Ba giả thuyết C05 và xếp hạng

**HYPOTHESIS, không phải simulation:** chấm1–5 theo đánh giá engineering hiện tại. Weighted score `0.35*potential+0.25*generalization+0.20*evidence+0.15*feasibility+0.05*AB_compatibility`. Chênh lệch nhỏ không có ý nghĩa thống kê; thiếu telemetry có thể đảo thứ hạng. Điểm cao không chuyển thành phần trăm giảm loss.

| Phương án | Tiềm năng35% | Generalization25% | Evidence20% | Trước G2 15% | A/B 5% | Tổng /5 |
|---|---:|---:|---:|---:|---:|---:|
| **H1. AHU pressure trim-and-respond, xét flow cap** | 4 | 4 | 3 | 4 | 4 | **3,80** |
| **H2. Phối hợp SAT–recirculation theo nhu cầu nhiệt** | 4 | 4 | 3 | 3 | 3 | **3,60** |
| **H3. Water-pressure reset, giữ water-temperature Base** | 2 | 4 | 3 | 5 | 4 | **3,25** |

Potential của H1/H2 do có thể đổi cả comfort và energy/carbon, không phải dự đoán gain4/5. Generalization đánh giá dựa vào state/demand thay ID. Evidence chỉ 3 vì mới có physical mechanism và component export, chưa có actuator causal trace. H3 dễ triển khai một biến nhưng chưa biết pump share nên potential thận trọng. Mapping/handoff chưa giải quyết sẽ giảm feasibility H1/H3; không vì điểm bảng mà bỏ qua gate.

### H1 — AHU pressure trim-and-respond

- **Vấn đề:** Khi Base đã bật AHU, áp suất theo |u| gắn với SAT, không trực tiếp theo demand của các zone/giới hạn flow. Có thể thổi quá mạnh khi đã cap hoặc chưa phù hợp nhu cầu còn lại. Nếu mean error=0 làm Base tắt AHU, C chỉ sửa áp suất không bật được thiết bị: đây thuộc scheduling B và phối hợp A/B/C, không phải lợi ích được nhận cho H1 pressure-only.
- **Cơ chế/bằng chứng:** q∝√p, P∝Qp; flow cap làm p tăng không nhất thiết thêm nhiệt. Source chắc chắn; Fairbanks energy/carbon cao và flow chạm20 là dấu hiệu nghiên cứu, chưa xác minh pressure wastage.
- **Input features:** current/past zone Kelvin, bands/schedule hợp lệ, AHU–zone mapping, A-requested damper/reheat, actual damper readback, AHU flow/fan-speed/pressure/run telemetry, Base continuous. Không dùng hidden capacity, p_design, future ΔT hoặc ID. Phải phân biệt A-requested van cùng bước và actual van bước trước.
- **Output:** chỉ verified AHU pressure slots; giữ SAT/recirc/water/A/B nguyên bản.
- **Thuật toán:** vòng feedback chậm có deadband/dwell: trim từng bước nhỏ khi nhu cầu thấp hoặc có dấu hiệu flow cap và comfort đủ dự trữ; respond khi nhiều zone còn lệch, demand cao và nhiệt không phục hồi. Không mặc định mọi cold zone cần tăng p: khí cấp lạnh có thể làm tăng cooling load. Guard cold/hot mode, rate limit và fallback Base nếu telemetry/mapping không đủ. Không tích phân kéo dài khi plant không chạy.
- **Tham số:** pressure multiplier/bounds theo metadata, trim/respond step, quantile demand, error margin, dwell, recovery threshold. Bản đầu chỉ một cấu hình bảo thủ, không grid lớn trước G2.
- **Rủi ro:** tăng p có thể làm phòng lạnh thêm; giảm p mất heat/ventilation; sensor pressure có floor, speed có thể là proxy không đầy đủ; Base water reset vẫn dùng effort trước C; B bật sau C.
- **Bác bỏ:** không giảm mean official loss trên đủ 5 case, hoặc vi phạm comfort/worst-case guard đã khóa; phần tiết kiệm bị comfort bù hết; liên tục fallback vì thiếu mapping/input. Nếu p giảm mà flow/energy không đổi ở trace hợp lệ, cơ chế tiết kiệm chưa được chứng minh.
- **Paired comparison:** `Base` vs `Base+C(H1)`, A/B off,5×8640 mỗi phía; chẩn đoán pressure/flow/speed/error và components. Bản thử đầu chỉ kỳ vọng authority áp suất ở bước Base đã ON; không ghi nhận khả năng cứu tình huống mean triệt tiêu khiến Base OFF. Sau interface A review, kiểm tra riêng `Base+A` vs `Base+A+C(H1)` đủ 5×8640; không coi kết quả member_a cũ là nhánh A cùng revision.

### H2 — Phối hợp SAT và recirculation

- **Vấn đề:** trộn gió ngoài và cooling ceiling có thể tạo cold inlet cần reheat, hoặc dùng chiller trong khi ngoài trời đủ lạnh. Base đã có economizer nên đóng góp phải vượt cơ chế đang có.
- **Cơ chế/bằng chứng:** Tmix tuyến tính theo r; SAT chỉ cắt nhiệt khi dưới Tmix; tăng r giảm exhaust bill nhưng mất free cooling. Source chắc chắn, chưa có trace đo simultaneous cooling/reheat hay recirc plateau trong các case.
- **Input features:** zone temperature/bands và A valve/damper demand theo AHU; outdoor sensor đã giải chuẩn đúng field; Base SAT/recirc và legal flow/run readbacks; history để lọc nhiễu. Return proxy từ zone được gắn uncertainty, không dùng exact simulator mixing hoặc room areas ẩn.
- **Output:** SAT và recirculation slots; pressure/water giữ Base trong ablation đầu.
- **Thuật toán:** mode/demand-aware supervisor nhỏ: khi heating chiếm ưu thế, tránh tăng cơ học cooling/reheat và giữ recirc trong giới hạn có tác dụng; khi cooling, cân đối free cooling với exhaust theo mô hình rút gọn, giữ cold-zone guard. Dùng mô hình mixed-air để giới hạn/đề xuất, không giả định nó là actual stream đo được. Khi Tmix proxy dưới SAT, nâng SAT tiếp không có authority; fallback thay vì đuổi lệnh.
- **Tham số:** demand aggregation quantile, SAT offset/rate limit, khoảng r hữu hiệu từ contract được review, cold-zone margin, deadband chuyển mode, hysteresis. Constants COP/η từ source phục vụ phân tích, không đọc thiết bị ẩn tại inference.
- **Rủi ro:** return proxy khác flow-weighted actual, outdoor cực lạnh gây overshoot, một AHU có zone nóng/lạnh trái dấu, thông tin nước Base tính trước thay SAT; tương tác van A và schedule B mạnh hơn H1.
- **Bác bỏ:** không cải thiện đủ suite; comfort Denver/Phoenix xấu dù cooling/fan giảm; lệnh thay đổi chủ yếu trong plateau; không hơn Base economizer sau ablation cùng điều kiện.
- **Paired comparison:** `Base` vs `Base+C(H2)` đủ 5×8640 mỗi phía; SAT-only và recirc-only là ablation full5 nếu main candidate có tín hiệu và còn budget, không suy gain từ smoke. A/B-on acceptance dùng cùng A/B revision ở hai phía sau handoff.

### H3 — Water-pressure reset độc lập

- **Vấn đề:** Base đặt p_water20 bar khi có bất kỳ AHU active, không theo mức mở van nước. Cooling-only hoặc ít heating có thể không cần pressure đó; zero total valve đã tự cho flow 0 nên không có pump saving khi flow vốn0.
- **Cơ chế/bằng chứng:** fixed valves cho flow∝√p và pump power∝p^1.5; coil saturation có thể làm nước thêm không thêm heat. Source chắc chắn, chưa đo pump share hoặc tỷ lệ coil saturation nên đánh giá potential thấp hơn.
- **Input features:** legal observed/requested reheat valve, cold error/bands, HWS pressure/run, Tw sensor và Tw requested để biết lag; topology và Base water-pressure action. Không dùng heating_request_count làm effective heat demand, không lấy Kv/tank/discharge cap nội bộ làm input.
- **Output:** chỉ verified HWS pressure slot; giữ water-temperature reset Base để không đổi hai yếu tố cùng lúc.
- **Thuật toán:** pressure trim khi ít heat demand, nhiều zone đã đủ nhiệt và sensor ổn định qua dwell; respond khi cold kéo dài kèm van mở cao, có fallback nếu Tw đang lag hoặc không đủ dữ liệu. Rate limit, reset state, tránh chase pressure khi pump OFF. Tăng p không được coi là cách duy nhất xử lý cold error.
- **Tham số:** minimum fraction trong bounds, valve quantile, cold threshold, trim/respond step, dwell, water-lag tolerance.
- **Rủi ro:** hạ p mất reheat và tăng fan runtime/gas; pump share có thể quá nhỏ; van cao do airflow thiếu; pressure sensor là setpoint proxy; hidden coil cap.
- **Bác bỏ:** mean/worst comfort tăng vượt guard, pump saving không đủ bù gas/fan, hoặc không đo được lợi ích trên đủ 5 case. Không kết luận bằng ratio p^1.5 đơn lẻ.
- **Paired comparison:** `Base` vs `Base+C(H3)` đủ 5×8640 mỗi phía, A/B off; chỉ p_water khác. Sau bàn giao A, lặp `Base+A` vs `Base+A+C(H3)` vì van A quyết định water demand. Có lợi rồi mới đề xuất phase water-temperature riêng, ngoài C04 này.

Không đề xuất water integral, thay PID gains A/B hoặc một model ML lớn như phương án thứ tư. Water reset đã có trong Base; nếu phát triển sau phải chứng minh contribution khác Base, tách khỏi lịch sử integrator trong docstring chưa có receipts độc lập ở checkout.

## 10. Thiết kế kiểm chứng và đề xuất chạy simulator — CHƯA THỰC HIỆN

### 10.1 Cách so sánh H1/H2/H3

- Khóa Base code, module revision/config/flags, manifest exact5, assets/weather hashes, reset state, time step300 s, episode8640, dependency/thread/runtime và random seed. Default occupancy source seed17321; cùng seed chưa đủ nếu nhánh logging tạo thêm RNG draws. Không thêm query occupancy để ghi log. Không dùng future labels hoặc fit trên building đánh giá.
- Đối chứng chính để nhận diện C là cùng Composer/config, chỉ đổi enable_c; all-off identity đã có synthetic evidence. Direct Base runtime parity còn cần smoke duyệt riêng. Không so candidate mới với shipped baseline_returns lịch sử.
- Candidate chỉ ghi slots C được xác minh, không cast/clip che lỗi ở Validator; module off trả y hệt action upstream; giữ reset và copy contract. Không cần mở rộng Composer/test suite khi chưa có vấn đề cụ thể.
- Một cấu hình được chọn trước theo physical reasoning; không tối ưu chỉ Fairbanks. Nếu tuning, khóa validation theo building, ghi mọi trial và tách training/calibration khỏi đánh giá. DEV-SMALL đã dùng lựa chọn nghiên cứu nên không gọi là unseen final; holdout đóng.
- Tính từng `ΔL_s=L_candidate-L_base`, mean/worst, wins/losses, component deltas, occupied comfort severity và runtime. Năm case là tập development nhỏ, không suy p-value/generalization guarantee hay chọn vài case thắng để báo.
- Đề xuất guard trước khi chạy: mean ΔL<0; mọi case không tăng quá `max(0.001,0.02*Lbase_s)`; mean và worst-case comfort contribution không xấu. Đây là **tiêu chí nghiên cứu đề xuất để người dùng review**, không official rule, không sửa sau khi xem kết quả. Full artifacts phải finite/đủ membership/đủ bước/provenance; nếu thiếu ghi INCOMPLETE, không tính mean suite hợp lệ.
- Khi A/B bật, so hai phía có cùng A/B; thêm startup transitions và cold/hot tails. Gain Base+C không tự chứng minh gain Base+A+B+C.

### 10.2 Đề xuất smoke compatibility trên Composer hiện tại

**Research question:** source Composer đang audit có chạy với simulator/metadata thật và giữ direct PID-water parity khi flags off không?

**Cấu hình đề xuất:** train_1/fairbanks_1,288 bước, flags A/B/C off, direct PID-water độc lập làm shadow trên cùng obs; simulator chỉ step một action sau khi so. Dùng API loader/evaluator hiện có qua harness local, không sửa official hoặc shared runner.1 worker,1 thread; timeout180 s, tổng wall budget300 s gồm import/khởi tạo. Đây là trần ngân sách đề xuất, không dự báo runtime.

**Nghiệm thu:** đủ 288; mọi action hợp lệ/finite; byte equality từng bước; không input mutation hoặc action rejection; log source/config/hash/seed và thời gian thực. Failure dừng và giữ evidence; không tự sửa code ngoài phạm vi. Kết quả chỉ compatibility, không dùng smoke reward để xếp hạng.

**Trạng thái: NOT RUN, cần người dùng duyệt trước.** Không suy test synthetic81 hoặc smoke cũ thành bằng chứng run này.

### 10.3 Nếu người dùng chọn C05 và duyệt full experiment

Research question: một H được chọn có giảm official DEV-SMALL loss so cùng Base mà giữ comfort guard không? Baseline5 và candidate5, mỗi job8640 ⇒86.400 simulator steps.1 worker/thread; đề xuất cap1800s/job và4 giờ toàn batch, dừng khi vượt budget. Runtime của năm case hiện chưa đo trên môi trường này; có thể INCOMPLETE nếu ngân sách không đủ, không bỏ case để ép đủ mean.

Dữ liệu chi tiết cần ghi trước: request normalized/native, legal actual readbacks và trạng thái ON/OFF, zone error/band/occupancy đúng interval, reward components, diagnostic fan/AC/pump/gas rates nếu evaluation instrumentation đã được B duyệt. Diagnostic có thể dùng nội bộ simulator offline để giải thích nhưng không đưa vào policy inputs; instrumentation không được đổi numerical path/RNG. Thu này là đề xuất sau duyệt, không thực hiện trong C04.

## 11. Kết quả kiểm tra C04 và phần bàn giao

VERIFIED FROM SOURCE / số học hôm nay:

- Đọc tĩnh30 config, cùng5 native ranges; pressure role mapping xác minh từ tuples ở cả 30, đối chiếu thêm dictionary lịch sử hai building. Không tạo metadata runtime mới.
- Kiểm đủ 15 export entries và exact5 identities mỗi policy; tính lại loss/component means. Component residual tối đa1,23e−6.
- Kiểm ba CSV Fairbanks mỗi file8640 dòng, finite, time interval300 s, alignment và reward sum; formula residual mỗi bước tối đa9,54e−8.
- So official source đã đọc với upstream không khác; kiểm footprint trước/sau để bảo toàn code và dữ liệu. Chi tiết hashes/scripts/checks lưu trong bộ bằng chứng local, không đưa raw logs vào Git.

Không chạy test suite, test mới hoặc simulator vì thay đổi chỉ tài liệu; số81/279/34 của Task4 là bằng chứng đã review trước đó, không phải kết quả mới C04. Không mở rộng Composer. Không có score cải tiến C05, Kaggle run, mới fit model hoặc owner signoff.

Giới hạn ảnh hưởng quyết định: thiếu causal trace và producer receipts; actual SAT/return observability hạn chế; pressure name↔slot trên unseen chưa có binding đầy đủ; B final intent chưa có trong ctx; A/B thật chưa integration. ASHP source có nhưng30 config local dùng boiler: không suy model boiler hay COP có thể dùng nguyên cho mọi building ẩn. Trong ASHP hiện COP theo ambient, không có leaving-water-temperature dependence để khẳng định giảm Tw làm tăng COP.

Việc tiếp theo sau người dùng review: chọn một H và thống nhất mapping/handoff với A/B, duyệt smoke nếu cần; sau đó mới lập plan C05 tối thiểu và khóa tiêu chí full comparison. Mục đích là biến một cơ chế vật lý có lý thành thay đổi nhỏ có thể quy được nguyên nhân và bác bỏ bằng dữ liệu trước G2 **05/12/2026**.

## 12. Đọc code để kiểm soát quyết định

Không cần đọc từng dòng. Đọc theo thứ tự sau, mỗi file trả lời một câu:

1. `evaluate.get_action_indices/create_building_meta_data`: slot nào có quyền điều khiển và metadata thực có gì? [S1]
2. `BoundedActionNormalizer.setpoint_value/agent_value`, `StandardScoreObservationNormalizer._get_normalization_constants`: action/sensor đang mang đơn vị gì? [S2]
3. `AirHandler.get_mixed_air_temp/get_supply_air_temp/compute_intake_fan_energy_rate`: tại sao SAT cao chưa chắc sưởi được và fan tốn điện thế nào? [S3]
4. `Vav._compute_flow_rate_demand/_reheat_effectiveness/compute_reheat_energy_rate`: áp, van và dòng khí ghép nhau ở đâu? [S4]
5. `HotWaterSystem._calculate_flow_rate`, `WaterPump.compute_pump_power`, `Boiler.apply_heat_draw`: nước thực thay đổi thế nào và điện/gas được tính ra sao? [S5,S6]
6. `PIDWorstZonePolicy.get_action`, `PIDEconomizerPolicy._ahu_error/_recirculation`, `PIDWaterResetPolicy.get_action/_water_fraction`: phần nào Base đã làm rồi? [S7]
7. Reward `compute_reward`, scorer `main`: improvement được đánh giá bằng gì? [S8,S12]
8. `PolicyComposer.get_action`, `ActionValidator.validate_update`: C nhìn được gì trước B và được sửa gì? [S14]

## 13. Nguồn kiểm chứng

Các vị trí dòng tham chiếu thuộc SHA đầu tài liệu; link tương đối để đọc trong repo. Simulator source là mô hình competition, không phải kết luận thực địa về mọi HVAC.

| Ref | Source và function/vị trí trọng tâm |
|---|---|
| S1 | [evaluate.py](../smart_buildings/evaluate.py), `get_action_indices`308–341, `get_action_normalization_metadata/create_building_meta_data`408–470; [environment.py](../smart_buildings/smart_control/environment/environment.py)518–526,1218–1254; [hybrid_action_environment.py](../smart_buildings/smart_control/environment/hybrid_action_environment.py)132–194. |
| S2 | [bounded_action_normalizer.py](../smart_buildings/smart_control/utils/bounded_action_normalizer.py), `setpoint_value/agent_value`66–113; [observation_normalizer.py](../smart_buildings/smart_control/utils/observation_normalizer.py), exact lookup48–55, transform57–87. |
| S3 | [air_handler.py](../smart_buildings/smart_control/simulator/air_handler.py), clamps200–203, sensor224–225, pressure 228–243, mixing257–290, energy325–399. |
| S4 | [vav.py](../smart_buildings/smart_control/simulator/vav.py), defaults 46–80, command setters214–235, airflow238–290, coil296–413, update_settings454–496. |
| S5 | [hot_water_system.py](../smart_buildings/smart_control/simulator/hot_water_system.py), reset157–166, run208–220, counts243–256, flow 332–364; [pump.py](../smart_buildings/smart_control/simulator/pump.py), power73–88, pressure conversion90–152. |
| S6 | [boiler.py](../smart_buildings/smart_control/simulator/boiler.py), defaults 39–52, active mode 86–99, tank update138–179, energy253–312, loss 314–362. |
| S7 | [pid.py](../smart_buildings/baselines/pid.py), PID defaults 44–54, mapping101–147; [pid_plus.py](../smart_buildings/baselines/pid_plus.py), sensor flag77–97, control 184–259, mean/economizer290–350, water policy425–590. |
| S8 | [base_setpoint_energy_carbon_reward.py](../smart_buildings/smart_control/reward/base_setpoint_energy_carbon_reward.py), comfort69–118, electric/gas132–179; [setpoint_energy_carbon_regret.py](../smart_buildings/smart_control/reward/setpoint_energy_carbon_regret.py), normalization197–313, reward333–344. |
| S9 | [simulator_flexible_floor_plan.py](../smart_buildings/smart_control/simulator/simulator_flexible_floor_plan.py), step281–508, return693–756, reward760–837. |
| S10 | [DEV_SMALL_RESULTS.json](DEV_SMALL_RESULTS.json), aggregates/rows1–455; [data_dictionary_fields.csv](data_dictionary_fields.csv); [data_audit_checks.json](data_audit_checks.json). |
| S11 | [Representative config](../smart_buildings/training_scenarios/building_train_1/fairbanks_1/config.gin), HVAC143–245, reward294–312, action normalization318–373, observation411–475, tuples517–542. Static audit đọc thêm 29 config thuộc public training_scenarios. |
| S12 | [score_leaderboard.py](../score_leaderboard.py), metric3–16,8640 constant68–71, flat mean 166–180. |
| S13 | [scenario_generator.py](../smart_buildings/smart_control/utils/scenario_generator.py), tracker1714–1758. |
| S14 | [composer.py](policy/composer.py), `reset/get_action`; [action_validator.py](policy/action_validator.py), `__init__/validate_update`; [zone_controller.py](policy/zone_controller.py), `adjust`; [run_batch.py](../team_tools/run_batch.py), bootstrap42–52; [compare_bases.py](../team_tools/compare_bases.py)17–19. |
| S15 | [baseline_returns.json](../baseline_returns.json); [benchmark_checks.json](benchmark_checks.json)61–76; [base_lock.yaml](../configs/base_lock.yaml); [local C summary](../results/c01_full/building_train_1/fairbanks_1/pid_water/summary.json) và ba CSV cùng thư mục. Raw nằm local; Git history chỉ dùng read-only. |
| S16 | [randomized_arrival_departure_occupancy.py](../smart_buildings/smart_control/simulator/randomized_arrival_departure_occupancy.py), seed190–200; [air_source_heat_pump.py](../smart_buildings/smart_control/simulator/air_source_heat_pump.py), sensor122–125, electric/COP151–205. |

## 14. Hai câu hỏi kiểm tra hiểu

1. AHU đang ON, khí hỗn hợp288,4 K. Nếu tăng SAT từ 295 K lên 305 K, khí vào VAV có nóng hơn không? Muốn biết nhiệt thực tới phòng, còn phải xem những đại lượng nào?
2. Hạ áp từ 1000 xuống 500 Pa có thể giảm điện quạt mạnh. Vì sao vẫn phải chạy paired comparison đủ 5×8640 bước và xem cả Comfort, thay vì kết luận ngay từ công thức p^1.5?
