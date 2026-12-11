# R18 — rearm departure inference after a return

## Motivation and scope

R04 sets `day_off=True` when a delayed global occupancy increase follows a
decrease (`leaving=True`). This deliberately protects against releasing rooms
after an unlocalized return, but disables departure inference until two zero
global counts. A lunch return can therefore remove the afternoon opportunity.
This is a conservative design tradeoff, not an established simulator bug.

Test a new R04 subclass. Preserve R04/M29 and existing model, schedule,
classifier thresholds, samples, pump/boiler, normalizers and official code.
M29 now has user-reported displayed score0.00952, unchanged from R04 at display
precision. This is a separate bounded research candidate, not an established gain.

## Policy API and exact behavior

`team/research/nmindui_20261209/occupancy_rearm.py` defines
`Team3OccupancyRearmPolicy`, name `team3_occupancy_rearm_r18`, extending
`Team3FlowPreservingPressurePolicy`. Constructor keyword
`occupancy_rearm_enabled=True`; forward ordinary parent kwargs cooperatively.

Call the inherited `_sense` exactly once. Detect the **same delayed positive
transition** it uses: pre-call `count_1 > count_2`, both present, pre-call
`leaving=True`, successful live sensor and inherited `day_off=True` afterward.
Then clear departures and released arrays, set `day_off=False, leaving=False`.
Do not merely remove the latch while retaining old departure credits: a return
invalidates that ledger. Leave signature samples and capacity inference intact.

Start a diagnostic-only after-return phase; end it on inherited two-zero reset
or failed sensor. Later departures must pass the unchanged classifier/census.
No room is released at the return itself; current target branch remains the
ordinary occupied branch, as in R04 when day_off blocks release.

Reset/diagnostics: strict integer `r18_flag_enabled`, `r18_zone_count`,
`r18_decisions` (successful real decisions), `r18_rearm_events`,
`r18_discarded_departures` (ledger sum cleared), `r18_released_zone_steps`
(increase of inherited released_zone_steps only in the after-return phase).
No additional learner update. Disabled actions/model/core state must match R04.
Activation for research gates requires released target zone-steps, not merely
unlatching events. This is no ground-truth occupancy or comfort guarantee.

## Evidence and predeclared progression

Meaningful tests: delayed transition, complete ledger reset (including a
capacity2 stale-credit counterexample), arrival-without-prior-departure,
invalid/dead sensors, reset, exact disabled replay, unchanged return targets,
and a later unchanged-classifier departure producing an additional release.

Freeze source before runtime. Run paired R04/R18 Fairbanks2016 and, only if
promising, Atlanta2016 with 600s/arm,1200s/case, one worker/thread, no retries.
Require Fairbanks gain >=0.1%, per-case loss delta<=1e-7 and weighted comfort
delta<=1e-6, target-release activation, zero guards and verified source/inputs.
Atlanta is a regression-only screen: require per-case total/comfort bounds,
valid source/input/receipt/action contract; no separate minimum gain or target
activation is required there. Report inactive activation honestly. Preserve
failed runs, do not tune to them. This role is fixed before either pilot.

Full only if both pass and time remains: five fixed DEV cases,8640steps/arm,
one worker/thread, unchanged full gates, no holdout. Bound total wall by7200s
and leave time for audit/delivery before user23:59. A prepared CPU notebook is
not a run; competition M34 is separate. No automatic promotion/score claims.
