# Lịch sử phát triển và kiểm chứng

Nhật ký bắt đầu ghi ngày 10/12/2026. Các mốc trước đó được tổng hợp lại từ
commit và bằng chứng có sẵn; không suy ra giờ làm hoặc tác giả chưa xác nhận.
Mỗi việc hoàn tất ghi: thay đổi, file/commit, kiểm chứng, tác động score và việc
còn chờ. Thêm entry mới, giữ lịch sử cũ. Git log cung cấp commit chính xác của
entry; tránh tự ghi hash của commit chưa được tạo.

## 2026-12-10 — Audit R05 và sơ đồ kiến trúc (M13)

- User gửi kết quả/ZIP r05-430fae956f99 và yêu cầu sơ đồ kiến trúc, duy trì
  hồ sơ Notion sau các công việc mới. Ghi quy ước cập nhật cùng root vào AGENTS.
- Input ZIP SHA e4c5919147d220959229a6c7e1d2610e0371d0407582cd3014d0b514a1e217ed.
  Summary byte được lấy từ fixed member trong ZIP, không independently
  downloaded; đối chiếu fields chính với summary user dán và lưu provenance.
- Chạy offline auditor trên raw ZIP và trusted frozen package: VERIFIED,
  KEEP_R04, 10 arms, errors rỗng. Không rerun benchmark/test/train/install.
- Mean loss R04 .011317605897921718 → R05 .011318219267071088;
  tăng .0054196016%. Fairbanks/Denver vượt regression gate; Phoenix/Atlanta
  tốt hơn, Singapore xấu rất nhỏ. Rank đổi1948,off_to_on0,trim4176→6015.
  Comfort tốt hơn nhưng cost/carbon bù vượt lợi ích; không promote R05.
- Export report/JSON/2PNG/hash manifest, mở cả hai ảnh kiểm nhãn/dấu/scale.
  Portable evidence ở research/nmindui_20261209/r05_verified_20261210;
  raw ZIP/CSV receipts/dataset giữ local. Cập nhật report và trạng thái hiện tại.
- Thêm 6 sơ đồ Mermaid: runtime,lineage,data/ML,transition,R04-vs-R05,audit.
  Notion thêm chương12/13, cập nhật root và phần R05 ở các chương cũ. Source
  sơ đồ được kiểm tĩnh; chưa inspect render UI từng Mermaid block.
- Notion chuẩn hóa bold khi đổi 11→13 chương; một câu trạng thái cũ không
  khớp do dấu cách đã được fetch lại và sửa đúng, không bỏ dở warning.
- Builder chỉ sửa 2 strings trạng thái audit R04 lịch sử PENDING→VERIFIED;
  không đổi controller/scorer/runner. Không chạy lại unit suite cho prose.
- M13 cung cấp notebook R04 (cùng control hash các mốc R04), giữ R05 research
  lịch sử và kết quả âm. R04 là lựa chọn giữa hai arm, không tự suy human
  release/default/leaderboard approval. Next: team đọc/trình bày tradeoff;
  mọi can thiệp mới cần giả thuyết/protocol/evidence riêng.

## 2026-12-10 — Hoàn thiện walkthrough, tests và lịch sử B (M12)

- User bỏ ngưỡng dừng 10% quota và yêu cầu tiếp tục hoàn tất. Cập nhật AGENTS;
  giữ manual-run rule và payload/controller, không suy quyền chạy benchmark.
- Notion mở rộng từ 7 lên 11 chương: transition/code walkthrough, Ridge tính
  tay, giải thích tests, đầy đủ các registry records và hỏi đáp nguyên lý.
- Thêm source đầy đủ 20 file test vào phụ lục riêng; 19 source modules giữ
  nguyên và gom vào phụ lục A. Chỉ chuyển các trang mới tạo trong cùng cây
  private draft; không đổi/chia sẻ workspace hoặc trang ngoài phạm vi.
- Fetch lại 53 trang: 39 source/test khớp nguyên văn, 11 chương có đóng góp,
  hierarchy đủ root13/A19/B20. 39 file còn khớp Git106df1c/local canonical LF.
- Registry có32 benchmark/diagnostic,7dataset,1forecast records. Giữ failure,
  timeout,interrupt/resume; assembly/reuse không là rollout độc lập mới.
- AST có138 test definitions, không gọi là138 tests passed. Không chạy runtime,
  refit,render hoặc simulation. Ví dụ số là minh họa được gắn nhãn.
- Giữ manifest M11, thêm manifests/readback và backup 11 chương local ignored.
  Hướng dẫn portable ở report/B_LEARNING_INDEX.md; private URLs không vào Git.
- M12 là mốc tài liệu, cùng controller M11, không gain mới. R05 vẫn PENDING;
  bước tiếp là user đọc/đối chiếu/ghi công việc cá nhân và nhận export để audit.

## 2026-12-10 — Hồ sơ học B trên Notion và phụ lục code (M11)

- User yêu cầu cấu trúc lại tài liệu, giải thích bài toán/kiến thức/ý tưởng,
  công thức/thí nghiệm và đóng góp B, sau đó bổ sung code để đọc hiểu.
- Dùng Superpowers để chia scope tài liệu, HumanWriting để soạn giọng giải
  thích, Notion research workflow để lưu private draft và Context7 đối chiếu
  Ridge/train-only preprocessing (bản 1.7.1 thay 1.6.1 không có trong index).
- Đã tạo 7 chương và 19 trang code toàn bộ module chính, chốt nguồn 106df1c.
  Mỗi module có mục đích/bản đồ hàm/số dòng/hash. Fetch lại 26 trang con:
  19 source khớp nguyên văn, 7 chương có đóng góp, không truncation.
