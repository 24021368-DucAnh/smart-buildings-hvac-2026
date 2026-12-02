# C05 — Triển khai H1b và giải thích thuật toán

Ngày thực hiện: **02/12/2026**. Người dùng đã chọn H1b và cho phép triển khai. Việc chạy simulator, tuning và thao tác Git/Kaggle cần được duyệt riêng. Thuật toán hiện là giả thuyết đã có code, chưa có bằng chứng cải thiện điều khiển.

Nền Git: `101033c46aeb72a358b24c7f59071daea2604068`. Module/test mới là thay đổi local; receipt kiểm thử lưu SHA256 riêng, không gán ngược code mới vào commit nền. PID-water official và mọi source A/B/Composer/Validator/runner/simulator/scorer giữ nguyên. Source official được kế thừa theo Apache-2.0. C phụ trách triển khai H1b, kiểm thử và tài liệu.

## 1. Phạm vi triển khai

- [module_c.py](policy/module_c.py): `AdaptiveStaticPressureController` và resolver binding local. Tận dụng file C rỗng hiện có; chỉ pressure AHU đã xác minh từ named records mới được ghi.
- [test_module_c.py](../tests/test_module_c.py): unit/contract tests với dữ liệu tổng hợp, thêm đối chiếu dictionary runtime lịch sử. Dùng thư mục tests đang auto-discover; giữ nguyên empty `team/tests/test_c.py` và pytest.ini.
- README, PROJECT_KNOWLEDGE, report_c cập nhật quyết định, kết quả và giới hạn. Tài liệu này là bản bàn giao để kiểm tra phần mã thay đổi trước simulation.

Không thêm dependency, config YAML, registry framework, wrapper evaluator hoặc thay đổi API Composer. Bốn parameters lưu trong constructor; receipt tương lai cần pin resolved config. Chưa chuẩn bị notebook hoặc submission.

## 2. Mapping: local đã làm gì, Kaggle còn thiếu gì?

**VERIFIED FROM SOURCE:** `create_building_meta_data()` chưa có ordered action-name binding đầy đủ. `pressure_indices` còn chứa HWS và unknown continuous fields. Không dùng danh sách này để cấp quyền chung, không lấy K slot đầu/slot cuối hoặc index của training building.

`resolve_local_pressure_bindings(metadata, action_spec, action_records)` nhận records có `device_id`, `setpoint_name`, `setpoint_type` như public action-record API local. Resolver:

1. Dùng Validator hiện có kiểm cấu trúc metadata/spec; tách continuous/discrete bằng loại field thực.
2. Đếm index riêng từng nhóm; **record.idx mixed không được coi là continuous index**.
3. Kiểm count, duplicate, role indices và zone action mapping.
4. Match exact AHU static-pressure field cùng SAT/run field và topology zone hợp lệ; loại HWS/unknown khỏi output bindings.
5. Kiểm normalization/native feasible bounds của đúng pressure field, kể cả action_spec là subset của normalizer range.

Có hỗ trợ AHU được bọc trong parent device và AHU device độc lập; không cố định số AHU/zone hoặc tên phòng. Với schema room_→VAV_ của starter kit, chỉ chuyển khi key thực tồn tại; không tự đoán mapping zone thiếu.

**Đường local-only:** config `local_action_records` phải do caller lấy từ public API/corpus nguồn đáng tin và giữ provenance. Resolver kiểm **tính nhất quán**, không thể chứng nhận nguồn gốc của một list tự khai. Không có flag `verified=True` hoặc bảng index tùy ý để mở quyền. Raw training indices không có named records bị no-op.

Đối chiếu với dictionary runtime đã lưu của train1/train8 xác nhận binding đúng hai layout lịch sử, không khởi tạo environment hoặc chạy step mới. Đây chưa phải runtime compatibility hiện tại.

