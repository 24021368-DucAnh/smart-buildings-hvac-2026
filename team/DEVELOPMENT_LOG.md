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


## 2026-12-11 — Hydraulic trim development on cleaned R04

- User goal: improve the actual competition score below the observed0.00952,
  focusing on energy/carbon without sacrificing comfort. Isolated branch
  feature/hydraulic-energy-trim at1a898e0; no main/default/holdout change.
- Added hydraulic_trim.py and test_hydraulic_trim.py; reused the earlier local
  evaluate_thermoshift.py with R04/candidate registry, full diagnostics and dirty
  source disclosure. Details and gates recorded in PROJECT_KNOWLEDGE before runs.
- Focused unit checks:35passed in2.69s. Compared float32 emitted water commands
  using public HotWaterSystem/WaterPump/Vav classes, including different Kv and
  saturated coils,1/3/12zones and alternative action normalization. Air commands,
  water target, discrete modes and observer record unchanged on same-input replay.
  Disabled/missing-pump/OFF/reset contracts pass. This is not a score result.
- Bounded sequential Fairbanks2016-step R04/candidate pilot started with exact
  source/input archives and one thread. R04 completed2016steps, loss
  0.0382276533884203, comfort0.000013726191766528201, wall104.828s, CPU100.5s.
  Candidate result pending at this entry; no gain claimed before reconciliation.
- Mathematical scope: zero header resistance (public default); pressure reduction
  preserves each valve flow to2e-6 relative after float32 normalization. Hydraulic
  energy counter omits efficiency, not claimed as metered electrical savings.
  Long-term thermal trajectories still require paired evaluation.
- New code/tool adaptation AI-assisted; inherited nmindui/R04 attribution unchanged.
  No new notebook/submission/commit/push. Next: audit pair, then full DEV if it passes.


### Hydraulic pilot reconciled; full DEV started

- Pilot VERIFIED_PAIRED_PILOT: both2016-step CSVs recomputed; same source/input
  hashes before/after, finite rewards, no guarded fallback. R04 loss
  0.0382276533884203 -> candidate0.038221920324022426 (-0.0149971654%).
  Weighted deltas: comfort-2.1799591888e-9, cost-4.5909278376e-6,
  carbon-1.1399316160e-6.660pump trims;36quantization skips. Candidate
  wall103.953s/CPU100.672s. This passes the predefined pilot gate only.
- Full DEV pair sweep started under artifacts/hydraulic-full-01 with frozen
  local source archives, one worker/thread,1200s/arm and7200s batch ceiling.
  It stops on case loss delta>1e-7 or weighted comfort delta>1e-6; ten arms
  are required for a full mean. Runner now also hashes its three imported
  provenance helpers. Source is uncommitted and explicitly reported as dirty;
  archived byte hashes identify the actual implementation, not HEAD alone.
- Full result RUNNING, new Kaggle score NOT RUN. No claim the goal is achieved.

## Recheck GitHub and notebook scores — 11/12/2026

- Requested read-only check completed: successful origin fetch found no newer remote tips than the preceding check. Main remains1725eb3; newest branch codex/independent-occupancy-observer remainsb300f9f (22:57:45+07). No merge/push/source changes.
- Kaggle submissions UI rechecked live: R01 V2=0.00953; PressureTrim, R04 M01/M04, R05 M05/M06, R13 M25 and R15 M29=0.00952, all Succeeded. R18 M34/R20 M36 remain Notebook Running. Values are displayed precision only; no newly confirmed improvement below0.00952.
- Read b300f9f:team/HANDOFF_M39_M41.md: M39 observer reduces pilot loss but fails Atlanta comfort gate; M40 does not beat its parent; M41 has zero action changes. These are2016-step pilots, not full DEV or Kaggle results. Keep R04 as reference.
- Validation was remote refs, published handoff and live Kaggle UI; no new runtime test or submission. Existing hydraulic full run50387 continues unchanged (first R04 arm4320/8640 at observation); full gain remains unverified. Goal remains active. Next: finish paired full validation and recheck pending Kaggle scores. Notion synchronization unavailable in this session.

### Hydraulic candidate packaging while full evaluation runs — 11/12/2026

