# Nhật ký notebook nộp theo mốc

Đây là lịch sử các snapshot đã tạo, không phải danh sách việc phải chạy lại.
Thư mục hiện hành giữ R01, R04 M13, R05 M12 và notebook CPU R01/R04;
giữ manifest đi cùng các snapshot có manifest. Chỉ ghi điểm sau khi Kaggle xác nhận.
Hạn mức nộp lấy từ giao diện cuộc thi khi nhóm chuẩn bị dùng lượt nộp.

Sau đợt dọn ngày 10/12/2026, các notebook R04 M01–M04 và R05 M05–M11
cùng manifest được tra trong [cây Git trước khi dọn](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/tree/1725eb3/team/submission).
Các liên kết mốc bên dưới trỏ đúng phiên bản lịch sử, không thay bằng notebook mới.
Cell code từng nhóm giống hệt bản đại diện; giữ tài liệu lịch sử trong Git.
Chỉnh tài liệu thuần túy không cần sinh thêm notebook.
[Mục lục sử dụng hiện tại](../HANDOFF_20261210.md).

| Mốc | Policy nộp | Bằng chứng hiện có | Trạng thái Kaggle |
| --- | --- | --- | --- |
| R04_M01_20261210 | R01 + giảm áp giữ lưu lượng mọi VAV | Đối chứng DEV-SMALL của R04 giảm mean loss khoảng 0,121%, audit artifact gốc PENDING | PREPARED_NOT_KAGGLE_VERIFIED, điểm chưa có |
| R04_M02_20261210 | Cùng controller M01 | Mốc bằng chứng A/B/C, bổ sung metadata nguồn, tài liệu và test. Chưa có kết quả gain mới, audit artifact gốc PENDING | PREPARED_NOT_KAGGLE_VERIFIED, điểm chưa có |

M01 ở `artifacts/r04-milestone-m01-20261210/` và M02 ở
`artifacts/r04-milestone-m02-20261210/`. Mỗi thư mục có notebook, manifest
và hướng dẫn upload. Hai mốc có cùng `control_sha256`
`00b5286ab45d75d1660f14bde9698920aca121fccaacfcbfa770d5002cd7e687`.
Bản R01 vẫn có thể dùng từ
[notebook R01 gốc](Team3_ThermoShift_R01_20261209.ipynb).

## Tạo snapshot cho mốc sau

Chạy từ gốc checkout, với một thư mục output mới.

```powershell
python -m team_tools.build_r04_milestone --milestone R04_M03_20261211 --note "Next evidence checkpoint" --output artifacts/r04-milestone-m03-20261211
```

Manifest ghi `control_sha256` từ các cell thực thi theo thứ tự, cùng hash
nguồn và hash notebook. Từ M02, manifest ghi Git HEAD, trạng thái thay đổi
của ba file policy, SHA-256 trên byte gốc và SHA-256 sau chuẩn hoá xuống dòng
về LF trước khi lược import. Khi mốc chỉ sửa tài liệu, test hoặc audit mà code
thực thi giữ nguyên, giữ cùng `control_sha256` và ghi **cùng controller**.
Mỗi mốc có hash notebook riêng. Cập nhật nhật ký với ID, nội dung thay
đổi, `control_sha256`, trạng thái xác minh, version Kaggle và submission ID
nếu người dùng đã nộp. Tách kết quả DEV-SMALL, kết quả dự báo và điểm Kaggle
theo đúng nguồn bằng chứng.

R01 kế thừa nmindui V2, Apache-2.0. R04 dùng ý tưởng giảm áp của teammate
`ac3e07c` với ràng buộc bảo toàn lưu lượng cho mọi VAV của Team 3. Việc
hiện thực, kiểm tra, đóng gói và tài liệu có AI hỗ trợ. Giờ công chưa
xác nhận. [Nguồn và revision](../research/nmindui_20261209/PROVENANCE.json) · [Kết quả R04](../research/nmindui_20261209/R04_RESULTS.md)

## Kiểm chứng package

Bộ test notebook **NOT RUN** trong phiên chuẩn bị. Chạy từ gốc checkout
trong môi trường Python của dự án. Kiểm tra schema chuẩn chạy khi môi
trường đã có `nbformat`.