**UNKNOWN — deployment blocker:** chưa kiểm chứng ordered binding thực sự có trong Kaggle inference. Mặc định không đưa `local_action_records` thì C1 có empty slots, không thay đổi upstream, diagnostics `UNVERIFIED`. Khi có local named binding, scope ghi **LOCAL_ONLY**, tuyệt đối không tự nâng thành Kaggle verified. Nếu dùng đường local để nghiên cứu phải trình người dùng duyệt riêng; không dùng evaluator-only metadata để giả lập một solution Kaggle-compliant.

Helper trả binding để caller sau này truyền **cùng AHU-only pressure indices** vào Composer `verified_pressure_indices`; config module nhận action_spec thật để giải mã feasible bounds. Không sửa Composer. Source bounds/record semantics đủ local, chưa đủ giải quyết deployment blocker.

## 3. Bảng điều kiện ưu tiên đã hiện thực

Trước mọi điều chỉnh, C1 tạo independent copies cho hai mảng action. Không sửa obs/metadata. Feature inputs được đọc tại t, còn measured feedback ở obs_t phản ánh command trước.

| Ưu tiên | Điều kiện | Hành vi |
|---|---|---|
| 1 | C tắt | Hard fallback nguyên giá trị upstream; xóa state. |
| 2 | B bật, handoff chưa duyệt | Hard fallback `B_HANDOFF_UNRESOLVED`. B tắt không cản C hoạt động. |
| 3 | Mapping không có/sai | Không khai báo slot đó, giữ upstream; không tồn tại state thích nghi cho actuator chưa cấp quyền. |
| 4 | Feature bắt buộc lỗi/thiếu, unit/band/normalization không hợp lệ | Hard fallback AHU liên quan, xóa cả history không đáng tin. AHU khác vẫn có thể chạy. |
| 5 | Base OFF hoặc feedback chưa ON | Giữ upstream, reset thích nghi; chờ actual run feedback rồi warmup. |
| 6 | Base pressure nhảy >4gamma×span so call liền trước | Hard fallback `BASE_JUMP`, reset thích nghi và cập nhật mốc mới để không lặp mãi. |
| 7 | Heating shortfall>e_off hoặc reheat request/readback chưa quiet | RECOVER residual về0; nếu đang0 thì HOLD. Không tăng vượt Base để chữa heating. |
| 8 | Cooling demand lớn, SAT có hướng làm mát, reheat quiet và cap proxy hợp lệ chưa full | RESPOND. |
| 9 | Cooling demand lớn nhưng authority/cap không đủ hoặc chưa biết | RECOVER về0; nếu đang0 thì HOLD. |
| 10 | Dmax≤e_off, reheat quiet, chưa có observed floor chặn bước trim | TRIM. |
| 11 | Còn lại | HOLD residual cũ trên **Base hiện tại**. |

Các mode 7–11 còn phải qua warmup, dwell và update interval. Trường hợp safety/fallback1–6 được phép bỏ qua rate limit để trả quyền cho Base; lý do có trong diagnostics.

### Dwell khác update interval thế nào?

- Dwell: đếm số quan sát hợp lệ **liên tiếp cùng desired mode**. Đổi mode reset streak về1.
- Update interval: chỉ cho đổi residual ở call ON thứ M,2M,3M... tính từ lần reset/warmup.
- Mặc định M = 3: call 1/2 giữ residual0; call 3 mới có thể cập nhật nếu cùng điều kiện đủ 3 quan sát. Sau đó call 4/5 tiếp tục áp residual đã lưu, không TRIM liên tục.
- Nếu mode đổi ở call 5, đến call 6 tuy đúng lịch nhưng streak mới2 ⇒ HOLD; call 7 đủ dwell nhưng chưa đến lịch ⇒ HOLD; call 9 mới cập nhật nếu điều kiện vẫn đúng.

State/history vẫn được cập nhật mỗi call hợp lệ, kể cả OFF/startup/jump/fallback. Jump so **previous Base request**, floor so **previous issued command**; không trộn hai mốc.

## 4. Đặc trưng đầu vào và ý nghĩa vật lý

`_features()` gọi `_read()` giải chuẩn theo exact measurement metadata: `x_native=z*std+mean`. Lookup thiếu normalization dùng identity theo semantics source local đã kiểm; không áp giả định này như chứng cứ mọi server ẩn.

