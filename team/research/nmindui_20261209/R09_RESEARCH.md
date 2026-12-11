# R09 — Adaptive Statistical Empty-Day Confirmation

## Problem

Across all five DEV-SMALL scenarios (`fairbanks_1`, `denver_8`, `phoenix_8`,
`atlanta_6`, `singapore_6`), `SetpointSchedule` does not configure a holiday
calendar. On weekdays that fall on holidays, `comfort_mode_now` stays `1` at
`06:00` while `num_occupants == 0` all day. R04 inherits `EMPTY_CONFIRM_HOURS = 1.0`
from `nmindui V2`, conditioning an empty building for 60 minutes (`06:00-07:00`)
before releasing zones to setback.

Observed wasted R04 loss in `06:00-07:00` on empty weekdays (`r08-full-20261211-02`):
- `fairbanks_1` (`2023-01-02`, `2023-01-16`): `5.425` loss (`1.48%` of total episode loss).
- `denver_8` (`2023-11-10`, `2023-11-23`): `0.618` loss (`1.96%`).
- `atlanta_6` (`2023-09-04`): `0.142` loss (`0.41%`).
- `singapore_6` (`2023-09-04`): `0.160` loss (`0.35%`).

## Mathematical Formulation

Using only online observable headcount (`num_occupants`) and time-of-day, let
`N = self.peak` be the observed peak occupant count after at least one complete
occupied workday (`empty_occupied_days >= 1`). Under an independent per-occupant
arrival hazard `p = 1/36` per 5-minute step across the morning arrival window:

    (1 - p)^(m * N) <= alpha,   alpha = 1e-4
    m_stat = ceil(ln(1 / alpha) / (-ln(1 - p) * N))

To account for buildings with staggered or later initial arrivals (e.g., `singapore_6`),
define a self-calibrated empirical arrival safety floor from completed occupied days:

    m_safe = max(EMPTY_MIN_CONFIRM_STEPS, latest_first_arrival_steps + EMPTY_SAFETY_MARGIN_STEPS)

with `EMPTY_MIN_CONFIRM_STEPS = 3` (15 min), `EMPTY_SAFETY_MARGIN_STEPS = 2`
(+10 min), and ceiling `EMPTY_MAX_CONFIRM_STEPS = 12` (60 min, equal to R04):

    m = min(EMPTY_MAX_CONFIRM_STEPS, max(m_stat, m_safe)),   confirm_h = m / 12.0.

Safety guards:
- Requires `empty_confirm_enabled=True`, `count_col is not None`, `not sense_dead`,
  `empty_occupied_days >= 1`, `peak > 0`, and valid finite integer `num_occupants >= 0`.
- Only triggers on a day that has not yet seen any occupant (`not empty_day_had_occupants`).
- Immediately restores active comfort targets on the first step with `count > 0`
  and records `empty_false_confirm_recoveries`.
- Does not modify preheat (`wait <= lead`), pressure trim, observer, or water loop.

## Offline Log Estimate and Simulator Watchpoint

- **OFFLINE ESTIMATE (NOT VERIFIED SIMULATOR SCORE):** Replaying the R04
  `reward_components.csv` logs from `r08-full-20261211-02` gives **0 false
  triggers** across 102 occupied workdays and an estimated `~-0.62%` mean loss
  reduction across the 5 scenarios.
- **Physical watchpoint:** Cutting `2023-01-16` (holiday) conditioning 35 minutes
  earlier in `fairbanks_1` leaves thermal mass slightly colder entering the
  `2023-01-17` morning ramp. Full closed-loop simulation must verify that
  `delta_weighted_comfort_loss <= 1e-6` still holds across all 5 cases.

## Stopping Gates and Provenance

Paired evaluation compares `team3_flow_pressure_r04` against
`team3_empty_confirm_r09` through B02 on DEV-SMALL (`8640` steps, `warmup=0`)
with all R04 gates plus candidate-only `activation` (`trimmed_plans > 0`) and
`empty_confirm_activation` (`empty_early_confirm_steps > 0`).
Inherits `Team3FlowPreservingPressurePolicy` / `nmindui V2` (Apache-2.0);
AI-assisted adaptation by Team 3.


## Independent assessment before the first rollout

The geometric formula is conditional on independent arrivals with a fixed
per-person hazard. Direct source inspection establishes that the official
RandomizedArrivalDepartureOccupancy uses p=1/n_halfway, where
n_halfway=(latest-earliest)*12/2. For the public6-hour arrival window this is
1/36. This is a simulator-derived model prior, not an arbitrary measured rate.
Past peak headcount is a lower-bound proxy for the fixed population in that
model. Therefore alpha1e-4 is a conditional model parameter, not a measured
false-empty probability or a guarantee for different arrival processes.
The observed first-arrival floor reduces known late-arrival exposure, but
one prior workday cannot establish a statistical safety guarantee.

The offline estimate is retained as a reported hypothesis. This checkout
has no immutable replay script/output that independently establishes the
reported0.62% or zero-false-trigger figure. Reward timestamps/headcounts
may be delayed relative to policy observations; the live controller uses
only its own current/past observations. Only the paired simulator run will
be used for promotion.

The final sentence in the earlier development entry suggests --smoke/--full.
The actual reused CLI accepts --steps288 or --steps8640. No new CLI flags
are being introduced. Planned full gate: original five cases, both arms,
8640steps, one worker/thread and14400s shared budget. Retain all case results.


Primary implementation read directly:
[ZoneOccupant._get_event_probability and arrival draw](../../../smart_buildings/smart_control/simulator/randomized_arrival_departure_occupancy.py).
The five development configurations all declare06:00–12:00 arrivals; inference
does not read these configuration files or hidden occupancy states. The live
features remain observed count, clock and past arrival history. Transfer to
a different window requires fresh evidence.


## Full paired result — 11/12/2026

`r09-full-20261211-01` completed all10arms,8640steps each, at source
`a5c374bb50f78cd1f3a4d8ead6c99acc50092463` in3394.52s wall.
Report SHA-256 `8a0f330549d4db023b97c60644b3b7b177c92207a713c0823b779ea799e7207d`.
Recomputed mean: R04 `0.011317080817151976`, R09 `0.011292060828992428`, reduction `0.221082%`.

Fairbanks, Denver and Phoenix improve total loss; Atlanta increases by
8.559078230104683e-7 and Singapore is identical. Fairbanks weighted comfort
increases by2.2849736861492854e-5. Thus the original per-case total-loss and
comfort gates fail: decision **KEEP_R04**. All other gates pass. These are
local development results, not a Kaggle score. The full portable case metrics
and diagnostics are in R09_RESULTS.json.

The mean improvement justifies an exploratory Kaggle comparison under the
user's score-optimization request, with the comfort tradeoff disclosed. This
does not override the original promotion gates or silently replace R04.