```powershell
python -m pytest -q tests/test_r04_milestone_notebook.py
```


M03 — đã nhận summary/ZIP và bổ sung phân rã kết quả, audit độc lập còn PENDING.
Snapshot R04_M03_20261210 dùng cùng controller vớiM01/M02, không có gain mới.

M04 — R04 raw auditVERIFIED, mean giảm0.1213676536%, mọi gateđạt.
[Notebook](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/1725eb3/team/submission/Team3_R04_M04_20261210.ipynb) giữ controlhash nhưM01–M03;
không có cải tiến prediction mới và chưa có điểm leaderboard.

M05 — [R05 experimental](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/1725eb3/team/submission/Team3_R05_M05_20261210.ipynb), controller mới
rankfan sau trim trướcargmin/OFF. Controlhash `3f28137cc74ca5a94b3e2be0f8b11eddc5d86070e0a6130e0dda624c1759ad95`.
R05tests/benchmark/gateway/leaderboard **NOT RUN**, không cógainclaim;
R04M04vẫn là bản đã có bằng chứngDEV-SMALL.

M06 — [R05 sau unitchecks user chạy](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/1725eb3/team/submission/Team3_R05_M06_20261210.ipynb):
31passed/1skipped/14cảnhbáocũ/2subtests; cùngcontrolhashM05, khônggainmới.
R05benchmark/gateway/leaderboard chưa được cung cấp; Codex không chạy lại.


M07 — [R05 offline tooling và bàn giao](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/1725eb3/team/submission/Team3_R05_M07_20261210.ipynb).
Thêm audit R05, xuất báo cáo, fixture kiểm chứng và receipt cho unit checks;
review độc lập source và hướng dẫn A/B/C. Những test/công cụ mới **NOT RUN**.
User báo Kaggle R04/R05 đang chạy, chưa nhận kết quả. Controller/hash giống
M05/M06; không có cải tiến prediction mới. Notebook **PREPARED_NOT_KAGGLE_VERIFIED**.
[Việc tiếp theo](../HANDOFF_20261210.md). File manifest ghi hash notebook và source.


M08 — [R05 biên bản unit và lịch sử](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/1725eb3/team/submission/Team3_R05_M08_20261210.ipynb).
User chạy suite all trên 7538559: 73 passed, 1 skipped (thiếu nbformat),
47 subtests passed, 14 warnings. Đã đối chiếu receipt/log/JUnit/source hashes;
không chạy lại test. [Bằng chứng](../research/nmindui_20261209/R05_OFFLINE_UNIT_EVIDENCE.json).
Thêm lịch sử, bảng đóng góp và quy tắc cập nhật log. Cùng control hash M05–M07;
không gain mới. R05 Kaggle research chưa có kết quả; gateway/leaderboard
chưa xác minh. PREPARED_NOT_KAGGLE_VERIFIED.


M09 — [R05 tài liệu report A/B/C](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/1725eb3/team/submission/Team3_R05_M09_20261210.ipynb).
Soạn giải thích thuật toán/flow proof, phương pháp paired trial/audit và bản nháp
report có bảng R04 từ audit VERIFIED. R05 giữ PENDING, không có số giả lập.
Chỉ kiểm tĩnh source/số/liên kết và package hashes; không chạy test/benchmark.
Executable cells giống M08; không có gain mới. PREPARED_NOT_KAGGLE_VERIFIED.
[Tài liệu A](../report/A_ALGORITHM_EXPLANATION.md) ·
[B](../report/B_EXPERIMENT_METHOD.md) · [C](../report/C_REPORT_DRAFT.md).


M10 — [Tích hợp main và cách thuyết trình](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/1725eb3/team/submission/Team3_R05_M10_20261210.ipynb).
Theo yêu cầu user: merge công cụ đã có unit evidence và tài liệu A/B/C vào main;
giữ nguyên controller/payload. Thêm kịch bản thuyết trình trung thực về phần
kế thừa, ràng buộc flow, ranking và kiểm chứng. Hash source/log/JUnit khớp lượt
user chạy 7538559, không chạy lại test. Executable cells giống M09, không gain
mới; R05 benchmark result/gateway/leaderboard chưa xác minh.
PREPARED_NOT_KAGGLE_VERIFIED. [Lịch sử](../DEVELOPMENT_LOG.md).


