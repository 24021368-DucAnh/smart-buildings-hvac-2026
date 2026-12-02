# Nguồn mã và kết quả kiểm chứng

Tài liệu được lập ngày **26/11/2026** và bổ sung theo các mốc bên dưới. Mỗi mốc giữ kết quả và giới hạn tại thời điểm đó. Các số liệu đi kèm trạng thái kiểm chứng và giới hạn sử dụng.

## 1. Nguồn ưu tiên và phiên bản

1. Quy định cuộc thi/giảng viên đã xác nhận; các điểm chưa xác nhận giữ UNVERIFIED.
2. Mã nguồn được pin và log thực chạy.
3. FINAL v2.1: 00_START_HERE, 01_MASTER_PLAN, 02_COMMON_CONTRACT,
   04_MEMBER_B, 06_TEMPLATES; các PDF do thành viên cung cấp, không vendoring vào Git.
4. Ý tưởng và tài liệu tham khảo cần được kiểm chứng với các nguồn trên.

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

## 2. Nguồn code và trách nhiệm

Base điều khiển dùng các policy quy tắc/PID từ starter kit. Mô hình B04 là Ridge dự báo ΔT từ dữ liệu transition; đây là thuật toán có sẵn được triển khai và kiểm chứng cho bài toán. Policy chạy offline.

A phụ trách điều khiển van phòng; B phụ trách dữ liệu, đặc trưng, mô hình dự báo và đánh giá; C phụ trách plant, tích hợp và đóng gói. Hiệu quả của module điều khiển cần được chứng minh bằng ablation. Kiểm tra kỹ thuật và xác nhận nghiệm thu của nhóm là hai bước riêng.

| File/phần | Nguồn và mức kế thừa | Kiểm chứng |
|---|---|---|
| `smart_buildings/`, `score_leaderboard.py`, dependencies, LICENSE/NOTICE | Official starter kit | Giữ nguyên; B đọc/dùng APIs, không viết lại evaluator/reward |
| `team/policy/*`, `team/evaluate_a.py`, MEMBER_A_LOG | Code A từ Git `3dd6b3a` | B audit và benchmark. |
| `team_tools/audit_data.py` | B mới, gọi loader/metadata chính thức, đối chiếu sensor/proto/normalizer | unit tests + runtime audit hai building |
| `benchmark.py`, `run_batch.py`, `score_generated.py` | B mới bao quanh official evaluator/summary; công thức từ FINAL v2.1 | tests âm membership/steps/NaN/duplicate, smoke/full thật |
| `dataset.py`, `collect_transitions.py` | B mới, dùng official env/policy/metadata, lưu NPZ và provenance | synthetic contract tests + corpus thật; không lấy latent state làm feature |
| `forecast.py` | B mới triển khai Ridge chuẩn bằng NumPy, persistence và causal features | đối chiếu sklearn trong test, train-only, model reload/reproduction |
| `forecast_diagnostics.py` | B mới tái dùng validator/causal features/frozen model B04; không fit/simulator | residual/slices/coverage/past-lag/readback và artifact binding tests; nguồn phase là simulator/vav/environment official |
| `prepare_scenarios.py` | B adapter đường dẫn từ whitelist B03 | giữ source, chỉ đổi đường dẫn và metrics destination, tests + generated smoke |
| `audit_main.py`, `compare_bases.py`, `assemble_benchmark.py` | B mới, gọi lại evaluator/wrapper A/receipt | audit ownership, bounded jobs, strict assembler và provenance tests |
| `tests/*`, notebook B, manifests, registry, ghi chú B | B mới theo FINAL v2.1 và source APIs | số thật lấy từ output; fixtures synthetic không phải score mô phỏng |
| C / submission | Chưa có bằng chứng đủ trong repo tại lần đọc 26/11 | Chờ hồ sơ nguồn, thời gian và receipt Kaggle của C |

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
| Hai case Base × ba policy | 25–26/11/2026 | 6 full runs; A/Phoenix bổ sung 468.160 s wall, 0.124722 CPU-core-hours |
| Hoàn thiện DEV-SMALL / delivery | 26/11/2026 | Đủ 15/15 full cases, strict assembly exit 0; xem DEV_SMALL_RESULTS/B_DELIVERY_CHECKS |

