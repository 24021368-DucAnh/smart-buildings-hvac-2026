# Nhật ký notebook nộp theo mốc

Mỗi mốc kỹ thuật có một notebook có thể lưu phiên bản và nộp thủ công trên
Kaggle. Giữ manifest cùng notebook. Chỉ ghi điểm sau khi Kaggle xác nhận.
Hạn mức nộp lấy từ giao diện cuộc thi khi nhóm chuẩn bị dùng lượt nộp.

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
[Notebook](Team3_R04_M04_20261210.ipynb) giữ controlhash nhưM01–M03;
không có cải tiến prediction mới và chưa có điểm leaderboard.

M05 — [R05 experimental](Team3_R05_M05_20261210.ipynb), controller mới
rankfan sau trim trướcargmin/OFF. Controlhash `3f28137cc74ca5a94b3e2be0f8b11eddc5d86070e0a6130e0dda624c1759ad95`.
R05tests/benchmark/gateway/leaderboard **NOT RUN**, không cógainclaim;
R04M04vẫn là bản đã có bằng chứngDEV-SMALL.

M06 — [R05 sau unitchecks user chạy](Team3_R05_M06_20261210.ipynb):
31passed/1skipped/14cảnhbáocũ/2subtests; cùngcontrolhashM05, khônggainmới.
R05benchmark/gateway/leaderboard chưa được cung cấp; Codex không chạy lại.


M07 — [R05 offline tooling và bàn giao](Team3_R05_M07_20261210.ipynb).
Thêm audit R05, xuất báo cáo, fixture kiểm chứng và receipt cho unit checks;
review độc lập source và hướng dẫn A/B/C. Những test/công cụ mới **NOT RUN**.
User báo Kaggle R04/R05 đang chạy, chưa nhận kết quả. Controller/hash giống
M05/M06; không có cải tiến prediction mới. Notebook **PREPARED_NOT_KAGGLE_VERIFIED**.
[Việc tiếp theo](../HANDOFF_20261210.md). File manifest ghi hash notebook và source.


M08 — [R05 biên bản unit và lịch sử](Team3_R05_M08_20261210.ipynb).
User chạy suite all trên 7538559: 73 passed, 1 skipped (thiếu nbformat),
47 subtests passed, 14 warnings. Đã đối chiếu receipt/log/JUnit/source hashes;
không chạy lại test. [Bằng chứng](../research/nmindui_20261209/R05_OFFLINE_UNIT_EVIDENCE.json).
Thêm lịch sử, bảng đóng góp và quy tắc cập nhật log. Cùng control hash M05–M07;
không gain mới. R05 Kaggle research chưa có kết quả; gateway/leaderboard
chưa xác minh. PREPARED_NOT_KAGGLE_VERIFIED.


M09 — [R05 tài liệu report A/B/C](Team3_R05_M09_20261210.ipynb).
Soạn giải thích thuật toán/flow proof, phương pháp paired trial/audit và bản nháp
report có bảng R04 từ audit VERIFIED. R05 giữ PENDING, không có số giả lập.
Chỉ kiểm tĩnh source/số/liên kết và package hashes; không chạy test/benchmark.
Executable cells giống M08; không có gain mới. PREPARED_NOT_KAGGLE_VERIFIED.
[Tài liệu A](../report/A_ALGORITHM_EXPLANATION.md) ·
[B](../report/B_EXPERIMENT_METHOD.md) · [C](../report/C_REPORT_DRAFT.md).


M10 — [Tích hợp main và cách thuyết trình](Team3_R05_M10_20261210.ipynb).
Theo yêu cầu user: merge công cụ đã có unit evidence và tài liệu A/B/C vào main;
giữ nguyên controller/payload. Thêm kịch bản thuyết trình trung thực về phần
kế thừa, ràng buộc flow, ranking và kiểm chứng. Hash source/log/JUnit khớp lượt
user chạy 7538559, không chạy lại test. Executable cells giống M09, không gain
mới; R05 benchmark result/gateway/leaderboard chưa xác minh.
PREPARED_NOT_KAGGLE_VERIFIED. [Lịch sử](../DEVELOPMENT_LOG.md).


