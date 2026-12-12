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


## 2026-12-11 — R14 two-step pulse/coast research

Added two-step finite-action planning using the inherited learned room heat
model. Compares R04 now/next with a1K pulse and predicted OFF step, requiring
comfort feasibility and lower fan/chiller/coil proxy cost. Does not force OFF
next call or add learner updates. Pump/tank/future-load effects remain omitted.
Extracted the existing trim/accounting helper into R04 and reused it in R05.
AST statements and128-step frozen-source replay preserve R04 action/model/state
on the tested traces;36R04/R05 tests passed. Final focused R14/notebook check
11passed,1skipped in0.74s. M26 source hash and research assumptions are recorded.
Simulator/Kaggle NOT RUN; no measured gain. Queue now prioritizes R13 thenR14
after running R10, before R11/R12, all within05:04UTC and one worker/thread.


### R14 M27 — include shared-pump cost before rollout

Added the common pump's marginal power, including its head effect on other
AHUs' prior issued coil flows. Uses the published20bar cap and0.98efficiency
prior; copies issued arrays. Tank charging and other groups' future changes
remain unmodeled. The selection compares energy proxy only and requires
comfort feasibility; it does not label comfort-penalty reductions as energy
savings. Regression matches the real pump and checks issued-record immutability.
Latest focused checks12passed,1skipped in0.76s. M26 is retained as the earlier
software snapshot; benchmark will use M27. Control gain and Kaggle NOT RUN.


### R14 M28 — room-specific backward reachable bands

Replaced the fixed1K proposal by solving the two-state passive model backward
for each room: the first-step band is intersected with the preimage of next-
step comfort plus noise reserve. This avoids heating rooms that can already
coast, rejects impossible coast intervals before extra planner queries, and
defers the next baseline plan until the pulse is feasible. Original bounds,
real learner updates and pump-aware energy comparison remain. Latest focused
check14passed,1skipped in0.79s, including inverse/forward endpoint consistency.
No measured gain or runtime improvement yet. M26/M27 are historical prepared
snapshots; the queued R14 run will bind M28.


## 2026-12-11 — R15 recovery/pulse composition

Added recovered_pulse.py by reusing the cooperative R13/R14 lifecycle, the
matching evaluator/runner, builder support and focused composition checks.
No parent controller equations changed. Actual focused software check:
12passed,1skipped in1.26s; evaluator CLI help passed. Ablations match R04, R13
and R14 in action bytes/core learner state across two resets. Recovery and a
selected pulse operate in one instance; embedded/local actions agree.
R15_RESEARCH.md records methods, source evidence and limits. R13 mean gain
and R14's partial Denver gain are not added or claimed for R15. Next: commit
source, package M29, freeze and run the existing full paired protocol after
R14; keep one simulator worker and the05:04UTC sprint deadline. Simulator
and Kaggle NOT RUN for R15 at this entry. AI-assisted; human hours unknown.


## 2026-12-11 — R15 M29 package

Created M29 from committed clean numerical sourceb0974cd. Verified every
embedded source, executable-cell compilation, notebook/manifest hash and
control hash169e6193eca1c9ae6e3a8c0a09c80f12963dd999e6626a8d0ce1033facf1ecf6.
No server/notebook execution, simulator gain or Kaggle score claimed.
Next: freeze this package commit for the bounded full R04/R15 comparison.


## 2026-12-11 — full R15 evidence and review checkpoint

R15 completed all ten 8640-step arms at a8ccb8f before the sprint deadline;
wall time 3276.01 s. The closeout audit verified 319 numerical pins, exact
source/input/runtime/artifact bindings, CSV totals, and all five byte-identical
R04 baselines against R13. M29 source/embedded/remote byte equality passed.
Mean loss decreases 0.4099859570%; mean comfort improves. Phoenix and Atlanta
fail the original total-loss gate, so KEEP_R04 remains the promotion verdict.
R15 is the best aggregate development candidate in this sprint, with its own
portable result. No numerical code or notebook changed in this closeout.
Kaggle remains NOT_SUBMITTED. R11/R12 have no launch logs/reports; no new
benchmark was started after 05:04 UTC.

## 2026-12-11 — M29 realized-pulse study; directional-buffer pilot freeze

AI-assisted work, human person-hours unknown. Uploaded M29 executable control SHA169e6193eca1c9ae6e3a8c0a09c80f12963dd999e6626a8d0ce1033facf1ecf6 matches local prepared source; stored Atlanta output is not five-case or remote-authenticated proof. No old R15 raw ZIP is required or expected.