UTC/ISO timestamps trong registry là thời gian thực của công cụ; diễn giải ngày
cho nhóm theo Asia/Saigon. Wall-clock là thời gian chờ hoàn tất, CPU-core-hours
lấy từ process CPU khi đo được. Timeout/interruption không có CPU đầy đủ thì
để trống/null. **Person-hours của B/A/C chưa có worklog xác nhận, không suy đoán.**
Không cộng CPU-hours với giờ lao động cá nhân; không suy giờ làm từ số commit.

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
  chưa được giao. Người dùng đã cho phép merge phần B đạt kiểm chứng ngày 26/11; điều
  này không phải Kaggle authorization hoặc G1 approval.
- DEV-FULL 30, full generated-dev 20, frozen holdout, B05/control gain và online
  B06 chưa chạy. Tối ưu theo evidence và paired ablation, không bảo đảm top điểm.
- Suite ngày 26/11 đã VERIFIED_FULL_SUITE_ASSEMBLY trong `DEV_SMALL_RESULTS.json`.
  A có mean thấp nhất nhưng còn regression Denver/Phoenix; không chọn theo mean
  đơn lẻ hoặc hardcode policy theo building/weather ID.

## 7. Cách tiếp tục và cập nhật tri thức

Đọc README, file này, kế hoạch B và small checks. Xác minh Git status/HEAD trước
thay đổi. Mỗi task cập nhật source/revision/trách nhiệm, lệnh và exit code thực, output
status, wall/CPU scope, hạn chế và next step. Khi merge, kiểm tra staged files
không chứa machine paths/data/binaries; chạy test ở clone không có generated data.
Kết quả kiểm tra kỹ thuật chưa thay xác nhận nghiệm thu của nhóm. Giữ Safe và snapshot trước.

Notebook B và MAIN_B04_REVIEW là ghi chú để hiểu/tái hiện, không phải báo cáo học
phần do sinh viên tự viết. Mỗi thành viên phải tự giải thích feature, split, loss,
nguồn code, đóng góp mới và kết quả thất bại khi vấn đáp.

## 8. Tiến độ B01–B09 theo FINAL v2.1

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
| B09 / 09–11/12 | Notebook/source/time notes hỗ trợ học và vấn đáp; sinh viên tự viết báo cáo và giải thích. Chưa có báo cáo học phần tự viết hoặc nghiệm thu vấn đáp. |

Ưu tiên tiếp: A sửa copy/flag contract; C bổ sung Safe/G0 và composition evidence;
B phân tích residual validation và action coverage với dữ liệu sẵn có trước khi
đề xuất thêm compute. Không mở B05/B06 chỉ vì B02 đã có điểm.

## Bằng chứng bàn giao — 26/11/2026

Latest suite: `DEV_SMALL_RESULTS.json`; code/test/time evidence: `B_DELIVERY_CHECKS.json`.
Suite status: VERIFIED_FULL_SUITE_ASSEMBLY. 179 passed, 15 warnings, 34 subtests passed in 87.10 s (0:01:27). G1 remains NOT APPROVED. Git delivery references belong to actual commit/PR history; do not fabricate future SHA.

## Chuẩn bị nộp thử theo yêu cầu người dùng — 26/11/2026

B01–B04 đã merge PR4, main `ed0791728fbfbccd07bf03c6509fb7f3c7306562`.
Người dùng tiếp tục yêu cầu gói đầy đủ và hướng dẫn tự nộp. Đã chuẩn bị builder
`team_tools/build_kaggle_trial.py` và `KAGGLE_TRIAL_GUIDE.md` để hỗ trợ C; không
upload, tự đồng ý Rules, submit hoặc ký G0/G1 thay nhóm.

Nguồn handshake thật: Ayush Rai, TransferPolicy Notebook v1 (Apache-2.0),
https://www.kaggle.com/code/ayushrai1114/transferpolicy-notebook; Data page yêu cầu
subclass server.Policy và chạy server.run, khác CLI evaluate.py local.
Notebook gói embed official PID/PID-plus và candidate A với đúng hash mã nguồn,
chỉ bỏ imports tới các class đã định nghĩa trước; wrapper do B tích hợp
kiểm tra action mà không clip/đổi điều khiển. Không đưa Ridge vào policy.
Kaggle data/server không vendoring; license input Kaggle riêng với code Apache.

