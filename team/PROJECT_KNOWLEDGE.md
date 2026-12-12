## 12/12/2026 — R31/M51 đã kiểm, không ưu tiên nộp

[Phân tích R31](research/nmindui_20261209/R31_RESEARCH.md) có đủ 10 lượt. Mean loss cao hơn R30 0,0348%. Giữ R04 làm chuẩn và R30/M50 là bản thăm dò ưu tiên hơn M51. Chưa ghi nhận điểm Kaggle mới.

## 12/12/2026 — R30/M50 đã kiểm đủ 25 lượt, giữ R04

[Đối chứng R30](research/nmindui_20261209/R30_RESEARCH.md) giảm mean loss DEV 0,9409% so R04 và 0,6671% so R20. Phoenix vượt ngưỡng tiện nghi, Fairbanks tăng loss so R28C. [M50](submission/experimental/Team3_R30_M50_20261212.ipynb) chỉ để nộp thử. Chưa có điểm M50. Mốc public đã biết của R20 là 0,00949.

## 12/12/2026 — R28/M48 và R28C/M48C là hai bản khác nhau

**Không nộp nguyên bản nào. Giữ R04.** [R28](research/nmindui_20261209/R28_TRACE.md)
giảm loss Denver 1,7038% so R27 nhưng tăng 0,0810% ở Phoenix. Đồng đội
đã ghép R26C với R27 thành [R28C](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/3597b26/team/research/nmindui_20261209/R28C_RESEARCH.md).
So R26C, Fairbanks giảm 0,3582% nhưng Denver tăng 1,4228%. Tiếp theo cần
kiểm riêng tác dụng bảo vệ phòng đang cần sưởi. Không cộng gain hai nhánh.

## 12/12/2026 — R27/M47, 15 lượt đã xác minh, giữ R04

[Đối chứng ba bản](research/nmindui_20261209/R27_COMPARISON.md). R27 giảm mean
loss 0,5012% so với R04 và 0,2262% so với R20, nhưng tăng phạt tiện nghi vượt
ngưỡng ở Denver và Phoenix. Bỏ Fairbanks thì R27 kém R20 0,2782%.
M47 chỉ để thăm dò. Mốc điểm R20 0,00949, chưa có điểm R27 được cung cấp.
Mục tiêu 0,00938 chưa đạt. Các ghi chú một ca bên dưới là lịch sử.

## 12/12/2026 — R27/M47 qua sàng lọc Fairbanks so với R20

**Giữ R04 làm chuẩn.** [R27/M47](submission/experimental/Team3_R27_M47_20261212.ipynb)
có thể nộp thăm dò. [Phân tích](research/nmindui_20261209/R27_RESEARCH.md)
và [JSON](research/nmindui_20261209/R27_RESULTS.json) xác minh 2 × 8.640 bước.
Loss giảm 0,39443%, phạt tiện nghi giảm 12,43% so với R20. Mới 1/5 ca,
chưa có điểm R27. Mốc công khai R20 0,00949, mục tiêu 0,00938.
Chưa thay controller mặc định. Các cập nhật cũ bên dưới là lịch sử.

## 12/12/2026 — R26/M46 bị loại ở Fairbanks

**KEEP_R04. Không nộp M46.** [Số liệu đối chứng](research/nmindui_20261209/R26_RESULTS.json)
và [phân tích](research/nmindui_20261209/R26_RESEARCH.md). Cặp chạy từ bc60571
đã xác minh 2 × 8.640 bước. Loss giảm 0,00655% so với yêu cầu 0,1%.
Phạt tiện nghi tăng 6,99843e-6, vượt trần 1e-6. Không chạy tiếp bốn ca.
Chưa có điểm R26. R20/M36 vẫn là mốc 0,00949. Các trạng thái trước đây là lịch sử.

## 12/12/2026 — R26/M46, giới hạn hoãn khởi động theo phản hồi

[Thiết kế và tiêu chí](research/nmindui_20261209/R26_RESEARCH.md). Nhánh này
từ R24 44c51de. R23Fast M45 ở nhánh codex/r23-runtime (ac854ae), khác R25 M45
đã loại. M43 timeout. R20/M36 0,00949 vẫn là điểm tốt nhất đã biết, mục tiêu
0,00938 chưa đạt. Giữ R04. Các trạng thái cũ bên dưới chỉ là lịch sử.