M11 — [Hồ sơ học B trên Notion](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/1725eb3/team/submission/Team3_R05_M11_20261210.ipynb).
Tổ chức bảy chương kiến thức/công việc/thí nghiệm/đóng góp và 19 trang source
đầy đủ module chính, có hướng dẫn đọc/bản đồ hàm/hash. Fetch lại code nguyên
văn và chương đóng góp; xem report/B_LEARNING_INDEX.md. Chỉ tài liệu/packaging,
không test/benchmark mới; R05 vẫn PENDING. Cùng executable cells M10, không gain
mới. PREPARED_NOT_KAGGLE_VERIFIED.


M12 — [Hồ sơ học B mở rộng](Team3_R05_M12_20261210.ipynb).
11 chương,19 module source,20 test source; đọc lại53trang,39file khớp nguyên
văn và Git snapshot. Thêm transition/Ridge/audit walkthrough, giải thích test,
registry catalogue và hỏi đáp. User đã bỏ ngưỡng dừng10%quota; giữ manual-run
rule. Không chạy lại test/training/simulator; cùng executable cells M11, không
gain mới. R05 audit thật PENDING; PREPARED_NOT_KAGGLE_VERIFIED.


M13 — [R04 sau đối chứng R05](Team3_R04_M13_20261210.ipynb).
R05 raw audit VERIFIED, KEEP_R04: loss tăng0.0054196016%, Fairbanks/Denver vượt
regression gate, comfort/provenance/activation đạt. Không promote R05.
Notebook chọn R04, executable cells giống M04, không cải tiến mới so R04 cũ.
Thêm 6 sơ đồ kiến trúc, cập nhật Notion/report và kết quả từng ca. Source
summary byte lấy từ ZIP user gửi, không independently downloaded. Chỉ offline
audit/report/packaging, không benchmark/test rerun. PREPARED_NOT_KAGGLE_VERIFIED.
[Bằng chứng](../research/nmindui_20261209/R05_RESULTS.md).


## R07 M17 — demand-based water reset, 11/12/2026

Experimental standalone notebook from the R04 baseline. Targeted checks passed
9/1 skipped; six 288-step paired arms completed with 0/1/1 occupied steps per
climate. Full-suite and leaderboard results are pending. This is a distinct
controller, control SHA-256 3dfa1d07a6ec9560765386f28efb53fd49656c168eea05974d0e78c1b12c50cd.
[Notebook](Team3_R07_M17_20261211.ipynb) and
[manifest](Team3_R07_M17_20261211.manifest.json).


## R07 M18 — discharge-feasible and idle reset corrections

This changes prediction code relative to M17. It caps water-reset demand by
the 308.15 K discharge capacity and drops the idle target immediately to310 K.
11 focused tests passed, one optional schema test skipped. Control SHA-256
cd3e76dbc97fe1e54506341bdd0ea317a3f0dc367b1636f10048a4a6ec8598e2.
M17 smoke gains do not establish M18 performance. Full/Kaggle results pending.
[Notebook](Team3_R07_M18_20261211.ipynb).


## R08 M19 — signed issued-forecast margins

Experimental R04 subclass with separate occupied cold/hot quantiles.
Control SHA-256 5f4b47000f1c91e5f405986fe55610b51ba9844e93e810ba73ece724360bafec.
Focused checks10passed/1skipped; full and Kaggle results pending.
[Notebook](Team3_R08_M19_20261211.ipynb).


## R08 M20 — issued validity and thresholds

Corrections after independent review. Control SHA-256 305a4f1475cf34dad987a2fecd8d2fc653a68d15ad3e6c9c8ed0bf5eb7ecd3a7.
12focused tests passed,1optional schema test skipped. Full/Kaggle pending.
[Notebook](Team3_R08_M20_20261211.ipynb).


## R09 M21 — arrival-aware empty-building delay

User-provided R09 delta integrated and reviewed. Focused checks17passed,1skipped.
Control SHA-256 20501fe4b9a2c93c463fa42ad61f22ea33292e5b8492e55b98bcb26cdd5c4f14.
Closed-loop benchmark and Kaggle score pending; offline estimates are separate.
[Notebook](Team3_R09_M21_20261211.ipynb).