- Bảng số lấy từ JSON có sẵn; nguồn có thể chưa phủ PDF gốc/nghiên cứu ngoài
  repo và không xác nhận cá nhân viết mọi dòng. Code/docs có AI hỗ trợ.
- Hướng dẫn portable: report/B_LEARNING_INDEX.md; URL Notion và hashes nằm
  trong manifest local ignored, không công khai private page ID trong Git.
- Không đổi controller/source modules hoặc chạy test/train/benchmark/install.
  M11 cùng executable cells như M10; không gain mới. R05 audit còn chờ.
- Dừng phần phát triển mới gần ngưỡng usage user yêu cầu; next: user đọc chương
  01→07, đối chiếu code và ghi phần trực tiếp làm; nhận export R05 để audit.

## 2026-12-10 — Sửa cách kể tiến trình dự án trong tài liệu thuyết trình

- User chỉ ra nhóm xây base trước khi kế thừa nmindui. Đối chiếu Git:
  62b0dde/e3dc6fc (20/11), PI/anti-windup và đón đầu 56d2329/e2c9ae5,
  B Ridge 429e234 (26/11), sau đó mới tích hợp R01 3ed9a1a (09/12).
- Sửa report/D_PRESENTATION_STORY.md và C_REPORT_DRAFT.md: kể đúng base A/B
  → tích hợp → R04/R05; phân biệt tiến trình dự án và lineage controller.
  Không khẳng định Ridge hoặc mọi module A/B đã nằm trong policy hiện tại.
- Chỉnh tài liệu của mốc M10, không thêm mốc thuật toán/notebook mới, không
  đổi controller/gain hoặc chạy test/benchmark. Giữ attribution đúng giai đoạn.

## 2026-12-10 — Tích hợp công cụ/tài liệu và chuẩn bị thuyết trình (M10)

- User yêu cầu merge nhánh codex/r05-offline-handoff vào main, giữ controller
  trong lúc chờ Kaggle. Base main 4480f1b; nhánh trước đợt này a2a57aa.
- Fetch xác nhận main là ancestor; chọn fast-forward để giữ nguyên code đã
  kiểm. Đối chiếu lại toàn bộ source/hash với receipt user chạy ở 7538559 và
  hash log/JUnit: khớp, 73 passed/1 skipped/47 subtests passed. Không chạy lại
  test theo working agreement. Skip nbformat schema vẫn chưa được xác minh.
- Thêm report/D_PRESENTATION_STORY.md: hướng kể đóng góp theo ràng buộc vật lý,
  ranking nhất quán, baseline và kiểm chứng; kịch bản slide/câu hỏi/giới hạn.
- Không đổi controller, simulator, runner, config, lock hoặc trial payload.
  Đóng gói M10 cùng control hash M05–M09; không có gain mới.
- Merge/push main theo yêu cầu user; commit và remote là bằng chứng trạng thái
  giao hàng. Giữ nhánh feature để truy vết, không xóa worktree hoặc raw receipts.
- Next: tải export R05, audit rồi điền report; gateway/leaderboard, R05 gain
  và human release signoff vẫn chưa được xác minh. Không nâng R05 thành default.

## 2026-12-10 — Chuẩn bị thuật toán và phương pháp report A/B/C (M09)

- Theo yêu cầu user, soạn ba phần độc lập trong `team/report/`: A giải thích
  heat balance kế thừa, chứng minh flow invariant R04, ví dụ ranking R05 và
  diagnostic; B protocol paired trial, metrics/gates, provenance và audit;
  C bản nháp phương pháp/kết quả R04, bảng R05 PENDING, giới hạn và attribution.
- Đọc trực tiếp policy.py, pressure_trim.py, rank_trim.py, nmindui_original.py,
  runner/core, benchmark manifest và raw audit R04. Bảng R04 được tạo từ JSON
  audit đầy đủ, không chép số từ ảnh hoặc tính gain từ số đã làm tròn.
- Kiểm tĩnh công thức theo source, các trường/numbers theo audit và liên kết
  file. Ví dụ surrogate trong A là minh họa được gắn nhãn, không benchmark.
  Không thêm controller, không chạy test/benchmark/install/render/gateway.
- Đóng gói M09 với cùng control hash M05–M08. Không có gain mới; R05 Kaggle
  vẫn chờ export. User/team cần đọc, hiểu và tự hoàn thiện báo cáo trước nộp.
- Next: nhận r05-summary.json/r05-results.zip, B audit, A diễn giải tradeoff,
  C xuất report/ảnh từ audit VERIFIED. Chưa có số thì giữ PENDING.

## 2026-12-10 — Ghi bằng chứng unit checks và chuẩn bị report (M08)

- User chạy suite `all` trên commit `75385590d4ebf983d2395ce459933a680bec5486`.
  Terminal: **73 passed, 1 skipped, 47 subtests passed, 14 warnings**, 25.66 giây.
  JUnit ghi 121 lượt gồm subtests; không gọi đó là 121 test độc lập đã passed.
- Codex kiểm hash receipt/log/JUnit và source trước/sau, xác nhận source hiện tại
  khớp lúc ghi. Không chạy lại test. [Bằng chứng portable](research/nmindui_20261209/R05_OFFLINE_UNIT_EVIDENCE.json).
- Skip `test_nbformat_schema`: thiếu `nbformat`. Kiểm schema này còn chưa chạy.
  Chưa chạy fresh-clone check, audit R05 thật, kiểm gateway hoặc kiểm ảnh report.
- Thêm [bảng đóng góp](CONTRIBUTION_EVIDENCE.md), cập nhật handoff và quy tắc log.
  M08 giữ cùng controller/hash M05–M07; không phát sinh gain mới.
- Kaggle user báo: `r05-430fae956f99`, bắt đầu full tại 66.4 giây. Đây là log
  bắt đầu, chưa biết số arm hoàn tất hay kết quả hiện tại. Chờ hai file r05.