- Full paired session50387 confirmed live by polling; first Fairbanks R04 arm completed8640 steps at loss0.042348683991637395, matching the recorded R04 reference. Driver audited its CSV and source/input pins and started the hydraulic candidate arm. Remaining pairs and full mean are still pending; no leaderboard gain established.
- Prepared one local candidate notebook under ignored artifacts/hydraulic-release-01, not published to team/submission. Existing template R04 M13 inherited source ASTs match current nmindui/R01/R04 after explicit import removal; bootstrap/server protocol/license preserved. Only hydraulic class added and selected. All code cells compile;864 seeded same-observation action pairs across1/3/12 zones match source bit-for-bit, no guards; reset and diagnostics match. No simulator or candidate numerical source edited during the full run.
- Package status PREPARED_FULL_VALIDATION_PENDING. Notebook SHA256022a936100b8938ed718f27eee322ec7df63db5448f65cfe402c63f2422fc5e3; control SHA256a43c51035176d4b7457ea2e4d4668070753c56090e6155cb18fe1172b5620f6b. Packaging checks prove source equivalence, not score. No upload/submit/commit/push.
- Investigated a separate fixed-supply-temperature economizer postprocessor: public AHU fan/chiller equations permit reducing recirculation while mixed air stays above the fixed cooling setpoint, but a conservative return/outdoor interval screen on1200 synthetic dispatch states found884 ON plans,233 cooling plateaus and0 eligible changes. This is not closed-loop evidence; do not implement or advertise a gain from it. Existing R12 expanded-grid idea was separately rejected in prior research and is not being repeated.
- Next: finish current full paired evaluation, audit each case and aggregate gates; publish/submit only a supported candidate and verify actual Kaggle result. Goal remains active. This turn made progress through a tested, source-bound candidate package; the prior turn included a verified wait on50387 and the requested external score check.

### Resumed goal and Git checkpoint authorized — 11/12/2026

- User resumed autonomous development and authorized pushing work/logs to a
  separate branch for continuation. Branch feature/hydraulic-energy-trim;
  author and committer Benn326 (configured user), no Codex coauthor. No main merge.
- Added one pending HydraulicTrim notebook+manifest, portable pilot summary
  HYDRAULIC_TRIM_REVIEW.json, and continuation instructions in the existing
  HANDOFF_20261210.md. Raw data/logs and internal machine paths are excluded.
- Focused release check rerun:35 passed in1.99s. Notebook packaging864 paired
  actions and code compile already verified. No numerical edit during live sweep.
- Full sweep session50387 confirmed live. Fairbanks R04 completed; candidate
  underway. Full five-case result and new Kaggle score still pending.
- R20 published evidence read: energy/carbon and loss all5cases decrease;
  Fairbanks comfort+0.787% (delta5.62776e-6). This passes the earlier5% delegated
  tolerance but fails R20's stricter1e-6 historical gate, which is retained.
  A future combined trial must declare a new protocol before measurement;
  no combined implementation or gain claimed. Goal remains active.

### Remote checkpoint verified

- Push succeeded to origin/feature/hydraulic-energy-trim at a582aa250b658cc682fbc5f99b0274245aa2229d; ls-remote confirmed the exact remote hash. Author and committer Benn326, no coauthor. Main unchanged.
- Clean tracked-file export of that commit (without ignored artifacts) passes the focused35 tests in1.96s. This is a clean-export check, not an independent reviewer or network clone. Notebook/source/control hashes and both pilot receipt references also verified. All numerical files stayed frozen throughout the live full sweep.

### Hydraulic full Fairbanks pair verified; remaining cases running

- Both Fairbanks arms completed8640 steps. CSV metrics independently recomputed against run receipts, exact receipt hashes and zero guards previously checked by the driver. R04 loss0.042348683991637395 -> hydraulic0.042343035079653014 (-0.01333904965%). Weighted deltas: comfort-1.1833938314e-9, cost-4.5276089939e-6, carbon-1.1201257823e-6. Both case gates PASS. Candidate CPU430.078125s, wall442.504058s.
- Portable HYDRAULIC_TRIM_REVIEW.json now includes completed full-arm receipts and verified first-pair deltas. Only1/5 pairs complete; full mean and Kaggle gain remain unverified. Live driver50387 started Denver R04; frozen source stays unchanged. Continue polling exact handle and audit remaining cases. No R20/hydraulic combination implemented yet.

### Offline combined-candidate preparation — 11/12/2026

- Previous goal turn made progress: checkpoint pushed and full Fairbanks pair verified. This turn confirmed live session50387 and Denver R04 child process4896; no duplicate simulation started.
- Prepared an isolated R20+hydraulic composition. First constructor probe FAILED (unaccepted hydraulic keyword); explicit combined constructor corrected it before measurement. Offline checks then PASS:1728 same-observation action pairs,5184 flag-off pairs,1/3/12zones, zero guards, reset/observer identity. Both mechanisms activate. Wall10.18157s; simulation and Kaggle NOT RUN for combined candidate.
- Prospective four-arm trial protocol and constructor are recorded in the existing HANDOFF, including attribution/source hash and a clearly disclosed return to the earlier max(5%,1e-5) comfort allowance for this NEW trial. Existing historical/ongoing strict gates remain unchanged. Mean comfort must not worsen; mean loss/cost/carbon must decrease; combined must also preserve R20 performance. No parameter sweep or claimed control gain.
- Prototype/check remains ignored locally to avoid publishing another framework or altering sources pinned by the live full sweep. After sweep terminal, integrate R20 and constructor, add portable checks and runner pinning, then pilot under the declared protocol. Goal active; current branch kept as resumable checkpoint.

### Public-source score verification and live runtime check — 11/12/2026

