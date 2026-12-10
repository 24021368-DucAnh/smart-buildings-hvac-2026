# Zone–Plant Preheat Implementation Plan — A/B/C đến hết 11/12

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A/B/C tự triển khai và kiểm chứng preheat phối hợp trên nền A, khóa code/thí nghiệm trước20:00 ngày11/12/2026 (Asia/Bangkok).

**Architecture:** Một context comfort dùng chung trong cửa sổ chuẩn bị60phút.
A giữ controller VAV; C nối context vào hook plant có sẵn; B chạy đối chứng bằng
runner/evaluator/scorer hiện có. Ba arm chung reset/hygiene, chỉ khác preheat.

**Tech Stack:** Python>=3.12, NumPy, pytest và dependencies hiện có; PowerShell.

**Spec:** [Thiết kế và hợp đồng khóa](../specs/2026-12-10-zone-plant-preheat-design.md).

**Execution:** Con người A/B/C triển khai theo owner bên dưới. Đây là kế hoạch,
chưa tạo các file Python/CLI mới và chưa chạy các lệnh dự kiến bên dưới.

## Global Constraints

- Python >=3.12; giữ dependencies/lockfile hiện có, không thêm package.
- Không sửa `smart_buildings/`, reward/evaluator/scenario chính thức hoặc R01.
- Giữ nguyên `ki=0.05`, `integral_limit=2.0`, `integral_decay=0.85`, damper cap0.35,
  ngưỡng mở thêm damper1.0K, luật lấy trung bình AHU và water-reset hiện tại.
- Cửa sổ60phút lấy từ `comfort_mode_soon`; không thêm ML/tuning lead/worst-zone.
- Action float32/int32, continuous[-1,1], discrete{0,1}; dùng metadata, không sửa obs.
- Một simulator worker, một numerical thread; run ID mới, không ghi đè receipt.
- Smoke288 bước; score bắt buộc đủ đúng5ca mỗi policy×8640, finite và pin provenance.
- Frozen holdout không mở. Dữ liệu/raw logs giữ local trong `artifacts/`.
- A1/A2 bắt buộc; A0 tùy ngân sách. Không ghép điểm lịch sử của A cũ vào baseline mới.
- Hạn kỹ thuật đề xuất20:00 ngày11/12; báo cáo23:30 thứ Hai14/12, Asia/Bangkok.

## Review Focus

1. Parent gọi reset trước khi zone init: không AttributeError; reset lại khớp fresh instance (Task2).
2. Thiếu/NaN flags, cuối tuần, phòng đã đạt: không forceON bằng lịch tự dựng (Tasks1–2).
3. Ngoài preheat/A1 legacy: plant không đổi; không gọi zone hai lần (Task2).
4. Chỉ bật quạt mà nước vẫn eco, hoặc economizer dùng band cũ: đủ ba hook dùng context (Task2).
5. Source đổi giữa batch/thiếu ca/timeout: không công bố mean hoặc sửa receipt lịch sử (Task3).

## File map và quyền sửa

| Owner | File | Đầu ra |
|---|---|---|
| A | **Tạo** `team/policy/preheat_context.py` | Dataclass + resolver đúng spec |
| A | **Sửa** `team/policy/zone_controller.py` | `preheat_enabled`, nhận context, reset, copy action |
| A | **Tạo** `tests/test_preheat_context.py`, `tests/test_zone_preheat.py` | Contract zone/context |
| A | **Tạo trước sửa code** `tests/fixtures/preheat_legacy_actions.json` | Golden chuỗi obs/action nhỏ từ source cũ |
| C | **Tạo** `team/policy/preheat_policy.py` | A0/A1/A2, plant hooks, reset/common pipeline |
| C | **Tạo** `team/evaluate_preheat.py` | Đăng ký3policy keys, gọi official main |
| C | **Tạo** `tests/test_preheat_policy.py` | Parity, plant consistency, reset, one-call |
| B | **Tạo** `team_tools/run_preheat.py` | Driver từng ca gọi B02 và xuất index |
| B | **Sửa** `team_tools/run_batch.py` | Pin thêm `team/evaluate_preheat.py` |
| B | **Sửa** `team_tools/assemble_benchmark.py` | Bảo vệ/pin wrapper mới tương tự evaluate_a |
| B | **Tạo** `tests/test_preheat_runner.py` | Bootstrap, budget, provenance, exact roster |
| B | **Tạo sau chạy** `team/PREHEAT_RESULTS.json`, `team/PREHEAT_RESULTS.md` | Evidence nhỏ có nguồn và giới hạn |
| B | **Cập nhật sau chạy** `team/PROJECT_KNOWLEDGE.md`, `team/README.md` | Liên kết kết quả, trạng thái thật |