Denver2016 observation-only diagnostic at sourcec5fc7fc7d54d3afcdcf9efc73e3487030725635c completed in224.293s wall (child221.539s/221.380s CPU):2016bit-exact parent actions,0guards/errors;10pulse events,8nextOFF and2nextON. Eight actualOFF events yield80zone coast errors: mean actual-minus-prediction -0.030465K, min-0.188255K/max0.077584K. Small, selected sample; no new controller gain established. Action-exact replay has0conservative vacancy-onlyAHU-coast opportunities, so that proposed override is not implemented. Signed-innovation replay is a mechanism probe, not causal gain.

Next isolated module extends R04 only: directional signed learner-innovation EWMA versus symmetric half-noise and unchanged R04. Older R08/R10 already explored signed issued-forecast quantiles; new contribution is this uncertainty-signal question and its ablation, not invention of asymmetric buffers. Design/implementation plan predeclare48valid transitions,1hstartup retention, unchanged parentmodel/classifier/plant, zero-guard source-bound Fairbanks2016×3/600sarm1800stotal/no retries. Independent module review found no blocker;71focused software checks passed2.10s. Pilot NOT RUN at this freeze, no score claim. Current user autonomous-runtime authorization supersedes historical manual-run restriction for this bounded task. No holdout/submit/merge.


## 2026-12-11 — Directional buffer rejected after source-bound three-arm pilot

Frozen publicsource456d49a275be032c892759f133481032c0eb3d3a/tree80ae9aee92b687edf77c95cb5ce15c767a838a54. Fairbanks2016, R04/half/directional,600sarm1800stotal,1worker/thread,no armretry. Originaldriver FAILED after completedR04 due strict1e-10 versus float32protobuf roundoff. Originalreceipt/raw preserved; externalcontinuation ran only two unattempted arms, unchanged frozenchild/control/evaluator/inputs, conservativeoriginalelapsed447.979s. Derivedfloat32magnitude reconciliation and exactobjectiveweight checks, not performancegates, are retained in corrected publicrunner.

Independentaudit verified allsource/input/filehashes, pairedweights/timestamps/occupancy, finite2016rows/actions,0guards. Directional gain-0.053965754%, deltaloss+2.0629841394e-5, weightedcomfortdelta-9.3001891465e-7: STOP_NO_PROMOTION. Half gain+0.211222164%, weightedcomfortdelta+1.1398801715e-6>1e-6: alsoSTOP. Target/actiondiffs672/674vsR04 and675/679vs half. No Atlanta/full or post-outcome tuning. R04 remainsselected.

M29 diagnostic c5fc7fc preserves206pinnedruntimefiles, all bytehash-equal to public456d49a; per-file equivalence is not identicalcommit/tree. Offlinecoast replay2016actionexact/zero guards finds11791OFFoutcomes but filtering to pulseeligible stable firstON leaves8events/80values, matching aggregatepulse statistics without event-IDsetproof. No additionalcalibration support demonstrated; no forecastcorrector/forcedcommitment implemented. One initialofflineprototype failedidentitydue wrongattribute and was corrected before any conclusion; no simulatorarm rerun.

77focusedtests pass2.67s, incldisabled/offidentity, enabledreset, perzoneinvalidisolation, savedinnovationdecomposition, guardrails and notebookadapterparity. Numeric/staticreview is AItechnicalreview, not humanrelease signoff. VersionedM35 archives changedpredictions, PREPARED_NOT_KAGGLE_VERIFIED/STOP_NO_PROMOTION, controlSHA2d059aac4a4c8a30a24db59eb1fc493ce65021c75675ecbb40d490e07299a2e2. No actualgateway/LB/submit/holdout/merge. NotionexistingBdossier stillobject_not_found; no duplicate root or newuser-filedependency. Rawprivateevidence stays outsidepublicGit; aggregate/code/tests/report published onfeaturebranch. Codex-assisted; humanhours unknown.

Next: retainR04, carry explicitnegative evidence into report. Pulsehorizon/regime question needs a separately designed shadowforecast collection before a new controlmodule; sharedplantvacancy recovery needs validmetadata/capacity assumptions. Do not promote a harmful module merely to retain a contribution.

Portable delivery check: clean committed checkout without generatedartifacts passed13newfocusedchecks1.18s, gitstatusclean. No additional simulation.