- Previous turn made progress through tested R20/hydraulic composition and a pushed prospective protocol. This turn polls the exact50387 handle live; Denver R04 child4896 is actively consuming CPU and producing daily rows. Last observed1440/8640steps; this is slower than published R20 runtime on a different environment. Keep the declared1200s arm timeout and preserve any partial receipt. Do not call stale batch.json a dead process or restart over the same ID.
- Investigated potential stronger public bases from https://alexchilton.github.io/ml-competitions/board.html. Its listed scores conflict with live Kaggle pages: plarmuseau/sb-v3bugsaw V1/scriptVersionId367263334 displays Public/Best0.01107, NOT the aggregator0.00884; penguin069/smart-buildings-cold-initial-prepared-nov15 V1/scriptVersionId369817674 displays Public/Best0.01048, NOT aggregator0.00605. Both primary pages show Apache2.0. No source copied/executed and neither selected as a better baseline. No conclusion about the reason for score changes.
- Live team Submissions rechecked: R18 M34 and R20 M36 remain Notebook Running, best completed displayed score0.00952. No new submission or final selection. External notebook scores are not group reproduction results. Goal remains active.


### EarnedHydraulic implementation on isolated branch — 11/12/2026

- Active work branch feature/earned-hydraulic based on11908c3. Original hydraulic sweep remains in its separate checkout; its frozen source bytes untouched. New source earned_margin.py is an exact copy from9447cf5 (SHA256b353cb1661b8756809466f9c960d12f998d45c4e1ad68b0c61b6db01e745ae1e), with its upstream CtrlX attribution added to NOTICE. earned_hydraulic.py composes inherited R20 and hydraulic trim with independent flags; evaluate_thermoshift now registers earned_margin/earned_hydraulic and pins them through the existing research glob.
- New tests/test_earned_hydraulic.py verifies all flag-off parents, reset, same-input air/discrete/observer/margin identity and activation across1/3/12zones. Initial fixture ran only192 warm steps and failed3 activation assertions (44passed); extending the fixed diagnostic sequence through night/day and heating activates both mechanisms. Final47passed3.79s. No parameter changes made to satisfy tests.
- One new milestone notebook Team3_EarnedHydraulic_20261211.ipynb with manifest. All cells compile;864 same-input source/package action pairs exact, zero guards. ControlSHA3a284f741ad55f2f59930402ffd7ee07d396b7cb3c377ec2e8f4ad86d36b2408, notebookSHA05017d673266326f0be57258019d7515dd46c434febe6bf6c432fe74426aa926. PREPARED_NOT_KAGGLE_VERIFIED, combined simulation NOT RUN, no score claim.
- Keep the prospective four-arm protocol in HANDOFF: first Fairbanks2016 then Atlanta2016, then full only if gates pass. Wait for current hydraulic batch to finish before starting another simulation worker. Both current5case mean and actual Kaggle gain remain unverified. Goal active, holdout closed, main unchanged. This milestone is implementation and packaging progress, not controller gain.


### CLI preflight fix after implementation checkpoint

- Source/package checkpoint32d7bf2 pushed to origin/feature/earned-hydraulic, author+committer Benn326. Existing hydraulic sweep remains live in its original checkout.
- Checking --help exposed eager official-evaluator import taking over a minute; that read-only CLI probe was INTERRUPTED (session86091). Move this import inside main after argument validation, so help/invalid args exit without loading simulator dependencies. Dynamics/reward/controller code unchanged. Added subprocess contract tests with15s ceiling for help and invalid policy.
- Final focused suite49passed4.60s (including two CLI cases). The earlier47pass result remains historical. Notebook numerical cells and control hash unchanged. Combined simulation NOT RUN; current hydraulic full sweep stillRUNNING. No new leaderboard result.


### Prepared prospective pilot; verified third full arm — 12/12/2026

- Exact live50387 handle polled repeatedly. R04 Denver completed8640steps at loss0.003657007544324255, matching the older reference. All3 completed full arms re-audited:8640CSV rows, finite reward/components, metric reconciliation, zero guards and live numerical/input hashes. Portable hydraulic review now contains three arms, but only1/5 completed pairs; Denver hydraulic has started. No full mean or new score.
- Local ignored artifacts/earned-hydraulic-pilot-01/driver.py prepared and compiled, not started. Eight sequential arms (R04/hydraulic/R20/combined on Fairbanks then Atlanta,2016steps),1200s/arm,9600s nominal pilot ceiling, exact source/input/packages/timestamp/occupancy matching, CSV recomputation, incremental and interaction metrics. Driver SHA256e05c53930367256c57d590404554b27ee3ec1f1dbe383c1a20e2282dfffac1be. This is operational preparation, not closed-loop evidence. The same protocol and individual CLI commands are portable through existing evaluate_thermoshift; no extra public runner framework added.
- Next: wait for50387 terminal status before starting the prepared pilot in the earned-hydraulic checkout. Do not modify its controller/runner after launch. Keep source and notebook hashes bound to the actual code. Goal active; no blocker or completion claim. Prior turn classified progress (implementation,49passedchecks and pushed notebook), this turn includes verified waits and new baseline evidence.