## 2026-12-10 — Công cụ độc lập và bàn giao (M07)

- Commit `7538559`, nhánh `codex/r05-offline-handoff`: auditor R05, reporter,
  manual unit-check runner, fixture, static review và hướng dẫn A/B/C.
- Review chéo đã sửa hợp đồng baseline diagnostics, package bindings, counter
  rank và mean dùng xét gate. [Review](research/nmindui_20261209/R05_STATIC_REVIEW.md).
- Tại thời điểm commit: AST/hash/whitespace đã kiểm; test mới NOT RUN. Kết quả
  unit user chạy sau đó nằm ở entry M08 phía trên, không thay lịch sử này.
- M07 cùng controller M05/M06; chưa có R05 gain hoặc leaderboard score.

## 2026-12-10 — Merge candidate R05 (M05/M06)

- Main được fast-forward tới `4480f1b`, giữ controller mặc định.
- R05 xếp hạng phương án bằng fan cost sau pressure trim; dùng R04 làm baseline.
- User trước đó cung cấp 31 passed, 1 skipped, 2 subtests passed; ghi trong
  [biên bản cũ](research/nmindui_20261209/R05_UNIT_CHECKS.json).
- Có triển khai và test không đồng nghĩa có cải thiện reward. Đối chứng R04/R05
  chưa được audit; M05/M06 là experimental, chưa có điểm leaderboard xác minh.

## 2026-12-10 — Chốt R04 so R01 (M04)

- [Raw audit portable](research/nmindui_20261209/R04_VERIFIED_RESULTS.json):
  VERIFIED, đủ 10 arm/5 ca DEV-SMALL, 8640 bước mỗi arm; cả năm gate đạt.
- Mean loss R01 0.011331358017268317 → R04 0.011317605413919627;
  giảm tương đối **0.1213676536%**. Total loss giảm cả năm ca; comfort tăng rất
  nhỏ ở ba ca trong ngưỡng đã chốt. Không gọi là improvement trên leaderboard.
- R04 kế thừa nmindui qua R01; nhóm phát triển pressure trim với ràng buộc bảo
  toàn modeled flow mọi zone. [Chi tiết](research/nmindui_20261209/R04_RESULTS.md).

## Quy tắc ghi tiếp

Mỗi entry mới: ngày → mục đích/thay đổi → file và commit/source → bằng chứng
đã chạy hoặc NOT RUN → ảnh hưởng score đã xác minh → còn chờ/next step.
Ghi người thực thi và AI hỗ trợ đúng bằng chứng; không tự tạo giờ công. Không
đưa raw receipts, dataset, đường dẫn riêng, account ID hoặc token vào public Git.
Notebook theo mốc vẫn ghi riêng tại [MILESTONE_LOG](submission/MILESTONE_LOG.md).


## 2026-12-10 — Dọn bố cục đọc và viết báo cáo, giữ nguyên thuật toán

- Theo yêu cầu user: giảm file trùng, hướng dẫn lỗi thời và việc sinh thêm tài
  liệu; không sửa logic/thuật toán. Nhánh `chore/readable-project-layout` từ
  `origin/main` tại `1725eb3`, làm trong worktree riêng. Chưa commit/push/merge.
- Bỏ 11 notebook trùng code (R04 M01–M04, R05 M05–M11), 11 manifest đi cùng
  và 2 hướng dẫn bị thay thế (`R05_NEXT_STEPS.md`, `R04_KAGGLE_STATUS.md`).
  Tổng 24 file, 907.204 byte nội dung Git; submission từ 15 còn 4 notebook.
  R01, R04 M13, R05 M12 và CPU R01/R04 được giữ. Nội dung từng mốc cũ vẫn
  truy được qua Git tại `1725eb3`; không đổi tên lịch sử thành mốc mới.
- Viết lại `HANDOFF_20261210.md` thành mục lục theo nhu cầu đọc/viết báo cáo;
  rút `R04_NEXT_STEPS.md` thành trang dẫn để giữ liên kết cũ. Bổ sung chú giải
  hàm trong `report/A_ALGORITHM_EXPLANATION.md`, cập nhật guide R05/research
  README, đường dẫn trong kế hoạch/kết quả và `submission/MILESTONE_LOG.md`.
  Không tạo thêm file. Giữ nguyên `team/README.md` theo quy ước của user.
- VERIFIED (kiểm tĩnh): 11 notebook bỏ có toàn bộ cell code đúng bằng bản
  đại diện tương ứng; SHA-256 của 411 file còn lại ngoài Markdown khớp byte
  checkout từ `1725eb3` (áp dụng `.gitattributes` và CRLF của Git trên Windows).
  `team/README.md` cũng khớp byte. Không đổi Python, tests, config, evidence,
  ảnh, notebook giữ lại hoặc simulator/reward. Liên kết file Markdown nội bộ
  được kiểm trước/sau: không có đường dẫn hỏng; `git diff --check` đạt.
- Runtime tests/benchmark/train/Kaggle: NOT RUN. Không có điểm mới hoặc claim
  cải thiện; kết luận R04/R05 được dẫn lại từ evidence đã audit, không đo lại.
  Kiểm tĩnh không thay cho một lần chạy runtime mới.
- Dọn tài liệu có AI hỗ trợ; không nhận quyền tác giả thuật toán kế thừa và
  không suy giờ công. Notion chưa đồng bộ: phiên này không có công cụ Notion.
- Next: dùng HANDOFF để đọc và lấy bảng/hình đã audit cho báo cáo; chỉ tạo
  notebook mới khi có nhu cầu đóng gói thay đổi code. Review diff trước khi
  nhóm quyết định commit/merge; không cần chạy lại mô phỏng chỉ để viết report.


## 2026-12-10 — Đóng gói bản dọn để push theo yêu cầu user

