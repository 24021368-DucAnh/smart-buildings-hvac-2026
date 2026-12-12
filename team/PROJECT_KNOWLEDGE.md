# Nguồn gốc, AI và tri thức làm việc chung

**12/12 — R23 timeout đã xác minh:** SubmissionDetails version381420745 ghi vượtallowedruntime, no score. Publicgateway chỉ1caAtlanta thành công848.1s. R20version381305035Succeeded/public0.00949 đã đọc live; R04baseline. [Hồ sơ họcB mới và giới hạn](report/B_LEARNING_UPDATE_20261212.md), [receipt timeout](report/R23_TIMEOUT_20261212.json). NotionB thêm chương19/5trang/609dòngsource; những mục chờR23 bên dưới là lịch sử. Không đổi controller hoặc chạy lạibenchmark.

**12/12 — R20 diagnosis và hướng kế tiếp:** [phân tích](report/R20_DIAGNOSIS_AND_NEXT_20261212.md). Fairbanks cost+carbon saving3.70006e-5 bù comfortincrease5.62776e-6, nên totalloss giảm nhưng strictcomfortgate fail. Không có rawR20trace để kết luận giờ/zone/mép gây vi phạm. Không lặp passive-reserve đã thất bại. Ưu tiên nghiên cứu deadline-aware startupMPC trênR04, sau diagnostic opportunity; chưa implementation/run. R23 giữ frozen, chưa có score mới trong lượt này; R04 baseline.

## Cập nhật12/12 — điểm và nghiên cứu mới

**R20 EarnedMargin M36 đạt0.00949 theo ảnh submissions người dùng gửi.**
R18/M34, R13/M25, R15/M29 và PressureTrim hiển thị0.00952. R23/M43 còn
Notebook Running trong ảnh, chưa có điểm; không phải live job poll ở đây.
R04 là baseline đối chứng, R20 là best reported submission; goal0.00938 chưa đạt.

[Thành quả, thuật toán, đóng góp A/B/C và các kết quả âm](report/TEAM_PROGRESS_20261212.md)
· [Ledger nguồn/hash và15remote tips](report/TEAM_PROGRESS_20261212.json).
R20 DEV giảm0.270469% trên5ca nhưng fail strict comfort Fairbanks; R23 mới
có2full-length pairs, chưa full-roster. R18 đã chạy pilot inactive, không còn
NOT RUN. Tách điểm từ ảnh và portable Git evidence khỏi rawaudit/liveverification.
Không đổi controller hoặc merge main trong đợt đồng bộ này.

Các trạng thái “chưa có leaderboard gain”, “R18 chưa chạy”, “M29 đang chờ”
ở bên dưới được giữ như lịch sử và được phần12/12 này thay thế.


**11/12 — Bàn giao ngay theo user:** [R18 handoff](HANDOFF_R18_20261211.md), [nghiên cứu nguồn ngoài](report/EXTERNAL_RESEARCH_20261211.md). R18 tests92pass/44subtests; pilot/full/gateway NOT RUN. M29 user-reported0.00952, R04 baseline, goal0.00938 chưa đạt. Trạng thái chờ M29 bên dưới là lịch sử.

**11/12 — Handoff A/B/C hiện tại:** [CURRENT_STATUS](CURRENT_STATUS.md) là điểm vào gọn. [Đối chiếu objective](report/OBJECTIVE_ALIGNMENT_20261211.md) dùng R04 đã audit, không benchmark mới: điện/gas chiếm20.9670%/77.6234% của mean weighted DEV loss; không là tỷ trọng kWh. Marginal ratio1.81335..2.34598 so với proxy1.9. Bound0.61069% chỉ cho same-flow3%pump slack với gas/comfort cố định, không áp R08 hoặc dự báo Kaggle.30tests PASS; R08 full USER_REPORTED_RUNNING, source ZIP/M18 unchanged, goal0.00938 chưa đạt. Các trạng thái cũ bên dưới giữ lịch sử.

**11/12 — R08 unit59 USER_REPORTED, smoke checked:** 288Fairbanks R04/R08đềuSUCCEEDED_SMOKE,sourcecf27318,counters/errors0,raised0/13heating,alloccupancy0. ActualreportINSUFFICIENT_OPPORTUNITY. Offline49tests agent-run PASSED sauusercho phépnecessarylocalruntime; userchọnKagglefull vàcho phépKaggleuploadvềsau. No duplicatefull, giảmroutinechatupdates. R04baseline,sourceZIP/M18unchanged,full/gainNOTRUN.

**11/12 — R08 implementation/runtime NOT RUN:** anticipatory_boost.py dự báo pressure tại target R04 để chỉ nâng target332..350 khi cần; không mang R07 vào action, không hạ baseline350. [Method](report/R08_METHOD_AND_ABLATION.md), [guide](R08_KAGGLE_GUIDE.md). Unit/smoke/full/gateway NOT RUN; source snapshotcd6a581, M18 làcandidateunverified. R04 baseline, originalgates/roster/sourcepins giữ nguyên; goal0.00938 active/unachieved.

**11/12 — R07 full VERIFIED / KEEP_R04:** meanR04=0.011317605897921718,R07=0.011322794589075884 (+0.0458462%). Reset2016steps, watercontract/comfortgate qua; gain/per-case loss gate fail. Gas savings0.8688201 < electricitycost increase10.0749421 trên5ca; chưa tách pump meter. Xem [R07_RESULTS](research/nmindui_20261209/R07_RESULTS.md). Original pastedJSON bằng semantics, auditor dùng summarymember nguyênbyte trongZIP; ghi rõ same-archive limitation. Offline export/crosscheck đã chạy, newunits NOT RUN; giữ R04, không claim goal/leaderboard gain.

**11/12 — R07 full USER_REPORTED_RUNNING:** user xác nhận cutoff notebook trước23:59. Đề xuất freeze23:00/no new full sau17:30, tối đa một candidate tiếp nếu có cơ chế và đủ budget. [Roadmap](ROADMAP_00938_20261211.md); target0.00938 cần khoảng1.47% từ displayed0.00952 USER_REPORTED, không là DEV→LB forecast. Reporter/window tools mới IMPLEMENTED/runtime NOT RUN; independent static review và freeze source/package hashes đã kiểm. R04 baseline, controller/runner/auditor/CPU/M17 unchanged; no benchmark/test/submission mới bởi agent.