Không ai cần sửa `member_a_policy.py`, `evaluate_a.py`, Ridge, dataset manifests,
notebook R01 hoặc mở branch mới của nmindui trong đợt này. A/C không cùng sửa
zone_controller. B review quyết định discrete của C; A review VAV output của C.

## Thứ tự và mốc bàn giao

| Mốc | A | B | C | Gate |
|---|---|---|---|---|
| Ngay khi bắt đầu, tối đa45phút | Chốt fixture/context | Chốt roster, máy chạy và budget | Chốt class/hook | Cùng đọc spec, thống nhất signatures |
| 10/12: vòng đầu | Task1 | Task3 phần driver/tests với fake evaluator | Task2 skeleton/tests dựa interface | Không chạy full khi interface chưa ổn |
| 10/12: sau khi A bàn giao | Review zone integration | Chuẩn bị manifest/index | Hoàn thành Task2 | A+C test pass, B kiểm discrete |
| 10/12: cuối phiên | Cross-review C | Smoke A1/A2 | Cross-review A | Checkpoint S: parity + smoke đạt |
| 11/12 trước10:00 | Chỉ sửa lỗi gate | Full A1/A2 trên source đã commit | Hỗ trợ xử lý launch | Checkpoint F: không thêm feature |
| 11/12 trước16:00 | Viết phần zone/phương pháp | Assembly10ca và phân tích | Viết plant/integration | Thiếu ca thì ưu tiên hoàn tất A1/A2 |
| 11/12 từ16:00–20:00 | Review bảng/hình | Public evidence/fresh-clone check | Review kết luận/release | Khóa code, kết quả và limitations |

Đây là lịch đề xuất, không phải cam kết runtime. Nếu bắt đầu muộn, bỏ A0 và Kaggle
packaging trước; không bỏ nửa roster rồi lấy mean. 12–13/12 dành viết report.

### Task 1 — A: context và zone, bàn giao interface cho C

**Files:** preheat_context.py, zone_controller.py, test_preheat_context.py, test_zone_preheat.py.

**Consumes:** metadata observation_field_names, comfort_temp_window, normalization,
zone_action_indices; obs float vector; action dict plant đã chọn.

**Produces:** `PreheatContext(low_K:float,high_K:float)` frozen;
`PreheatSchedule(metadata).resolve(obs, *, enabled:bool)->PreheatContext|None`;
`ZoneController(...,preheat_enabled:bool=True)`;
`adjust(obs,action,ctx:PreheatContext|None=None,*,ctx_resolved:bool=False)
->dict[str,np.ndarray]`; `reset()->None`.

- [ ] Trước sửa ZoneController, ghi golden fixture nhỏ từ MemberAPolicy source
  3ed9a1a: metadata1AHU/3zone, chuỗi obs hữu hạn có heating/cooling/comfort và chuyển
  preheat, hai action arrays từng bước, sourceSHA/hash. Không có dữ liệu thật hoặc
  đường dẫn máy; không regenerate bằng code mới để vượt test. Đây là oracle parity.
- [ ] Viết test context với fixture comfort=(294.,298.), eco=(289.,303.),
  temp_mean295.,temp_std5.; now0/soon1=>context(294.,298.); now1=>None;
  disabled/thiếuflag/NaN/+inf/-inf=>None; obs sai shape=>ValueError kể cả disabled.
  Không có building ID trong rule.
- [ ] Chạy test mới trước implementation và xác nhận fail vì API chưa có:
  `.\.venv\Scripts\python.exe -m pytest tests/test_preheat_context.py -q`.