### 11 Dec 2026 — attributed margin, release and transfer tests

Fetched R18–R21 evaluation branches. Recalculated R20 five-case total-loss reduction 0.270469% from team summaries and confirmed its local M36 control hash. The new R20 directional coast rule improved comfort against R20 in Fairbanks/2016, but increased loss 0.021158% against R04. Stop. Partial-departure consensus and the four-arm elreyleon V10 transfer screen also stopped on comfort. Existing team pressure trim transferred to V10 with a 0.117580% within-parent pilot benefit. No team leaderboard gain established. See team/report/R20_PASSIVE_RESERVE_20261211.md and team/report/DEPARTURE_CONSENSUS_20261211.md for source freezes, gates, attribution and raw-accounting scope. AI-assisted.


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


R22 source review found one Medium reference mismatch below the inherited1W
pump threshold. Corrected before any simulator run: reference uses delivered
heat after cutoff, as the candidate stage does. Regression includes0.5/1/1.5W
and another heat user. No R04/official code changed; old temporary package is
not a competition version and will be replaced by a clean source-bound build.


R22/M42 source/package review PASS, pushed atf25deb1. Smoke288 finished and
2/2arms passed source/input/runtime/receipt/reward audit, zero guards. Both
288-step arms had0occupied steps and0horizon evaluations; no gain claimed.
Proceed to the frozen8640suite with Fairbanks as early screen,1200s/arm and
7200s total; stop on failed per-case gates and keep partial artifacts.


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


### 12/12/2026 — M43 package verification

Built R23 M43 from clean c012510 and independently verified all five source
payloads, seven compiled cells, source/manifest hashes and R23 adapter selection.
Fresh checkout focused checks: 11 passed/11 deselected in 1.73s. Added notebook
and portable manifest to submission/experimental; control a6f58c8e…70d4b46.
No closed-loop or Kaggle gain yet. Next is full Fairbanks paired screen with
one worker/thread under declared budget; smoke288 Sunday has no occupied
planning opportunity, so no repeated smoke is claimed as MPC validation.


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

## 12/12/2026 — R24 source freeze

Parent 43d7a91. AI-assisted deadline_start.py, evaluator/runner R24, milestone
builder and test_deadline_start.py. R24_RESEARCH.md records rationale, limits
and the single authorized pair. Focused pytest for R04/R22/R23/R24 passed
74 tests in 2.85s including active embedded parity. No measured gain at freeze.
Next action is one paired Fairbanks screen and stop. No Kaggle submission.

## 12/12/2026 — R24/M44, thử nghiệm giờ khởi động riêng cho từng AHU

Source 115582d. Cặp Fairbanks sau khi chạy bù riêng candidate giảm 0,4642%
loss so với R04 nhưng tăng phạt comfort 4,005e-6, vượt ngưỡng 1e-6.
Xem [kết quả](research/nmindui_20261209/R24_RESULTS.json) và
[phân tích](research/nmindui_20261209/R24_RESEARCH.md). Đã so hash 5 nguồn
và biên dịch 7 cell. Kaggle nhận V1 381563962, đang chấm. R20 đạt 0,00949,
R23 timeout. Chưa thay bản chọn cuối. Codex hỗ trợ phân tích và đóng gói.

## 12/12/2026 — R26/M46, giới hạn hoãn khởi động theo phản hồi

[Thiết kế và tiêu chí](research/nmindui_20261209/R26_RESEARCH.md). Nhánh này
từ R24 44c51de. R23Fast M45 ở nhánh codex/r23-runtime (ac854ae), khác R25 M45
đã loại. M43 timeout. R20/M36 0,00949 vẫn là điểm tốt nhất đã biết, mục tiêu
0,00938 chưa đạt. Giữ R04. Các trạng thái cũ bên dưới chỉ là lịch sử.

Nguồn 22e1346, opening_feedback.py, runner/evaluator R26 và builder M46.
42 tests đạt tại workspace và clone sạch, cùng notebook SHA-256
253d7d3e40ec2dcba6fed4636936f6f47dc36080be0279cf43f5bf1b43789171.
Control SHA-256 4234d7f0c94e125be3f7c4d327dc0e4d20f18a3127d61421529c0e7aedd9f1b1.
Bỏ bản dựng trước commit có nguồn chưa sạch. Chưa có đối chứng hay điểm R26 tại mốc đóng gói.
Codex hỗ trợ, thời gian người làm chưa biết. Chưa review độc lập.