M11 — [Hồ sơ học B trên Notion](Team3_R05_M11_20261210.ipynb).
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

## R06_M14_20261210 — component guard candidate

- Notebook [R06 M14](Team3_R06_M14_20261210.ipynb), manifest cùng tên. Source c5cdc333293d818c97002638b5f985ee52b4ca1f, nhánh codex/r06-component-guard; R04 baseline giữ nguyên.
- Control SHA256 d45a99cddb838e2345e51348837bf450a5f3bd1af18e42efadab8cb9c36bba74; source chain5module. Đây là thay đổi controller thử nghiệm mới; unit/full/leaderboard NOT RUN, chưa có gain.
- Đã tạo notebook, kiểm JSON/AST11codecells hai notebook và hash/archive. Review source độc lập không Critical/Important; không thay pytest. Không auto submit hoặc promote.
- Gói R04/R06 CPU nằm local artifacts/kaggle-r06-cpu-20261210-01; hướng dẫn team/R06_HANDOFF.md. Notebook CPU dùng Internet ON cho setup, submission dùng OFF.

## R06_M15_20261210 — offline reporter/tài liệu, cùng controller M14

- [Notebook M15](Team3_R06_M15_20261210.ipynb) và manifest cùng tên. Thay đổi metadata/note của mốc, không thay codecells/prediction.
- Control SHA256 d45a99cddb838e2345e51348837bf450a5f3bd1af18e42efadab8cb9c36bba74, bằng M14. Notebook SHA2564a0c135d2f200f89b7c4812a7f5b94efd223c8fb07abf8b1ad97f6ade1e42a24. Không có gain mới.
- User báo Kaggle fullR04/R06 đang chạy, chưa có kết quả audit/leaderboard. Gói CPU đang chạy giữ sourceZIP30bcc20b3f3be9ee2b60df19d5b7fb64927eaa342731f4f5c2a09d4105d11e00; không chạy lại cho mốc tài liệu.
-32passed/1skipped là suite trước; reporter mới tests NOT RUN. Notebook cạnh tranh để user submit thủ công nếu muốn, không yêu cầu dùng lượt quota chỉ vì mốc docs.

## R06_M16_20261210 — auditor fixture/unit-evidence checkpoint

[Notebook M16](Team3_R06_M16_20261210.ipynb),manifest cùngtên. Controller bằngM14/M15,controlSHA d45a99cddb838e2345e51348837bf450a5f3bd1af18e42efadab8cb9c36bba74. NotebookSHA47cb185d775ede3522d022e96c9d8647a9ac873157a428ba9224bdbe30d75007. Chỉ đổi note/milestone;không có gain mới hoặc score. Không cần chạy lại CPUtrial. User manualSubmit theoquota nếu muốn. Newauditor testsNOTRUN;reporter suite29passed/32subtests userreported là bằngchứngriêng.


## R11_POSTTRIM_M21_20261211 — experimental, below pilot progression gate

[Notebook M21](experimental/Team3_R11_M21_20261211.ipynb), manifest cùng tên. Policy `Team3PostTrimRedispatchPolicy`, sourcef6068e7dbaf344b0f428f7b644c87e6c0b400108, controlSHA152d1f23d3b728a6d76e07825082b4c091e4c78f66e7e11161d43aea99866517, notebookSHAfd0344e1c763177508ccb31d18d8e39f788b9e30d6bc6cafcb7971c0e134c8e9. Có thay đổi prediction thật so với R04: một dispatcherrow sau pressuretrim, component/per-zone guards. Fairbanks2016 giảmloss0.05181660%, dưới preset0.1%; không mởfull hoặc promote.68tests/30subtests pass cả workspace và cleanclone. Gateway/scoreNOTRUN. CPU comparison làgói riêng, chỉbuild. R08full KEEP_R04.