- [ ] Implement resolver đúng signatures/rule spec; cache indices từ metadata.
- [ ] Viết test zone: ctx cho band294–298 với temp290K mở reheat; disabled bỏ
  preheat và dùng sensor eco; ctxNone+ctx_resolved=False giữ hành vi legacy;
  ctxNone+ctx_resolved=True không kích hoạt lại preheat bằng flag vô hạn. Invalid ctx=>ValueError.
  Trong giờ làm A0 vẫn dùng comfort sensors bình thường; không ép eco cả ngày.
- [ ] Test copy: lưu bytes input obs và hai action arrays; sau adjust input nguyên
  vẹn, output không shares_memory, mọi non-VAV slot giữ nguyên; discrete giữ nguyên.
- [ ] Giữ `adjust(obs,action,{})` của audit_main tương thích khi ctx_resolved=False.
  Chỉ import context dưới TYPE_CHECKING (relative) và quote annotation; runtime
  kiểm structural low_K/high_K, không isinstance phụ thuộc class import.
  Không thêm future import trong zone file. Chạy tests/test_kaggle_trial.py để
  bảo đảm source nhúng cũ vẫn compile/chạy; không cần tạo notebook nộp mới.
- [ ] Thêm reset integral; test sau vài bước lạnh integral>0, reset=>tất cả0;
  replay reset khớp controller mới. Không đổi công thức/gain PI.
- [ ] Chạy hai file test đến PASS; gửi C signatures, test command và commit SHA.
- [ ] Commit phần A: `feat(a): add shared preheat context and zone reset contract`.

### Task 2 — C: plant wrapper và ba arm, B review discrete

**Files:** preheat_policy.py, evaluate_preheat.py, test_preheat_policy.py.

**Consumes:** APIs Task1; MemberAPolicy/PIDWaterResetPolicy hiện tại; metadata/action_spec.

**Produces:** PreheatStudyPolicy(MemberAPolicy), PreheatOffPolicy,
ZoneOnlyPreheatPolicy, CoordinatedPreheatPolicy; keys preheat_off/zone/joint;
`get_action(obs)->dict`, `reset()->None`, evaluator wrapper độc lập.

- [ ] Viết fixture1AHU và fixture3AHU, indices không liên tục; sensor normalization
 295/5; flags; eco band289–303, comfort294–298. Định nghĩa temps để đạt/cần heating/cooling.
- [ ] Test parity: fresh MemberAPolicy và A1 chạy cùng chuỗi obs nhiều bước,
  hai arrays khớp bit trên obs hợp lệ; đối chiếu thêm golden Task1 để không bỏ sót
  regression do cảhai dùng ZoneController mới. Input obs giữ nguyên; spy zone.adjust đúng1lần/bước.
- [ ] Test phối hợp: trước ca temp290K (eco đạt, comfort chưa), A1 plant có thểOFF;
  A2 phải có heating effort, AHU/pumpON, water setpoint nóng hơn idle. Kiểm native
  bằng normalizer, không giả định slot/giá trị normalized cố định.
- [ ] Test cả3hook nhận band294–298 trong active context; ngoài active gọi parent
  band cũ. Với temps296K trong comfort và PID state fresh, không forceON.
  Parity ngoài preheat chỉ so matched state/obs hoặc trước preheat đầu tiên;
  không so bit-exact sau hai trajectory có lịch sử PID khác nhau. Test context
  được clear sau active call và cả khi parent ném lỗi.
- [ ] Test water không bị che bởi saturation:1AHU, hai zone291/296.5K, mean293.75K,
  PID state fresh, default gains. Heating effort u=.155; shortfall mean1.5K làm
  water fraction=.375 thay vì .155 nếu vẫn đọc eco. Kiểm native water325K thay
  vì316.2K (range310–350), tolerance1e-4K; fixture đủ normalizer. Không chỉ spy tham số.
- [ ] Test economizer riêng: zone299K, OAT285K, fresh u=-.62, metadata đủ weather/
  recirc; comfort low294K phải chặn target mix ở294K, native recirc=9/14 trong
  tolerance1e-6. Nhiệt độ290K heating không thể chứng minh hook economizer đúng.
