# R11 Post-trim Redispatch Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans for native execution.

**Goal:** Test actual energy/reward benefit of recomputing flows after R04 pressure trim.

**Architecture:** Optional R04 subclass; one original-dispatcher call at fixed post-trim pressure/SAT/recirculation, same-state component guards, bounded paired pilot and immutable notebook snapshot.

**Tech Stack:** Python/NumPy, official AirHandler/pump, pytest, original evaluator.

**Spec:** `docs/superpowers/specs/2026-12-11-r11-posttrim-redispatch-design.md`.

## Constraints/review focus

R04/R08 frozen; flag/reset/grid restoration; every-zone flow/coil/miss guard and shared-pump composition; modeled vs observed energy; pilot vs full/leaderboard scope. One row only; no new target/margin/lead settings.

## Tasks

- [x] A: RED tests for39zone heating witness, native energy/pump comparison, fallback/flag/reset/grid restoration; implement helper and policy; GREEN.
- [x] B: commit source-bound evaluator/pilot/full-run validator; run Fairbanks2016once, independently reconcile summaries/CSV/receipts and inspect progression gates.
- [x] C: fresh technical review and embedded-policy replay; prepare M21/full CPU only with accurate status, additional/full comparison only if evidence and time justify. Update Notion/log/git and concise delivery.

## Observed decision

Fairbanks2016 source220068e4b06fc50cf332f38f4e415392b7dbc3ab: loss reduction0.05181660%, below preset0.1% progression gate. Keep STOP status; no full or promotion. Raw/source-bound postrun reconciliation complete. C packaging is experimental only; no score. R08 full audited KEEP_R04.

Delivery: M21 experimental + CPU package built at f6068e7;68focused tests/30subtests pass in workspace and clean clone. No R11 full. Teammate R15/M29 preferred exploratory trial after59clean-checkout tests and source/notebook binding; per-case gates stillfail, rawfull not independently audited. R04 baseline; goal unachieved.