Saufetch phát hiệnnhánhđồngđội R15/M29cóbáocáofullmean giảm0.409985957% nhưng failPhoenix/Atlanta; agentđãkiểm7source/embeddedhashes và59testscheckout sạch, chưa raw10armsaudit/gateway/score. ƯutiênM29nguyênbyte đểthửleaderboard, R04baseline, M21checkpointphụ. Đây khônglàR11economicwater/M23 củanhánhkia; ghibranch+policy+SHA/controlhash đểtránhtrùngtên. Không nhậncodeR15làđónggópmớicủachatnày. [Kết quả/phạmvi](../report/R08_FULL_R11_PILOT_20261211.md).


## 11/12 — R15 ablation analysis only, prediction unchanged

No new competition notebook. User reports M29 running/awaitingscore; preserve controlSHA169e6193eca1c9ae6e3a8c0a09c80f12963dd999e6626a8d0ce1033facf1ecf6. New reported-ablation tool18focused tests pass, no simulator or score. [Mechanism split and evidence](../report/R15_ABLATION_DIAGNOSIS_20261211.md). R08userZIP reconfirmedKEEP_R04; M21 unchanged. Do not submit another renamed M29 for a docs/tooling milestone.


## 2026-12-11 — R18 M34 prepared for handoff, NOT RUN

- New optional occupancy rearm candidate on R04; clear all stale departure
  credits after return, then retain unchanged classifier for new departures.
- Source1571519cea4181e843588b0c69cd592beb516a91; controlSHA256
  0215a614964caff1e0d8317ff170f6891de3233245ff0680f800d161086f4797.
- Competition: experimental/Team3_R18_M34_20261211.ipynb. Paired CPU:
  research/R18_CPU_20261211; source ZIP reproducible from pinned Git commit.
- Status PREPARED_NOT_KAGGLE_VERIFIED. Pilot/full/gateway/leaderboard NOT RUN.
  Workspace92tests/44subtests pass; cleancheckout69focused checks pass.
  Neither software checks nor packaging establish gain. R04 remains baseline.
- User requested immediate packaging/push; no automatic full, submit or merge.


## R20 M36 — earned margins, 11/12/2026

Source b6c29522bde9577b26846a80be39ff7b91ae7466 committed clean; source review PASS.
Control SHA256 453cfefb09eba6953ae877b1f12979fc35c0b9030bb293f5d004e3a1d8195e21.
Original source/notebook hashes and executable AST checked. Ten focused
tests passed/one optional schema skip. Benchmark, public gateway and
competition score NOT RUN at packaging. Experimental artifact, R04 retained.


## 11/12/2026 — R20 full audit and exploratory submission

Purpose: test earned occupied-margin relaxation on R04 with observed/estimated
temperature guards, adapted from Apache-2.0 CtrlX mechanism8. Source/package
reviews PASS; historical focused10passed/1optional schema skip, package32checks.
No further controller changes. Full run source ff1530841289bea4e757cbc8d4de171cdb6e0296,
10/10arms audited, fivecases8640steps, one worker, wall3451.226935s. Mean loss
reduces0.270469%; all five total-loss deltas negative. Fairbanks comfort
+5.6277638358e-6 fails original1e-6 gate, so KEEP_R04_EXPLORATORY_R20.
Portable evidence: research/nmindui_20261209/R20_RESULTS.json.
Kaggle accepted M36 Version1/scriptVersionId381305035, score pending; receipt
R20_KAGGLE_STATUS.json separates gateway from LB. One new submission this round.
No holdout access, official-source edits or final selection. Next: finish
separate R21 screening, at most one more submission, then stop for user review.

## R25/M45 — 12/12/2026, không nộp

[Notebook](experimental/Team3_R25_M45_20261212.ipynb) từ e813f9b chỉ dùng
tái lập thử nghiệm. Control SHA-256 f73c538a45f7aba3b21424962bc850a63a83da45d55f4833d62eba22452ca87f.
[Manifest](experimental/Team3_R25_M45_20261212.manifest.json) ghi lúc đóng gói.
Kết quả Fairbanks sau đó trượt cả tiêu chí loss và comfort so với R20.

## 12/12/2026 · R27C Storage

[M47 Storage](experimental/Storage/manifest.json) chỉ để tái lập. Control faad48592027, 7 cell code, 5 nguồn. Không đạt ngưỡng Fairbanks. Không đưa lên Kaggle.