Replay actual exported cells trên288 observation liên tiếp ×2 building ×2policy
khớp BIT_EXACT với code gốc. Đây là replay từ corpus có sẵn, không simulator run
hoặc control score; base class server được stub local. Bootstrap/server/Kaggle
hidden runtime, notebook saved version và Accepted/score vẫn NOT RUN.
Guide nêu rõ UI editor/Submit chưa xem trong tài khoản người dùng; không đoán tên file
output hoặc quota. C tiếp tục owner submission; các phần đóng gói, kiểm thử và hướng dẫn không thay đổi thuật toán PID hoặc chứng minh thứ hạng.

## B04 frozen-model diagnosis — 26/11/2026

Task tiếp theo được người dùng giao khi Safe đang scoring: `B04_DIAGNOSTICS.md/json`
và CLI `team_tools.forecast_diagnostics.py`. Không đổi model/features/normalizer,
không collect/fit/holdout hay can thiệp notebook đang nộp. Reproduce đủ 12metric
building×model cũ trong 1e-10; input/source hashes kiểm tra trước/sau, no dropped rows.
Giữ ba run diagnostic raw riêng; tổng processCPU40.546875 s, không phải giờ lao động cá nhân.
Person-hours chưa ghi nhận; tests/previous training/Kaggle không cộng vào số này.

Generated0500 Ridge MAE kém111/120 zone; vùng abs(delta)<=0.1 K gồm 634,143 mẫu:
persistenceMAE0.011013 vs Ridge0.132188 K. Ridge tốt hơn với delta>1 K, giải thích
tradeoff RMSE/MAE về mặt số học. Đây là retrospective label slices, không được
dùng delta tương lai để chọn model/fallback lúc inference. Generated đã xem là
development evidence, không còn là final held-out acceptance cho nghiên cứu mới.

Coverage generated có 114/120 reheat channel hằng. Pearson lag chỉ mô tả closed-loop
observations, không causal effect. Reheat readback[t+1] khớp command[t]100%; damper
khớp max(command_native,0.1)100% **trong tolerance 1e-5**, không bit-exact/thermal
response. Default floor lấy từ official VAV source, không fit từ generated data.
Large sensor jumps còn tồn tại; B01 physical plausibility chưa đóng. Quyết định
giữ Ridge offline/B05off, validation-led next design; chưa thử model/control mới.

Người dùng screenshot trong chat26/11 cho thấy team có TransferPolicy trước đó Succeeded,
PublicScore0.41179; bản SafePID-water Version 2 vẫn Notebook Running ở thời điểm
ảnh. Đây là USER_PROVIDED_UI_EVIDENCE, chưa có URL/version-code/runtime độc lập
để lưu ledger đầy đủ. Không gán0.41179 cho SafePID-water/A hoặc tự ký G0/G1;
nhận định cũ “chưa thấy bằng chứng submission nào” đã được bổ sung bằng ảnh này.

## Member C — foundation ngày 30/11/2026

Nhóm đã xác nhận dùng PID-water làm Base theo thông tin Member C cung cấp. `configs/base_lock.yaml` lưu nguồn, hash và bằng chứng liên quan. C bổ sung Composer/Validator cùng `tests/test_contract.py` và `tests/test_composition.py`. Base tham chiếu là `e5363a0`, code C mới đang là thay đổi local và được nhận diện bằng hash trong log kiểm chứng.

42 test mới đạt, 240 test đã chạy đạt cùng 34 subtest. Test fixture có Git add/commit được dành cho người dùng. Smoke thật 288 bước với flags tắt khớp action PID-water từng byte và reset khớp Base mới. Chưa có đánh giá cải thiện control score cho Composer. A cần bàn giao interface/reset, B/C cần chốt mức đặt khi khởi động và đăng ký group policy vào runner. C04 cung cấp mapping áp suất đã kiểm chứng trước khi C ghi các slot đó.

## Member C — hardening Task 4 ngày 01/12/2026

C bổ sung kiểm thử trước khi sửa Composer/Validator: metadata bắt buộc và nhất quán, alias bộ nhớ đầu vào/đầu ra, context do Composer tạo, Base gọi đúng một lần mỗi bước và reset qua nhiều episode. Comment/docstring mới dùng tiếng Việt không dấu. Phần này kế thừa PID-water chính thức tại Base `e5363a0`; không thay thuật toán A/B hoặc simulator/reward/evaluator.

