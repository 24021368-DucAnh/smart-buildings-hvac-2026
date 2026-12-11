# R20 earned margin and the next unconditioned temperature

AI-assisted follow-up to codex/r20-earned-margin at 9447cf5, control 453cfefb09eba6953ae877b1f12979fc35c0b9030bb293f5d004e3a1d8195e21. Direct recomputation from the published five paired summaries gives a 0.270469% mean loss decrease and a Fairbanks weighted comfort increase of 5.62776384e-6. Raw reward logs for that full run were not used here. Credit and observed-state guards descend from CtrlX and the R20 team adaptation. R19 model preheat spends more energy; R21 lower-only preheat changes very few decisions. Neither supports combining preheat and margin modifications.

Our new question is whether a zone can safely spend earned margin on the side toward which its air temperature would drift without conditioning for the next step. Compute the inherited dispatch OFF forecast from the current delay-compensated temperature, mass, gain and load. If it lies below the true comfort band restore only the original R04 lower margin. If above restore only the upper margin. Otherwise leave R20 intact. A one-step shared-plant counterfactual is an approximate risk indicator, not an occupancy or safety guarantee. No weather ID, reward, new tuning constant or training. Flag off gives R20, reset clears counters. In this integration the R04 trim method was previously extracted into a helper. R20 earned_margin.py is byte-identical to the pushed source.

Predeclared Fairbanks screen on the same staged inputs with R04, R20 and the candidate, 2016 steps each, serial one thread, 600s per arm, 1800s total and zero retries. Require complete source/input/raw file bindings, matching timestamps, headcounts and component weights, finite actions, zero guards, positive target restoration and encoded action divergence from R20. Require >=0.1% candidate gain over R04, loss and weighted comfort deltas vs R04 <=1e-7 and <=1e-6, and strictly better comfort than R20. Case failure stops this candidate. Atlanta regression-only after Fairbanks, otherwise no later case or full run. No Kaggle submission. Report all components for all arms and no conversion to leaderboard. No older failed candidate is reopened. Clock budget fits before the sprint deadline.

## What changed in the newly fetched team branches

| Branch and tip | Evidence read | Decision |
|---|---|---|
| codex/r18-team-evaluation 55e98df | Occupancy rearm inactive in a 2016-step pair. Agrees with the separately reproduced zero-activation result. | Stop R18. |
| codex/r19-model-preheat 02a7522 | Model preheat, run source 8019809. Fairbanks 8640 steps per arm, comfort improved 41.82%, total loss increased 1.28733%. | Reject. |
| codex/r20-earned-margin 9447cf5 | Guarded earned margin on R04, run source ff15308. Five full pairs, total loss improved for all. Fairbanks comfort exceeded the limit. Local notebook hash and ordered executable cell hash match the Git manifest. | Use as research parent. |
| codex/r21-conservative-preheat 58bfc1d | Lower-only preheat, run source 90d4d66. Fairbanks 8640 steps per arm, 37 zone targets lowered, loss reduction 0.0000020874%. | Negligible signal on this pair. Other cases untested. |

R20 mainly benefited Denver, contributing 48.2% of the sum of its five absolute loss reductions. The Fairbanks total loss fell 0.07409% while weighted comfort increased 5.62776e-6. All reductions recomputed from the paired summaries. Ten raw historical CSVs were not independently read in this review. Existing R20 Kaggle receipt is dated 20:51:06 UTC+7 and reports acceptance, score pending. Public lookup of that script version returned HTTP 404 during the review. Its current leaderboard result remains unverified. No assumption about current job status.

## Attribution and falsification

| Item | Origin | Claim supported by the comparison |
|---|---|---|
| Early project base | Team A zone/reheat/PI and Team B Ridge/evaluation work, before nmindui integration. Commits 62b0dde, e3dc6fc, 56d2329, 429e234. | Development history. No part of the whole inherited controller score is credited to this phase. |
| R04 selected-plan pressure trim | Team 3 on the nmindui heat-balance dispatch. The most open damper sets the pressure reduction and the remaining dampers compensate to preserve each room's flow. | R01 versus R04 measures the incremental trim effect. V10 versus V10+trim independently measures portability of that same change. |
| R20 earned margin | External CtrlX mechanism 8, including the numerical credit schedule. R20 adds measured/estimated-state guards, daily reset and released-zone handling. | R04 versus R20 identifies the combined mechanism. Its five-case 0.270469% gain cannot establish the share due to any particular team guard. |
| Passive reserve | Team-designed use of the inherited OFF prediction to condition each side of the R20 target independently. The temperature predictor itself and the earlier R14 coast planning are prior work. New code reads only information available at the decision. | R20 versus reserve measures adding that one rule. R04 versus reserve tests release eligibility. Reset and disabled identity are tested. If the rule worsens loss or misses a gate, its implementation and negative result are research contributions, with no scoring gain attributed. |