Với mỗi zone: `h_i=max(L_i−T_i,0)` và `c_i=max(T_i−U_i,0)` [K]. Hmax/Cmax giữ outlier, C90 dùng quantile0.9 cho cooling demand, fraction_out chỉ diagnostic. Nhiệt độ và band phải finite, Kelvin dương và L<U; cần đủ zones thuộc mapping, không tự điền zone bị thiếu.

Reheat quiet đòi requested valve sau A và readback hợp lệ cùng≤0.05. Thiếu readback không suy valve0. Cooling demand và cooling authority là hai predicates khác nhau: C90≥e_on hoặc Cmax≥2e_on mới là demand; SAT request phải thấp hơn mọi zone đang cần cooling ít nhất e_on mới là một guard authority. AHU chỉ cooling nên SAT cho upper bound khí cấp khi ON, không phải đo actual temperature.

Flow-cap proxy dùng AHU fan-speed fraction≥0.99 cùng flow sensor dương; không lấy hidden capacity. Thiếu flow/speed hoặc không có moving-air evidence thì cap status unknown, không positive RESPOND. Proxy trễ một bước nên không dùng riêng nó làm trigger TRIM. Không dùng VAV flowrate_setpoint vì đó là design max; không dùng heating_request_count hoặc luật damper cao⇒tăng áp.

Floor_seen đòi ON alignment và measured pressure lớn hơn **command thực phát trước** quá0.005span; target trim dưới plateau đó thì HOLD thay vì tích lũy residual âm. Không hard-code floor200 Pa làm property mọi building. Sensor áp có thể là setpoint proxy, không tự coi là đo hydraulic độc lập.

## 5. Công thức và hàm thực hiện

| Function | Công thức/trách nhiệm |
|---|---|
| `_normalization`, `_native` | `P=Pmin+(a−amin)/(amax−amin)*(Pmax−Pmin)`; đọc đúng field, kiểm bounds finite. |
| `_features`, `_read` | Giải chuẩn sensor; tính h/c/max/quantile, reheat quiet, run, cap, SAT authority. |
| `_choose_mode` | Bảng ưu tiên heating protection→cooling demand/authority→TRIM→HOLD. |
| `_update_residual` | TRIM −gamma; RESPOND +gamma; clip±rho; RECOVER từng gamma về0, không vượt zero. |
| `_emit_pressure` | `Ptarget=clip(Pbase+r*W,Plo,Phi)`; inverse qua normalizer đầy đủ; float32 được làm tròn vào miền hợp lệ. |
| `adjust` | Gate flags/startup/jump, counters, bounded output, history và diagnostics; chỉ write pressure bindings. |
| `reset`, `_empty_state` | Xóa state và statistics khi episode reset. |
| `get_diagnostics`, `_record` | Snapshot nhỏ và counters, không ghi file hoặc tích lũy trace vô hạn. |

`W=Phi−Plo` là feasible native span sau giao normalizer/action_spec. Inverse vẫn dùng Pmin/Pmax/amin/amax đầy đủ; không nhầm feasible span với native normalization nếu spec chỉ cho một subset.

### Bốn giới hạn khác nhau

1. **Correction bound:** ±rho×W, rho mặc định0.15.
2. **Correction update rate:** bước yêu cầu thông thường≤gamma×W khi tới lịch; gamma = 0.025. RECOVER cũng theo bước này.
3. **Pressure request bound:** target nằm trong feasible native/spec interval. Rounding float32 vào phía trong, không nới quyền actuator.
4. **Actual response:** còn floor, AHU cap, van, thermal dynamics; output valid không chứng minh actuator đã đạt target.

