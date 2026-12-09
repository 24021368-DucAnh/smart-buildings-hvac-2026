# R03 — consistent return-air candidate scoring

One source-supported intervention after R01. No arbitrary tuning/grid/observer/
occupancy/trim change. Source: public simulator_flexible_floor_plan.py
_recirculation_temps uses current-action VAV flows; R01 uses self.last_flow shared
across every candidate. Public AHU supply sensor is a setpoint, not delivered air.

Keep original candidate damper generation. For each generated conductance row,
derive return temperature from its own flow weights, then supply, coil capacity,
predicted temperature, comfort miss, fan/chiller and cost. Rank and return those
same arrays. Returned pump/valves and observer record remain based on the plan.
This improves internal physical consistency; lower controller loss is unproven.

Candidate dampers remain feasible, but are not necessarily the closed-form optimum
under the corrected supply. One rescoring pass, no fixed-point iterations.

Sanity tests: hand-computed flow-weighted return/energy, equal-temperature
invariance, selected-plan consistency/caps, flag-off identity and reset.
Offline: replay existing R01 observation streams through both policies; inspect
action/rank changes and fallback. If no action mechanism, no simulation budget.
Then bounded smoke followed by paired full suite only if warranted, stopping
expansion on any >1% per-case regression, with no dropped cases or mean on a subset.

Cap correction was considered and rejected for now: public rated flow sums in
the two pilot buildings never exceed per-AHU 20m3/s even at full dampers. Do not
spend an arm on a provably inactive correction. R02 trim remains negative.
