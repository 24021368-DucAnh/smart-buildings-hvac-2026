# Plant Microbenchmark Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Test a useful plant-level mechanism independently of the pending R08 building comparison.

**Architecture:** Read-only official components plus synthetic heat profiles. One diagnostic module, one focused test file, portable results and a report.

**Tech Stack:** Python, NumPy, official Boiler/HotWaterSystem/WaterPump, pytest.

**Spec:** `docs/superpowers/specs/2026-12-11-plant-microbench-design.md`

## Global Constraints

- Controller/CPU/M18 frozen; no new building benchmark or holdout.
- dt300 s, max120 s local process budget; output directories must be new.
- Same requested/delivered heat and terminal temperature required for comparisons.
- Fixed ratio1.9 for the synthetic experiment; no leaderboard prediction.

## Review Focus

Pressure bar-to-head conversion, clipped valve/pressure infeasibility, storage boundary bias, loss computed before step, synthetic-vs-real attribution. Tests below explicitly cover these conditions.

### Task 1: Plant experiment and evidence

**Files:** `team_tools/plant_microbench.py`, `tests/test_plant_microbench.py`.

**Interfaces:** `loop_state(q,s,water)` returns pressure/flow/pump/delivery/feasibility; `frontier(q,s,ambient,ratio)` returns candidate equilibrium operating points; `rollout(profile,strategy)` returns raw and storage-corrected joules, heat deficit, energy residual and final tank temperature.

- [x] Write tests: pressure9 boundary/formula, official pump equivalent, finite/nonnegative matching inputs, no-heat case, infeasible heat, integrated tank balance and equal terminal state.
- [x] Observe missing feature RED, implement smallest standalone diagnostic, run focused tests GREEN.
- [x] Run fixed four synthetic profiles × four strategies and static frontiers with a bounded subprocess; preserve receipts and failures.
- [x] Fresh-context technical review; fix substantive issues and verify frozen numerical sources/packages.
- [x] Publish source-bound results/report, update current status, Notion and development log; commit and push existing research branch. State no demonstrated building or Kaggle gain.

Execution: native in existing linked research worktree. Final tests49passed/9.25s; source02 experiment16runs/0.579s. Fresh read-only review Important baseline-reset fixed via RED→GREEN; minor exact-threshold scheduling coverage deferred in report/checks. No numerical controller/package changed.
