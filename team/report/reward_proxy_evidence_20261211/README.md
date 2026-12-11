# Frozen R04 objective accounting

Existing R04 baseline arms from the VERIFIED R07 raw export, five cases8640steps each. No new simulation, candidate or scored submission.

`PROXY_ALIGNMENT.json` contains the model-derived fuel-loss budget, timestamp-specific marginal ratio summaries, raw ZIP/audit/GIN/model-source/analysis-code pins and limitations. CSV contains aggregated tariff regimes, not raw building data. The original export manifest pins JSON/CSV/Markdown. `figure_manifest.json` separately pins the inspected figure and plotting recipe.

The power split is reconstructed from costs using verified default simulator tariffs and checked against carbon and normalized reward. It is not an isolated pump meter. Percentage budgets are shares of mean normalized DEV loss, not kWh/currency shares. No DEV→leaderboard prediction.

To reproduce the figure, copy `PROXY_ALIGNMENT.json` and `plot_recipe.py` into a fresh directory and run the recipe; it refuses to overwrite a figure. Runtime30tests passed; raw unit logs/JUnit and input ZIP remain local. Source/analysis/tests have Codex assistance, human hours unknown.

See [method and conclusions](../OBJECTIVE_ALIGNMENT_20261211.md) and [current handoff](../../CURRENT_STATUS.md). The frozen source ZIP/M18 for the user's R08 Kaggle run remain unchanged.
