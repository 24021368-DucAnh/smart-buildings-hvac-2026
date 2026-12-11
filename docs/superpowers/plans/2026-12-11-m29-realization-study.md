# M29 pulse realization study plan

> **For agentic workers:** use superpowers:executing-plans for this bounded study; independent source review is required before any controller change.

**Goal:** Identify whether M29's pulse opportunity is limited by thermal forecasting, changed targets, or plant-cost approximation without requiring old raw R15 arms.
**Architecture:** An observation-only R15 subclass records frozen pulse predictions and matches them to next plans and delayed readings. A separate unmodified R15 instance returns a bit-exact action reference on the same observations. No controller change or gain claim.
**Tech Stack:** existing Python3.12/NumPy/evaluator, pytest; no new dependencies.
**Spec:** this short protocol is the binding research spec; user explicitly requested autonomous continuation and no more supplied resources.

## Constraints and predeclared decisions

- Preserve all parent numerical source, official simulator/reward and frozen holdout.
- Uploaded notebook controlhash169e6193eca1c9ae6e3a8c0a09c80f12963dd999e6626a8d0ce1033facf1ecf6 must match parent executable cells. Saved output covers Atlanta_2 only, not a five-case reproduction or leaderboard verification.
- One Denver2016 diagnostic,600s total,1worker/thread,no retries. This case is selected from existing reported activation, not a new outcome. If zero pulses, report insufficient opportunity and stop; do not expand time/cases after inspection.
- Freeze Git source and original/staged input pins before runtime; validate after. Fresh output, failed receipts retained. Action mismatch, diagnostic error, nonfinite or parent guard invalidates the study.
- Lack of commitment is NOT automatically a defect. An observed-safe coast override is source-redundant: inherited dispatch already returns OFF at zero OFF miss.
- ON after pulse must be separated into changed target/load/gain/state versus physically inaccurate forecast. No ON-affected temperature is an OFF counterfactual label.
- Only a repeatable, delay-aligned failure with enough support can justify a single planning-only candidate. No new threshold sweep; fixed-reserve comparator required if testing learned uncertainty.

## Task1: diagnostic and identity tests

Files: tests/test_pulse_realization.py; team_tools/pulse_realization.py.
- [ ] RED: tests for bit-exact action/model replay and reset, selected-pulse event forecast, next-plan indexing and delayed measured-temperature indexing, no OFF counterfactual under ON, timeout/failure persistence.
- [ ] GREEN: implement subclass and fixed-case bounded launcher with source/input receipts.
- [ ] Run focused tests alongside inherited R14/R15 tests; no unrelated suite.
- [ ] Commit source and obtain independent read-only source review before diagnostic.

## Task2: one diagnostic and decision

- [ ] Run Denver2016 once under600s; verify actual action identity, steps, guards, source/input integrity and delayed attribution.
- [ ] Separate model evidence from any cost-proxy claim. Stop if no supported mechanism; if supported, write one concrete controller design with ablations before code.
- [ ] Update existing status/log and preserve receipts privately, publish only portable aggregate evidence. No new competition notebook for diagnostic-only work; no main merge/submit.
