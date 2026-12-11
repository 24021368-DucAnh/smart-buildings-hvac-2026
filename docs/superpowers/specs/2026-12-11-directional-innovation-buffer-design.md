# Directional innovation buffers on R04 — bounded research design

Final outcome: REJECTED_AFTER_FAIRBANKS_PILOT; KEEP_R04. See team/report/M29_DIRECTIONAL_RESEARCH_20261211.md.

Pre-run status: SELECTED_FOR_BOUNDED_PILOT, not proven improvement. User explicitly asks
for autonomous research/implementation with existing sources and no more files.

## Research question and prior art

R04's ordinary occupied band uses one absolute-error EWMA for both edges:
margin=clip(BASE_MARGIN+MARGIN_SIGMA*noise, BASE_MARGIN, MAX_MARGIN),
noise'=0.95*noise+0.05*min(abs(innovation),1 K).
A warm prediction residual increases cold protection even though that sign does
not represent under-temperature risk. Does separating the two signs improve
the energy/comfort tradeoff beyond merely shrinking both buffers?

Existing team branch forecast_margin.py already has delayed issued-forecast
cold/hot quantiles; startup_margin.py adds a one-hour startup guard. Reported
R08/R10 full results failed original per-case/comfort gates. Do not recreate
that work or call asymmetric margins globally novel. Zonal's _risk_margins and
occupancy/supervisory papers are prior art; their scores are not ours.

The new question isolates the uncertainty signal: current learner innovation
split by sign, retaining its exact existing EWMA/clipping, versus inherited
absolute innovation and a fixed symmetric half-noise control. No new RLS,
quantile learning rate, grid, occupancy classifier or plant changes.

An action-exact M29 Denver2016 replay shows potential but not gain: active-heating
zone samples have median cold/warm shares0.33584/0.66416 of absolute-error EWMA;
628occupied target calls show mean parent/heating-directional margins
0.091746/0.072513 K. This is one recorded M29 trajectory, not paired R04 evidence.

## Small module

Create directional_buffer.py: Team3DirectionalBufferPolicy extends exact R04.
Modes: off (identity), symmetric_half (ablation), directional (candidate).
One inherited _observe call. In Kelvin, after the parent update:

negative'=0.95*negative+0.05*min(max(-innovation,0),1)
positive'=0.95*positive+0.05*min(max( innovation,0),1).

Seed each to parentnoise/2 at reset; sum must match parentnoise on valid history.
Use48valid transitions before activation (same minimum support as old R08), and
retain original targets for the first1h of scheduled comfort (borrowed R10 guard).
These choices are fixed before pilot, not searched. In directional mode:

m_heat=clip(BASE_MARGIN+MARGIN_SIGMA*negative,BASE_MARGIN,MAX_MARGIN)
m_cool=clip(BASE_MARGIN+MARGIN_SIGMA*positive,BASE_MARGIN,MAX_MARGIN).

The control uses parentnoise/2 for both margins. All arms share support/startup
eligibility; only ordinary inherited comfort bands may change. Released zones,
idle/prestart bands and invalid inputs retain R04. Decoder must validate raw
physical temperatures; missing/repaired readings cannot train signed buffers.
Reset affected support/signed history on invalid current/previous observations.
Flag off delegates directly to R04, including its guards and lifecycle.

The same borrowed EWMA/scale is a heuristic, not a calibrated quantile, optimal
risk allocation or guaranteed comfort bound. A buffer can become too narrow;
feedback and future recovery may erase energy savings. Test rather than promise.

## Falsification and attribution

Three arms from one frozen source/input/runtime: R04, symmetric_half, directional.
Each has2016steps on Fairbanks;600s/arm,1800s total,1worker/thread,no retries.
Exact source/input receipts, finite CSV, all steps and0guards required.
Candidate must gain>=0.1% versus R04, delta loss<=1e-7 and weightedcomfort<=1e-6,
with actual target AND actuator differences. To justify sign separation beyond
constant shrinkage: either half-noise violates R04 comfort gate while candidate
passes it, or candidate beats half-noise loss by>1e-7 without worsening its
weightedcomfort by>1e-6. Otherwise do not claim a directional contribution or
open full for this module. No gate changes after results.

If Fairbanks passes, Atlanta2016 is regression-only for candidate/R04 with same
600s/arm1200total, no minimum gain/activation. Full five fixed cases8640steps/arm
only after screens pass and remaining deadline budget can accommodate7200s plus
audit. Include half-noise full if claiming directional benefit over that control;
otherwise defer the stronger claim. No holdout, automatic submission or merge.

A/B/C ownership: A module/identity/reset/signed decomposition, B source-bound
three-arm accounting/gates, C source/competition packaging only if predictions
actually change. Code is AI-assisted; ownership is not personal authorship or
hours. Parent nmindui/R04 and old R08/R10 concepts remain attributed separately.
