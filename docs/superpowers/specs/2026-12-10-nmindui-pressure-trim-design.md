# R04: giảm áp AHU có bảo toàn lưu lượng — thiết kế và protocol khóa

Ngày10/12/2026. Base c8e58b7, branch codex/nmindui-diagnostics, checkout độc lập
do user chọn. User giao kiểm cost proxy,
chọn một cải tiến, chạy đối chứng R01, và chỉ tích hợp khi có evidence cải thiện;
yêu cầu mới bổ sung review phương hướng teammate trước khi chọn.

## So sánh và lựa chọn

- d3513a3 / docs/heattrim-v2-upgrade-plan: H0–H3 là roadmap dài hạn; nhiều cơ chế
  mỗi bậc không tách được đóng góp. H0/H1/H3 không có H2 không đo riêng hiệu quảH3.
  Chạy H0 trong cùng checkout đang sửa vi phạm frozen source. building0500 đã là
  development; forecast-MAE Ridge không cùng metric với controller loss.
- ac3e07c / feature/thermoshift-energy-opt: có code5flags và6tests (đã chạy lại6pass),
  chưa full benchmark. exact_tou_dispatch gộp fuel ratio, comfort weighting,
  economizer grid, pump proxy, pressure trim; không dùng như một ablation đơn.
- Chọn R01 + một can thiệp áp suất bảo toàn lưu lượng. Ý tưởng p_exact từ teammate;
  nhóm sửa để bảo toàn **mọi zone**, không chỉ zone active, rồi kiểm bằng paired
  experiments. Không nhận static-pressure reset là thuật toán mới trong ngành.

Cost-proxy audit đã tìm ratio1.9 cố định khác marginal-input-fuel ratio1.81–2.35.
Nhưng gas phụ thuộc tháng, điện phụ thuộc holiday và giờ reward sau advance;
không có live month/holiday trong interface để gọi TOU hiện có là exact.
Pump proxy nhánh ac3e07c thiếu Kv0.108 trong đổi want sang volumetric flow ở case
đơn giản; không bật whole layer để tránh gộp sai lệch đó vào thử nghiệm này.

## Can thiệp duy nhất

R01 vẫn chọn ON/OFF, supply temperature, recirculation, conductance và coil.
Với plan ON ở áp suấtP và damper native d_i của mọi zone cùng AHU:

    m = max_i d_i
    P_new = max(PRESSURE_FLOOR, P * m**2)
    d_new_i = d_i * sqrt(P/P_new)

Khi P_new<P, đổi đúng pressure/damper. Giữ nguyên conductance/supply/coil/miss;
quan sát/observer/load/mass, schedule/occupancy, grid, water/pump/valve và weights
đều giữ R01. OFF/floor/fully-open anchor không đổi. Theo công thức VAV công khai
F_i=d_i*Fmax_i*sqrt(P/Pdesign), mọi flow được giữ; fan W=F*P/eff giảm ở fixed flow.
Đây là dự đoán vật lý, chưa phải gain simulator. Float32 và ngưỡng điều khiển có
thể làm trajectory lệch; phải đo đúng cùng scenario và phân tích từng ca.

## Giao diện

Tạo team/research/nmindui_20261209/pressure_trim.py:
- trim_pressure(pressure_pa:float,dampers:np.ndarray,*,floor_pa:float=200.0)
  -> tuple[float,np.ndarray]; pure, không sửa input, output array copy.
- Team3FlowPreservingPressurePolicy(Team3HeatBalancePolicy), name=team3_flow_pressure_r04,
  constructor(building_meta_data,action_spec=None,*,pressure_trim_enabled=True).
- Override _dispatch để gọi super rồi sửa bản sao plan chỉ2field. Disabled trả
  nguyên đường R01, bit-exact; reset xóa counters, giữ reset/fresh parity.
- experiment_diagnostics thêm on_plans,eligible_plans,trimmed_plans,
  modeled_fan_Wh_before/after và max_flow_relative_error. Đây là modeled, không
  gán là realized meter. Không đổi R01 source/policy.py/__init__/notebook.

## Ràng buộc

- Python3.12, NumPy2.0.2/Numba0.60.0 theo lockfile; không thêm dependency.
- Không sửa smart_buildings, score_leaderboard, uv.lock, model/dataset/holdout/R01.
- Inference chỉobs/metadata hiện tại/quá khứ; không hidden month/IDs/state/API.
- Continuous float32[-1,1], discrete int32{0,1}, obs bất biến, reset/fresh match.
- Chỉ pressureAHU và damper của AHU đó thay; water/valve/SAT/recirc/discrete giữ.
- Native flow kiểm cảzone inactive, actual encoded float32: rtol2e-6,atol1e-8m3/s.
- Một worker/thread; no overwrite, no automatic retries; receipt/source/input pins.