VERIFIED: 81 test foundation; regression đã chạy đạt 279 test và 34 subtest, 14 cảnh báo dependency, pytest 91,60 giây và tiến trình wall 93,294 giây. Test Git staging được giữ cho người dùng, không chạy lại tự động. Replay PID-water thật trên observation tổng hợp gồm hai episode × 32 bước, hai kích thước K/V và hai cách sắp mapping khớp từng byte khi flags tắt; không phải control score. Smoke 288 bước ngày 30/11 là evidence của phiên bản trước; smoke/full với code hardening hiện tại NOT RUN. CPU và giờ lao động cá nhân của lượt này chưa đo.

Nền ghép đã qua kiểm thử local, còn chờ người phụ trách kiểm tra và bàn giao module thật: A cần copy action, reset, action_slots và factory/config tương thích; B review đăng ký composed trong evaluator process con, giữ tương thích phần thay chuỗi bootstrap của compare_bases; A/B/C chốt mức đặt khi B bật máy sau C. Phương án wrapper mới chỉ là đề xuất, chưa sửa runner. Mapping áp suất còn thuộc C04; C mặc định không được ghi nhóm áp suất thô. Chi tiết API và đề xuất nằm trong README. Raw logs và fingerprint nguồn giữ local; chưa chuyển sang Task 5/C05, chưa commit/push hoặc nộp Kaggle.

## Member C — C04 Plant Audit ngày 01/12/2026

Người dùng đã review/chấp nhận Task 4 foundation theo 81 targeted, 279 regression/34 subtests và synthetic parity; yêu cầu không mở rộng Composer/test khi chưa có vấn đề cụ thể. C04 được duyệt đầy đủ năm bước, chỉ audit source/dữ liệu và tạo tài liệu. Source hiện tại `101033c46aeb72a358b24c7f59071daea2604068`; giữ nguyên Base lock/source IDs lịch sử. [C04_PLANT_AUDIT.md](C04_PLANT_AUDIT.md) lưu công thức, nguồn và Knowledge Transfer.

VERIFIED FROM SOURCE: năm action groups có cùng native ranges trên 30 config public train; pressure binding được đối chiếu exact device/field tuples, thêm dictionary runtime lịch sử train1/train8. Các slot minh họa không phải constants inference. Metadata hiện không có ordered action-name map, pressure_indices còn gom unknown: unseen binding chưa chứng minh thì không tự cấp quyền. AHU chỉ cooling; SAT sensor trả setpoint, r cap 0,7 và p floor200 Pa trong config hiện tại; water pressure dùng bar, flow Kv chia3600. Coil có effectiveness/discharge saturation, boiler tank có quán tính. Base mặc định USE_SENSOR_BAND=False và USE_WORST_ZONE=False; không suy hành vi từ tên lớp/docstring. HWS heating_request_count không phải effective heat demand. Boiler energy-balance không gate OFF nên HWS OFF không tự chứng minh gas0.

VERIFIED FROM EXPERIMENT — lịch sử, kiểm số học hôm nay: đủ 15 DEV-SMALL exports; Base mean 0,08769696, Comfort/Energy/Carbon share45,33%/23,75%/30,92%. Fairbanks Base loss 0,30178389, E+C69,05%; A giảm Fairbanks chủ yếu E+C, không comfort. Denver/Phoenix A tiết kiệm chi phí nhưng comfort xấu hơn và tổng loss tăng. Ba CSV Base Fairbanks8640 dòng/file finite/aligned, reward sum khớp; chưa có pressure/water/valve trace hoặc producer receipts để quy nguyên nhân. Empty-step E+C chiếm30,10% loss Fairbanks không đồng nghĩa tránh được toàn bộ. Shipped reference0,21167865 khác numerical simulator lịch sử, không dùng làm paired control baseline mới.

HYPOTHESIS: H1 AHU pressure trim-and-respond3,80/5, H2 SAT–recirc3,60/5, H3 water pressure 3,25/5 theo weights user35/25/20/15/5. Điểm là lựa chọn nghiên cứu, không simulation result. Chưa chọn/triển khai C05, fit model hoặc dùng simulator internals làm inference features. Ưu tiên H1 có điều kiện mapping/handoff; paired test phải đủ 5×8640 mỗi phía và xét comfort/worst-case, sau đó same-A/B integration ablation. Smoke288 trên Composer hiện tại mới là đề xuất có budget/acceptance, cần người dùng duyệt riêng.

