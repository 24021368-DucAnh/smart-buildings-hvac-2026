# R09 Zonal Prestart Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans for native task-by-task execution.

**Goal:** Test a substantive heating-demand change without modifying the pending R08 comparison.

**Architecture:** Optional R04 subclass changes only prestart lower targets; existing dispatch/plant stay inherited. Source-bound bounded pilot first, then experimental notebook packaging if justified.

**Tech Stack:** Python/NumPy/pytest, official evaluator, inherited notebook builders.

**Spec:** `docs/superpowers/specs/2026-12-11-r09-zonal-prestart-design.md`.

## Global constraints

- R04/R08, CPU ZIP and M18 unchanged; no holdout or duplicate full.
- New inputs only public metadata/current/past observations; no fitted city switches.
- Pilot2016steps per arm,600s/arm,1200s total,1worker/thread, no retries; PILOT_ONLY.
- Full acceptance remains original five pairs8640 plus source/activation/comfort gates.

## Review focus

Flag-off identity; now/late/precooling target identity; own-lead vs global lead; reset/counters; source-bound pilot results vs full score claims.

## Tasks

- [x] A: tests first, observe RED, implement `zonal_prestart_low` and optional policy; GREEN contracts.
- [x] B: evaluator + bounded pilot with immutable input/source hashes and actual row/guard checks; commit sources before run; run Fairbanks paired2016 once.
- [x] C: inspect pilot, request independent technical review, package changed experimental notebook/CPU only with explicit status; validate embedded policy, keep original gates, Notion/log/git and one concise handoff.

Execution: R09 rejected after audited2016pair; one explicit mass-aware follow-up R10 also rejected. No full run opened. User milestone-file preference honored with REJECTED archival notebook copies; no release/promote or automatic submission. Original R04/R08 numerical sources unchanged.