- Sau khi nhận bản dọn, user trực tiếp cho phép commit/push nhánh riêng và
  yêu cầu author/committer dùng danh tính Git của user. Không đổi lịch sử
  commit cũ, không merge main, không thêm đồng tác giả tự động.
- Phạm vi vẫn là 24 file bỏ và 10 tài liệu sửa của đợt dọn phía trên;
  không thay logic hay sinh notebook. Kiểm staged diff và whitespace trước
  commit; dùng tài khoản GitHub đã đăng nhập để push nhánh.
- Kiểm byte/cell/link kế thừa kết quả VERIFIED của đợt dọn; runtime tests và
  benchmark NOT RUN. Không có thay đổi điểm được đo. AI hỗ trợ dọn tài liệu
  như đã ghi ở trên. Next: nhóm review nhánh trước khi quyết định merge.


## 2026-12-11 — R07 demand-based hot-water candidate

User authorized autonomous local research, implementation, benchmarks, notebook
creation and Kaggle submission in this chat, superseding the manual-run agreement
for this task. Work is isolated on codex/r07-demand-water from 1a898e0.
R04 remains the reference controller. Kaggle UI was inspected directly: existing
R04/R05 entries display 0.00952, and the team has zero submissions remaining
until the next daily reset (about five hours at inspection). No new submission
was made. Uploaded code binding and unrounded scores remain unverified.

R07 changes only the hot-water temperature command after inherited R04 dispatch.
It derives required coil heat before water-cap clipping, chooses water temperature
for a 9-bar reference pressure plus 0.5 K reserve, and limits downward changes
to 0.5 K per step. This replaces the inherited 350 K / 36-step boost hold.
Original upstream source, R04, simulator and reward remain byte-identical.
Codex assisted research, code, targeted regressions and packaging. Human hours
and causal score improvement remain unknown.

Actual command: pytest tests/test_demand_water.py tests/test_r04_milestone_notebook.py
with bytecode/cache writes disabled or redirected. Result: 9 passed, 1 skipped
in 0.71 s. The optional notebook-schema test skipped because nbformat is absent.
Tests cover disabled identity, unclipped demand, idle downward slew, reset and
embedded/local action equality. They do not establish control gain.

Paired smoke r07-smoke-20261211-01 completed six arms of 288 steps using the
existing pinned B02 producer and reward reconciliation. Loss R04/R07:
Fairbanks 0.003543265361/0.003362734597; Denver 0.002720210816/0.002689494306;
Phoenix 0.000104800546/0.000008874646. Occupied steps were respectively 0/1/1
in both arms. Weighted comfort differences are zero on these windows. These
short windows primarily test vacancy and initialization, not occupied performance.
Raw results stay in ignored artifacts. Full 5-case comparison is pending.

Notebook R07_M17_20261211 was prepared with control SHA-256
3dfa1d07a6ec9560765386f28efb53fd49656c168eea05974d0e78c1b12c50cd.
Kaggle execution and leaderboard score for R07 are NOT RUN.
Next: fixed 5-case paired 8640-step evaluation, budget 14400 s, one worker/thread;
retain every case and apply the existing gain/regression gates.


### R07 correction before full evaluation

Independent source review found that unmet heat above the 308.15 K terminal
discharge cap cannot be recovered by hotter water. The initial full run was
interrupted after 76.85 s, before completing a paired result; its artifacts
are retained under r07-full-20261211-01. No full gain is claimed.
Reset duty now retains demand above current-water capacity but caps it by
G*(308.15-S). The 310 K floor exceeds the discharge cap, so a separate
S+Q/G temperature request is redundant. Added a regression with infeasible
heat demand and diagnostics for discharge-limited plans. This changes the
R07 controller hash; M17 remains the pre-correction historical snapshot.

Review also found that a 0.5 K downward limit could retain a high idle target
for up to 80 steps. Corrected reset applies that limiter only while heat is
requested; otherwise it immediately requests 310 K. Water temperature still
evolves under the unmodified tank balance. R07_RESEARCH.md records four primary
sources, equations, assumptions and the review corrections.

Corrected-source focused check completed: 11 passed, 1 skipped in 0.76 s.
M18 control SHA-256 cd3e76dbc97fe1e54506341bdd0ea317a3f0dc367b1636f10048a4a6ec8598e2.
Full paired run restarts under a new run ID; old outputs remain immutable.


### R07 M18 rejected after the first full pair

The source-bound official evaluator completed R04/R07 on Fairbanks, 8640
steps each. R04 loss0.04234605172315174; R07 loss0.04241354946804205,
regression0.1593956%. Weighted comfort improved by8.9207452e-7, but weighted
cost increased6.3695179e-5 and carbon increased4.6946316e-6. Electricity cost
increased18.19055144 and gas cost decreased1.61462807 in simulator units.
These reconcile the loss change; they do not identify pump electricity alone.
AHU ON plans changed14760 to14828.

The existing per-case regression gate (1e-7) already fails. Remaining cases
were stopped and retained as INTERRUPTED, with no full-suite mean or gain.
Portable result: R07_RESULTS.json, including hashes, components and diagnostics.
Baseline values differ slightly from the prior Kaggle CPU environment, so this
conclusion uses only the paired local arms.

The private M18 notebook was uploaded through Kaggle UI and Version1 began
Save&RunAll. The rendered page showed the correct M18 control hash. Cancellation
was requested after local rejection; final session state pending. No submission
was made and no new score was obtained. The team daily quota was zero.
Decision: retain R04, reject the current9bar water-reset candidate.


## 2026-12-11 — R08 signed issued-forecast margins

