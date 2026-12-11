# R07 DEV-SMALL results

Audit: **VERIFIED** · decision: **KEEP_R04**

Full development comparison, not leaderboard/holdout evidence or human release approval.

| Case | Loss R04 | Loss R07 | Delta | Water lowered steps |
| --- | --- | --- | --- | --- |
| building_train_1/fairbanks_1 | 0.0423486840 | 0.0423737600 | +2.5075971588094104e-05 | 1336 |
| building_train_2/denver_8 | 0.0036570100 | 0.0036580255 | +1.0155818367147025e-06 | 644 |
| building_train_4/phoenix_8 | 0.0011926619 | 0.0011925138 | -1.480976539757796e-07 | 36 |
| building_train_5/atlanta_6 | 0.0040225501 | 0.0040225501 | 0 | 0 |
| building_train_7/singapore_6 | 0.0053671235 | 0.0053671235 | 0 | 0 |

## Gates

| Gate | Passed |
| --- | --- |
| relative_mean_loss_reduction | False |
| per_case_total_loss_regression | False |
| per_case_comfort_regression | True |
| activation | True |
| source_and_input_provenance | True |
| water_reset_contract | True |

## Weighted components and measured meters

| Case | Comfort delta | Cost delta | Carbon delta | Electricity-cost delta | Gas-cost delta |
| --- | --- | --- | --- | --- | --- |
| building_train_1/fairbanks_1 | -7.474591827755141e-07 | +2.4495855972821515e-05 | +1.3276348585777864e-06 | +7.896265298128128 | -0.5151097909547389 |
| building_train_2/denver_8 | +1.9585820744005714e-07 | +2.688240080412187e-06 | -1.8685221729593075e-06 | +2.1323002874851227 | -0.3431463757151505 |
| building_train_4/phoenix_8 | +2.419725875471284e-09 | +5.545589374430365e-09 | -1.5606503708375397e-07 | +0.04637655429542065 | -0.010563900519628078 |
| building_train_5/atlanta_6 | 0 | 0 | 0 | 0 | 0 |
| building_train_7/singapore_6 | 0 | 0 | 0 | 0 | 0 |

Activation counts water target reductions, not inherited fan trim. Nominal pressure feasibility concerns the model/requested capped coils only.

## Target 0.00938

Displayed 0.00952 to 0.00938 requires approximately1.47% reduction of that displayed score. This arithmetic does not predict leaderboard improvement from this DEV loss. Actual scored submission is required.

Raw ZIP authentication belongs to the source-bound auditor. This reporter only validates the supplied complete audit record. Use occupied/unoccupied raw-window analysis before drawing recovery/comfort conclusions. No person-hours inferred from CPU/wall time.