Sau khi phát float32, state được back-calculate bằng `(decode(emitted_action)−Pbase)/W`. Nếu chạm bound chỉ phát được20 Pa correction, không lưu50 Pa “nợ” để vòng sau dùng tiếp. Rate là correction, **không absolute pressure slew**: `ΔPC=ΔPBase+Δcorrection`. Hard fallback có thể trả correction về0 ngay và vượt rate bình thường; test riêng đường này. Giới hạn bước thường được kiểm ở độ chính xác float32: rounding có thể lệch rất nhỏ cỡ ULP so với phép tính số thực (ví dụ khoảng 50,00001 Pa thay50 Pa), không phải nới bound actuator hoặc một tham số tuning mới.

No-op/residual0 giữ nguyên byte upstream slot, không decode/re-encode hoặc ép Base sang floor. HOLD vẫn phát `Base_mới+residual_cũ`; chỉ bỏ ghi khi target bằng upstream **hiện tại**, không phải vì bằng command trước.

## 6. Một timestep: tính tay và code tổng hợp

Bốn zone band294–297 K, T=[297.10,297.08,297.06,297.04]K ⇒ Hmax0, Cmax0.10, C90≈0.094. Reheat0, máy ON ổn định, có binding local hợp lệ, cùng desired TRIM đủ 3 quan sát.

Base yêu cầu400 Pa, native range0–2000 Pa. gamma = 0.025, residual cũ0:

`correction=−0.025×2000=−50Pa`; `Ptarget=350Pa`; `a=2×350/2000−1=−0.65`.

Replay tổng hợp qua **chính class đã viết** ghi call 1/2 HOLD, call 3 TRIM, output float32≈−0.65 và pressure≈350 Pa. Sai số rất nhỏ do float32 được ghi đúng trong evidence local. Đây là unit-level arithmetic replay, không simulator/control-score experiment.

SAT/recirculation/nước/van/discrete giữ nguyên từng giá trị. Nếu bước sau weak cooling nằm giữa e_off/e_on, HOLD giữ−50 Pa quanh Base mới; ví dụ Base450 Pa ⇒ request≈400 Pa. Nếu thiếu nhiệt xuất hiện, RECOVER đưa residual âm về0, không tự tăng vượt Base.

## 7. State và hyperparameters

Mỗi AHU giữ residual fraction, ON age, update tick, desired vote/streak, previous Base request, previous issued pressure và ON alignment. Không có model hoặc zone integral mới; không state xuyên episode/building.

Bốn defaults đúng yêu cầu người dùng: e_on = 0.25 K, gamma = 0.025, rho = 0.15, M = 3; e_off=e_on/2. Constructor kiểm giá trị hữu hạn/hợp lệ. Chưa tuning. C06 chỉ được xét sau MVP được kiểm chứng và người dùng duyệt; không có Optuna/CMA-ES/search chạy trong C05.

Các guard fixed lấy từ design đã review: reheat quiet0.05, cap proxy0.99, floor tolerance 0.005span, Base jump4gamma×span. Không tự gọi chúng là calibrated hoặc tối ưu. M theo số calls; chỉ quy thành phút khi interface bảo đảm5 phút/step.

## 8. Diagnostics và cách đọc activation

Mặc định `diagnostics=False`; không log I/O theo timestep. Bật `diagnostics=True` để có counters; `trace=True` thêm **snapshot call gần nhất**, tối đa một row mỗi bound AHU, không append lịch sử.

- `detected_ahus`, `bound_ahus`, `skipped_ahus`: số cấu trúc/topology và binding tĩnh.
- `binding_scope`: LOCAL_ONLY hoặc UNVERIFIED, không bao giờ tự sinh KAGGLE_VERIFIED.
- `modified_timesteps`: số calls có ít nhất một pressure khác upstream.
- `modified_ahu_steps`: số lần AHU cụ thể có pressure khác upstream. HOLD có residual vẫn có thể tính là modified so Base.
- `modes`: số timesteps có ít nhất một AHU ở mode đó; cùng call có các mode khác nhau thì nhiều counters có thể tăng.
- `mode_ahu_steps`: tổng số AHU-step mỗi mode, tránh nhầm2 AHU TRIM cùng call thành 2 timesteps.
- `fallbacks`: các event theo reason; missing mapping tính theo AHU/call, global disable/B gate theo call; dùng reason/scope khi diễn giải, không gộp thành tỷ lệ vô nghĩa.
- Snapshot có Base Pa, correction Pa/fraction, requested Pa, mode/reason, floor/cap flags. Invalid data có thể không giải mã được Base pressure, ghi None thay vì bịa số.

