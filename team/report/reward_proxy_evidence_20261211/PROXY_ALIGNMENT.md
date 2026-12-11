# R04 proxy versus frozen official reward

| Case | Fixed proxy | Actual marginal ratio min / median / max | Electrical loss | Gas loss |
|---|---:|---|---:|---:|
| building_train_1/fairbanks_1 | 1.9 | 1.81335 / 1.84844 / 2.10165 | 0.0014183920 | 0.0402152008 |
| building_train_2/denver_8 | 1.9 | 1.81702 / 1.94455 / 2.20871 | 0.0003981332 | 0.0031859160 |
| building_train_4/phoenix_8 | 1.9 | 1.81702 / 1.92490 / 2.20871 | 0.0006804576 | 0.0005106392 |
| building_train_5/atlanta_6 | 1.9 | 2.02390 / 2.08148 / 2.34598 | 0.0040125602 | 0.0000075137 |
| building_train_7/singapore_6 | 1.9 | 2.00072 / 2.06247 / 2.31819 | 0.0053552715 | 0.0000062844 |

Aggregate conditional DEV budget:

```json
{
  "mean_loss": 0.011317605897921718,
  "electric_loss": 0.0023729629087691903,
  "gas_loss": 0.008785110825727764,
  "electric_share": 0.20967004242522208,
  "gas_share": 0.7762340290839247,
  "pump_slack_optimistic_total_relative_bound": 0.006106894439569573,
  "illustrative_dev_fraction": 0.014705882352941176,
  "electric_fraction_needed_for_dev_illustration": 0.0701382142286062,
  "gas_fraction_needed_for_dev_illustration": 0.018945165764371826,
  "limitation": "Conditional DEV accounting, not a Kaggle score forecast. Pump bound optimistically treats all electricity as pump and keeps gas/comfort fixed."
}
```

Offline frozen-training accounting only; GIN never used by inference.
Fuel power inferred from default model tariffs, not a separate electricity/pump measurement.
Requested coil is not instantaneous gas burn: storage/loss and future demand matter.
No candidate rollout, causal intervention, holdout or leaderboard prediction.