- [ ] Test disabled plant-context=A1 exact; now1/soon1 không được nhận là preheat;
  missing/nonfinite flags không override ở cảzone/plant. Case cooling giữ water
  temperature idle; pump vẫn có thểON vì parent bật pump khi any AHU active.
- [ ] Test reset từ constructor và sau episode: không lỗi init-order, zone integral,
  pid_state, water-integral/context được reset giống nhau; replay khớp fresh cùng arm.
- [ ] Chạy test mới để xác nhận fail; implement pipeline spec (gọi trực tiếp
  PIDWaterResetPolicy.get_action rồi zone.adjust đúng1lần với ctx_resolved=True ở
  cả3arm), reset guard và3hook. Resolver dùng zone_enabled; plant ctx chỉ có ở A2.
  Clear `_plant_ctx` trong finally sau khi action hoàn tất; không giữ context cũ qua lỗi.
- [ ] `reset()` phải xóa `_water_integral` của parent cho cả3arm dù gain đang0;
  không đổi water-reset rule/gain. Không thêm catch-all exception che lỗi trong benchmark.
- [ ] Tạo evaluator wrapper giống evaluate_a: đăng ký3class vào POLICY_MAP trước
  gọi main; gọi class constructor vẫn đúng `(building_meta_data,action_spec)`.
  Đặt từng class.name bằng đúng key preheat_off/preheat_zone/preheat_joint;
  test summary.policy và result directory khớp key, không thừa kế name=member_a.
- [ ] Chạy focused tests A+C; B review discrete/plant demand, A review VAV slots.
- [ ] Commit phần C: `feat(c): coordinate preheat targets across zone and plant`.

### Task 3 — B: runner và provenance, làm song song sau khi khóa interface

**Files:** run_preheat.py, run_batch.py, assemble_benchmark.py, test_preheat_runner.py.

**Consumes:** wrapper Task2; B02 run_batch.build_parser/run_batch;
assemble_benchmark.assemble/main; configs/benchmark_manifest.yaml.

**Produces:** CLI dự kiến:

```text
python -m team_tools.run_preheat --policies preheat_zone preheat_joint --steps 8640 --experiment-prefix ph-20261211-f1 --timeout-seconds 1800 --max-wall-seconds 14400
```

`--steps` chỉ288/8640; `--scenario BUILDING/WEATHER` chỉ ca nằm trong dev_small;
policies chỉ3keys của spec; prefix an toàn<=48ký tự. Không có holdout option.
Mỗi case gọi B02 với ID `<prefix>-001`...; một worker/thread. Driver lưu
`artifacts/preheat/<prefix>/index.json` dạng `{"run_dirs":[...]}` và
`driver.json` (expected/completed/missing jobs, wall budget, terminal status,
policy keys+flags, `source_sha` và wrapper hash); các receipts B02 giữ ở benchmark_runs.
Driver còn freeze `frozen_numeric_sources` từ rb.numeric_source_pin() và
`evaluator_bootstrap` đúng wrapper trước launch, dùng working bytes hashes chứ
không raw Git blobs có thể khác CRLF. Loop scenario trước, A1/A2 liền nhau.
Driver redirect rb.REGISTRY_PATH sang `artifacts/preheat/<prefix>/registry.csv`;
finally khôi phục cả REGISTRY_PATH và EVALUATOR_BOOTSTRAP. Không commit giữa batch.

- [ ] Viết test fake runner: policy×roster đúng, ID không trùng; prefix đã tồn tại
  fail trước launch; policy ngoài whitelist/steps khác/ca ngoài manifest bị từ chối.
- [ ] Test bootstrap gọi `team.evaluate_preheat`, không gọi module official trực
  tiếp hoặc thêm wrapper bằng sửa source BTC. Tham khảo compare_bases.py17–19.
  Test registry chỉ ghi vào artifacts, tracked experiments/registry.csv giữ nguyên;
  globals được khôi phục cả khi child fail. Dirty numerical source trước full bị từ chối;
  không dùng git diff --check (chỉ kiểm whitespace) thay cho source/provenance guard.
- [ ] Pin evaluate_preheat.py trong numeric_source_pin; source đổi giữa run=>fail.
  Thêm wrapper vào PROTECTED, patch regex và CLI git-diff guard của assembler;
  giữ evaluate_a và mọi guard cũ. Test dirty wrapper và hash đổi đều bị từ chối.