Nếu modified_timesteps0 hoặc binding 0 thì chưa có bằng chứng tác động H1, dù loss bằng Base. Không lấy no-op làm ablation thành công.

## 9. Các quyết định khi triển khai

- Kaggle mapping chưa đủ bằng chứng: implementation có cách ánh xạ theo tên **local-only** và default fail-closed, không thêm schema Kaggle tự giả định hoặc boolean verified để cấp quyền.
- action_spec thật truyền qua config nội bộ module để tính feasible bounds; không đổi factory signature của Composer. Records chỉ là runtime input cho local research sau duyệt, không bảng index train.
- Snapshot helper nhận MappingProxy/tuples từ Composer mà không sửa các container. Phát hiện qua integration test, sửa ở Module C thay vì đổi Composer.
- Không tạo YAML/config adapter/runner wrapper khi B chưa review; bốn defaults nằm trong module, resolved runtime config phải được pin khi runner sẵn sàng.
- Bật diagnostics đếm riêng timestep và AHU-step; sửa nhầm lẫn này bằng test2 AHU cụ thể.
- Review phát hiện normalizer lỗi ở một AHU làm mất cả binding khác; đã thu hẹp exception handling theo từng AHU, không đổi global fail-closed cho record/spec contract.
- Giữ phần pressure controller nhỏ, không thêm heating positive response hoặc học online. Chưa biết những phần đó có lợi hay không.

## 10. Kiểm thử thực tế

**VERIFIED FROM EXPERIMENT — kiểm thử tổng hợp, không simulator experiment:**

- 45 test Module C đạt; targeted gồm module mới + Composer/Validator hiện có: **126 passed in 0.40s**.
- Regression cuối: **324 passed, 34 subtests passed**, 14 cảnh báo thư viện, pytest **84.33s**; wall tiến trình **85.375s**. Exit code0. CPU cho toàn suite và giờ lao động cá nhân chưa đo, không suy từ wall.
- TDD đã thấy test đỏ trước code: slice binding/TRIM5 failed; phần control 14 failed/25 passed; diagnostics 2 AHU bắt sai timestep; review normalizer per-AHU có 2 test đỏ trước patch.
- Kiểm tra kỹ thuật độc lập phát hiện lỗi phạm vi fallback normalizer; đã sửa tại Module C và xác nhận review patch không còn finding cần sửa. Kết quả kiểm tra kỹ thuật chưa thay thế xác nhận tích hợp của A/B.
- Sau review, normalizer lỗi ở một AHU chỉ skip AHU đó; test hai AHU xác nhận AHU hợp lệ vẫn TRIM. Kiểm tra global records/spec sai vẫn fail-closed.

Raw regression log và receipt/hash nằm trong bộ bằng chứng local. Code fingerprint cuối module_c: `bd1523d49de0a36f54346b84f9c2a4a7fb8e6f38f53633767155cfebaffc2a1c`; test_module_c: `a96e86dfe3b12c2880b3fdaf490059c73cebd4d658144255281e7f47c4d10087`.

Test dùng fixture với nhiều K/V, shuffled action/observation layout, HWS và unknown fields; named binding đối chiếu thêm dictionary runtime lịch sử hai building. Các chuỗi áp suất/feedback trong unit test là **tổng hợp**, không sinh bằng simulator. All-flags-off parity tái dùng các test PID-water stateful đã có trong targeted Composer suite.

Test `tests/test_staged_provenance.py` không chạy tự động vì fixture có git add/commit trong repo tạm; quyền đó vẫn dành cho người dùng. Không thay nội dung test này. Regression cũ được phép chạy, không mở experiment288/full mới hoặc Frozen Holdout.

## 11. Rủi ro và các điều kiện còn thiếu

