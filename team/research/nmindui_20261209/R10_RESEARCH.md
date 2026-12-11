# R10 — margins conditioned on startup

## Question and alternatives

R08 lowers mean DEV-SMALL loss by 0.04393%, but fails the original gain and
per-case gates. Hourly reward slices locate most net comfort regression in
the first scheduled hour. These slices describe where the loss occurs; they
do not establish that a startup guard will fix it. Later energy rebound remains.

Alternatives are to retain R04, fit separate startup quantiles, or retain R04
startup targets and learn only outside startup. This candidate tests the third:
it reuses R08 without introducing a sparsely observed second calibrator.
The one-hour boundary is a declared development choice, not a learned optimum.

## Method

During the first hour after metadata morning_start_hour, use inherited R04
targets. Exclude forecasts issued in that interval from quantile calibration.
Outside it, use R08's separate cold/hot buffers after 48 valid samples per zone:

    error = observed_temperature - issued_prediction
    score_cold = -error; score_hot = error
    q_next = clip(q + 0.01 * (indicator(score > q_issued) - 0.05), 0, 0.44) K
    margin = 0.06 + q K

Clock is captured before the parent increments its step counter. Sensor delay,
issued validity and issued thresholds retain the R08 correction. Calibration
needs valid sensors at issue and outcome. Released rooms retain their bands.
This does not guarantee equal closed-loop startup actions after earlier days
have diverged, nor distribution-free comfort coverage.

## Validation and decision

Actual focused check: 15 passed, 1 skipped in 0.95 s. Checks cover startup target
identity, exclusion from calibration with the fallback clock, unchanged R08
checks, and local/notebook action equality. Optional nbformat schema check is
skipped because the dependency is absent. No simulator gain established yet.

Next: paired R04/R10, five fixed DEV-SMALL cases, 8640 steps per arm, one worker
and thread, existing timeout/provenance controls. Preserve the declared gates:
mean gain >=0.1%, each loss delta <=1e-7, each weighted comfort delta <=1e-6,
real activation, valid provenance and no guarded fallback. No frozen holdout.
Do not use R08 or a short smoke as evidence of R10 effectiveness.

## Sources and attribution

- R08_RESEARCH.md and R08_RESULTS.json: delayed issued-forecast quantiles and
  full local evidence. R08 hourly diagnosis is development evidence only.
- Angelopoulos et al., online conformal prediction with online learning:
  https://arxiv.org/abs/2307.16895. R10 uses a bounded quantile-gradient idea;
  it does not implement that paper's full procedure or claim its guarantees.
- Inherited nmindui V2 code is Apache-2.0; see PROVENANCE.json.

Team 3 implementation and analysis assisted by Codex. Human hours unknown.
Simulator and Kaggle execution: NOT RUN at packaging.


## Full paired outcome — r10-full-20261211-01

Completed all10arms x8640steps at `3c08827017d81a00fd515ea88ad5baba689ac33b` in
3261.98s wall. Report SHA-256
`9cadcef3b736e42c123076f2358a4fb049df5f1f0b047b76e83eb6d589096351`. Independently recomputed mean loss:
R04 `0.011317080817151976`, R10 `0.011295171106114898`, reduction `0.193599%`.
Mean weighted comfort delta is `-9.1132231796429122e-06` (lower is better),
but Fairbanks comfort increases by1.751682660819636e-5. Atlanta and Singapore
total loss increase. Original per-case loss and comfort gates therefore fail:
**KEEP_R04**. All other gates pass. See R10_RESULTS.json for each case.

This supports an aggregate development improvement, not a general comfort
guarantee or a Kaggle gain. This agent has not submitted M22. Browser scoring
is blocked by the locked Mac; the current whole-team submission state is not
assumed. R13 recovery is now running, with R14 lookahead prioritized next.
