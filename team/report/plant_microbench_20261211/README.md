# Independent synthetic plant evidence

`PLANT_RESULTS.json` is the exact source-02 output, `RUN_RECEIPT.json` binds its bytes, and `CHECKS.json` binds the source/test evidence. `COMPARISONS.json` is derived from that output. Source-01 remains local and is superseded for a reset-state mismatch; it is not included in comparisons.

No actual building data or forecast targets are present. There is no new policy, submitted notebook, real DEV score or leaderboard improvement here. All16dynamic comparisons share useful heat, initial332K and final350K; heating and recharge gas are both billed. The constant ratio1.9 is explicit, not a time-varying official reward.

Reproduce with `python -B -m team_tools.plant_microbench --output artifacts/my-new-plant-run`; use a new directory. The delivered run was externally bounded by a120s subprocess timeout and one BLAS/OpenMP thread. It completed in0.579s wall /0.546875s processCPU, not human hours. Run focused tests with `python -B -m pytest -q -p no:cacheprovider tests/test_plant_microbench.py tests/test_analyse_reward_proxy.py`.

To redraw only, copy `PLANT_RESULTS.json` and `plot_recipe.py` to a fresh directory and run the recipe there. It refuses to overwrite an existing figure. The final figure was visually inspected. `MANIFEST.json` pins the portable evidence bytes.

See [method, conclusions and next direction](../INDEPENDENT_PLANT_RESEARCH_20261211.md).