UNKNOWN/handoff: tỷ trọng fan/AC/pump/gas, saturation frequency, cold-vs-hot occupied-zone causes và gain từng H; cần B bàn giao raw receipts/source/config/trajectory và review runner registration, A bàn giao interface/reset/copy. C trước B nên không biết final ON intent; tránh dựa Base discrete để bỏ chuẩn bị startup setpoints. Không đổi order/ctx/runner trong C04. Chờ người dùng review C04, chọn hướng rồi mới lập C05 trước G2 ngày 05/12. Không chạy simulator, holdout, test suite mới hoặc thao tác ghi Git hoặc Kaggle trong audit.

## Member C — C05 H1b implementation ngày 02/12/2026

Người dùng chấp nhận C04/chọn H1b và cho phép implementation/tests, vẫn yêu cầu review trước simulation. [C05_H1B_IMPLEMENTATION.md](C05_H1B_IMPLEMENTATION.md) là handoff. Source nền101033c; code C1 mới local, source/test hashes lưu riêng. Module, kiểm thử và tài liệu thuộc phần C; thuật toán T&R và PID-water là các phương pháp kế thừa.

`AdaptiveStaticPressureController` trong module_c dùng local named action records + action_spec hợp lệ để resolve từng AHU pressure, loại HWS/unknown; không nhận raw index/verified flag để cấp quyền. Binding scope LOCAL_ONLY; metadata Kaggle thiếu ordered map thì empty action_slots/no-op và xóa state, deployment UNKNOWN. Dictionary runtime lịch sử train1/train8 được đối chiếu bằng test, không có metadata runtime hoặc simulator mới. Semantic resolver kiểm consistency, caller còn phải lưu provenance records public API.

Bốn defaults 0.25 K/0.025/0.15/M3 giữ nguyên. Heating/mixed/reheat chưa quiet thì RECOVER về0; cooling đủ authority/cap mới RESPOND; low demand TRIM; HOLD giữ residual quanh Base mới. Dwell theo consecutive condition, interval theo call M/2M riêng. Warmup/ON feedback, OFF/reset/jump/invalid hard fallback có reason. Rate limit chỉ correction; back-calculate state theo float32 emitted request, không nhận đó là physical response. B off vẫn chạy C; B on chưa handoff thì no-op, không sửa discrete.

VERIFIED FROM EXPERIMENT — synthetic tests only:45 test C1; targeted 126passed0.40 s; regression 324+34 subtests,14 warnings,pytest 84.33s/process wall 85.375 s,exit 0. Test fixture Git staging vẫn dành người dùng, không chạy lại. Independent review tìm lỗi normalizer một AHU làm mất binding khác;2 test đỏ tái hiện rồi sửa per-AHU, patch review đã xác nhận. Metadata MappingProxy được snapshot ở C1; Composer/Validator/A/B/runner/official giữ nguyên. Code/test comments/docstrings Việt không dấu.

Diagnostics mặc định không ghi log; bật counters/snapshot để phân biệt actual modified timesteps và AHU-steps, mode counts/fallback reasons/pressure/floor/cap proxy. Activation0 không chứng minh gain. HYPOTHESIS giảm loss chưa có simulation evidence; C06/Optuna/CMA-ES/holdout chưa chạy. Next gate: người dùng kiểm tra phần mã thay đổi, quyết định local-only smoke và B review registry/config/binding provenance; Kaggle mapping còn UNKNOWN. Không thao tác ghi Git hoặc Kaggle hoặc gửi tin B qua công cụ.

## Deadline Mode — 02/12/2026

Ưu tiên hai candidate mới, không đổi tên/no-op để đủ số lượng. [DEBT_REGISTER.md](DEBT_REGISTER.md) là sổ nợ ngắn; source/receipt thô giữ local. Bản evaluate Data Kaggle khớp byte local; core relay dùng protobuf map cho dict, nên không dựa vào normalizer key order để suy named pressure binding. Kiểm tra schema/protobuf là tổng hợp, chưa phải actual relay/simulator. C1 deployment hiện BLOCKED theo đường binding đang có; C1/Composer/Validator/Base/A/B/runner giữ nguyên trong milestone này.