## R10 M22 — startup-conditioned forecast margins

R04 targets during the first scheduled hour; R08 quantiles outside startup.
Focused checks15passed,1skipped. Control SHA-256
ebed692aca7a52bed0720e083c2f608c5f3c75a7175c71b989558c6e48c2ad21.
Simulator/Kaggle NOT RUN. This is a new candidate, without measured gain.
[Notebook](Team3_R10_M22_20261211.ipynb).


## R11 M23 — pump/boiler economic water target

Steady physical objective balances pump electricity and tank standing loss.
Upward-only active reset, retaining R04's idle timeout. Focused checks13passed,
1skipped. Control SHA-256
baab02be566ac1ae396ae187013e484e4f3d44d33d0638bfb6187391fa5f715e.
Simulator/Kaggle NOT RUN; model savings do not establish measured gain.
[Notebook](Team3_R11_M23_20261211.ipynb).


## R12 M24 — continuous economizer mixing candidates

Adds analytic recirculation breakpoints to the original R04 candidate grid.
Combined focused checks18passed,1skipped. Control SHA-256
e86356415cbacd3625037ce42e30d8f607d25d1b887725d235499852e0346eac.
Simulator/Kaggle NOT RUN. No measured gain; separate from R10/R11.
[Notebook](Team3_R12_M24_20261211.ipynb).


## R13 M25 — recovery after an observed empty day

Combines R09 with a model-derived preheat ceiling after early empty-day
confirmation. Focused checks22passed,1skipped. Control SHA-256
046c1ad10dd67165df603ddccee3f333d24d478c548d1e138dcfb2b4fd2e5cd6.
Simulator/Kaggle NOT RUN. R09 gains do not establish R13 effectiveness.
[Notebook](Team3_R13_M25_20261211.ipynb).


### M21 local full outcome

R09 completed10/10paired arms at a5c374b; mean loss improves0.2210816%.
Original comfort and per-case total-loss gates fail, so KEEP_R04. M21 control
source is unchanged. Exploratory Kaggle scoring is next; no Kaggle gain yet.


## R14 M26 — two-step heat-then-coast comparison

Compares two predicted R04 actions with a1K heating proposal and a predicted
OFF step, retaining comfort buffers. Control SHA-256
40ef12589a82d0a1152846e0659e435d9a75a9bbd867757cf8f01d7db27dc1aa.
R04 accounting extraction passed frozen-source replay and36component checks;
final R14/notebook checks11passed,1skipped. Simulator/Kaggle NOT RUN.
[Notebook](Team3_R14_M26_20261211.ipynb).


## R14 M27 — shared-pump-aware two-step objective

Before the first rollout, includes marginal common-pump power and preserves
issued records.12focused tests passed,1optional schema test skipped.
Control SHA-256 5a905336ccdbf6acc1a3a9db5fa619d529dc7e0f0693b5b378fb38f110b76479.
M26 is the pre-correction snapshot; its checks do not establish M27 gain.
Simulator/Kaggle NOT RUN.
[Notebook](Team3_R14_M27_20261211.ipynb).


## R14 M28 — backward reachable room targets

Replaces the blanket1K target with per-room inverse-model bounds and prunes
infeasible coast choices.14focused checks passed,1optional check skipped.
Control SHA-256 9a860102439a26e08fd57dfaa91513818f611c037293398c42abe632251aa4f7.
M26/M27 remain pre-rollout snapshots. Simulator/Kaggle NOT RUN.
[Notebook](Team3_R14_M28_20261211.ipynb).


M29 — R15 recovery/pulse composition. Parent controller sources unchanged;
focused check12passed,1skipped in1.26s. M29 source/embedded-cell/compile and
control hash equality verified on committed numerical sourceb0974cd.
Control SHA-256 `169e6193eca1c9ae6e3a8c0a09c80f12963dd999e6626a8d0ce1033facf1ecf6`.
Full DEV-SMALL and Kaggle NOT RUN at packaging; no combined gain claim.
R04 remains the selected baseline.