**Kết quả hiện tại:** [R05 đã audit VERIFIED, KEEP_R04](research/nmindui_20261209/R05_RESULTS.md): mean loss tăng0.0054196016%, Fairbanks/Denver vượt gate. Không promote R05. Các nhãn PENDING/đang chạy bên dưới là lịch sử trước khi nhận ZIP.

**Cập nhật kiểm chứng:** user đã chạy suite all trên `7538559`: 73 passed,
1 skipped, 47 subtests passed; hash receipt/log/source khớp. R05 Kaggle vẫn
chờ kết quả, không có gain R05 hoặc leaderboard score xác minh.
[Nhật ký công việc](DEVELOPMENT_LOG.md) · [Phần đóng góp và bằng chứng](CONTRIBUTION_EVIDENCE.md).


**Kết quả mới:** R04 DEV-SMALL đã audit VERIFIED, mean loss giảm0.1213676536%; [báo cáo chốt](research/nmindui_20261209/R04_RESULTS.md). Không suy điểm leaderboard hoặc human release approval.

## Cập nhật đóng gói Kaggle CPU — 10/12/2026

User yêu cầu dừng benchmark local và tự chạy R01/R04 trên Kaggle CPU.
Local full run **INTERRUPTED_BY_USER**,1/10 arm đã verified, không có mean;
receipt hoàn tất được giữ nguyên, dấu ngắt lưu riêng. Smoke6/6 trước đó đạt,
R04 trims Fairbanks9/52,Denver29/162,Phoenix0/36; không gọi là full score.
Thiết kế ưu tiên hiện tại là R04 all-zone-flow-preserving pressure trim, xem
[so sánh và phân công](research/nmindui_20261209/PLAN_SELECTION_20261210.md).
Gói Kaggle tái sử dụng runner strict, source gốc6cd9e21 và snapshot Git mới được
phân biệt rõ; official simulator/reward/lockfile giữ nguyên. Packaging và tests
có AI hỗ trợ; Kaggle DEV-SMALL đã được user báo VERIFIED_FULL/ELIGIBLE_FOR_REVIEW;
artifact audit và release signoff còn PENDING. Không suy điểm leaderboard.
Xem [hướng dẫn](KAGGLE_R04_CPU_GUIDE.md). Không mở holdout hoặc tự submit.


Ngày cập nhật: **26/11/2026**. Đây là tài liệu kỹ thuật và bàn giao; sinh viên tự
viết báo cáo học phần từ các bằng chứng đã đọc hiểu. Không dùng số liệu chưa chạy.

## 1. Nguồn ưu tiên và phiên bản

1. Quy định cuộc thi/giảng viên đã xác nhận; các điểm chưa xác nhận giữ UNVERIFIED.
2. Mã nguồn được pin và log thực chạy.
3. FINAL v2.1: 00_START_HERE, 01_MASTER_PLAN, 02_COMMON_CONTRACT,
   04_MEMBER_B, 06_TEMPLATES; các PDF do thành viên cung cấp, không vendoring vào Git.
4. Ý tưởng/tài liệu ngoài và AI, phải kiểm chứng với nguồn trên.

