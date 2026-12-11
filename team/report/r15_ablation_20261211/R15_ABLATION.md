# R13/R14/R15 reported ablation

**Offline metadata/source comparison; not an independent raw full audit or score.**

| Case | R15−R13 loss | Comfort | Cost | Carbon | Pulse plans | Same reported R13/R15 CSV |
|---|---:|---:|---:|---:|---:|---|
| building_train_1/fairbanks_1 | +0 | +0 | +0 | +0 | 0 | True |
| building_train_2/denver_8 | -6.258063308e-05 | -6.290550192e-05 | +8.841253239e-08 | +2.364506131e-07 | 75 | False |
| building_train_4/phoenix_8 | +2.900783852e-06 | +3.867614027e-07 | +1.253655436e-06 | +1.260368794e-06 | 38 | False |
| building_train_5/atlanta_6 | +0 | +0 | +0 | +0 | 0 | True |
| building_train_7/singapore_6 | +0 | +0 | +0 | +0 | 0 | True |

## Interaction: R15−R13−R14+R04

| Case | Loss residual |
|---|---:|
| building_train_1/fairbanks_1 | +0 |
| building_train_2/denver_8 | -5.01163029e-07 |
| building_train_4/phoenix_8 | +1.841963947e-07 |
| building_train_5/atlanta_6 | +0 |
| building_train_7/singapore_6 | +0 |

## Removing only observed regressions, holding other results fixed

Extra DEV relative improvement: 0.00581559 percentage points; resulting DEV gain: 0.41580154%.
Replace only the observed positive R15-minus-R04 case deltas with zero; all other case losses unchanged.
Arithmetic prioritization only, not a feasible controller, global bound or Kaggle prediction.

## Shared dependency difference

R13 inline trim versus R14/R15 helper extraction; helper inlining gives identical complete module AST.
R15 composition: Team3TwoStepPulsePolicy → Team3EmptyRecoveryPolicy.
Source arithmetic normalization is not a general proof of runtime equivalence under arbitrary subclass overrides.

Reports and participating source bytes are bound to immutable Git revisions.
Reported CSV hash identity is not independent authentication of raw CSV contents or execution.
Differences describe complete trajectories, not event-level causal attribution.
Do not sum gains, open holdout, infer a Kaggle score or promote from this analysis.