After R07 failed its first full per-case gate, R08 tests a distinct mechanism
on the R04 controller. Water control remains inherited R04. Separate cold/hot
quantile buffers use stored issued predictions, matched to delayed readings
at call k+2. Warmup48 valid samples per zone; qinit0.075 K, step0.01 K and
tail0.05; bounded margins0.06–0.50 K. Room release and preheat are preserved.
Primary sources and limits: R08_RESEARCH.md. Codex assisted research and code.

Actual focused checks: 10 passed, 1 skipped in0.77s for forecast-margin and
existing R04 packaging tests. Covered flag-off, feedback timing/direction,
invalid raw sensors, forecast copies, reset, released rooms and local/embedded
actions after calibration. These are software checks, not control gain.
The full comparison retains the R04 gates. A failed per-case gate can stop
the batch early; incomplete runs will have no full mean.


### R08 feedback review correction

Read-only review confirmed forecast timing against the sensor latch in the
simulator. Two micro-checks found that issue-time sensor validity and the
issued quantile thresholds also need to be stored. Both are now part of the
forecast record. Calibration excludes released/idle service bands and uses
finite errors without a6K censor. The initial R08 full run was interrupted
before a paired result; preserve r08-full-20261211-01, no gain claimed.

Final R08 feedback review found no further material correctness issue by source
inspection. Actual focused checks after corrections:12passed,1skipped in0.71s.
Kaggle UI subsequently confirmed R07 Version1 was canceled after509.4s;
no submission or score was produced. M20 supersedes the pre-correction M19.


### 2026-12-11 — R08 full DEV-SMALL verification (KEEP_R04)

Full paired DEV-SMALL evaluation `r08-full-20261211-02` completed 10/10 arms at
8640 steps (`SUCCEEDED_FULL`, `runtime_wall_s=3292.71`, `source_sha=85a7433`,
`report_sha256=ceb1920cb4860a03ee32289569fad830f2ec4249a51825a9861f9009c7077b95`).
Portable summary recorded in `team/research/nmindui_20261209/R08_RESULTS.json`
and appended to `team/research/nmindui_20261209/R08_RESEARCH.md`.

Mean loss moved from `0.01131708` (R04) to `0.01131211` (R08), `-0.04393%`
(below the `0.1%` gate). 3/6 gates passed (`activation`,
`source_and_input_provenance`, `forecast_margin_activation`); 3/6 failed
(`relative_mean_loss_reduction`, `per_case_total_loss_regression`,
`per_case_comfort_regression`). Per-case deltas: Denver `-2.145%`, Phoenix
`-0.004%`, Fairbanks `+0.088%`, Atlanta `+0.130%`, Singapore `+0.205%`.

Hourly log diagnosis showed 93%–101.5% of comfort regression occurred during
morning startup (`06:00–07:00`) due to non-stationary startup forecast errors,
and midday energy rebounded in Fairbanks (`09:00–18:00`), Atlanta
(`07:00–13:00`), and Singapore (`08:00–14:00`). Decision: `KEEP_R04`. Kaggle
submission status: `NOT_SUBMITTED`. Next: keep R04 and test orthogonal
improvement (R09).


## 2026-12-11 — R09 adaptive statistical empty-day confirmation (implementation + unit tests)

Isolated on local branch `codex/r09-empty-confirm` from `85a7433`. Observed
that DEV-SMALL `SetpointSchedule` does not configure holidays, so
`comfort_mode_now == 1` on holidays when `num_occupants == 0` all day, causing
R04 (`EMPTY_CONFIRM_HOURS = 1.0`) to condition empty buildings for 60 minutes.

Added:
- `team/research/nmindui_20261209/empty_confirm.py`: `Team3AdaptiveEmptyConfirmPolicy`
  (subclass of R04 `Team3FlowPreservingPressurePolicy`) computing an online
  geometric stopping threshold `(1 - 1/36)^(m * peak) <= 1e-4` bounded by
  `[max(3, latest_first_arrival_steps + 2), 12]` after at least 1 occupied day,
  with immediate comfort restoration on arrival.
- `team/research/nmindui_20261209/R09_RESEARCH.md`,
  `team/evaluate_nmindui_r09.py`, `team_tools/run_nmindui_r09.py`, and
  `tests/test_empty_confirm.py`.

Offline R04 log replay estimated ~`-0.62%` mean loss across DEV-SMALL with 0
false triggers over 102 occupied workdays (`ESTIMATE`, not simulator result);
requires full simulation to verify `fairbanks_1` comfort transition after
earlier holiday shutoff.

Actual verification: `.venv/bin/python -m pytest -q tests/test_empty_confirm.py`
passed `11 passed in 0.30s`; combined suite
`.venv/bin/python -m pytest -q tests/test_empty_confirm.py tests/test_forecast_margin.py tests/test_nmindui_pressure_trim.py`
passed `44 passed in 0.47s` (software checks only). Simulator smoke/full
benchmarks and Kaggle execution remain `NOT RUN`. No commit/push made.
Next: user runs `--smoke` (`team_tools/run_nmindui_r09.py`) and, if clean,
commits and runs `--full` (8640 steps).

### R09 integration and source-bound validation

The user supplied the R09 implementation, tests and R08 full result summary
in the working tree. Codex read these files and independently checked the
completed R08 driver report before integration. R08 mean gain0.04393% fails
the0.1% gain gate and several per-case/comfort gates, so R04 remains selected.
Added R09 support to the existing milestone builder and a source/notebook
action-equivalence regression. Actual focused check:17passed,1skipped in0.72s.
The optional nbformat schema check remains skipped because that dependency
is absent; executable cell parsing and equivalence ran successfully.

Direct inspection of the official occupancy implementation derives p=1/36
from its public6hour arrival window. Conditional independence, timing and
transfer assumptions remain explicit; no hidden occupancy is used in policy.
R09's offline0.62% estimate remains an estimate. Preparing a fixed five-case
R04/R09 comparison,8640steps per arm,1worker/thread,14400s shared budget.
User authorized committing milestones and pushing improvements, plus Kaggle
submissions after verification and within the displayed team quota.


