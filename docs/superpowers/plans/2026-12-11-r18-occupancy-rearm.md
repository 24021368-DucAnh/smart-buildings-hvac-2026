# R18 Occupancy Rearm Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development for independent A/C tasks and superpowers:executing-plans for B.

**Goal:** Test whether conservative ledger reset and rearming after a return
recovers useful afternoon vacancy control, toward the user score goal.

**Architecture:** Optional R04 subclass, no change to parent inference or
physics. Source-bound short pairs screen before a time-bounded full suite.
Competition M29 remains immutable and scoring independently.

**Tech Stack:** Python/NumPy, official evaluator, existing bounded driver and
Kaggle packaging/audit utilities, pytest.

**Spec:** `docs/superpowers/specs/2026-12-11-r18-occupancy-rearm-design.md`.

## Global constraints and review focus

No city switch, hidden/future state, new threshold fitting, holdout or altered
reward. Exact delayed transition and ledger reset; no stale-credit release;
one learner update; flag-off/reset; source/input/receipt/CSV reconciliation;
meaningful target activation; pilot vs full vs leaderboard scope; deadline.

- [x] A: new policy and `tests/test_r18_occupancy_rearm.py`, RED before code.
- [x] B: evaluator, bounded full/pilot runners and strict diagnostics;
  `audit_r18_pilot.py`, source/input/CSV binding tests. Freeze before pilots.
- [x] C: M34 builder, CPU builder, full auditor, packaging/audit tests and guide,
  reusing reviewed R11 infrastructure with exact R18 profile/gates.
- [ ] Independent fresh source review and focused tests, then Fairbanks pilot;
  Atlanta only if Fairbanks passes. No edits to frozen sources during a run.
- [ ] If both promising/time fits, full fixed suite under7200s; otherwise stop
  honestly. Export results, update same Notion dossier/log and push featurebranch.

## Handoff decision

User requested immediate packaging/push before any R18 benchmark. A/B/C source
implemented; independent static review cleared final fixes; focused92tests plus
44subtests pass. Pilot/Atlanta/full/gateway remain NOT RUN. No source freeze is
evidence of simulation gain. Use team/HANDOFF_R18_20261211.md to resume.

Developer appropriate-testing instruction scopes verification to changed R18
paths and inherited R04/integration contracts, rather than full unrelated suite.
M34 stderr adapter telemetry is action-preserving in a stub-server test; actual
gateway remains unverified. Official simulator/reward/evaluator unchanged.
