# Objective Alignment and A/B/C Handoff Plan

> Use executing-plans inline and one independent static/code review. Runtime unit tests are now authorized; do not run a duplicate simulator benchmark while user runs full R04/R08 Kaggle.

**Goal:** Quantify nmindui's fixed electric/gas proxy against the actual reward and bound the leverage of candidate mechanisms, using existing R04 exports only. Prepare one canonical team handoff. Do not modify/enable any controller or promise0.00938.

**Design/spec:** Read only previously VERIFIED R07/R08 full audit/raw ZIP, selecting the R04 baseline. Pin ZIP/CSV/summary/receipt and original GIN LF hash. Read only known scalar reward scales; reject custom fuel tariff overrides. Use official default Electricity/NaturalGas cost models and UTC conversion to derive weighted marginal coefficients. The log timestamp equals RewardInfo start in this simulator, NOT the preceding five-minute start; verify money→energy→carbon/normalized components against actual rows. Reconstruct fuel loss contributions and compare fixed1.9 to timestamp-specific marginal ratio. This is offline diagnostics only, no inference access to GIN or simulator instance.

**A output:** Mathematical note distinguishing electrical/gas energy, requested coil, pressure capacity, storage and true reward; conservative same-flow3%pump-slack upper bound using whole electrical budget. Bound is DEV conditional, not leaderboard forecast.

**B files/interfaces:** `team_tools/analyse_reward_proxy.py`: RewardScales; marginal_coefficients(timestamp,scales), split_row(row,scales), analyse(audit_path,results_zip,scenarios_dir,kind='r07'), fresh portable export/CLI. Tests `tests/test_analyse_reward_proxy.py`: independent official reward equivalence at tariff boundaries/holiday/timezone, float serialization, invalid inputs/scales, tamper/hash/config rejection, fresh export. No raw data/GIN/private paths on public Git.

**C output:** `team/CURRENT_STATUS.md` and local START_HERE note: single status/source/package/run/file pointer, A/B/C next actions and no extra user work while full runs. Existing history retained in log, no repeated instruction wall.

### Task 1: Tests then diagnostics
- [x] Write tests first; run RED (module absent) and confirm reason.
- [x] Implement, run GREEN; inspect existing data reconciliation, not synthetic performance.

### Task 2: Interpretation and delivery
- [x] Independent review, fix material issues and verify scoped tests.
- [x] Generate real existing-data report/CSV/JSON and inspect figure if plotted; state assumptions and limits.
- [ ] A note/C handoff, source/AI disclosure, frozen source+package check, Notion/log and push. No new prediction notebook because M18 unchanged.

## Constraints/rulings

Original five-case/future full gates and holdout stay fixed. User reported full R04/R08 running; not independently live-polled without job URL. Fewer updates: one grouped result, no routine polling narration. Known holiday/price constants are the competition's frozen source model, not current real-world tariffs. A1.47% DEV sensitivity illustration must never be called a predicted Kaggle0.00938. The official reward/local simulator remain immutable.

Implementation, A/B note, C handoff, Notion and log prepared.30tests passed; final publication/fresh-checkout verification and push remain. No duplicate simulation; score goal remains unachieved.