Implementation and analysis were AI-assisted. No claim of international novelty, personal authorship by A/B/C or inferred human hours.

R20 integration check: an independently loaded copy of the exact four source modules at ff15308 and the imported parent emitted byte-identical continuous and discrete actions at all 2016 Denver/M29 archived observations. End diagnostics matched, with zero guarded steps and active occupancy sensing. Observation trace SHA-256 7d577885d8e62d375a15fddf7515f311599bb1856ff95e16266b2bf8dc06b1fb. This is same-input replay, not a new Denver closed-loop comparison.

## Paired result and decision

STOP. On Fairbanks at 2016 steps, the new rule reduced weighted comfort loss by 11.7703% against R20, reduced its total loss by 0.013439% and changed 674 encoded action steps. Against R04 the comfort delta was -6.04130e-8, but total loss increased 8.08835e-6 (+0.021158%). Both total-loss conditions failed. R20's full-month improvement and this first-week R20 regression correspond to different evaluation windows.

| Policy | Loss | Weighted comfort | Weighted cost | Weighted carbon |
|---|---:|---:|---:|---:|
| R04 | 0.0382276533884 | 0.000013726192 | 0.010787163784 | 0.027426763372 |
| R20 | 0.0382408808369 | 0.000015488861 | 0.010788568544 | 0.027436823504 |
| R20 + passive reserve | 0.0382357417339 | 0.000013665779 | 0.010789452370 | 0.027432623610 |

Lower/upper edges restored on 17913/1060 zone-decisions; the same room can count repeatedly. All three arms had 2016 steps and zero guards. Total wall 359.02s. Candidate child wall 118.43s and CPU 118.24s. Original R04 reward CSV bytes matched both earlier local Fairbanks experiments. Independent CSV arithmetic and artifact rehash passed. Candidate numerical source 6299c5d9ea11060dafc89930b6cd4c210048ce0c, equivalent published source tree eda58cf5c81786e7b6721f838aabb64c9efa6e8c. Notebook M38 control SHA-256 de043e4960b170cc688fd5e59598b27040d79b43c97a079b382b4fe079179a52. Each of M36 consensus, M37 V10 transfer and M38 reserve passed 128 local embedded/repository synthetic action comparisons including reset; official Kaggle gateway unverified. No Atlanta/full or competition submission. R04 remains the validated team baseline.

The data now motivate a diagnostic before proposing another controller. Denver contributed 48.2% of the absolute five-case R20 gain, largely through comfort. Check whether error on the cold edge is predictable from recent *issued versus realized* next-step temperatures around occupied recovery, and whether that signal is stable across time blocks. This is distinct from today's modelled no-conditioning trajectory. Archived M29 Denver observations can support retrospective forecasting checks; they cannot establish the effect of a new R20 action. Reject a new scoring experiment unless a causal forecast improves out-of-sample errors over the existing R04/R20 predictions and has adequate coverage of cold events. No performance projection.

## Issued-action error follow-up, Denver replay

AI-assisted, retrospective. Replay of the archived Denver M29 trace (SHA-256 7d577885d8e62d375a15fddf7515f311599bb1856ff95e16266b2bf8dc06b1fb) matched 2016/2016 issued actions with zero controller guards. At issue t, forecast from the delay-compensated state and the issued record, and compare to the reading at t+2. Compare the original forecast to adding the latest available per-zone signed residual at issuance. No fitted parameter. Evaluate issuance steps with positive observed building count; zone occupancy is unknown. First three days vs final four days (312 eligible issue steps, 26520 zone readings in each). Mean absolute error fell from 0.017390 to 0.006080 K and 0.020312 to 0.008777 K. Missed crossings below the lower comfort threshold were unchanged (10/243 and 18/143 cold readings); false alarms increased from 0 to 2 and from 0 to 14. Correlated observations on one trajectory. This forecast improvement does not support using the correction as a cold alarm or establish any control-score improvement. No new scoring run.