## Kiểm chứng trước full

Fixture độc lập kiểm P800,d=[.2,.5]=>P200,d=[.4,1.0]; all-zone flow và fan giảm.
Kiểm OFF/Pfloor/maxd1 no-op; invalid finite/bounds; normalized real metadata,
variable AHU layout, input immutability, flag-off identity, reset và fallback.
Activation smoke288 trên Fairbanks, Denver và Phoenix: cần trimmed_plans>0 ở ít nhất1ca,
không guarded step và source drift. Smoke chỉ là wiring/activation, không gain.
Nếu cả3không có activation, giữ kết luận insufficient opportunity, không chạy
full-suite mù. Trước khi có outcome, đã kiểm cấu hình: cả3 bắt đầu Chủ nhật06:00,
288bước kết thúc Thứ hai06:00; cửa sổ này có thể chưa có tải occupied.

**Bổ sung protocol trước outcome (10/12):** nếu cả3 smoke không kích hoạt và đều
hợp lệ, chạy đúng một paired **Denver diagnostic probe 8640bước**, CLI scenario
building_train_2/denver_8. Chọn khí hậu ôn hòa đã khai báo để bao phủ ngày làm việc;
không đổi policy, config, scoring hay gates. Cap1200s/arm,2400s/probe,1worker,
0retry, prefix mới. Đây là một cặp diagnostic, không phải full-suite, mean=null.
Nếu probe có trimmed_plans>0, guard0 và pins hợp lệ, được chạy full10arm theo
protocol dưới; nếu không thì dừng, giữR01 và báo giới hạn. Probe được báo riêng,
không trộn subset vào mean hay nhận lần lặp là thêm sample độc lập. Full-suite
nếu chạy dùng prefix mới và lặp lại Denver như mọi ca, không chọn kết quả tốt hơn.
Full-budget14400s không đổi; probe là budget bổ sung tối đa2400s đã khai báo.
Không đổi sang5flags hoặc tuning sau khi xem outcome.

## Full đối chứng và gate tích hợp (chốt trước kết quả)

R01 key team3_heat_balance_r01 và R04 key team3_flow_pressure_r04; cùng frozen
sourceSHA/config/packages. Roster5ca trong configs/benchmark_manifest.yaml dev_small:
train1/fairbanks1,train2/denver8,train4/phoenix8,train5/atlanta6,train7/singapore6
(tên đầy đủ trong manifest). Mỗi ca8640bước; chạy từngscenario, baseline rồicandidate.
Budget14400wall seconds, tối đa1800s/case,1worker/thread,0retry. Không bỏ ca xấu.

Primary loss=mean_s(abs(return_s/8640)); deltaR04−R01 âm là tốt. Báo đầy đủ5rows,
weighted comfort/cost/carbon, actual fan/meter nếu có, runtime và pressure counters.
Mean chỉ khi đủ10arm, đúngroster/steps, finite, no fallback và provenance hợp lệ.
Weighted comfort/cost/carbon được chia horizon, cùng thang per-step loss; tổng
components khớp abs(return/steps) với atol1e-8,rtol1e-10. Raw reward residual chỉ
là diagnostic vì protobuf ghi reward và components bằng float32 độc lập.

Eligibility tích hợp: relative mean loss giảm>=0.1%; mỗi ca total-loss regression
không vượt1e-7 absolute; mỗi ca weighted comfort-loss tăng không quá1e-6 absolute;
activation>0 và source/contract/reset đều đạt. Gain nhỏ hơn vẫn báo đúng nhưng
chưa promote. Thiếuca=>INCONCLUSIVE, mean=null; gain/guard trượt=>KEEP_R01.
Không dùng chữ statistical significance cho deterministic repeated same scenario.
Không sửa gate sau khi xem kết quả. R04 vẫn research, không đổi default/Kaggle
notebook hoặc submit tự động. User/team chỉ chọn release sau evidence.

## Đóng góp và giới hạn

Kế thừa: toàn observer/dispatch/occupancy của nmindui Apache2 + R01 reset.
Teammate: ý tưởng pressure tightening trong ac3e07c. Nhóm: ràng buộc all-zone-flow,
implementation độc lập nhỏ, physical/encoded-action tests, benchmark có nguồn,
phân rã gain/regression. AI trợ lập trình/kiểm chứng phải ghi thật, không tự gán
người nào tự viết mọi dòng, giờ công hay phát minhML. HeatTrim/Ridge lịch sử được
trình bày riêng; không nhận DEV-SMALL đã xem là unseen, không mở frozenholdout.