## 2026-12-11 — R10 startup-conditioned forecast margins

Prepared a standalone R04/R10 comparison from a5c374b in an isolated worktree
while the main checkout runs R09. R10 preserves R04 targets for the first
scheduled hour and excludes those issued forecasts from R08 calibration.
This tests a startup-regime hypothesis; R08 hourly slices are not causal proof.
Changed forecast_margin.py, added startup_margin.py and evaluator/runner,
extended the existing milestone builder and added three focused regressions.
Actual check:15passed,1skipped in0.95s. No new dependency. Simulator/Kaggle NOT RUN;
no demonstrated score gain. Queue a fixed five-case paired run after R09.


## 2026-12-11 — R11 pump/boiler economic reset

Added an upward-only water target chosen from published pump and tank-loss
equations, plus evaluator/runner, focused tests and milestone builder support.
The surrogate explicitly omits tank charging and future demand; real rollout
will decide effectiveness. Reuses R04 actions and its existing idle timeout.
Actual checks13passed,1skipped in0.91s; simulator/Kaggle NOT RUN. No measured gain.
Source, equations, assumptions and queued validation are in R11_RESEARCH.md.


## 2026-12-11 — R12 analytic economizer breakpoints

Added intermediate recirculation candidates from the sensible mixed-air
equation to the existing R04 dispatch grid. Old candidates remain available;
all grid state is restored on exception. No change to observer, water or bands.
R12_RESEARCH.md records the derivation, LBNL G36 reference and physical limits.
Actual combined focused check18passed,1skipped in1.02s. Simulator/Kaggle NOT RUN;
no measured gain. A separate paired R04/R12 run follows R11.


## 2026-12-11 — R13 empty-day recovery hypothesis

The completed R09 Fairbanks pair saves0.208% total loss but adds weighted
comfort loss;98.6% of that episode comfort difference occurs on17January.
R13 tests a longer allowed preheat ceiling after an observed early-confirmed
empty day, derived from the inherited mass time constant. The usual gap-based
lead request still applies. Source/limits and corrected interpretation of
Chen2026's28% re-scoring result are in R13_RESEARCH.md. Actual focused
checks22passed,1skipped in0.81s. Simulator/Kaggle NOT RUN; no measured R13 gain.


## 2026-12-11 — R09 full outcome, research improvement with failed gates

Verified full five-case comparison at a5c374b:10arms x8640steps,
wall3394.52s. Independently recomputed mean loss from the
five rows: R040.011317080817151976, R090.011292060828992428, reduction0.221082%.
Atlanta total loss and Fairbanks comfort exceed the original per-case gates;
decision KEEP_R04. R09_RESULTS.json preserves portable metrics and raw-report
hash. Do not equate this with a Kaggle gain.

Brought verified implementation commits R10–R13 into this research checkout
by fast-forward; their policy classes remain opt-in. R10 is running in its
frozen worktree; R11–R13 are queued sequentially. No change to main/default
controller, official evaluator/reward/simulator, or frozen holdout. Next: push
the research branch and attempt exploratory R09 Kaggle scoring within quota.


## 2026-12-11 — full R10 result and trial priority

Verified10/10paired full arms at3c08827; recomputed mean reduction
0.193599%, with mean weighted comfort delta-9.11322318e-06.
Fairbanks comfort and Atlanta/Singapore loss fail original per-case gates,
so KEEP_R04. R10_RESULTS.json preserves source/report hashes and case metrics.
This agent has not submitted M22; Kaggle UI is blocked by the locked Mac.

Stopped only the three unstarted waiting launchers, then their unstarted
coordinator; no simulator was interrupted. Current queue is running R13, then
R14, R11, R12, with one worker and05:04UTC total sprint deadline. R14 is on
local branch codex/r14-two-step-pulse atbc8f06a with M28: per-room backward
coast-feasibility intervals plus shared-pump-aware two-step comparison. Its
software checks passed; it has no measured control gain. No default change.


## 2026-12-11 — MPC source check and report explanation

Added a student-facing section to C_REPORT_DRAFT.md with source-bound R09/R10
results, the R13/R14 research questions and the limits of a ten-minute horizon.
Verified Drgona2020 DOI via Crossref/OpenAlex and read the relevant open
preprint sections on economic cost, horizon and model uncertainty. No paper
saving percentage is transferred to our controller. A direct calculation with
the public official energy models and Fairbanks nominal powers gave
electricity/gas marginal-loss ratios1.922151 and2.340730 at the two stated
example times. These are calculations, not measured controller gains or runtime
features. The observation clock does not provide month. Numerical sources,
notebooks and running benchmarks are unchanged. R14 branch was pushed at
bc8f06a; fresh focused checks14passed,1skipped. Kaggle remains NOT_SUBMITTED.


## 2026-12-11 — verified full R13 and recovery comparison

Run r13-full-20261211-01 completed10arms x8640steps, wall3260.08s. A read-only
source-bound re-audit verified317numerical pins, inputs/runtime, ten artifact
bindings and reward CSV totals; no simulator rerun. Mean loss reduces
0.3045173%, comfort improves on average and every comfort gate passes. Atlanta
loss delta exceeds the old gate, so KEEP_R04; preserve R13 as an exploratory
Kaggle candidate. R13_RESULTS.json includes portable metrics and the
Fairbanks17January comfort-recovery comparison with CSV hashes. Updated
research note, student report, README, knowledge and milestone log. M25
compile/source hashes verified, remote notebook byte-identical. No controller
or benchmark source changed. Kaggle NOT_SUBMITTED; R14 M28 is running next.


## 2026-12-11 — full R14 evidence and R15 integration trial

