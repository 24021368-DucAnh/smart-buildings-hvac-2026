# R08 Offline Results Implementation Plan

> Use superpowers:executing-plans inline; one fresh static review. User runs new tests. R08 controller/runner/auditor/source ZIP/M18 remain frozen.

**Goal:** Read the eventual full R08 evidence immediately, without pretending an unrun candidate has improved score.

**Design/spec:** Adapt the established R07 offline boundary to R08 in separate files. Reporter consumes only VERIFIED full R08 audit (five fixed pairs8640/ten arms), checks exact gates/valid_boost, source pins and whitelist metrics; no fabricated ranking fields. Windows bind actual ZIP/summary/reward CSV hashes, weights/timestamps/occupancy and reconcile totals. Increases/raised_steps replace R07 reductions/lowered_steps throughout. CLI helper profiles restore on exceptions; sequential use only. No arbitrary JSON authentication claim, simulator, full-result fixture publication or DEV→LB forecast.

**Files:** team_tools/report_r08_results.py, analyse_r08_windows.py; tests/test_report_r08_results.py, test_analyse_r08_windows.py; team/report/C_R08_RESULTS_PLAYBOOK.md and log/Notion navigation.

### Task 1: Reporter
- [x] Write synthetic full/inactive/wrong schema/gate/contract/provenance/privacy/restoration/export tests first.
- [ ] Implement exact R08 policy/gates/raised diagnostics; static AST review. New runtime NOT RUN.

### Task 2: Windows and handoff
- [x] Write adapted hash-bound CSV/ZIP/reconciliation/freshness tests first; implement R08-only schema/CLI/output names.
- [x] Static reviewer confirms direction/source/counters/fixture semantics and no frozen-source edits.
- [ ] Publish manual unit→audit→report→windows commands; update Notion/log, freeze hashes and push branch. No new notebook because M18 prediction bytes unchanged.

## Execution ruling

Original scope already authorizes independent offline A/B/C work while waiting. Exact workflow has been chosen in R07; no new design question needed. User manual-run rule overrides automatic RED/GREEN; mark runtime tests NOT RUN, not passed/completed. This delivery is useful preparation, not completion of the0.00938 goal.

Implementation and static delivery ready. All new runtime tests remain NOT RUN; no actual full R08 to process. Notion/log updated; push is final delivery step.
