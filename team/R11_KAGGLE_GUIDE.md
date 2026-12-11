# R11 — experimental pilot below progression gate

**EXPERIMENTAL_PILOT_BELOW_PROGRESSION_GATE.** R04 remains the release baseline
and competition fallback. The Fairbanks 2016-step paired pilot at source
`220068e4b06fc50cf332f38f4e415392b7dbc3ab` reduced loss by approximately
**0.05181660%**, below the preset **0.1%** pilot progression threshold. This
positive pilot result does not establish a five-scenario gain or leaderboard score.
Full DEV-SMALL, competition gateway and leaderboard validation remain **NOT RUN**.
Do not promote R11 or start a full comparison automatically from this package.

R11 reuses R04 pressure trimming and makes at most one additional original
dispatcher call at the resulting pressure, supply target and recirculation.
Per-zone flow, requested coil heat, modeled miss and pressure guards apply at
the same state. These modeled checks do not guarantee future comfort, physical
energy savings or competition return. R04/R08 and the original thresholds stay
unchanged; the frozen holdout remains closed.

## Prepare artifacts after committing source

Run from the repository root with a prepared Python environment. Each output
must be a fresh directory. These commands package committed source only; they
do not upload, run a benchmark or submit a competition entry.

```powershell
python -B -m team_tools.build_r11_milestone --output artifacts/r11-m21-new --milestone R11_M21_20261211
python -B -m team_tools.build_kaggle_r11_cpu --output artifacts/r11-cpu-new
```

The M21 `Team3_R11_M21_20261211.ipynb` is a self-contained experimental competition
notebook. It embeds `Team3PostTrimRedispatchPolicy`, the pinned nmindui base and
Team3 wrappers, with ordered executable-cell hashes and source provenance.
Keep its experimental warning. For a manual experimental competition trial,
attach official competition data, select CPU and Internet OFF, save a version
with Save & Run All, and inspect the official gateway log. No automatic competition
submission is performed. The validated R04 notebook remains
the fallback; preparing M21 supplies no release approval or score.

## Optional research CPU comparison

`kaggle-r11-cpu.ipynb` is a separate research notebook. A future full run requires
an explicit decision to revisit the below-threshold pilot. Select Accelerator
None, Internet ON for pinned dependencies, and attach a private Dataset containing
the matching `r11-source.zip.bin`. Keep the original manifest beside the notebook.
`MODE="full"` declares five scenario pairs, 8,640 steps for each of ten arms,
one worker/thread, no retries, at most 1,800 seconds per arm and 14,400 seconds
overall. `MODE="preflight"` checks workflow at 288 steps; it cannot establish gain.
Do not duplicate an existing run or infer execution from this prepared notebook.

Download `r11-summary.json` and `r11-results.zip`, retaining the original source
ZIP and trusted local package `manifest.json`. Audit offline with a fresh output:

```powershell
python -B -m team_tools.audit_r11_results --results-zip downloads/r11-results.zip --summary downloads/r11-summary.json --source-zip artifacts/r11-cpu-new/r11-source.zip.bin --package-manifest artifacts/r11-cpu-new/manifest.json --output artifacts/r11-audit-new
```

The auditor binds source ZIP/notebook/manifest bytes, raw arm receipts,
diagnostics, inputs, runtime, exact roster and recomputed full gates. It requires
the exact R11 source-bound review precondition; its presence is not evidence
that the tests ran. Keep a separate receipt tied to the actual source SHA:

```powershell
python -B -m pytest -q tests/test_r11_posttrim_redispatch.py tests/test_r11_runner.py tests/test_r11_packaging.py tests/test_audit_r11_results.py tests/test_nmindui_pressure_trim.py
```

Full review still requires relative mean loss reduction at least 0.1%, each
case's absolute total-loss increase at most `1e-7`, absolute weighted comfort-loss
increase at most `1e-6`,
activation, source/input provenance and the post-trim redispatch contract.
Keep the runner's original numeric tolerances. `VERIFIED` describes export
integrity; `ELIGIBLE_FOR_REVIEW` is not human release approval or a Kaggle score.

The base inherits [nmindui revision 376604497](https://www.kaggle.com/code/nmindui/smartbuildingbynmindui?scriptVersionId=376604497)
and the [official starter kit](https://github.com/smart-buildings-2026/starter-kit)
at `1fb75606d12e016463fbc63de704967c5b2bf9d5`, Apache-2.0. Team3 adds the reset
wrapper, all-zone flow-preserving trim and isolated R11 redispatch. Codex assisted
implementation, tests, review, packaging and documentation. Measured wall/CPU
time belongs in execution receipts; human hours are unknown.


## Branch identity and current trial priority

This R11 is `team3_posttrim_redispatch_r11`/M21 on `codex/r06-component-guard`, not the teammate economic-water R11/M23. Use branch, policy, source SHA and control hash; do not merge colliding runner/evaluator filenames automatically. After fetching teammate branches, R15/M29 is the preferred exploratory competition trial on available five-case evidence, while R04 remains baseline. See report/R08_FULL_R11_PILOT_20261211.md; M21 is a secondary experimental checkpoint, not a stronger validated release.