> Cập nhật cuối11/12/2026: KEEP_R04. DIB/Fairbanks2016 thất bại gate, không có gain mới; M29 chỉ sourcebound/storedonecase. RawR15full không có và không còn được yêu cầu. [CURRENT_STATUS](CURRENT_STATUS.md) và [báo cáo mới](report/M29_DIRECTIONAL_RESEARCH_20261211.md) thay các trạng thái lịch sử “đang chạy” hoặc đề nghị R18-first bên dưới.

# Nguồn gốc, AI và tri thức làm việc chung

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


## Bố cục đọc và báo cáo — 10/12/2026

[Mục lục hiện hành](HANDOFF_20261210.md) gom đường đọc kiến trúc, thuật toán,
phương pháp, báo cáo và thuyết trình. Tài liệu lịch sử dùng để tra nguồn;
không lấy trạng thái PENDING cũ làm kết luận hiện tại.

Đợt dọn trên `1725eb3` giữ nguyên toàn bộ mã/config/evidence và 4 notebook
đại diện: R01, R04 M13, R05 M12, CPU R01/R04. Notebook trùng và manifest cũ
được tra qua liên kết Git cố định trong [nhật ký mốc](submission/MILESTONE_LOG.md).
Không sinh thêm notebook cho thay đổi tài liệu thuần túy. Chú giải đọc hàm
nằm trong [giải thích thuật toán](report/A_ALGORITHM_EXPLANATION.md).

Thay đổi chỉ bố cục/tài liệu, có AI hỗ trợ, không tạo gain mới. Kiểm byte,
code cells và liên kết đạt; runtime NOT RUN. Chi tiết phạm vi và giới hạn ở
[nhật ký phát triển](DEVELOPMENT_LOG.md). Chưa commit/push/merge.


## 11/12/2026 — autonomous research sprint status

The user authorized whole-system implementation, bounded runtime experiments,
Kaggle upload/submission, milestone commits and pushing improvements. Earlier
manual-only notes do not block these actions in this sprint.

R04 remains the default. R09's completed paired DEV-SMALL mean improves by
0.2210816%, but fails per-case loss/comfort gates; see
[portable result](research/nmindui_20261209/R09_RESULTS.json). Kaggle R09 is
NOT_SUBMITTED at this entry; current verified UI baseline is rounded0.00952.
No unrounded leaderboard value or source-hash binding is inferred.

Separate candidates have notebooks M22–M25 and research notes: R10 startup
margin guard, R11 pump/boiler economic reset, R12 continuous economizer mixing
points, R13 recovery after R09's observed empty day. Their implementation
checks are logged; runtime is running/queued, not evidence of control gain.
Do not add their estimated benefits or combine their results implicitly.

### 11 Dec 2026 — latest independent research branch

R04 remains the baseline. The R20 teammate branch is the strongest new full-roster research parent, with all five total losses improved and one failed comfort gate. The one-step passive reserve improved R20 comfort locally while missing R04 total-loss gates. Consensus occupancy and V10 transfer pilots also stopped. See team/report/R20_PASSIVE_RESERVE_20261211.md for the source-bound comparisons and the limits of the attribution.


## 12/12/2026 — R22 economic horizon implementation

Đã fetch cập nhật nhóm; dùng b300f9f (M39–M41) làm nền của nhánh
`codex/r22-economic-horizon`, giữ nguyên checkout và các bằng chứng R04–R21.
User yêu cầu tiếp tục triển khai tự động và tìm thay đổi lớn, thay cho việc
chỉnh ngưỡng nhỏ. R22 tìm chuỗi AHU liên tục trong 60 phút bằng CEM, tái dùng
mô hình từng phòng và chỉ thực thi lệnh đầu. Giữ learner/occupancy/preheat/HWS;
không sửa simulator/reward hoặc mở holdout.

