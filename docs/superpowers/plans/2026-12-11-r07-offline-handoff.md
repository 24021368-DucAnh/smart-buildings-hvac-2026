# R07 offline handoff implementation plan

> **For agentic workers:** Use superpowers:executing-plans inline and one independent static review. User runs runtime tests/experiments.

**Goal:** Make full R07 results immediately inspectable and define an evidence-based same-day path toward0.00938 without changing live experiment source.

**Architecture:** Reuse existing reporter's pure validation/provenance/plot helpers in restored sequential profiles, with R07-specific water contract/gates and markdown. Bind raw reward CSVs to audited SHA256 values for a strict temporal partition tool. Document A invariants and C deadline/release decisions.

**Tech:** Python stdlib/Decimal/CSV/ZIP, existing report matplotlib helpers; no new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-11-r07-offline-handoff-design.md`.

## Constraints and review focus

- No edits to controller/evaluator/runner/auditor or frozen packages; verify archived bytes after work.
- VERIFIED full10arm/8640/fivecase roster only; water activation is not trim activation.
- Recompute totals/gates, use whitelisted portable fields, restore inherited globals on exception.
- Temporal partition requires pinned original summary/CSV bytes, exact timestamps/occupancy and weights; zero-count groups mean null.
- Public-score gap is displayed-score arithmetic, never DEV→LB inference; no success/novelty/ETA guarantee.

## Task1 — reporter
- [x] Write tests/test_report_r07_results.py: full fixture, KEEP_R04/no activation, missing water source, invalid gates/mean/diag, privacy, restoration and export freshness.
- [x] Implement team_tools/report_r07_results.py and static AST checks. User RED/GREEN remains NOT RUN.

## Task2 — windows
- [x] Write tests/test_analyse_r07_windows.py: partition additivity, empty group, CSV tamper, nonfinite/misaligned/gapped/duplicate timestamps, occupancy mismatch.
- [x] Implement team_tools/analyse_r07_windows.py, strict raw ZIP/CSV/summary binding and portable CSV/MD/JSON export. Do not run against invented full results as competition evidence.

## Task3 — A/C documents and target roadmap
- [x] A invariant/failure review; C exact audit→report→windows→manual release checklist; goal gap/deadline/conditionalR08 plan.
- [x] Independent static review, address material findings, freeze hash check, Notion/log/knowledge updates, commit/push and manual unit commands.

## Ledger

User explicitly requested autonomous independent work and prior scope already authorized offline tools/docs. No new controller or external submission. Runtime test steps defer to manual-run agreement, not claimed passed. User specified notebook cutoff23:59; recommended freeze23:00 and no new full run after17:30 to preserve buffer. Goal0.00938 remains active/unachieved until actual scored evidence.

Implementation/static review/source freeze completed; new runtime suites NOT RUN under manual-run agreement. Notion and log updated; push is the final delivery step. Runtime pass and performance remain unverified.