- **UNKNOWN:** mapping Kaggle/unseen và schema/order guarantee. Chưa có quyền deploy một controller active bằng evaluator-only inputs.
- **UNKNOWN:** runner registry/config/source pin cho C1; cần B review bootstrap wrapper và hash config/binding, giữ compare_bases tương thích. Chưa sửa shared files.
- **UNKNOWN:** B-on startup handoff; MVP no-op khi B enabled. Base+C với B off đã có synthetic contract test, không đồng nghĩa combined controller thực đã nghiệm thu.
- **HYPOTHESIS:** residual control giảm official loss. Heating/mixed conservatism có thể khiến stress lạnh ít active; quan sát và fallback trễ/dao động có thể hạn chế gain.
- Cap/floor là proxy có điều kiện alignment; pressure request khác thermal response. Base Water reset vẫn dùng effort của nó, không tự cập nhật theo pressure C đã sửa.
- Receipt và per-actuator full trace cũ còn thiếu; không tái dùng baseline lịch sử như paired control khi provenance chưa khớp.

## 12. Đề xuất thí nghiệm cần người dùng duyệt — KHÔNG CHẠY

**Smoke research question:** module C1 chạy với metadata/obs thật, đúng ownership/flags và có activation hợp lệ không? Cần người dùng chấp nhận scope local-only nếu Kaggle mapping chưa xong và B đồng ý runner/provenance route trước.

Cấu hình đề xuất: train1/fairbanks1, E00 flags off shadow direct PID-water288 bước, sau đó E01 C on/B off288 bước. Nếu A chưa bàn giao thì A off. Dùng named records từ public API local, pin metadata/action-spec/records/config/source hashes.1 worker/thread,180 s timeout/job,10 phút ngân sách cho giai đoạn gồm startup/trace. Không sửa official evaluator. Chưa có runtime C1 đo trong simulator; ghi kết quả này NOT RUN.

Nghiệm thu: đủ 288, finite/valid action, không input mutation/rejection, E00 bit-exact action parity, chỉ pressure AHU được sửa ở E01, diagnostics có coverage/fallback rõ và interval/dwell đúng. Không bắt buộc phải TRIM ở bất kỳ thời tiết cụ thể để ép activation: nếu0 thì INACTIVE/thiếu evidence, xem trace trước. Smoke score không chọn thuật toán.

**Full research question:** E01 có giảm official loss trung bình so E00 mà giữ comfort/worst-case guard không? Cần duyệt riêng sau smoke.5 scenario DEV-SMALL exact membership×8640 mỗi cấu hình ⇒86.400 steps.1 worker/thread,1800s/job,4 giờ toàn E00/E01; timeout/budget cut ghi INCOMPLETE, không bỏ case.

Planning từ B historical15 lượt chạy đầy đủ: trung bình450.607s/job, E00/E01 khoảng 75.1 phút chỉ là ước lượng khác máy/policy. Không dùng thành cam kết runtime C1. Cập nhật ước lượng bằng smoke runtime thực trước full, không tự tăng budget. Đề xuất guard C04 giữ nguyên để người dùng review: mean delta<0, per-case regression không quámax(.001,2%Lbase), mean/worst comfort không xấu. E03/E04 chỉ sau A interface và pin cùng revision; C06/E02 duyệt riêng, không tune holdout.

Việc tiếp theo: người dùng review diff/logic và quyết định có cho một local-only smoke hay cần ưu tiên giải mapping Kaggle trước; phối hợp B về runner/provenance. Chưa ký thay owner hoặc gửi thông điệp cho B qua công cụ.

## 13. Hai câu hỏi kiểm tra hiểu

1. Base tăng 400→450 Pa khi C đang giữ correction−50 Pa và modeHOLD: C phải phát bao nhiêu? Vì sao không được vô tình trả lại450 Pa?
2. Controller ghi modified_timesteps0 và binding_scopeUNVERIFIED nhưng score bằng Base: điều đó chứng minh H1 hiệu quả không? Cần giải quyết gate nào trước khi diễn giải kết quả?