- [ ] Với policy preheat, assembler thêm `--preheat-driver PATH` bắt buộc; hàm
  assemble nhận optional keyword preheat_driver mapping để test độc lập. Đối chiếu
  driver source_sha với source-sha arg và mỗi receipt; require exact
  source_guard=before_after_sha256_v1, evaluator_bootstrap==driver expected và
  mọi frozen_numeric_sources key/hash hiện diện trong receipt. Kiểm pin giữa jobs
  và cuối batch; thêm negative tests missing/wrong wrapper hash, sai bootstrap,
  receipt legacy thiếu guard, driverSHA khác. Legacy non-preheat behavior giữ nguyên.
- [ ] Test hết budget/timeout=>terminal INCOMPLETE_BUDGET/FAILED, giữ receipt,
  exit khác0; không có mean_loss. Trước mỗi launch, timeout=min(case_limit,remaining).
  Không chạy song song. Smoke/one-case chỉ là diagnostic, không suite score.
- [ ] Chạy test mới để thấy fail, implement driver quanh B02; không viết lại evaluator,
  action validator hoặc công thức score. Không chạy Python source của teammate bằng exec.
- [ ] Focused tests B + regression suites runner/assembly/provenance phải PASS.
- [ ] Commit phần B: `feat(b): add bounded preheat comparison driver and source guards`.

### Task 4 — A/B/C: gate tích hợp, B chạy smoke rồi full

**Consumes:** commit A+B+C tích hợp; Python env đã cài; scenario gốc.
**Produces:** source SHA chung cho10cases, immutable receipts và assembly.

- [ ] B kiểm environment sẵn có; máy chưa cài thì setup theo team/README.md,
  giữ lockfile. Không lấy việc máy Codex hiện tại thiếu Python làm bằng chứng testfail.
- [ ] Review chéo diff; commit numerical files trước mọi full run. Giữ một SHA có
  cảA1/A2; không checkout hai branch khác nhau để benchmark. Không push/merge tự động.
- [ ] Chạy `.\.venv\Scripts\python.exe -m pytest -q`; mọi test phải PASS, lưu log
  và cảnh báo thật. `git diff --check` phải sạch. B kiểm source guards trước launch.
- [ ] Smoke dự kiến (CLI này chỉ tồn tại sau Task3):

```powershell
.\.venv\Scripts\python.exe -m team_tools.run_preheat --policies preheat_zone preheat_joint --steps 288 --scenario building_train_1/fairbanks_1 --experiment-prefix ph-20261210-s1 --timeout-seconds 300 --max-wall-seconds 1200
```

- [ ] Chỉ khi smoke/gate PASS, chạy full command Task3 trên source chung; pin
  manifest/environment/config; không sửa code giữa batch. Đọc tiến độ và failed logs.
- [ ] Nếu gặp bug cần sửa, giữ batch cũ trạng thái thật, commit bản sửa và chạy lại
  cả cặp A1/A2 cần thiết trên SHA mới; không trộn source chỉ để đủ10ca.
- [ ] Assembly dự kiến sau đủ10ca (sourceSHA lấy từ driver, không tự điền lịch sử):

```powershell
$preheatDriver = Get-Content -Raw artifacts/preheat/ph-20261211-f1/driver.json | ConvertFrom-Json
$preheatSourceSha = $preheatDriver.source_sha
.\.venv\Scripts\python.exe -m team_tools.assemble_benchmark --index artifacts/preheat/ph-20261211-f1/index.json --preheat-driver artifacts/preheat/ph-20261211-f1/driver.json --suite dev_small --policies preheat_zone preheat_joint --source-sha $preheatSourceSha --output artifacts/preheat/ph-20261211-f1/assembled.json
```

- [ ] Expected: VERIFIED_FULL_SUITE_ASSEMBLY, mỗi policy5ca×8640,10rows,
  không thiếu/thừa/NaN, receipt/config/source hashes khớp.
