# R24 / M44 — Optimal start by AHU, 12 Dec 2026

Parent [43d7a91](https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/commit/43d7a91e14ffb1232bf302ff90c7422a974183eb).
R04 is the control. R22 and R23 plan during settled occupancy. R19 and R21
changed heating targets once engaged. R24 decides when an AHU should start.
No change to default policy, the observer, the official scorer or the simulator.

In the R23 Fairbanks R04 arm, summing -agent_reward at local timestamps
03:00 through 05:55 gives 86.10094 out of 365.86989. All 19 occupied
06:00 snapshots have a minimum zone temperature below 294 K. The 23.53%
share is exposure, not potential savings. Logs are for diagnosis only.

## Hypothesis and controller

A common start based on the coldest room can run some AHUs unnecessarily.
Use the optimal-start principle in [PNNL-20761](https://www.pnnl.gov/main/publications/external/technical_reports/PNNL-20761.pdf)
and [PNNL-33134](https://www.pnnl.gov/main/publications/external/technical_reports/PNNL-33134.pdf).
The finite search, implementation, analysis and tests are AI-assisted.
R22 supplies the thermal, airflow and marginal pump equations. See
[PROVENANCE.json](PROVENANCE.json) for nmindui V2, Apache-2.0. No external
paper code copied. Human hours unknown.

* Only consider deferring an R04 heating call before comfort mode with a
  measured zero headcount, clock and observed outdoor/water temperatures.
  The upstream observer has already replayed the pending action.
* Let W be ticks to morning start and N = W - 3 for R04's reserve. Require
  W - d to cover the unscaled R04 lead of the coldest room in this AHU.
  Enumerate OFF prefixes d and nine fixed pressure levels. Each remaining
  step ramps toward the lower buffered band from the predicted air state.
  Simulate coil limits, air and thermal mass. Reject any room outside either
  buffered edge at N. If no immediate-start profile works, keep R04.
* Compare against the cheapest feasible zero-delay profile. Add positive
  deficits in terminal stored heat to the energy proxy in W-steps, summed
  by room as (T_ref-T)+ / gain + coupling * (M_ref-M)+ / MASS_RATE.
  Only a strictly cheaper delay permits one OFF command. Replan at the
  next observation. Once heating starts, leave dispatch to R04. The
  planning comparator is a proxy, not a replay of future R04 decisions.

A 04:30 decision for a 06:00 opening has 18 ticks and a 15-tick forecast.
For a room at 287 K with target 293.285 K, the nominal lead is 11 ticks,
so the search permits at most 7 ticks of delay. This is a synthetic example.
Weather and disturbance stay fixed, water stays at min(observed,332 K),
and other AHUs use previous pump demand. A cooling tank, shared return
air and model error can invalidate the forecast. Delayed demand may rebound.

## Prospective screen

One Fairbanks DEV-SMALL pair, R04 then R24, 8640 steps each, one worker,
1800 seconds maximum, no retry. Require verified receipts, zero guarded
actions, positive deferrals, at least 0.1% relative loss reduction and
weighted comfort delta <= 1e-6. Report energy and carbon separately.
Even a pass cannot promote the candidate. No other case, holdout, upload
or second iteration. Preserve failed results. Reproduction from frozen source
requires a fresh experiment prefix.

    python -m team_tools.run_nmindui_r24 --steps 8640 --scenario building_train_1/fairbanks_1 --experiment-prefix r24-fairbanks-20261212-01 --max-wall-seconds 1800