M29 — full R15 result VERIFIED_FULL at a8ccb8f, ten arms × 8640 steps.
Mean loss reduction 0.4099859570%, best among this sprint's completed new
comparisons. All comfort gates pass; Phoenix and Atlanta fail the original
total-loss gate. KEEP_R04 remains the promotion decision.
[Portable result](../research/nmindui_20261209/R15_RESULTS.json). M29 control
hash remains 169e6193eca1c9ae6e3a8c0a09c80f12963dd999e6626a8d0ce1033facf1ecf6.
Notebook/local/immutable remote bytes verified. Kaggle NOT_SUBMITTED;
leaderboard score unknown. No result-only notebook copy was generated.


## R22/M42 — economic horizon, 12/12/2026

Clean controller source8a1d94018fbe93c565a978610ae9e78720d9fa21; pre-simulator
reference cutoff corrected, original temporary build never published/submitted.
Control SHA256ad310446e88eb5f030bf323f4f490ab608ffe26eb839a293e86bd849b599b199.
Notebook SHA2564c40000966772e22fcfaa5784012280b08dc23e07796fa2a15469e1044a52686.
Sources/AST/hashes checked, focused45passed/1optional schema skip in1.27s,
clean-checkout7passed0.82s. Independent source/package review PASS; reviewer independently verified the six cutoff regressions.
Planning microbenchmark10–16ms/AHU on synthetic1/12/60zone observations;
not a measured simulator gain. Same official bootstrap/input contract.
Smoke288, full-length Fairbanks first pair and Kaggle NOT RUN at packaging.
Reuses the existing runner; no new partial-horizon framework or dependency.


## R23 M43 — 12/12/2026

Source c012510, clean numerical tree; independent source/package review PASS.
Notebook: experimental/Team3_R23_M43_20261212.ipynb.
Control SHA-256 a6f58c8ec654ef5c9e2d05d1bc48fffffd0db63bdb0ba2d2fe65ca97070d4b46.
Notebook SHA-256 d644445bc8f51fca82321dab52daa0a3265c57d83b3af9f63d5eb7edab71eb55.
Five controller payloads match source/AST; seven code cells compile; R01
bootstrap preserved, adapter selects Team3ExpectedRegretPolicy. Fresh checkout:
11 focused checks passed in 1.73s without generated data. No gain from packaging.
Closed-loop DEV-SMALL, gateway and Kaggle: NOT RUN at package checkpoint.
New source/tests/package/docs have Codex assistance; human hours unknown.


M43 execution update,12/12: gateway V1/script381420745 SUCCEEDED848.1s;
submitted02:03:38 Asia/Ho_Chi_Minh. New submission row and Details select
M43 expected-regret V1; status NOTEBOOK RUNNING, score unknown. The gateway
reported8641steps on building_train_1/atlanta_2, not a paired DEV comparison.
Fairbanks/Denver full pairs audited VERIFIED_PARTIAL at c3916a8; relative loss
-0.1938926%/-0.0371702%, no five-case mean. See R23_RESULTS.json. R04 retained.
User requested closing this iteration; no further candidate launched.

## 12/12/2026 — R24/M44

[Version 1](https://www.kaggle.com/code/dxngcm/team3-r24-deadlinestart-m44?scriptVersionId=381563962)
đã chạy thử thành công trong 779,2 giây. Đã gửi một lượt, Kaggle hiển thị
Notebook Running, chưa có điểm khi ghi nhận. Không thay final selection.
[Manifest](experimental/R24_M44_20261212.manifest.json) ghi trạng thái lúc
đóng gói. Đã kiểm hash trong máy, chưa so từng byte với notebook trên Kaggle.

## 12/12/2026 · R26C Recovery MPC

[M46](experimental/RecoveryMPC/manifest.json) của c40715d, control 353b607bceb5. Đã kiểm 9 cell code và 7 nguồn. Khác Opening Feedback cùng số. Chưa có kết quả Kaggle cho Recovery MPC tại mốc này.

### R26C M46 · đã nộp 12/12/2026

[Kaggle V1 381657489](https://www.kaggle.com/code/dxngcm/team3-r26c-recovery-mpc-m46?scriptVersionId=381657489)
đã qua gateway sau 863,4 giây. Kiểm tra tên lớp, control SHA hiển thị, dữ liệu
chính thức và Internet tắt. Chưa băm lại mã từ Kaggle. Đã gửi một lượt,
Notebook Running. R24 cũng còn chờ chấm. Không đổi final selection.