Saved portable R14 metrics and updated the student report, README, knowledge
and milestone log. R14 completed10arms x8640steps, wall3275.97s; re-audit
verified318numerical pins, all source/input/runtime/artifact bindings and
CSV/mean arithmetic. Mean loss reduces0.1049085%, comfort improves, Phoenix
loss fails the original gate. KEEP_R04; measured plant cost/carbon increase.
No numerical code or notebook payload changed in this checkout.

R15 composition and M29 were separately implemented, checked12passed/1skipped
and pushed at a8ccb8f. Parent controllers are unchanged. Reprioritized only
unstarted trials; R14 completed without interruption. R15 is now running
paired full five-case comparison, one worker, fixed05:04UTC sprint deadline.
R11/R12 follow only within budget. Combined gain and Kaggle remain NOT VERIFIED.


## 2026-12-11 — R15 full result, report and review figure

Saved R15_RESULTS.json after re-auditing all ten full arms, 319 numerical
pins, exact producer/artifact/runtime bindings, CSV totals and full means.
All five baseline reward CSVs match the R13 trial byte for byte. M29 source,
embedded cells, compilation and immutable remote bytes verified. Mean loss
reduces 0.4099859570%; every comfort gate passes, Phoenix/Atlanta loss gates
fail. KEEP_R04 is preserved; M29 is the priority exploratory Kaggle candidate.

Updated the report's section 5, README, knowledge and milestone history.
Generated one tradeoff figure from the five verified result JSONs; checked
common baselines and component arithmetic, then opened the image and fixed
an overlapping heading. Final figure SHA-256: cbf59bc398f6ef530c9617a67dbc26a0acbb32c836f5f611f05a15aa2da475f9.
Axes are weighted loss components, not kWh/K. Numerical code and notebook
unchanged; no new simulator run in this closeout. R11/R12 have no queued-run
launch logs/reports. No new Kaggle submission or score is claimed.


## 11/12/2026 13:24 +07 — R15 M29 submitted to Kaggle

Authenticated UI confirmed Notebook Running for Version 1, scriptVersionId
381130148. Source/control matches M29. Public notebook run succeeded in
867.7 s with reward -23.299549913372175; that is not a leaderboard score.
Submitted through Competition > Submit Prediction selecting Version 1 and
submission.parquet. Editor submit incorrectly reported Internet access while
the editor showed Internet off; no setting bypass was used. Version 2 was a
Quick Save with unchanged control/no output and was not submitted.
Leaderboard score pending; final selection remains 0/2. Next: monitor the
accepted submission and append actual result. No new algorithm gain claim.


## 11/12/2026 — R13 M25 public Kaggle run started

Verified M25 source/embedded cells/hash and compiled all code cells at 7650b0e.
Pushed that research branch and verified its remote SHA. Imported the immutable
M25 into a separate Kaggle notebook; CPU/Internet off/competition data confirmed.
Version 1, scriptVersionId 381139872, is Running. This is not a submission yet.
Purpose: compare recovery-only R13 with recovery/pulse R15 on Kaggle; no gain
is inferred before scoring. Next: wait for submission.parquet and submit
through the competition page, within remaining quota.


## 11/12/2026 — R16 stopped on a declared gate; R17 started

R16 completed four 8640-step arms: Fairbanks delta loss -1.8606976649002127e-5;
Denver +1.5641880050107707e-6 exceeds the unchanged 1e-7 per-case gate.
Sent SIGINT to the identified driver; parent report finalized INTERRUPTED,
validated arms preserved. One later unfinished arm is not evidence of an
outcome. Audited all four receipts/runtime/source/input/artifact/reward bindings;
R15 baseline reward CSVs are byte-identical with the prior R15 full run in
both completed climates. Stored R16_RESULTS.json as VERIFIED_PARTIAL, no
full-suite mean; reject this R16 version under the original gate.
R17 started at bb452186; one simulator worker/thread. Source
remains frozen. Report draft section 5 explains the negative R16 result and
R17 hypothesis; section 6 separates mean gains from promotion. No Kaggle gain.


## 11/12/2026 13:53:52 +07 — R13 M25 submitted

Version 1 scriptVersionId381139872 completed its public run successfully in
772.2 s, reward -23.285940486395702 (not a leaderboard score). Submitted
through the competition page selecting submission.parquet; UI confirmed
Notebook Running at 13:53:52 +07. Description saved and verified separately.
R15 remains Notebook Running at the latest observation. Two submissions sent;
no new score yet, final-selection 0/2 unchanged. No algorithm change here.


## 11/12/2026 — close current iteration and pause for review

R17 M32 independent re-review PASS; two regression probes passed independently
and 38 packaging checks passed. Corrected run -02 at f52cdf2 completed exactly
two Fairbanks arms. Delta loss +3.9798160792609005e-6 and weighted comfort
+2.167152504092937e-5 fail the unchanged gates. Cost/carbon deltas were negative
but smaller in total than the comfort increase. Stopped with SIGINT, audited
2/2 completed receipts, source/input/runtime/artifact bindings and reward
arithmetic. R15 baseline CSV matched its previous full run byte for byte.
R17_RESULTS.json is VERIFIED_PARTIAL, no full-suite mean and no submission.

Source/package review R16 PASS is distinct from its rejected control result.
R12 QUICK source/package review PASS, but dirty provenance in historical M24
requires clean repackaging before future use; no R12 rollout was started.
Report sections5/6 and project knowledge now reflect these results.

User asked to stop after this iteration. Latest readable Kaggle observation
showed R15/R13 Notebook Running; the final UI check was blocked by Mac locking.
Two submissions sent, zero new scored outcomes confirmed. No final selection
change. Process inspection confirmed no local benchmark worker or queued restart remained.


## 11/12/2026 — resumed research: R12 full-length screening

