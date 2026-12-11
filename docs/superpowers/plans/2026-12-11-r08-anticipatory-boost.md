# R08 Anticipatory Boost Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans inline, one independent whole-change static review. User runs new runtime tests/experiments; do not claim RED/GREEN.

**Goal:** Implement and package one R04/R08 paired candidate toward0.00938, with current-state identity except upward water target.

**Architecture:** Separate R04 subclass captures requested coil/supply and anticipates target-water decay. New R08 evaluator/runner/auditor/builders adapt R07 scaffolding in new files only. Immutable R04/R07 remain fallback/reproduction sources.

**Tech:** Existing Python/NumPy/protobuf, stdlib packaging, no new dependency.

**Spec:** `docs/superpowers/specs/2026-12-11-r08-anticipatory-boost-design.md`.

## Global constraints

- Flag-off exactR04; enabled only nativewater may increase at identical state, never lower it; current deliveredheat history unchanged.
- Only public metadata/current/past observation; no simulator instance/GIN inference access, future sensors or scenario IDs.
- Original full roster/gates/time budgets/source-bound review retained; no guaranteed gain.
- User runs new unit/smoke/full; agent may static parse/package/read existing exports. No upload/submit/holdout.

## Review focus

- Idle350/no heat, missing/partial normalization, group/zone loss/aliases retainR04 and report counters.
- Nativefloat32 ceiling/upper350 bound and unchanged native value must not fabricate activation.
- R08 source/gates/test-review references must survive raw auditor and CPU final summary.
- Competition notebook must embed only original/wrapper/R04/R08 and restore helper profiles after exceptions.
- Export source ZIP and notebooks must match committed source and carry attribution/status, not reuse R07 control name/hash.

### Task 1: A policy

Files: tests/test_r08_anticipatory_boost.py, team/research/nmindui_20261209/anticipatory_boost.py.
Produces required_boost_target and Team3AnticipatoryBoostPolicy with r08 flag/decision/heating/raised/infeasible/idle/missing/capture/metadata/bound counters and target_increase_sum/max, max_target_reduction, max_predicted_pressure_excess floats.

- [x] Write formula witness, direction, inactive/infeasible/badinput, flag-off, current action/history, globalcapture, metadata/alias and nativefloat tests first.
- [ ] User RED/GREEN remains NOT RUN; implement matching contract, static AST/source review.

### Task 2: B harness

Files: tests/test_r08_packaging.py, team/evaluate_nmindui_r08.py, team_tools/run_nmindui_r08.py, team_tools/audit_r08_results.py.
Consumes Task1 exact name/counters; produces R04/R08 policy pair, valid_boost(d,steps), GATE_KEYS with anticipatory_boost_contract and r08_contract_review_precondition source/test refs.

- [x] Write contract/profile/activation/source-review tests before new modules.
- [x] Adapt R07 scaffolding in new files; no original evaluator/runner/auditor edits.

### Task 3: C packages and delivery

Files: team_tools/build_kaggle_r08_cpu.py, team_tools/build_r08_milestone.py, team/R08_KAGGLE_GUIDE.md, portable method/evidence/log/Notion updates.
Consumes Task1/2 modules; source r08-source.zip.bin, notebook kaggle-r08-cpu.ipynb, standalone Team3_R08_M18_20261211.ipynb. New package helpers source-bound to R08 and exact original budgets.

- [x] Define packaging/profile/notebook contract tests; implement builders, inspect generated AST/static dependencies.
- [x] Independent whole-change static review, fix material issues with test definitions; new runtime NOT RUN.
- [ ] Commit source, package fresh outputs, verify hashes/fresh extraction and prior freeze, copy manual delivery, update Notion/log and push feature branch. No merge main.

## Rulings

User explicitly opted into autonomous work and out of repeated questions earlier; proceed on scoped candidate, no new approval ritual. Manual-run agreement overrides skill commands that execute new tests/simulator; runtime test steps remain incomplete/NOT RUN until user supplies output. This is not completion of goal or proof candidate improves score.

Implementation/package static checks finished with sourcecd6a581; new runtime steps remain NOT RUN, not claimed complete. Notion/log/manual delivery prepared; push closes this delivery milestone, not the score goal.
