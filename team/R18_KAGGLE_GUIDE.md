# R18 occupancy rearm: prepared research candidate

**PREPARED_NOT_KAGGLE_VERIFIED.** Packaging does not execute the pilots, full
comparison, competition gateway or leaderboard submission. Their initial
execution status is **NOT RUN**; actual pilot metadata may be attached to a
later package manifest. A supplied `STOP*` pilot decision labels M34
`RESEARCH_ONLY_PILOT_REJECTED` and keeps it a research artifact. No R18 gain or leaderboard score is claimed. R04 remains
the baseline. M29 is an independent, user-reported competition result and is
unchanged by this candidate.

R18 extends R04 with `Team3OccupancyRearmPolicy` /
`team3_occupancy_rearm_r18`. After the inherited delayed global return following
a departure, it clears stale departure credits and released flags, resets the
`day_off`/`leaving` latch, and lets later departures pass the unchanged classifier.
It releases no zone at the return. Samples, model, schedules, classifier
thresholds and plant control remain inherited. Inferred occupancy is not
ground-truth occupancy, and the mechanism gives no comfort guarantee.

## Prepare committed artifacts

Run from the repository root after source is committed, using a fresh output
directory each time. These commands prepare artifacts without running or
submitting them:

```powershell
python -B -m team_tools.build_r18_milestone --output artifacts/r18-m34-new --milestone R18_M34_20261211
python -B -m team_tools.build_kaggle_r18_cpu --output artifacts/r18-cpu-new
```

M34 `Team3_R18_M34_20261211.ipynb` is the self-contained competition notebook.
It embeds the three R04 source files plus `occupancy_rearm.py`, removes only the
exact parent import, and records source hashes, executable-cell control hash,
license and attribution. Attach official competition data; choose CPU and
Internet OFF. Save & Run All and inspect the official inference gateway logs.
Competition submission remains a separate, explicitly requested manual action.
M34 emits `R18_DIAG` JSON to **stderr** at action calls 1, 288, 2016 and 8640,
showing policy name, zone count, availability of count/comfort-mode fields and
rearm/released-target counters. It emits no sensor values or IDs. The adapter
returns the already computed action even if logging fails. Its offline test
uses a stub inference server: **wiring test, NOT a real gateway run**. Inspect
the actual gateway trace to distinguish a wired but inactive feature.

`kaggle-r18-cpu.ipynb` is the research comparison. Choose Accelerator None and
Internet ON for the pinned environment; attach a Private Dataset containing
`r18-source.zip.bin`. `MODE="preflight"` checks workflow at 288 steps per arm.
`MODE="full"` runs the fixed five DEV-SMALL pairs at 8640 steps per arm. The
builder default `MAX_WALL_SECONDS=14400` preserves the original budget; for the
R18 deadline-bounded full run set **`MAX_WALL_SECONDS=7200` or less** in settings,
leaving time for audit/delivery before 23:59 on 11/12/2026 (Asia/Bangkok).
The driver receives and exports that actual setting. One worker, one thread,
1800 seconds per full arm, no retry. Do not duplicate an already running job.

## Pilot progression and full interpretation

Freeze source before runtime. First run paired R04/R18 Fairbanks2016, with
600 seconds per arm and 1200 seconds per case, one CPU/thread, no retries.
Atlanta2016 follows only if Fairbanks passes: relative loss reduction at least
0.1%, total-loss delta at most `1e-7`, weighted comfort-loss delta at most
`1e-6`, target-release activation, zero guarded actions and verified provenance.
Atlanta requires per-case loss/comfort, provenance and zero-guard action checks;
it has no separate gain threshold or activation requirement. Full proceeds only if both
pilots pass and sufficient time remains. Keep failed run evidence; do not tune
to these results or open the frozen holdout.

Full gates remain the original relative mean loss reduction at least 0.1%,
per-case total-loss increase at most `1e-7`, per-case weighted comfort-loss
increase at most `1e-6`, activation and source/input provenance, plus
`occupancy_rearm_contract`. Activation requires
`r18_released_zone_steps > 0`; a rearm event alone is insufficient.
All six R18 counters are strict integers, and the full auditor reconciles
parent departure/release counters, summaries, CSV totals, 300-second cadence,
paired timestamps/occupancy and reward weights. `VERIFIED` means export
integrity. `ELIGIBLE_FOR_REVIEW` is not release approval or a Kaggle score.

Download `r18-summary.json` and `r18-results.zip`. Retain the original source
ZIP and trusted local package manifest. Audit into a fresh directory:

```powershell
python -B -m team_tools.audit_r18_results --results-zip downloads/r18-results.zip --summary downloads/r18-summary.json --source-zip artifacts/r18-cpu-new/r18-source.zip.bin --package-manifest artifacts/r18-cpu-new/manifest.json --output artifacts/r18-audit-new
```

The auditor binds the source ZIP/notebook/manifest bytes, exact source profile,
raw arm receipts, inputs, diagnostics, runtime, roster and recomputed gates.
The exact `r18_contract_review_precondition` requires separate source-bound test
execution evidence; its mere presence does not mean tests ran:

```powershell
python -B -m pytest -q tests/test_r18_occupancy_rearm.py tests/test_r18_runner.py tests/test_r18_packaging.py tests/test_audit_r18_results.py tests/test_nmindui_pressure_trim.py
```

The base inherits [nmindui revision 376604497](https://www.kaggle.com/code/nmindui/smartbuildingbynmindui?scriptVersionId=376604497)
and the [official starter kit](https://github.com/smart-buildings-2026/starter-kit)
at `1fb75606d12e016463fbc63de704967c5b2bf9d5`, Apache-2.0. LICENSE/NOTICE remain
preserved. Team3 inherited/adapted the reset wrapper and R04 flow-preserving
trim; R18 policy, tests and tooling are newly AI-assisted by Codex. Do not infer
other members' AI usage. Record measured CPU and wall time separately in run
receipts. Human hours are unknown.
