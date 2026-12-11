# R06 bàn giao cho A/B/C — 10/12/2026

**Kết quả mới nhất 11/12:** [R06 audit VERIFIED/KEEP_R04](research/nmindui_20261209/R06_RESULTS.md). Metrics cả 5 ca bằng R04; số lần chấp nhận đổi phương án bằng 0. Không promote. Lượt full Kaggle đã hoàn tất; các ghi chú chờ kết quả bên dưới là lịch sử. Pump witness verifier vẫn NOT RUN. Trong PowerShell mới, cần `Set-Location` vào checkout và gán `$py` trước khi gọi module.

**Cập nhật mới nhất:** user báo auditor19passed/18subtests trong22.61s;reporter29passed/32subtests trước đó. Cả hai là USER_REPORTED vàkhông là benchmarkgain. Chờ realKaggleexport. Acc thứ hai dùng [brief review độc lập](R06_SECOND_ACCOUNT_BRIEF.md),không sửa controller/workingtree acc chính. Không cần submit M16 hoặc notebook mới cho việc ghi nhận test.

**M16 mới nhất:** user đã chạy reporter suite29passed,32subtests passed,14warnings trong1.23s. [Receipt](research/nmindui_20261209/R06_REPORTER_USER_UNIT_EVIDENCE.json) ghi rõ thiếu runSHA/JUnit. Thêm [ma trận lỗi auditor](report/B_R06_AUDIT_FAULT_MATRIX.md) và tests/test_audit_r06_results.py; test mới NOT RUN. Chạy cùng tests/test_audit_r05_results.py nếu kiểm bước này. Controller/payload không đổi, chưa có gain R06.

**M15 trong lúc chờ:** user báo full R04/R06 đang chạy; [walkthrough A](report/A_R06_GUARD_WALKTHROUGH.md) và [checklist B/C](report/C_R06_RESULTS_PLAYBOOK.md) đã thêm. Công cụ report_r06_results chỉ đọc audit VERIFIED; unit mới tests/test_report_r06_results.py + tests/test_report_r05_results.py chờ user chạy. Không cần chạy lại benchmark hoặc sửa notebook đang chạy. M15 có cùng control hash M14.

**Cập nhật unit:** user báo32passed,1skipped trong2.25s sau lệnh dưới; full command/runSHA/skip reason chưa gửi. Source hiện tại khớp payload đã khóa. [Evidence](research/nmindui_20261209/R06_USER_UNIT_EVIDENCE.json). Bước kế tiếp là full Kaggle; benchmark và gain R06 chưa có. Các nhãn NOT RUN bên dưới ghi trạng thái tại thời điểm bàn giao ban đầu.

Source candidate c5cdc333293d818c97002638b5f985ee52b4ca1f; nhánh codex/r06-component-guard. R04/R05 numerical source không đổi. [Nghiên cứu và lý do](research/nmindui_20261209/R06_RESEARCH.md), [protocol](R06_KAGGLE_GUIDE.md), [static package receipt](research/nmindui_20261209/R06_PACKAGE_STATUS.json). R06 tests và full benchmark NOT RUN; không merge main hoặc promote.

## Team lấy source

```powershell
git fetch origin
git switch --track origin/codex/r06-component-guard
```

Lệnh switch dùng khi chưa có branch local; nếu đã có, dùng switch tên branch rồi pull --ff-only. Giữ code local chưa commit trước khi switch. Không reset/discard thay đổi của người khác.

## User chạy unit trước

Dùng Python của virtualenv dự án đã có numpy/pytest; đứng ở checkout nhánh R06:

```powershell
& $py -B -m pytest -q -p no:cacheprovider tests/test_r06_component_guard.py tests/test_r06_packaging.py tests/test_r05_post_trim_ranking.py tests/test_r04_milestone_notebook.py
```

Gửi toàn bộ output kèm git rev-parse HEAD. Nếu fail, chưa full Kaggle. Static review/AST/hash và tạo notebook đã thực hiện; không là test pass.

## Kaggle và tải kết quả

Gói local artifacts/kaggle-r06-cpu-20261210-01/kaggle-r06-cpu-delivery.zip gồm notebook,source ZIP,manifest,guide. Payload khóa c5cdc33; các commit docs/public notebook sau không sửa numerical source. Mở guide đi cùng ZIP, CPU None/Internet ON, input Dataset Private r06-source.zip.bin. MODE full:10arms,8640steps/arm,1worker/thread,0retry,14400s. Tải r06-summary.json và r06-results.zip, giữ nguyên package gốc.

Sau tải, đặt $downloads và $package tới thư mục thực tế, dùng output mới:

```powershell
& $py -B -m team_tools.audit_r06_results --summary "$downloads/r06-summary.json" --results-zip "$downloads/r06-results.zip" --source-zip "$package/r06-source.zip.bin" --package-manifest "$package/manifest.json" --output artifacts/r06-kaggle-audit-01
```

Audit tool mới cũng chưa được unit chạy; gửi audit.json và lỗi nếu có. Báo từng ca và các component; không lấy driver recommendation thay audit. Cả7gate phải đạt mới ELIGIBLE_FOR_REVIEW, chưa tự ký release. Nếu full không kích hoạt hoặc kém, KEEP_R04; thiếu evidence INCONCLUSIVE.

## Notebook competition M14

[Team3_R06_M14_20261210.ipynb](submission/Team3_R06_M14_20261210.ipynb) là candidate thử nghiệm, chưa unit/full/leaderboard. File khác CPU research notebook; dùng dữ liệu cuộc thi,CPU,Internet OFF,manual Save&Run rồi Submit theo quota. Control hash d45a99cddb838e2345e51348837bf450a5f3bd1af18e42efadab8cb9c36bba74. Không gán gain R04 cho R06. R04_M13 vẫn là lựa chọn R04 giữ nguyên.

## Công việc tiếp theo

- A: xem/test OFF,tie,per-zone dominance,thermal parity và flag-off. Chưa đổi model/grid/weights.
- B: chạy unit, kiểm full export/provenance,gates/counters, phân biệt proxy với meter. Không tune theo ID hoặc mở holdout.
- C: kiểm notebook server handshake thủ công và ghi score/version nếu nộp; kết quả leaderboard tách DEV-SMALL.
- Cập nhật cùng hồ sơ Notion B chương14/source/evidence/log sau kết quả. Code/tài liệu có Codex hỗ trợ; human-hours và tác giả trực tiếp của từng phần chưa được suy từ commit.