| Nguồn | Phiên bản/bằng chứng | Cách dùng |
|---|---|---|
| [Official starter kit](https://github.com/smart-buildings-2026/starter-kit) | `1fb75606d12e016463fbc63de704967c5b2bf9d5`; Apache-2.0, LICENSE/NOTICE giữ nguyên | Simulator, reward, evaluator, baselines, scenario generators và metadata APIs |
| [Nhóm](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026) | nền kiểm chứng `3dd6b3a850354ea1eddfe58b9c8d2926f48bff31` | Bao gồm wrapper/policy zone A; Git author commit này là `Gnudxxx` |
| `pid_water` | `smart_buildings/baselines/pid_plus.py`, thuộc official revision trên | Nền kỹ thuật provisional/fallback; không tự coi là Base thắng mọi scenario |
| A / `member_a` | `team/policy/member_a_policy.py`, `zone_controller.py`, `team/evaluate_a.py`, tại `3dd6b3a` | Kế thừa `PIDWaterResetPolicy`, thay zone logic. B dùng để đánh giá, không nhận là code B viết |
| [Ridge, scikit-learn 1.6.1](https://scikit-learn.org/1.6/modules/generated/sklearn.linear_model.Ridge.html) | objective chuẩn `||y-Xw||² + alpha||w||²`; dependency pin trong pyproject/uv.lock | Tài liệu thuật toán và implementation độc lập dùng làm đối chứng unit test |
| [NumPy 2.0 solve](https://numpy.org/doc/2.0/reference/generated/numpy.linalg.solve.html) | runtime pin NumPy 2.0.2 | Giải hệ tuyến tính cho Ridge; không tự nhận phát minh thuật toán |

Hai notebook công khai trong Master Plan (`jazivxt/smart-buildings-facilities-v17`,
`malyshevdanil/smart-buildings-probe-zone-pi-k10`) hiện **NOT VERIFIED** về source,
license/version và reproduction của nhóm. Chưa sao chép code/weights của chúng;
không nhận Public score tác giả công bố làm điểm của nhóm.

B01–B04 ban đầu được làm khi code B còn dirty/untracked: Git SHA trong receipt
là HEAD nền tại thời điểm chạy, không có nghĩa toàn bộ code B đã nằm trong commit
đó. B02/B03 giữ patch/archive/fingerprint; B04 giữ SHA256 `forecast.py` và model.
Khi đưa code B lên Git, giữ nguyên SHA lịch sử và dẫn thêm commit/PR bàn giao;
không thay mọi receipt cũ bằng SHA merge mới hoặc tự nhận code đã commit từ trước.

## 2. AI đã làm gì, ai chịu trách nhiệm

**Code B trong lần bàn giao này được tạo/sửa với hỗ trợ đáng kể của Codex/ChatGPT.**
AI đọc source và yêu cầu của Member B, đề xuất thiết kế, viết code/test, chạy công
cụ local, phân tích log và viết ghi chú giải thích. Không trình bày toàn bộ code
này là sinh viên tự viết độc lập hoặc thuật toán mới do nhóm phát minh.

Member B là owner công việc và người cần đọc hiểu, kiểm tra, chấp nhận kết quả;
owner không đồng nghĩa mỗi dòng là do người đó tự gõ. Các lượt review AI độc lập
là technical review, không thay chữ ký A/C hoặc approval của giảng viên.
Model ID/API run ID chính xác cho từng phiên lịch sử không được lưu trong repo;
không tự điền phiên bản AI hoặc prompt transcript không có bằng chứng.

Phân biệt ba khái niệm: **AI trợ lập trình** là Codex/ChatGPT; **Base điều khiển**
là các policy quy tắc/PID chính thức; **mô hình ML B04** là Ridge học từ transition.
Policy hiện tại không gọi ChatGPT/OpenAI API khi inference. Ridge là thuật toán
có sẵn được triển khai/kiểm chứng cho bài toán, không phải thuật toán mới do AI
hoặc nhóm phát minh. Đóng góp B nằm ở dữ liệu, features, kiểm chứng, evaluation và
module điều khiển chỉ khi có ablation chứng minh hữu ích.

| File/phần | Nguồn và mức kế thừa | Vai trò AI / kiểm chứng |
|---|---|---|
| `smart_buildings/`, `score_leaderboard.py`, dependencies, LICENSE/NOTICE | Official starter kit | Giữ nguyên; B đọc/dùng APIs, không viết lại evaluator/reward |
| `team/policy/*`, `team/evaluate_a.py`, MEMBER_A_LOG | Code A từ Git `3dd6b3a` | B audit và benchmark. Mức sử dụng AI của A chưa được A xác nhận |
| `team_tools/audit_data.py` | B mới, gọi loader/metadata chính thức, đối chiếu sensor/proto/normalizer | AI-assisted; unit tests + runtime audit hai building |
| `benchmark.py`, `run_batch.py`, `score_generated.py` | B mới bao quanh official evaluator/summary; công thức từ FINAL v2.1 | AI-assisted; tests âm membership/steps/NaN/duplicate, smoke/full thật |
| `dataset.py`, `collect_transitions.py` | B mới, dùng official env/policy/metadata, lưu NPZ và provenance | AI-assisted; synthetic contract tests + corpus thật; không lấy latent state làm feature |
| `forecast.py` | B mới triển khai Ridge chuẩn bằng NumPy, persistence và causal features | AI-assisted; đối chiếu sklearn trong test, train-only, model reload/reproduction |
| `forecast_diagnostics.py` | B mới tái dùng validator/causal features/frozen model B04; không fit/simulator | AI-assisted; residual/slices/coverage/past-lag/readback và artifact binding tests; nguồn phase là simulator/vav/environment official |
| `prepare_scenarios.py` | B adapter đường dẫn từ whitelist B03 | AI-assisted; giữ source, chỉ đổi đường dẫn và metrics destination, tests + generated smoke |
| `audit_main.py`, `compare_bases.py`, `assemble_benchmark.py` | B mới, gọi lại evaluator/wrapper A/receipt | AI-assisted; audit ownership, bounded jobs, strict assembler và provenance tests |
| `tests/*`, notebook B, manifests, registry, ghi chú B | B mới theo FINAL v2.1 và source APIs | AI-assisted; số thật lấy từ output; fixtures synthetic không phải score mô phỏng |
| C / submission | Chưa có bằng chứng đủ trong repo tại lần đọc 26/11 | Không đoán tác giả, AI usage, số giờ hoặc Kaggle Accepted của C |

## 3. Kiến trúc và hợp đồng dữ liệu

`Official env + metadata -> B01 audit -> B02 runner/summary -> B03 transitions ->
validator -> B04 per-zone causal features -> train-only Ridge -> MAE/RMSE`.

- Observation/action thay kích thước theo building; dùng field names/metadata.
- Zone temperature được giải chuẩn hóa về Kelvin. Heating/cooling setpoint sensor
  là raw Kelvin trong source đã kiểm tra. `-0.2 * 5 + 295 = 294 K ≈ 20.85°C`.
- Command được chọn khác measured actuator state. Sensor VAV có phase delay;
  target B04 là delta giữa hai observation liên tiếp, không phải latent temperature.
- Corpus: observations `(T+1,D)`, action/reward/target `T`; label `T[t+1]-T[t]`.
  Chỉ features hiện tại/quá khứ; rewards/future state/hidden IDs không vào infer.
- Train buildings 1/2/4; validation 5/7; generated 0500 evaluation-only. Không fit
  scaler/hệ số trên generated-dev; frozen holdout chưa mở.
- B04 có 16 features/zone, Ridge alpha=1 cố định, persistence delta=0; model offline.
  Validation MAE giảm nhưng generated-dev MAE tăng. **B05 chưa bật.**
- B01 dictionary 807 dòng đại diện hai building; không phải toàn bộ khả năng vật
  lý đã được chứng minh. Giữ delta tail lớn để điều tra, không âm thầm clipping.

## 4. Thời gian và trạng thái bằng chứng

| Giai đoạn | Thời điểm bằng chứng | Nguồn thời gian/status |
|---|---|---|
| B01/B02 audit/harness | 20–21/11/2026 | Small checks + registry; log run có wall/CPU khi đo được |
| B03 collector/corpus | 22–23/11/2026 | dataset.json/episode.json, hashes, lineage, registry datasets |
| B04 + main compatibility | 25/11/2026 | B04_checks, model hash, metrics, tests và notebook-cell log |
| Hai case Base × ba policy | 25–26/11/2026 | 6 full runs; A/Phoenix bổ sung 468.160s wall, 0.124722 CPU-core-hours |
| Hoàn thiện DEV-SMALL / delivery | 26/11/2026 | Đủ 15/15 full cases, strict assembly exit 0; xem DEV_SMALL_RESULTS/B_DELIVERY_CHECKS |

UTC/ISO timestamps trong registry là thời gian thực của công cụ; diễn giải ngày
cho nhóm theo Asia/Saigon. Wall-clock là thời gian chờ hoàn tất, CPU-core-hours
lấy từ process CPU khi đo được. Timeout/interruption không có CPU đầy đủ thì
để trống/null. **Person-hours của B/A/C chưa có worklog xác nhận, không suy đoán.**
Không cộng CPU-hours với person-hours; không suy giờ làm từ số commit.

Run bị ngắt/timeout được giữ nguyên, không đổi thành thành công. Public exports
chỉ chuẩn hóa/redact đường dẫn máy; số, timestamps, trạng thái và hash gốc giữ
nguyên. Raw receipts/logs/NPZ/model lớn ở `artifacts/` hoặc `data/generated/`,
không có trong Git. URI trong public registry là logical relative reference;
không có nghĩa artifact đã được upload hoặc teammate đã tải được.

## 5. Scoring, provenance và nghiệm thu

`loss_s = abs(total_reward_s / 8640)`, `mean_loss = sum(loss_s)/N`, mỗi scenario
trọng số bằng nhau. Thấp hơn tốt hơn. Smoke 288 không phải score. Hai-case mean
không phải DEV-SMALL; DEV-SMALL không phải Kaggle score.

Assembler xác minh exact membership, policy, 8640 steps, finite reward, duplicate
JSON/scenario, SHA/config/runtime environment, canonical official assets, và source
archive không sửa numerical code. Nó không tạo receipt producer giả cho run cũ.
Hash summary của legacy run chỉ là hash quan sát khi assembly; run mới có producer
summary binding và before/after pin cho code + actual scenario/weather inputs.
Before/after pin không được gọi là giám sát liên tục mọi bước.

Dataset reuse mới phải so numerical pin của producer leaf gốc qua lineage với
current inputs. Với legacy, cần supplemental audit thật đã bind archive/episode;
thiếu thì từ chối reuse mới, không tự bịa audit. Đọc/validate corpus lịch sử vẫn
giữ nguyên mức bằng chứng lịch sử, không âm thầm sửa JSON/NPZ cũ.

## 6. Quyết định và các phần chưa hoàn tất

- G0/Kaggle Accepted: chưa có bằng chứng C xác nhận trong repo.
- G1: PREPARED_FOR_HUMAN_REVIEW, chưa APPROVED. Official pid_water là nền kỹ thuật
  provisional/fallback; member_a là candidate. Chưa có base_lock/signoff A/C đủ.
- A cần no-input-mutation và enabled/disabled identity trước composition. B chỉ
  ghi nhận phát hiện, không tự sửa policy A hoặc nhận phần đó là B đã hoàn thành.
- C sở hữu submission/composer/plant optimization. Không nhắn/submit thay khi
  chưa được giao. User đã cho phép merge phần B đạt kiểm chứng ngày 26/11; điều
  này không phải Kaggle authorization hoặc G1 approval.
- DEV-FULL 30, full generated-dev 20, frozen holdout, B05/control gain và online
  B06 chưa chạy. Tối ưu theo evidence và paired ablation, không bảo đảm top điểm.
- Suite ngày 26/11 đã VERIFIED_FULL_SUITE_ASSEMBLY trong `DEV_SMALL_RESULTS.json`.
  A có mean thấp nhất nhưng còn regression Denver/Phoenix; không chọn theo mean
  đơn lẻ hoặc hardcode policy theo building/weather ID.

## 7. Cách tiếp tục và cập nhật tri thức

Đọc README, file này, kế hoạch B và small checks. Xác minh Git status/HEAD trước
thay đổi. Mỗi task cập nhật source/revision/AI role, lệnh và exit code thực, output
status, wall/CPU scope, hạn chế và next step. Khi merge, kiểm tra staged files
không chứa machine paths/data/binaries; chạy test ở clone không có generated data.
Không biến technical AI review thành chữ ký người. Giữ Safe và snapshot trước.

Notebook B và MAIN_B04_REVIEW là ghi chú để hiểu/tái hiện, không phải báo cáo học
phần do sinh viên tự viết. Mỗi thành viên phải tự giải thích feature, split, loss,
nguồn code, đóng góp mới và kết quả thất bại khi vấn đáp.

## 8. B01–B09 theo FINAL v2.1: đã đến đâu, điều kiện bước tiếp

Nguồn lịch: `04_MEMBER_B.pdf`, mục task-by-task; không đổi deadline vì làm sớm.

| Task / lịch kế hoạch | Trạng thái kiểm chứng và việc tiếp theo |
|---|---|
| B01 / 19–20/11 | Audit/mapping/units/chronology usable; 807 dòng đại diện hai building. Chưa xác minh vật lý mọi sensor và delta tail; không ghi hoàn tất tuyệt đối. |
| B02 / 20–22/11 | Runner/scorer/manifest/registry usable; smoke, full và DEV-SMALL 15 cases thật; generated-dev full20 chưa chạy; holdout prepared_not_frozen, chưa đánh giá. |
| B03 / 22–26/11 | Corpus thật 6 episodes đã validate lại: 51,840 transitions. Policy thu là official pid_water provisional, không relabel thành Base cuối. |
| B04 / 27–29/11 | Đã làm sớm fixed Ridge/persistence offline; MAE/RMSE per-building/zone, plots/model hash trong B04_checks và artifacts. Validation tốt hơn, generated MAE xấu hơn; cần residual/sensor-phase/action-diversity audit trước control. |
| B05 / 29/11–02/12 | NOT IMPLEMENTED. Cần locked common base, enable_b, flag-off identity, copy action, discrete AHU/HWS-only, fallback và paired BASE/BASE+B1 full runs. Predictor một bước dưới policy cũ chưa chứng minh causal response cho pre-start. |
| B06 / 01–04/12 | OPTIONAL, NOT IMPLEMENTED. Chỉ thử bounded online calibration từ transition đã quan sát, reset state theo episode và ablation; tắt nếu yếu/chậm. |
| B07 / 03–05/12 | Chưa nghiệm thu control gain/G2. So cùng Base/suite/source, paired delta, mean/worst/win-loss, comfort/energy/carbon và runtime; không suy gain từ MAE. |
| B08 / 06–08/12 | Chưa thực hiện G3/holdout. Reproduce ledger và candidate composer trước; holdout chỉ mở một lần khi nhóm quyết định, không dùng tune. |
| B09 / 09–11/12 | Notebook/source/AI/time notes hỗ trợ học và vấn đáp; sinh viên tự viết báo cáo và giải thích. Chưa có báo cáo học phần tự viết hoặc nghiệm thu vấn đáp. |

Ưu tiên tiếp: A sửa copy/flag contract; C bổ sung Safe/G0 và composition evidence;
B phân tích residual validation và action coverage với dữ liệu sẵn có trước khi
đề xuất thêm compute. Không mở B05/B06 chỉ vì B02 đã có điểm.

## Delivery evidence — 26/11/2026

Latest suite: `DEV_SMALL_RESULTS.json`; code/test/time/AI evidence: `B_DELIVERY_CHECKS.json`.
Suite status: VERIFIED_FULL_SUITE_ASSEMBLY. 179 passed, 15 warnings, 34 subtests passed in 87.10s (0:01:27). G1 remains NOT APPROVED. Git delivery references belong to actual commit/PR history; do not fabricate future SHA.

## Chuẩn bị nộp thử theo yêu cầu user — 26/11/2026

B01–B04 đã merge PR4, main `ed0791728fbfbccd07bf03c6509fb7f3c7306562`.
User tiếp tục yêu cầu gói đầy đủ và hướng dẫn tự nộp. Đã chuẩn bị builder
`team_tools/build_kaggle_trial.py` và `KAGGLE_TRIAL_GUIDE.md` để hỗ trợ C; không
upload, tự đồng ý Rules, submit hoặc ký G0/G1 thay nhóm.

Nguồn handshake thật: Ayush Rai, TransferPolicy Notebook v1 (Apache-2.0),
https://www.kaggle.com/code/ayushrai1114/transferpolicy-notebook; Data page yêu cầu
subclass server.Policy và chạy server.run, khác CLI evaluate.py local.
Notebook gói embed official PID/PID-plus và candidate A với đúng source hashes,
chỉ bỏ imports tới các class đã định nghĩa trước; wrapper do AI-assisted B viết
kiểm tra action mà không clip/đổi điều khiển. Không đưa Ridge vào policy.
Kaggle data/server không vendoring; license input Kaggle riêng với code Apache.

Replay actual exported cells trên288 observation liên tiếp ×2building ×2policy
khớp BIT_EXACT với code gốc. Đây là replay từ corpus có sẵn, không simulator run
hoặc control score; base class server được stub local. Bootstrap/server/Kaggle
hidden runtime, notebook saved version và Accepted/score vẫn NOT RUN.
Guide nêu rõ UI editor/Submit chưa xem trong tài khoản user; không đoán tên file
output hoặc quota. C tiếp tục owner submission; AI hỗ trợ packaging/tests/guide,
không tự nhận sáng tạo PID hoặc đã đạt thứ hạng nào.

## B04 frozen-model diagnosis — 26/11/2026

Task tiếp theo được user giao khi Safe đang scoring: `B04_DIAGNOSTICS.md/json`
và CLI `team_tools.forecast_diagnostics.py`. Không đổi model/features/normalizer,
không collect/fit/holdout hay can thiệp notebook đang nộp. Reproduce đủ12metric
building×model cũ trong1e-10; input/source hashes kiểm tra trước/sau, no dropped rows.
Giữ ba run diagnostic raw riêng; tổng processCPU40.546875s, không phải person-hours.
Person-hours chưa ghi nhận; tests/previous training/Kaggle không cộng vào số này.

Generated0500 Ridge MAE kém111/120zone; vùng abs(delta)<=0.1K gồm634,143mẫu:
persistenceMAE0.011013 vs Ridge0.132188K. Ridge tốt hơn với delta>1K, giải thích
tradeoff RMSE/MAE về mặt số học. Đây là retrospective label slices, không được
dùng delta tương lai để chọn model/fallback lúc inference. Generated đã xem là
development evidence, không còn là final held-out acceptance cho nghiên cứu mới.

Coverage generated có114/120 reheat channel hằng. Pearson lag chỉ mô tả closed-loop
observations, không causal effect. Reheat readback[t+1] khớp command[t]100%; damper
khớp max(command_native,0.1)100% **trong tolerance1e-5**, không bit-exact/thermal
response. Default floor lấy từ official VAV source, không fit từ generated data.
Large sensor jumps còn tồn tại; B01 physical plausibility chưa đóng. Quyết định
giữ Ridge offline/B05off, validation-led next design; chưa thử model/control mới.

User screenshot trong chat26/11 cho thấy team có TransferPolicy trước đó Succeeded,
PublicScore0.41179; bản SafePID-water Version2 vẫn Notebook Running ở thời điểm
ảnh. Đây là USER_PROVIDED_UI_EVIDENCE, chưa có URL/version-code/runtime độc lập
để lưu ledger đầy đủ. Không gán0.41179 cho SafePID-water/A hoặc tự ký G0/G1;
nhận định cũ “chưa thấy bằng chứng submission nào” đã được bổ sung bằng ảnh này.


## Bổ sung nguồn và evidence — nmindui integration, 09/12/2026

Xem [bàn giao portable](research/nmindui_20261209/README.md) và
[provenance](research/nmindui_20261209/PROVENANCE.json). Upstream nmindui V2
scriptVersionId376604497, Apache-2.0, controller SHA256
43c20dde6ed3a8d9c8afa4736e16a4dbc4e7ec39b43496e60ff9ef0189b33f0b.
R01 sửa reset last_action, giữ action đường chạy hợp lệ; đủ5full DEV-SMALL local,
mean0.011331358017268317. Public0.00953 là số upstream quan sát, không là score
của nhóm. R02 negative pilot; R03 partial3/5 và INCONCLUSIVE_EXECUTION_OR_BUDGET.
Không gán mean5ca hoặc trạng thái release cho R03. Source/code/tests/summary được
publish riêng trong team/research; notebook R01 self-contained trong team/submission.
Raw logs, dữ liệu, đường dẫn máy và model binary giữ local. Runtime hash map ghi
nguồn đã đo; chưa tuyên bố tái benchmark trên main. Phần kế thừa và hỗ trợ AI được
ghi rõ; không suy chữ ký hoặc giờ công thành viên từ commit/test. Default policy,
B05/B06 và quyền truy cập frozen holdout không được thay đổi bởi gói này.

## Quyết định preheat zone–plant — 10/12/2026

User đã chọn nghiên cứu phối hợp preheat trên nền A trước nmindui, giao A/B/C
thực hiện và dừng kỹ thuật sớm để viết báo cáo nộp23:30 ngày14/12/2026.
[Thiết kế](../docs/superpowers/specs/2026-12-10-zone-plant-preheat-design.md) và
[kế hoạch A/B/C](../docs/superpowers/plans/2026-12-10-zone-plant-preheat.md) đề xuất
khóa kỹ thuật20:00 ngày11/12, Asia/Bangkok. A1(zone-only) và A2(zone–plant) phải
được đo lại trên cùng source, đúng5ca×8640; A0(no-preheat) là đối chứng thêm nếu
còn ngân sách. Không dùng bảng3dd6b3a làm điểm baseline của A mới. Giữ nguyên
PI/damper/lead60phút; Ridge vẫn offline, R01/default/holdout không đổi.
Tài liệu kế hoạch AI-assisted bởi Codex; implementation/tests/rollout mới đều
NOT RUN lúc ghi quyết định này. Hướng đã chọn không phải bằng chứng gain.

## R06 component guard — 10/12/2026

R05 audit VERIFIED/KEEP_R04, mean loss tăng0.0054196016%. R06 candidate tách nhánh: chỉ rerank ON khi fan/chiller/coil từng zone/miss từng zone không tăng theo proxy so với winner R04 ở cùng trạng thái. OFF/tie giữ R04; không có safety/return guarantee. Nguồn và phân rã từng ca: research/nmindui_20261209/R06_RESEARCH.md. SciSpace hỗ trợ literature map4paper (abstract/extraction, chưa fulltext). Unit/benchmark NOT RUN, user chạy. Không promote hoặc đổi default; đóng gói Kaggle CPU và competition riêng.

## R06 offline M15 khi Kaggle đang chạy — 10/12/2026

User báo full R04/R06 đang chạy; unit suite trước32passed/1skipped (USER_REPORTED). Thêm reporter R06 chỉ nhận audit VERIFIED, kiểm7gate và guard diagnostics, tái sử dụng reporter R05 theo context tuần tự có finally; không đổi reporter cũ hoặc source numerical nào. Tests mới NOT RUN, figures mới chưa render; upstream auditor vẫn chịu trách nhiệm raw provenance. Walkthrough A và playbook C giải thích proxy cùng trạng thái, trajectory, acceptance và ba nhánh kết quả. M15 notebook giữ controlhashM14;365file frozen nguồn/input khớp canonical và sourceZIPhash giữ nguyên. Không có kết quả/gain R06, không promote.

## M16 độc lập sau reporter unit — 10/12/2026

Reporter suite user báo29passed/32subtests/14warnings; R06_REPORTER_USER_UNIT_EVIDENCE.json giữ đúng thiếu runSHA/JUnit. Thêm syntheticZIPfixture tests/test_audit_r06_results.py cho audit→report,không sửa production hoặccontroller. Newtests NOT RUN. Ma trận B_R06_AUDIT_FAULT_MATRIX.md nêu các ca invaliddiag đã refreshhash để chạm semanticvalidators. Independent staticreview không Critical/Important;frozen365files/sourceZIP/controlhash không đổi. Chờ fullR06 thật,không suy gain từ dữ liệu giả.

## Đánh giá hướng và novelty — 10/12/2026

R06_DEVELOPMENT_DIRECTION_REVIEW.md phân biệt local engineering/experimental contribution với novelty quốc tế. SciSpace priorart xác nhận pressure reset theo damper đã có;R06guard chưa có evidence claim mới toàn cầu. Data reanalysis hai VERIFIEDexports riêng cho thấy92.2016%gainR04 ởFairbanks;gainremaining4=0.0376450% chỉ sensitivity hậu nghiệm,không đổi protocol/holdout.

Hướng ưu tiênnghiêncứu: khoảngcách proxy–reward và AHU→sharedplant composition. Codepump phụ thuộccoil/(water−supply),maxpressure vàboostthreshold9. Ví dụ plant-onlypressure5.895→10.480 chưa chứng minh reachable dispatcherrows hoặc R06 acceptedtradeoff;phải tìm witness/proof trước candidate. Accreviewthứhai nhận addendum này;không sửa controller. R04baseline,R06chờrealexport,không rollout/modeltestmới.

## 11/12 — Userreported leaderboard và plantbound

R01hiểnthị0.00953,R04/R05hiểnthị0.00952 qua5entryusergửi;webtoolkhôngđọcđược,nênchưaindependentverification hoặc uploadedcodebinding. LocalR04M01/M04samecontrol,R05M05/M06samecontrol. Chưa phân biệtrawscore hoặc kếtluậnR05tốtR04;DEVgatesgiữR04. Researchlemma trongreport/R06_PLANT_MONOTONICITY_NOTE.md thu hẹpmechanism:coil1<=coil0 vàsupply1<=supply0 đủcho pressure1<=pressure0 tại cùngcompositionstate. Không implementedguard hoặc returnguarantee. R06Kaggle~7000suserreported,chưaresult.

## 11/12 — Analytic pumpwitnesscandidate

R06_PLANT_WITNESS_CANDIDATE.md dựng11zonecase bằngcùng thermal equations vàgrid;scalarpumpformula8.96697→9.03929,kèmcoil/fan giảm. Chưa chạyactualR04/R06dispatch nênstatus ANALYTIC_CANDIDATE_NOT_SOURCE_EXECUTED. Verifier mới user-run,khôngbenchmark;pin5module,đủ360row,tracer khôngđổiwinner. __new__ injection khôngchứngminh_targets/observer/realepisode reachability. Vượt9làthresholdcrossing,actualboost_until cầnwater_slot. Không sửacontroller/guard/payload;chưa claimcounterexample hoànchỉnh hoặcscoreeffect.

## R06 full đã audit — 11/12/2026

Runr06-e9ffdd3c8111,snapshot4ccc84418870e41a5487ef7db84c0288e961083e,sourcec5cdc33:VERIFIED/KEEP_R04. MeanR04=R06=0.011317605413919627,từngcase/component/meterdelta0. 101855evaluations,1953unrestrictedchanges/rejections,accepted0,weakeligible438255,tínhlặp. Gain/rankactivationfalse. Không thêmguard hoặc promoteR06;không dùnganalyticpumpcandidate chưaverified đểquylỗi cho realno-optrial. Report/portableaudit trong research/nmindui_20261209/R06_RESULTS.md vàr06_verified_20261211.

Pastedsummary khácbyte vớiZIPnhưng parsedJSONbằngnhau. Audit01 INCONCLUSIVE giữlocal;02 dùngexactZIPsummary vàVERIFIED,same-archiveequality khôngdownload/replicationđộc lập. Giữnguyênauditor/controller/payload. ReporterPNG đãxemzerodeltas. Driver10038.29s,setup+run10112.24s,không person-hours.

## 11/12 — Witness đã user-run, khác kết quả full R06

FOUND_DISPATCHER_LEVEL đã được kiểm từ receipt/grid do user chạy: reference 2 → winner 44, guard qua, pump command theo công thức 8.96697 → 9.03929. Coil giảm không đủ bảo đảm pump không tăng khi water−supply cũng giảm. Scope là injected dispatcher inputs, không phải real episode hoặc physical plant/boost execution. Xem report/R06_AFTER_WITNESS.md và research/nmindui_20261209/R06_WITNESS_VERIFIED_20261211.json. Các ghi chú witness NOT RUN phía trước là lịch sử; unit suite witness vẫn NOT RUN.

R06 Kaggle vẫn KEEP_R04: accepted 0, mean bằng R04. Đề xuất nghiên cứu tiếp là shadow rejection/composition diagnostics trước candidate mới, chưa triển khai R07 hoặc thay guard. Không thể phục dựng per-proposal arrays từ counter tổng hợp hiện có.

## 11/12 — Shadow R06 đã implementation, chưa runtime

User đã giao triển khai observation-only shadow. Code mới trong team_tools/{r06_shadow,run_r06_shadow,build_r06_shadow_package}.py, hướng dẫn team/R06_SHADOW_GUIDE.md. R04 gốc vẫn tạo action, probe chỉ đọc bản sao; wrapper có exact action comparison với R04 tham chiếu trên cùng obs. Reason overlap/cost OFF/strict grid rows được tách, pump composition giữ toàn bộ AHU khác tại R04. Có started/failure/timeout receipts và bounded first-N samples; aggregation vẫn full.

Static review và đóng gói không xác nhận actual-episode identity, runtime hoặc gain; tất cả tests/preflight/Kaggle mới NOT RUN. Không thay frozen controller/payload và không phát hành leaderboard notebook cho tooling-only milestone. R04 vẫn baseline; R07 chưa triển khai. Next: user chạy unit suite, preflight 288 và chỉ sau đó diagnosis tối đa2016 bước; không dùng short-run reward làm đối chứng gain.

## 11/12 — Shadow unit lần đầu FAILED do fixture, chưa preflight

USER_REPORTED:31passed/1failed,2.67s. Test composition dùng largecoil nhưng defaultOFF1500 nên baseline=None đúng theo proxy. Test riêng đã đặtOFF20000 để chạm nhánhON vàgiữ mọiassertion cơ chế. Productiontool/controller khôngđổi; post-fix tests/preflight vẫn NOT RUN. Xem research/nmindui_20261209/R06_SHADOW_USER_UNIT_20261211.json. Không quy lỗi fixture thành R06 regression hoặc gain.

## 11/12 — Shadow preflight288 đã kiểm receipt

Fairbanks288 user-run DIAGNOSTIC_COMPLETE; receipt/hash/source/input consistency đã kiểm tĩnh. ActionR04 exact288,mismatch/error0;52rankeval,1100dispatch withoutgrid,strictimprovement0,changedproposal0,samples0. Chưa biết lýdo loại vì chưa cóproposalđổi; không chọnR07 từpreflight này. Nextthu gọnFairbanks2016/trần900s để giữhạnchốtnotebookhômnay. Unit saufixturefix chưa được báo,không suyPASS từpreflight. Xem research/nmindui_20261209/R06_SHADOW_PREFLIGHT_20261211.json.

## 11/12 — Đã chọn hướng R07 sau shadow2016

Fairbanks2016: exact R04 action2016,mismatch/error0,receipt/source/input/ZIP đã kiểm. 156 proposals tại126timesteps: fan và tổngcoil tăng, chiller khôngđổi, tổngmiss giảm. R06 chặn hết,61 tăngpump,3 crossing9; không chỉ bỏguard hoặc lowerfan dưới sàn200. Report: team/report/R06_SHADOW_DIAGNOSIS_RESULTS.md; portable evidence: research/nmindui_20261209/R06_SHADOW_DIAGNOSIS_20261211.json.

R07 hướng được chọn là demand-based hot-water boost reset theo requested coil toàn building, giữ R04 AHU/VAV decision. Spec docs/superpowers/specs/2026-12-11-r07-hot-water-reset-design.md. Status SELECTED_DIRECTION/NOT_IMPLEMENTED/NOT_RUN, không claim gain. 43saveddecisions/40timesteps water>=347 vàpump<=9 chỉ gợi ý headroom, không chứng minh boost dư. Không chạy thêm shadow trước candidate; R04 baseline/notebookfallback giữ nguyên, user yêu cầu chốt notebook hôm nay.

## 11/12 — R07 implementation, runtime pending

New water_reset.py là R04 subclass: target reset theo requested coil toàn building với Pnominal9, factor1.03, bounds332..350; chỉ hạ target của R04. Kiểm complete zone coverage, explicit normalization/role, effective native float32 và activation thật. Histories current delivered heat không đổi. Future action/comfort/pump energy có thể khác, cần đối chứng đầy đủ.

Evaluator/run_nmindui_r07, raw auditor, CPU comparison builder và R07 milestone builder mới; frozen R04/R06 untouched. Unit definitions gồm nonlinear quantization, metadata/roles/zone failures, identity/reset/history, runner/audit/package checks. All runtime NOT RUN. SciSpace chỉ mechanism context, có prior art, không guaranteed saving/novelty. Guide team/R07_KAGGLE_GUIDE.md; R04 fallback nếu full evidence không đủ hôm nay.

## 11/12 — R07 unit và smoke hợp lệ để chuyển full

USER_REPORTED unit57passed/0.99s. Smoke Fairbanks288actualreceipts checked:2verified arms, water reset5/13heating steps,error0; code/tests bằng frozen CPUpackage5188e8f. Source unitrunSHA chưa độc lập ghi lại. Tất cảrewardrow occupancy0, không suy comfort/gain trên episodeoccupied. Full/Kaggle NOT RUN. Giữ nguyên candidate/CPU/M17, chạy MODE=full; không cần thêm local benchmark/shadow trước. R04 baseline/releasefallback giữ nguyên.


## 11/12 — R08 offline results prepared

New report_r08_results/analyse_r08_windows và synthetic tests: exactR08 schema/policy/sourcepins/gates/valid_boost, raised/increase diagnostics; rawZIP/summary/CSV pins và temporalaccounting. Independentstaticreview khôngImportant/Critical;4AST vàsourceZIP/M18freezechecked. Newunit NOT RUN, actualR08full chưa nhận; không simulator/prediction change. Playbook team/report/C_R08_RESULTS_PLAYBOOK.md, cùngNotion18.11.9 cófullcode/tests. R04 baseline, target0.00938unachieved.

## 11/12 — Independent plant microbenchmark đã chạy

User yêu cầu làm nghiên cứu/mô phỏng độc lập trong lúc Kaggle R08 chạy. `report/INDEPENDENT_PLANT_RESEARCH_20261211.md` và `team_tools/plant_microbench.py` dùng official components trên tải nhân tạo, không building rollout. Source02 commit7884591:16ca/0.579s,49unit tests pass/9.25s; source01 superseded do reset-state mismatch đã fix bằng RED→GREEN. Same heat và terminal350K; greedy steady-state water target chỉ tốt hơn0.07264%equivalent energy ở tải cao liên tục, kém ở hai profile thay đổi. Không quy thành score. Nghiên cứu horizon gas+pump+storage là hướng tiếp, chưa controller/MPC mới; R04/R08/controller/CPU/M18 giữ nguyên.

## 11/12 — R09/R10 substantive prestart pilots rejected

User asked more independent algorithm work. R09 per-zone air lead and R10 observer-EMA-mass veto are isolated R04 subclasses, no R08 changes. Source-bound Fairbanks2016paired pilots worsen loss0.75482%/0.79763%, zero guard/target errors, activation77/78steps. Pre-occupation gas reductions are offset later; no mass-causality claim. Both STOP, no full runs/promote.56focused tests and clean-checkout replay pass; M19/M20 stored as RESEARCH_ONLY_PILOT_REJECTED. report/R09_R10_RESULTS_20261211.md records methods, exact deltas, caveats and next decision. R04 fallback; R08 full pending;0.00938 unachieved.


## 11/12/2026 — R08 full về, R11 pilot có gain nhỏ

R08 actual full raw audit VERIFIED/KEEP_R04: mean loss tăng0.00588764%, Fairbanks raised112, bốn ca còn lại không đổi. Summary được lấy exact bytes từ results ZIP, không independently downloaded. R11 isolated post-trim redispatch pilot Fairbanks2016 source220068e4b06fc50cf332f38f4e415392b7dbc3ab giảm loss0.05181660%, comfort+3.023462579e-7, accepted747/769/errors0. Chưa đạt preset0.1% progression gate; không mở full/promote, R04baseline. Source/input/CSV/receipt reconciliation thực hiện; giữ khác biệt pilot/full/LB. Xem report/R08_FULL_R11_PILOT_20261211.md và CURRENT_STATUS.md. M21 là file thử nghiệm, không score hoặc release. Giữ nguyên numerical R04/R08/sourceZIP/M18. Goal0.00938 còn chưa đạt; không infer human hours/authorship từ role A/B/C.


## 11/12/2026 — fetched parallel teammate R15 line

Remote codex/r15-recovered-pulse b791f870548798f07abed6174e7460bbc6446d1d reports full mean gain0.409985957% vs its own R04; Phoenix/Atlanta fail original per-case gates, KEEP_R04. Independent here:59focused tests clean checkout,7source/embedded digests, notebook/control hashes; raw10arms/gateway/score not independently verified. M29 priority exploratory trial, R04 release baseline. Different baseline means drift5.2508077e-7; compare within-run only. Rxx identifiers collide across branches (ourR11 posttrim vs teammateR11 economic water); use branch+policy+SHA/controlhash. Do not auto-merge conflicting files or claim teammate controller authorship. Full details in report/R08_FULL_R11_PILOT_20261211.md.


## 11/12/2026 — source-bound reported R15 ablation, unchanged M29 scoring

User says M29 running/awaiting score, no independently verified live handle or score. R08 submitted ZIP/pasted summary match previous raw audit; KEEP_R04. New offline R13/R14/R15 metadata/source comparison validates arithmetic, fivecases/tenartifacts/8640, reported baseline CSV identity, preserved parent modules and complete M29 seven-source manifest. pressure_trim bytes differ by helper extraction; narrowly inlined AST checked and disclosed, not general runtime-equivalence proof. Reported R13/R15 candidate CSVs identical Fairbanks/Atlanta/Singapore with pulse0. Denverpulse75 gives comfort benefit but weightedcost/carbon rise; Phoenixpulse38 worsens allthree. Cannot fix Atlanta solely by pulse guard. Removingonly observed positiveR15-R04deltas withothercasefixed adds0.00581559percentagepointsDEV (0.40998596→0.41580154%); not a feasible bound or LBforecast.18focused tests pass; no simulator/newprediction. See report/R15_ABLATION_DIAGNOSIS_20261211.md. Need actualM29version/score and rawR15bundle beforepromotion; goal unachieved.