Builder bỏ prose ngày/commit/G1 ghi cứng; 7 focused packaging tests đạt, code cells/metadata trước-sau giống nhau. A remote pin `67e550c46e9208883f4d2ccb65b4d8cfda134b0e` có thay đổi preconditioning/OFF và được đề xuất dự phòng, chưa sự chấp thuận của người phụ trách hoặc benchmark mới. UI checkpoint A Stage1 e2c9ae5 V2 Succeeded/0.04832 không chứng minh bản A mới. Simulator budget/fallback selection còn chờ người dùng; mọi thao tác ghi Git hoặc Kaggle vẫn do người dùng.

## A67 fallback — owner permission và smoke ngày 02/12/2026

Người dùng duyệt fallback A67 và xác nhận A cho phép đúng revision 67e550c. Hai file A được chép nguyên/kiểm blob hash, Base closure khớp revision A; không Git merge hoặc chỉnh thuật toán. C1 đóng băng trong sprint, không nghiên cứu mapping hoặc mở rộng Composer. Actual checkpoint V2 ID 374336850 khớp class AST e2c9ae5; score0.04832 không gán A67.88 kiểm thử trọng tâm và192step synthetic replay đạt; smoke A/Base288 đạt 30.559s/21.422 s. Full paired10jobs trên năm DEV-SMALL đang chạy, hard budget4 giờ đã được duyệt. Tái sử dụng run_batch/đường đăng ký team.evaluate_a sẵn có, không sửa shared runner; registry thô redirect vào artifacts local, owner B là label của template runner còn C thực hiện batch. Raw source/config/receipts/code snapshots giữ local.

## A67 full paired — 02/12/2026

VERIFIED:10 full jobs,5DEV-SMALL×8640 mỗi policy; source/config/input pins và timestamp/occupancy theo cặp khớp. Base mean 0.0876969553; A67 mean 0.0445004765; giảm 49.26%, loss giảm 5/5. Mean contribution Comfort/Energy/Carbon giảm 28.82/63.62/68.18%; Denver Comfort tăng 5.36% dù tổng loss giảm 2.16%. Batch wall 3397.87 s; không suy giờ lao động. Candidate A67-MVP-20261202 giữ notebook hash 41736eba77cec829d9b3d5ac163ef8588f636e5f286c45e07135e1972200b9f8; local ready, Kaggle status/score mới chưa được người dùng bàn giao. Raw receipts/source snapshots/configs/license/rollback giữ trong gói local. A67-SoftHeat là đề xuất chưa thực thi, chờ owner/config và thêm 5jobs trong hard budget4 giờ. C1 đóng băng, không có simulator gain của C1; C phụ trách audit/integration/evaluation/packaging, không nhận thuật toán A là đóng góp C.

## A67-SoftHeat và receipt Submission 1 — cập nhật cuối Candidate 2 ngày 02/12/2026

Người dùng xác nhận A cho phép đúng source 67e550c và hai override0.35→0 damper/1→2 K reheat; A on/B-C off. VERIFIED: smoke 288 +5 full×8640, local means Base/MVP/SoftHeat=0.0876969553/0.0445004765/0.0529243220; thay đổi +18.93% so với MVP.90 kiểm thử trọng tâm đạt, source/config/input/environment/time-occupancy và CSV components khớp. Giữ MVP làm ứng viên ưu tiên. SoftHeat đạt kiểm tra kỹ thuật nhưng loss trung bình kém hơn; người dùng đã chọn tự nộp SoftHeat để nghiên cứu. Đây không phải quyết định chọn Final hoặc công nhận cải tiến.

Notebook SHA256 `992767c0305cb9914914e52b0b58d82d5342d12714a16af7e54fd08890ddec82`; config SHA256 `c8a0a2f1c226d8a172fc6a198e3fc931f8d1a655a0a580d936aa597a373bd431`. Source A/Base unchanged; benchmark trực tiếp class nhúng notebook, full gateway NOT RUN. Submission 1 USER_REPORTED: Team3 MVP 20261202 V3 notebook Successful/competition Scoring, V2 Cancelled, score UNKNOWN; receipt immutable và hash 0aeeceae… đã lưu, không sửa receipt cũ. C1 frozen; không thao tác ghi Git hoặc Kaggle. Project Recovery snapshot giữ local, thuật toán A và đóng góp C được tách rõ.