- [ ] A0 chỉ chạy thêm khi checkpoint10ca xong, trước16:00 ngày11/12 và còn budget;
  dùng prefix mới và chạy đủ5ca. Không đợi A0 để bắt đầu viết report.
  Giữ cùng frozen source/environment, assembly riêng đủ5ca rồi mới so ba arm.

### Task 5 — B soạn evidence, A/C review, khóa trước20:00 ngày11/12

**Files:** PREHEAT_RESULTS.json/md, PROJECT_KNOWLEDGE.md, README.md.
**Consumes:** assembled.json và receipts/CSV cùng run; sourceSHA; test logs.
**Produces:** bảng paired results + phương pháp + giới hạn đủ để cả3viết báo cáo.

- [ ] Tạo JSON nhỏ giữ policy flags,5scenario scores/policy, deltaA2−A1, mean,
  per-case regression, source/config/manifest/receipt hashes và runtime đo được.
  Nếu thiếu suite ghi INCONCLUSIVE và mean=null; không điền số mẫu như kết quả.
- [ ] Từ summary.json đối chiếu component loss/episode:
  `-productivity_weight*total_normalized_productivity_regret`,
  `energy_weight*total_normalized_energy_cost`,
  `carbon_weight*total_normalized_carbon_emission`; tổng phải khớp abs(total_reward)
  trong tolerance numerical đã ghi. Chia8640 khi báo per-step. Thiếu field=>NOT RUN.
- [ ] Tạo2hình từ CSV thật: paired loss5ca; nhiệt độ/weighted comfort và AHU run
  quanh đầu ca Fairbanks. Đọc tên cột thực tế: timeseries.csv zone_i_temp;
  ahu_log.csv ahu_run_cmds_i; reward_components.csv. Sensor bands/flags không được
  giả là đã log nếu chưa có; chart mô tả lịch/temperature proxy phải ghi rõ.
- [ ] Kết luận: đủsuite+meanA2<A1=>CONTROL_GAIN_DEV_SMALL, vẫn ghi regressions;
  đủsuite không gain=>NO_GAIN; thiếuca=>INCONCLUSIVE. Không gọi statistical
  significance từ lặp simulator deterministic hoặc coi zone-rows là episode độc lập.
- [ ] A viết1đoạn zone/PI/preheat; C viết1đoạn plant/shared target; B viết1đoạn
  experiment/provenance. Ghi rõ kế thừa official/A và hỗ trợ AI thực tế; person-hours
  chỉ ghi nếu thành viên có worklog, không suy từ runtime.
- [ ] Cross-review bởi người khác owner; kiểm public diff không có raw logs,
  secrets/internal paths; fresh-clone/source-only focused tests trong env đã cài.
- [ ] Commit evidence/docs, đánh dấu technical freeze. Không nộp notebook mới hoặc
  chuyển cải tiến sang R01 trong gate này. Kết quả âm vẫn bàn giao đủ evidence.

## Checklist kết thúc cho nhóm

- [ ] Cả3người chạy/giải thích được ví dụ zone cần nhiệt nhưng plant theo eco.
- [ ] A1 parity golden, A2 ngoài preheat parity với matched state, reset/fresh replay và slot ownership đạt.
- [ ] Water/recirculation/AHU đều dùng context đúng, không chỉ épON.
- [ ] Tests+smoke có log thật; full có đủ10ca cùng source/environment hoặc ghi thiếu thật.
- [ ] Mean và từngcase/component đều được báo, không chọn riêng ca đẹp.
- [ ] Evidence/docs có nguồn, AI disclosure, runtime scope và limitations.
- [ ] Khóa kỹ thuật trước20:00 ngày11/12; phần chưa làm chuyển future work.

## Trạng thái lúc lập kế hoạch

Đã đọc source/hooks/runner/scorer và tự rà interface của kế hoạch. Chưa implement,
chưa chạy tests/simulation mới; mọi checkbox còn mở. CLI mới là hợp đồng dự kiến,
không phải lệnh đã có trên main. Không thay source chính thức/default policy/R01.
Đã có builder check độc lập cho tài liệu; đã xử lý các điểm về policy.name,
legacy context/notebook, test plant không bị saturation che và provenance giữa jobs.
Review tài liệu không thay thế tests, full benchmark hoặc human signoff.
