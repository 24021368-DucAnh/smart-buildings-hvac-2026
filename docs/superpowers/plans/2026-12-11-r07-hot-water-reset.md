# R07 Hot-Water Reset Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans inline; user runs runtime tests/experiments under AGENTS.md. Request one independent static code review before delivery.

**Goal:** Prepare one isolated R07 candidate, CPU comparison and standalone competition notebook without altering R04 or running experiments automatically.

**Architecture:** R04 computes all current actions and histories. A subclass captures complete requested coil/supply arrays, computes a conservative required water target at nominal pressure9, and only lowers the water-setpoint channel. Existing B02 comparison and offline auditor are reused with scoped R07 configuration; new activation and contract checks supplement unchanged gain/comfort/provenance gates.

**Tech Stack:** Python 3.12, existing NumPy/evaluator, stdlib AST/Git/ZIP, inherited Kaggle uv setup.

**Spec:** `docs/superpowers/specs/2026-12-11-r07-hot-water-reset-design.md`.

## Constraints / review focus

- Frozen R04/R06 files/payloads unchanged; no new training, simulator, inference or test execution by agent.
- Exact disabled identity, current-action changes limited to one valid water slot; no hypothetical delivered heat written to observer history.
- Complete multi-AHU requested-demand capture; no reset on missing/nonfinite/duplicate group data.
- Respect actual normalization, float32 rounding and nominal-pressure feasibility after encoding.
- No-heating/idle/missing-slot/infeasible cases retain R04; invalid diagnostics must fail closed in runner/auditor.
- Package/source/notebook pins, exact gate membership and clean snapshots; competition notebook labelled unverified and manual submission only.

## Task 1 — candidate and tests

Files: new `water_reset.py` under research, `tests/test_r07_water_reset.py`.
- [ ] Write formula, flag/reset, normalization, channel identity, multi-AHU, infeasibility and fallback tests before implementation.
- [ ] Implement pure decision + R04 subclass and numeric diagnostics.
- [ ] User runs RED/GREEN/full unit suite (deferred, NOT RUN by agent); inspect AST/frozen hashes statically.

## Task 2 — evaluator, runner, auditor and notebooks

Files: `team/evaluate_nmindui_r07.py`; `team_tools/{run_nmindui_r07,audit_r07_results,build_kaggle_r07_cpu,build_r07_milestone}.py`; `tests/test_r07_packaging.py`.
- [ ] Write runner restoration/diagnostic/gate/notebook tests first.
- [ ] Scope new R07 registration, exact water-reset activation and contract gate; preserve original thresholds and roster.
- [ ] Reuse audited R06 packaging/audit scaffolding with explicit scoped profiles and source pins. Prepare both CPU research and competition notebooks; no upload/inference.
- [ ] Package from a committed clean source, statically inspect embedded controller/code cells and source archive.

## Task 3 — scientific limits, review and handoff

- [ ] Record SciSpace evidence/limits and excluded low-quality search result. No full-PDF/novelty/savings claim.
- [ ] Independent static reviewer; address material findings. Runtime verification stays user-owned.
- [ ] Update Notion including source, development log, knowledge and exact run guide; commit/push, remote hash verification.

## Ledger

User already delegated execution and requested next work after selecting the R07 design; continue inline with that scope. Manual-run agreement overrides skill commands that would execute tests. Tests are authored first, but RED/GREEN is NOT RUN and cannot be claimed. R04 remains release fallback until full evidence; no G1 approval signed by agent.

Implementation/test definitions for tasks1/2 written inline. Static reviewer found no Critical issue but material fixes were made before packaging: effective native float32 decoding/ceiling and activation, explicit complete normalizer and disjoint water role, complete zone coverage, lowered+infeasible count consistency, smoke status based on water activation in both directions, nested auditor profile restoration tests, and source-bound R07 review prerequisites preserved in raw report/summary/audit. These fixes have regression definitions, NOT RUN; do not claim verified RED/GREEN.

Deferred minor: inherited audit CLI labels/temp prefix can still mention R06; identities, filenames, policies, workspace, schema and gate checks are scoped to R07. Requested coil is the already capped dispatch output, which all feasibility statements now acknowledge. No additional performance/score claims. Static package/source/hash inspection and user handoff still required.