Lệnh sàng lọc dùng Python 3.12 của dự án tại nhánh này, prefix mới cho mỗi lần.

```powershell
& $py -B -m team_tools.run_nmindui_r26 --steps 8640 --scenario building_train_1/fairbanks_1 --experiment-prefix r26-fairbanks-20261212-01 --timeout-seconds 1800 --max-wall-seconds 3600
```

## 12/12/2026 — R26/M46 bị loại ở Fairbanks

**KEEP_R04. Không nộp M46.** [Số liệu đối chứng](research/nmindui_20261209/R26_RESULTS.json)
và [phân tích](research/nmindui_20261209/R26_RESEARCH.md). Cặp chạy từ bc60571
đã xác minh 2 × 8.640 bước. Loss giảm 0,00655% so với yêu cầu 0,1%.
Phạt tiện nghi tăng 6,99843e-6, vượt trần 1e-6. Không chạy tiếp bốn ca.
Chưa có điểm R26. R20/M36 vẫn là mốc 0,00949. Các trạng thái trước đây là lịch sử.

Công cụ team_tools/audit_r26_pair.py kiểm lại chỉ số và chia theo giờ.
46 kiểm thử đạt tại workspace. Thời gian evaluator wall/CPU (giây) theo run.json
là 359,011/345,516 cho R04 và 350,018/342,875 cho R26.
Không thay mã suy luận hoặc hash notebook. AI hỗ trợ, chưa có số giờ người làm.
Hướng tiếp theo là phân tích tải trong giờ có người trên R20 thay vì tiếp tục siết lịch.

## 12/12/2026 — R27/M47 qua sàng lọc Fairbanks so với R20

**Giữ R04 làm chuẩn.** [R27/M47](submission/experimental/Team3_R27_M47_20261212.ipynb)
có thể nộp thăm dò. [Phân tích](research/nmindui_20261209/R27_RESEARCH.md)
và [JSON](research/nmindui_20261209/R27_RESULTS.json) xác minh 2 × 8.640 bước.
Loss giảm 0,39443%, phạt tiện nghi giảm 12,43% so với R20. Mới 1/5 ca,
chưa có điểm R27. Mốc công khai R20 0,00949, mục tiêu 0,00938.
Chưa thay controller mặc định. Các cập nhật cũ bên dưới là lịch sử.

Nguồn 8c26745 thêm closing_step.py, evaluator, runner và builder R27.
40 kiểm thử đạt ở workspace và clone sạch, cùng SHA notebook. Sau đó thêm
team_tools/audit_r27_pair.py và chạy lại đối chiếu receipt, dữ liệu theo giờ,
46 kiểm thử đạt tại workspace. Thời gian wall/CPU (giây) theo run.json
R20 342,555/333,672 và R27 342,424/333,625. Không mở holdout, chưa review độc lập.
Codex hỗ trợ. Chưa xác định giờ công. Cần đối chứng đa khí hậu và R04.

## 12/12/2026 — R27/M47, 15 lượt đã xác minh, giữ R04

[Đối chứng ba bản](research/nmindui_20261209/R27_COMPARISON.md). R27 giảm mean
loss 0,5012% so với R04 và 0,2262% so với R20, nhưng tăng phạt tiện nghi vượt
ngưỡng ở Denver và Phoenix. Bỏ Fairbanks thì R27 kém R20 0,2782%.
M47 chỉ để thăm dò. Mốc điểm R20 0,00949, chưa có điểm R27 được cung cấp.
Mục tiêu 0,00938 chưa đạt. Các ghi chú một ca bên dưới là lịch sử.

Nguồn 0f00a65. Mở rộng đăng ký evaluator nghiên cứu cho R04, thêm
team_tools/run_r27_comparison.py, team_tools/audit_r27_phases.py và kiểm thử.
15 lượt mới, 129.600 bước, 2.120,969 s wall, 8.072,25 s tổng CPU evaluator.
Không có retry, không có fallback, không mở holdout. 48 tests trước kiểm tra
theo giờ trên clone sạch, 51 tests sau bổ sung tại workspace. SHA notebook
36470424d68e2c4c3a5e10b440c4762ca9bf00294b42ca8b4da441b619c01aec không đổi.
Bước sau kiểm tra bằng log nội bộ quyết định thả phòng và thời điểm hồi nhiệt.
Mã và phân tích có Codex hỗ trợ, không xác định giờ công. Chưa có review độc lập.
Clone sạch 91abd08 đạt 51 kiểm thử, SHA-256 báo cáo khớp R27_PHASES.json. Khóa LF cho JSON đối chứng để bảo toàn mã băm trên Windows.