User resumed whole-system improvement and authorized milestone push. Reused
existing R12 without algorithm changes; five focused checks passed in0.65s.
M33 repackages committed clean sources at f157124; its control hash equals M24.
R04/R12 run r12-full-20261211-01 completed six8640-step arms. Fairbanks is
identical. Denver delta loss+8.916274897205999e-7; Phoenix+8.253330103494185e-7.
Selected new mixing plans2439/2568 respectively, without total-loss gain.
Stopped after the three paired cases with SIGINT; Atlanta interrupted and
Singapore NOT RUN. Audited all six completed arms against frozen source,
inputs, receipts, diagnostics, runtime and official reward components.
VERIFIED_PARTIAL, no full-suite mean; KEEP_R04_RESEARCH_ONLY. R12_RESULTS.json
retains the result; original receipts stay local. No R12 competition submission.
Kaggle UI rechecked R13/R15 still Notebook Running and3submissions remaining.
Import of a new R12 draft did not complete; no remote controller run is claimed.
Next proposed test is a model-consistent heating preheat ramp, isolated on R04.


## 11/12/2026 — R19 source milestone and team update

Preserved the model-preheat work and renamed it R19/M35 because the newly
fetched teammate branch already uses R18/M34 for occupancy rearm. Added
model_preheat.py, tests, evaluator and runner; extended existing builder only.
Latest R19/builder checks18passed/1optional schema skipped,14dependency warnings
in3.78s. Independent source review PASS includes state-space oracle and two
actual synthetic decisions; no extra learner update or action guard observed.
Reviewer requires committed sources and package binding before rollout.
No simulator gain or R19 submission. Group update1aa2ef9 is checked out
separately for an R18 Fairbanks2016 pilot; inherited R04 numerical sources
match this branch. Kaggle UI now verifies R13/M25 version381139872 and
R15/M29 version381130148 both Succeeded, displayed Public0.00952. No rounded
leaderboard improvement established. Codex assisted new code/tests/docs.


## R19 result — 11/12/2026

Fairbanks completed8640steps per arm at8019809. Audit verified both receipts,
source/input/runtime/diagnostics/reward bindings. Loss increases1.2873257485%;
weighted comfort decreases41.8243152%. Weighted cost delta+0.0002887554049165
and carbon+0.0005554321956340 exceed comfort saved0.0002990559697072.
Model preheat changes556steps, no model skips. Stopped with SIGINT, keeping
partial receipts; no five-case mean or R19 competition submission. M35's public
gateway version had been started while comparison ran; it is not a submission.
REJECT_R19_FAIRBANKS_LOSS_REGRESSION, keep R04. See R19_RESULTS.json. Better
terminal tracking without a fuel objective did not improve total loss here.


## 11/12/2026 — R21 lower-only preheat ablation

R19's raised/lowered diagnostics motivated separating the two directions,
without attributing all loss regression to one branch. Reused model_preheat.py
with an identity hook for R19 and a min(requested,R04) override for R21; new
evaluator/runner and builder M37 entry. Same-state target cannot increase,
but total energy and morning recovery remain unproven. Cold mass can need
more net watts while allowing lower first-step air; not a warm-mass detector.
Latest R19/R21+builder20passed/1optional schema skip,14dependency warnings
in3.28s. Fixtures corrected to exercise actual engaged/lowering conditions.
Review pending, simulator/Kaggle NOT RUN. No changes to frozen R20 worktree.


## R20/M36 — competition submission accepted, 11/12/2026

Direct UI verified Version1/scriptVersionId381305035 accepted and Notebook
Running; observed at20:51:06+07. First new submission by this agent in the
resumed round. Public gateway completed8641steps on building_train_1/atlanta_2,
reward-23.123235781717085; this is not the leaderboard score. Imported immutable
M36 artifact, source/control metadata match; remote code-cell hashing NOT RUN.
Editor displayed Internet OFF but version JSON preview said enabled; ordinary
competition Submit Prediction accepted the version. Keep this discrepancy in
evidence, do not infer runtime networking from JSON alone.
Fairbanks full pair reduced loss0.0740867% but comfort gate failed; five-case
local comparison still running. Exploratory only, R04 retained, final selection
unchanged0/2. R20_KAGGLE_STATUS.json holds receipt and public URL. Another R18
entry by teammate was visible; its source has not been bound to our R18 pilot.
No R19 submission. Finish R20 and screen R21, at most one additional submission
then stop; if R21 fails, stop at this one rather than filling quota.


## 11/12/2026 — round closed after R20 submission and R21 screening

R20 source/notebook/results are pushed on codex/r20-earned-margin (9447cf5).
This branch copies only its portable full results and submission receipt;
R20 controller is not merged into R21. R20 full: ten arms verified, five fixed
cases × 8640 steps, mean loss -0.270469%, all five total-loss deltas negative.
Fairbanks comfort +5.6277638358e-6 fails original 1e-6; retain R04.
R20 M36 Version1/scriptVersionId381305035 remains Notebook Running at final
UI check around21:42+07; no new score, final selection unchanged0/2.

R21 first Fairbanks pair source90d4d663c3c1d4e0667b2382d466a261a3c6aa85
re-audited2/2arms: 8640steps, 2964occupied steps/arm. Loss delta-8.8393790204e-10
(-0.0000020874%); 37lowered zone-decisions, raised0, 29preheat decisions.
Stopped for negligible screening signal, not a formal gate failure or global
inferiority proof. Wall703.005750s; third baseline interrupted, receipts kept.
No five-case mean, gateway or submission R21. Source/package reviews PASS;
historical focused20passed/1optional schema skip and clean2tests, not rerun
for docs. Changed files: portable R20/R21 evidence, research/log/report/README.
User stop condition met with one accepted new entry. No local simulator left
running or automatic restart queued. Next action requires user review/resume.