Source mới: economic_horizon.py, evaluator/runner R22, nhánh builder hiện có
và tests/test_economic_horizon.py. Thiết kế, công thức và nguồn tại R22_RESEARCH.md.
39 tests passed, 1 optional schema skip (1.00s); microbenchmark đo 10–16ms mỗi
dispatch trên fixture 1/12/60 phòng, zero guards. Đây là kiểm chứng phần mềm,
chưa phải cải thiện điều khiển. Reviewer đang kiểm độc lập trước pilot.
Không có điểm R22; lần đọc UI mới nhất R20 vẫn Notebook Running, R04/R13/R15
hiển thị 0.00952. Bước tiếp: review source, package sạch, smoke và pilot có
đối chứng. Nguồn và code mới có Codex hỗ trợ; giờ công cá nhân chưa biết.


## 12/12/2026 — R23 expected normalized-regret formulation

While R22 stayed frozen in its own checkout, inspected the official scorer.
It averages comfort per person, while the inherited objective sums target gaps
with30000W/K. Derived public-prior normalized energy/carbon coefficients and
a conditional occupancy-share comfort cost; independent math review confirmed
the illustrative11576.724W/K slope and identified required assumptions.
R23 reuses CEM but scores the true comfort band with analytic Gaussian expected
shortfall, not a five-point quadrature or a claimed exact hidden reward.
Published prior scales, fixed observed occupancy across horizon, independence,
capped-error proxy and omitted tank dynamics are explicit limitations.

Changed: expected_regret.py, owned hooks in economic_horizon.py, evaluator/
runner R23, existing milestone builder and tests/test_expected_regret.py.
38passed/1optional schema skip4.16s; scalar scorer, independent integration,
historical M42 replay, flag-off, reset and embedding verified. No R23 simulator
or leaderboard result. Prospective bounded-comfort gates differ from R22 and
are reported separately; old strict rule remains visible, not relabeled PASS.
Source/analysis/tests are AI-assisted. No new dependency install or holdout use.


### 12/12/2026 — R23 pre-simulator source freeze

AUTO mode now scores the same expected comfort objective as the rollout;
explicit per-block ON/OFF is retained through whole-trajectory CEM scoring.
Default R22 sampling and active M42 replay remain unchanged. Independent
review verified the old-stage regression fails and the corrected path passes.
Focused final check: 41 passed, 1 optional schema skip in 2.49s; diff check clean.
Final 8-dispatch fixtures (1/12/60 rooms) wall 0.096665/0.120088/0.193344s,
CPU 0.091856/0.113807/0.176021s. No simulator or leaderboard gain at this point.
R22 stopped after two pairs with small gains/carbon increases; its separate
383c331 result commit was pushed. Next: source-bound M43, package review,
then R23 full Fairbanks screen under the prospectively declared gates.
New code/tests/docs have Codex assistance; human hours remain unknown.


## 12/12/2026 — R23 closed at user review checkpoint

R23 source/package c012510/c3916a8 was committed and pushed. Focused checks
41passed/1optional skip; fresh checkout11passed; independent source/package
review PASS. Paired simulator screen completed Fairbanks and Denver only,
4arms×8640,2964occupied steps per arm, guards0. Offline source/input/receipt/
runtime/reward audit VERIFIED_PARTIAL before any result commit. Relative loss
changes -0.1938926%/-0.0371702%. Cost/carbon decrease in both; Denver weighted
comfort rises0.2871131% (absolute2.0947126e-7), within declared bounds.
No five-case mean or promotion. User requested finish-current-and-stop;
Phoenix baseline was interrupted and its partial receipts preserved. No R23
simulator process remains. Portable evidence: research/nmindui_20261209/R23_RESULTS.json.

M43 gateway V1/script381420745 SUCCEEDED848.1s on a separate Atlanta gateway
case; submitted02:03:38 Asia/Ho_Chi_Minh, observed Notebook Running, score
unknown. R04 stays baseline, final selection0/2 unchanged. Kaggle result is
not a DEV score. New source/tests/docs/package and analysis have Codex
assistance; no human-hours estimate. No new candidate after the stop request.
Next action requires user review; the research note holds unimplemented
partial-heat and deadline-startup hypotheses with their required checks.
R22's383c331 two-case result is copied unchanged for shared context.

## 12/12/2026 — Kết quả mới sau R23

[Nhật ký R24](research/nmindui_20261209/R24_RESEARCH.md) cho thấy phần lớn
mức tiết kiệm trước 06h bị bù trừ sau đó tại Fairbanks. Giữ R04 làm đối chứng.
R20/M36 đạt 0,00949 public. R23 hết thời gian chấm, dù chạy thử thành công.