## 12/12/2026 — Chẩn đoán R28 trên R20/R27

Nguồn e75fe28, team/evaluate_r28_trace.py và team_tools/run_r28_trace.py.
13 kiểm thử đạt. Bốn trace 8.640 bước xác nhận action và reward cũ, wall
793,812 s, CPU từng lượt xem R28_TRACE.json. [Phân tích](research/nmindui_20261209/R28_TRACE.md).
Không sửa dự đoán, không tạo điểm hay notebook mới ở bước này. Tiếp theo
kiểm tra nhiễu trước quyết định thả phòng. Codex hỗ trợ. Giờ công chưa biết.

## 12/12/2026 — R28/M48 và R28C/M48C là hai bản khác nhau

**Không nộp nguyên bản nào. Giữ R04.** [R28](research/nmindui_20261209/R28_TRACE.md)
giảm loss Denver 1,7038% so R27 nhưng tăng 0,0810% ở Phoenix. Đồng đội
đã ghép R26C với R27 thành [R28C](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/3597b26/team/research/nmindui_20261209/R28C_RESEARCH.md).
So R26C, Fairbanks giảm 0,3582% nhưng Denver tăng 1,4228%. Tiếp theo cần
kiểm riêng tác dụng bảo vệ phòng đang cần sưởi. Không cộng gain hai nhánh.

Nguồn 5d866e4. release_confidence.py, runner, evaluator và M48. 43 tests
đạt trên workspace và clone sạch, SHA notebook 69517aa6e42953a0e767dbfb5c5b37c9a6ef7d7ab82de6dc930e540dca3d774b.
Đã đối chiếu 4 lượt qua team_tools/audit_r28.py, không chạy lại khi tiếp tục.
Wall cặp Denver/Phoenix 1280,656/985,219 s song song, CPU từng lượt xem
R28_RESULTS.json. Codex hỗ trợ. Giờ công chưa xác định. Chưa có điểm mới.

## 12/12/2026 — R30/M50 đã kiểm đủ 25 lượt, giữ R04

[Đối chứng R30](research/nmindui_20261209/R30_RESEARCH.md) giảm mean loss DEV 0,9409% so R04 và 0,6671% so R20. Phoenix vượt ngưỡng tiện nghi, Fairbanks tăng loss so R28C. [M50](submission/experimental/Team3_R30_M50_20261212.ipynb) chỉ để nộp thử. Chưa có điểm M50. Mốc public đã biết của R20 là 0,00949.

Source 827b099. Codex hỗ trợ mã, audit, tài liệu và đóng gói. Chưa ghi nhận giờ công. Wall 3588,078 s, CPU 13437,047 s. Chi tiết trong R30_RESEARCH.md.
53 tests đạt, 14 cảnh báo. Không mở holdout, chưa có đánh giá độc lập.

## 12/12/2026 — R31/M51, trước đối chứng

Nguồn cha 72293d4. directional_reserve.py, evaluator, runner, builder và tiêu chí R31_RESEARCH.md. 53 tests đạt, 14 cảnh báo. DEV và Kaggle R31 chưa chạy. Codex hỗ trợ. Tiếp theo so R30.

## 12/12/2026 — R31/M51 đã kiểm, không ưu tiên nộp

[Phân tích R31](research/nmindui_20261209/R31_RESEARCH.md) có đủ 10 lượt. Mean loss cao hơn R30 0,0348%. Giữ R04 làm chuẩn và R30/M50 là bản thăm dò ưu tiên hơn M51. Chưa ghi nhận điểm Kaggle mới.

Nguồn bc514da. team_tools/audit_r31.py xác minh 10/10, wall 2384,781 s và CPU 8949,859 s. 53 tests đạt ở workspace và clone, 14 cảnh báo. Codex hỗ trợ. Giờ công chưa có. Tiếp theo tách hai tác động nới/siết.

## 12/12/2026 — R32/M52 và R32T/M52T trước thử nghiệm

Tách hai tác động R31 tại 95f99c6, reserve_ablation.py, evaluator, runner, builder và R32_RESEARCH.md. 57 tests đạt, 14 cảnh báo. DEV và Kaggle chưa chạy. Codex hỗ trợ.
