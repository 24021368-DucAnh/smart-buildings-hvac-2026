# R07 proposal: demand-based hot-water boost reset

Status update: **IMPLEMENTED_CANDIDATE / RUNTIME_TESTS_NOT_RUN / BENCHMARK_NOT_RUN**. User asked for evidence-based R07 selection after Fairbanks 2016 and a notebook decision today. R04 stays the immutable baseline. This is not an approved gain/release or a claim of global novelty. The earlier SELECTED_DIRECTION state is retained in the development log.

## Evidence and alternatives

See `team/report/R06_SHADOW_DIAGNOSIS_RESULTS.md` and its portable receipt. All 156 unrestricted proposals increase fan and total coil, with unchanged chiller; proxy gains pay for smaller predicted target-band miss. R06 rejects all. A pump-only relaxation leaves 89 such proposals and still buys comfort with energy; not selected. Fan trim below 200 Pa conflicts with the simulator floor. A comfort-weight sweep lacks enough evidence and uses the remaining run budget poorly.

Selected: retain the entire R04 AHU/VAV dispatch and change only the hot-water target when a lower target can support the currently requested coils under a nominal pump budget. Forty saved timesteps show water ≥347 K and global pump ≤9; this is an opportunity hypothesis, not proof of unnecessary boost.

## Proposed algorithm

Capture each R04 `_dispatch` result's requested `coil` Q_i and actual modeled `supply` S_i, retaining the exact returned plan. After original R04 `_decide` has produced the action, all groups must be complete and finite. Read the existing R04 water target T04 selected in that decision without introducing simulator internals or future data.

For heating (some Q_i >1), use existing controller constants:

```text
P_nominal = 9
safety_factor = 1.03
COIL_WK = 4180 * 1000 * 0.108 / 3600
T_required = max_{i:Q_i>0}(S_i + Q_i / (COIL_WK * sqrt(P_nominal / safety_factor)))
T_candidate = clip(T_required, HOT_WATER_ACTIVE=332, HOT_WATER_BOOST=350)
T07 = min(T04, T_candidate)
```

This inverts the inherited current-step pump formula. When required temperature is within bounds and future coil/supply demands are held fixed, it provides nominal pressure ≤9, leaving headroom below the model's maximum20. If clipping at350 prevents that bound, do not claim feasibility: retain the unlowered R04 target. T07 never exceeds T04, never lowers an active target below332, and does not change the current pump/valve command.

Only replace the encoded water-setpoint channel, respecting participant-facing action normalization and bounds. No water slot, no heating, disabled flag, nonfinite/incomplete capture, or unavailable target decoding means unchanged R04 action. Idle behavior, release logic, grid, observer and learning constants remain inherited. Diagnostics record lowered targets, bounds, predicted feasibility, fallback and activation; no silent exceptions counted as success.

Implementation review refinement: require explicit complete normalization, one water slot disjoint from all other actuator roles, and every zone captured once. Verify the effective native float32 request using the public normalizer's arithmetic order; normalized-only changes do not count as activation. Native temperature rounding allowance1e-4K is separate from the unchanged loss/comfort gates. Requested coil is already capped by original dispatch, before later delivered-heat clipping; no claim about unbounded thermal need. Unsupported/coarse mappings retain R04.

## Contracts and validation before release

- Disabled feature is exact R04 across multiple observations/reset and varied metadata; enabled output differs only in the water-setpoint slot at identical state.
- Demand aggregation covers every nonempty AHU and uses requested coil, not merely delivered heat, so an already clipped coil cannot hide unmet demand.
- Formula units and safety factor match source; feasible targets support all current coil loads at the nominal pressure in an algebraic test. Preserve the R04 output when requirements exceed its target or metadata cannot encode the proposal correctly.
- No-heating, missing slot, saturation at350, threshold and floating-point ties must be explicit tests. Generic dimensions and normalization metadata; no building/climate IDs in inference.
- Collectors reset per decision; do not replace inherited `applied` heat history with hypothetical future delivered heat. Current delivered heat still uses the actual current water sensor; future observations update the inherited observer.
- Smoke checks software and activation only. Full R04/R07 uses the existing five-case roster, 8640 steps/arm, no retries and unchanged gain/total-loss/comfort/provenance gates. User executes all new tests/experiments.

## Important limits

Changing a target affects future water and observations; it may increase pump electricity, change comfort or impair recovery despite the same-state calculation. Tank inertia, future demand and 36-step boost hysteresis are not captured by the inversion. Lower target is not a theorem of lower total official loss. This replaces some boost hold behavior and needs full paired evidence, not only a gas saving or short episode. Do not infer R07 is enabled or passing from this design.

## Files proposed for implementation

- New `team/research/nmindui_20261209/water_reset.py`: R04 subclass and pure reset formula, flag-off identity.
- New `tests/test_r07_water_reset.py`: the contracts above, written before code; runtime runs belong to user.
- New evaluator/runner, CPU comparison builder and standalone milestone notebook builder following R06's provenance pattern; frozen R04/R06 numerical files stay untouched.
- A checks unchanged zone/air action; B checks identity/evidence/gates; C checks water composition/normalization and notebook. AI assistance attributed; human hours remain unknown.

Deadline decision: choose only this candidate; no parallel parameter search. R04 notebook remains the fallback if full evidence is missing or gates fail by the team's same-day cutoff. Never promote on the 7-day shadow receipt.
