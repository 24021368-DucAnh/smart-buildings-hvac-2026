# R06 offline A/B/C implementation plan

> For agentic workers: use superpowers:executing-plans. User explicitly delegated this independent work; new runtime tests are user-run.

**Goal:** chuẩn bị giải thích thuật toán và xuất report R06 sau audit mà không sửa controller đang chạy.
**Architecture:** adapter offline cho reporter R05 với scoped profile, guard validation và thêm diagnostics table. Tài liệu A/C riêng, nguồn/report/Notion liên kết theo mốc.
**Tech stack:** Python standard library; Matplotlib hiện có chỉ khi user render report. Không thêm dependency.
**Spec:** docs/superpowers/specs/2026-12-10-r06-offline-abc.md

## Global constraints
- Payload c5cdc33, R04/R05/R06 policy, evaluator, runner, auditor, builders và7gate không sửa.
- Không benchmark, install, inference, tests hoặc holdout mới. User chạy tests; mọi trạng thái NOT RUN ghi rõ.
- Không chứa raw/private paths trong portable output. Report không thay raw ZIP audit.

## Review focus
- Missing/malformed guard counters fail closed; boolean không phải integer.
- KEEP_R04 hợp lệ vẫn xuất được; missing activation không biến thành missing data.
- Global profile phục hồi kể cả exception; không thread-safe nên chỉ CLI tuần tự.
- Report không nhận notebook summary/partial audit hoặc schema R05 giả làm R06.
- Export không ghi đè output có sẵn; fail render không tạo report hoàn chỉnh.

## B — Reporter
- [x] Viết tests/test_report_r06_results.py trước source: valid/negative/no-op, exact gates, guards, portability, profile restoration và export.
- [ ] RED runtime: NOT RUN, user instruction.
- [x] Implement team_tools/report_r06_results.py. Input audit VERIFIED; output R06_RESULTS.md/json,guard_diagnostics.csv,loss_delta.png,component_delta.png,export_manifest.json.
- [ ] Static AST/hash + review; user chạy test mới cùng test_report_r05_results.py.

## A — Giải thích
- [x] Viết team/report/A_R06_GUARD_WALKTHROUGH.md: lưu lượng/áp suất, ví dụ2row, per-zone tradeoff, same-state vs trajectory và references tới fixtures.

## C — Nhận kết quả/report
- [x] Viết team/report/C_R06_RESULTS_PLAYBOOK.md: download,audit,report,quyết định7gate và template3kết quả. Không điền gain trước result.
- [x] M15 notebook chỉ đổi metadata/docs, control hash bằng M14; user submit thủ công nếu muốn.

## Bàn giao
- [x] Independent review sửa Critical/Important; static/frozen-source check.
- [ ] Cập nhật cùng Notion B, log/history/handoff và push nhánh hiện có. Không merge main.

## Decision ledger
Ruling: dùng adapter context reporter R05 — tái sử dụng validators thay clone500dòng — giới hạnCLI tuần tự, không dùng concurrently.
Ruling: chỉ chuẩn bị tests và static checks — user giữ quyền chạy tests/benchmark — runtime correctness còn chờ.

Validation: AST2files OK;365frozen input/source canonical match;M15 control hash=M14. Runtime unit RED/GREEN,new figures,fresh-clone runtime and full audit still NOT RUN. User reports Kaggle RUNNING; no result.
