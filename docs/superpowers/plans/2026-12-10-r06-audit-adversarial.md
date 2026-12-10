# R06 auditor adversarial fixture plan

Goal: kiểm hợp đồng raw export→audit R06 trước khi Kaggle có kết quả, không sửa controller/tool production đang frozen.
Spec: audit_r06_results.py existing contract; protocol R04/R06 source c5cdc33.
Architecture: copy/adapt existing synthetic R05 fixture producer into tests/test_audit_r06_results.py; do not alter old fixture/production. It writes fake raw receipts/meters/ZIP in temp only. Values are invented, never benchmark evidence. User runs tests, RED/GREEN NOT RUN by instruction.

- [x] Record29passed/32subtests/14warnings reporter USER_REPORTED, preserve absence of runSHA/JUnit.
- [x] Adapt fixture helper strings/policy schema/workspace/snapshot and R06 guard counters; source hashes bind real runner dependencies but thermal results remain synthetic.
- [x] Tests prepared: validfull→reporter,validno-op,missing arm,source manifestbytes mismatch,wrong gate membership/type,notebook literal mismatch,armmetadata mismatch,tampered diagnostics with fresh hashes,and guard rejectionprecedence. Assert no mean on incomplete audit,profile restored,inputbytes unchanged.
- [x] Static AST and independent review, no tests run. Add B_FAULT_MATRIX_R06.md explaining covered/not-covered layers and user commands.
- [ ] Notion same root,ch15 update; log,push,current-controller milestoneM16 only metadata. Frozen payloadhash must remain unchanged.

Ruling: adapt fixture helper instead of editing frozen production modules; code duplication is limited to synthetic test producer and preserves prior tests.

Static acceptance complete: AST,newfixture reviewed,no Critical/Important,365frozenfiles+ZIP/controlhash unchanged. Runtime tests are user-run and NOT RUN; no RED/GREEN claim.
