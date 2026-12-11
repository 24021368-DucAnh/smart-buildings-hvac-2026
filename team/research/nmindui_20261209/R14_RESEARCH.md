# R14 — a two-step heat-then-coast comparison

## Problem and alternatives

A one-step controller can repeatedly run an AHU to keep one cold room just
inside its lower target. Other rooms still receive the running unit's minimum
ventilation. A short heating pulse might permit a later OFF step and reduce
that shared ventilation cost. It can also increase airflow, pump power and
tank charging, so fixed hysteresis is not assumed beneficial.

Alternatives: retain R04; apply a fixed pulse without checking its consequence;
or compare a pulse against two predicted R04 actions. R14 tests the third,
using the existing learned per-room model and planner. This is a restricted
two-step action search, not a globally optimal MPC solver.

## Prediction and objective

Starting from the delay-bridged temperature estimate T, inherited mass estimate
M, learned gain g, coupling c, load d and a candidate plan (G,S,H):

    T1 = (T + g*(H + G*S + c*M + d)) / (1 + g*(G+c))
    M1 = M + beta*(T1-M)
    T2_off = (T1 + g*(d+c*M1)) / (1+g*c)

All room terms retain the inherited units: K, W, W/K and K/W per step. Each
step is300s. Load, outside temperature, water temperature and model parameters
are held constant over these predictions. No future sensor is read.

The energy proxy extends R04 with shared-pump power and uses the selected
plan's post-trim fan pressure:

    kappa = 1.9*(Pfan + Pchiller + Ppump_marginal) + sum(H)     [gas-equivalent W]
    J_base = kappa(R04_now) + kappa(R04_next_after_predicted_first_action)
    J_pulse = kappa(pulse_now) + 0            [AHU OFF in the second prediction]

The final M28 proposal computes first-step bounds backward from a comfortable
second-step OFF state. Write the passive prediction as T2=alpha*T1+b, where

    alpha = (1+g*c*beta)/(1+g*c) > 0
    b = g*(d+c*(1-beta)*M)/(1+g*c)
    I_first = [low,high] intersect
              [(low+reserve-b)/alpha,(high-reserve-b)/alpha]
    reserve = MARGIN_SIGMA*noise

An empty interval rules out this coast without another planner query. Otherwise
the existing planner proposes a first action that reaches the interval. Thus
each room receives a target determined by its own learned response and load,
rather than a blanket1K increase. Original released-room bands also remain
bounds of both predictions. The selected action must pass the forward two-step
check and lower J_pulse than J_base by more than1e-7. The reserve is a heuristic,
not a calibrated two-step coverage guarantee. Baseline first-step feasibility
is required. Compute the hypothetical second R04 plan only after the pulse is
feasible. This avoids work that cannot affect the selected action.

Only occupied service after the first scheduled hour and before the last ten
minutes is eligible. Each real call replans; the second-step OFF action is not
forced if new information makes it unsuitable. Higher predicted cost or lack
of feasibility leaves the R04 plan selected.

## Implementation invariants

Hypothetical plans call the pure inherited R01 dispatcher. They do not call
get_action, observe, update or remember. The hypothetical next return-flow
weights are scoped and restored with finally. Only the final selected plan
passes through R04's actual trim/accounting helper. The shared helper was
extracted into R04 and R05 now reuses it, avoiding a third accounting copy.

The model's original first-step band and physical reward band remain distinct;
no reward or simulator code is changed. Pulse plan miss is reported against the
caller's original operational band, not its temporary raised proposal target.

## Checks and limits

- The extracted R04 accounting statements match the frozen method by AST.
- A direct replay against frozen07f09f8 R04 verified128synthetic steps over two
  resets: identical action bytes, model arrays and state counters.
- R04/R05 component tests passed36/36 after helper extraction.
- Final R14/notebook focused check:11passed,1skipped in0.74s. Checks cover a
  feasible selected pulse in a declared toy system, state restoration on
  failure, unchanged disabled actions/state, one learner update per real call,
  schedule/release gating and notebook/local action equality. Optional nbformat
  schema check is skipped because that dependency is absent.

Synthetic proxy savings are not measured control savings. Other AHUs' future
coil changes, boiler charging/standing loss, weather/load changes and a
terminal value beyond two steps are omitted. Prediction error can prevent the planned coast or harm
comfort. Eligible AHUs need three planner queries instead of one; runtime must
be measured. The prior R04 numerical source hash changes due to extraction;
no historical receipt is rebound to the new source.

## Sources and experiment

- Current nmindui V2 model and planner, Apache-2.0: PROVENANCE.json. New
  lookahead logic and integration assisted by Codex; human hours unknown.
- Chen et al.2026, section4:
  https://arxiv.org/html/2611.33946v1
  Provides the model-based optimization/replanning formulation; their reported
  experiments use horizon1. R14 is a new limited horizon2 experiment on this
  project's model, not a reproduction of their solver or scores.
- EnergyPlus24.1, System Availability Managers/Night Cycle:
  https://bigladdersoftware.com/epx/docs/24-1/engineering-reference/system-availability-managers.html
  Describes temperature-driven on/off operation. R14 is not its field sequence
  and does not replace real ventilation or humidity protections.

Next: M28 and paired R04/R14 through the existing five-case8640-step protocol,
one worker/thread, actual activation and unchanged promotion gates. Run after
R13 and before lower-priority plant trials within the sprint budget. No frozen
holdout. Simulator/Kaggle status: NOT RUN at packaging.


## M27 correction before the first rollout — shared pump

M26 is retained as the pre-correction notebook. Its original cost omitted pump
power, even though R07 had shown that electricity can erase gas savings. M27
therefore evaluates a shared-pump counterfactual, holding other AHUs' prior
issued heat/supply estimates fixed and replacing only this group's plan:

    want_i = H_i / (K_coil * max(Twater-S_i,1))
    pressure = clip(1.03*max(want_i)^2,0,20)                  [bar]
    Vdot = K_coil/(rho_water*cp_water) * sum(min(want_i,sqrt(pressure)))
    Ppump = 100000*pressure*Vdot/0.98                         [W]
    Ppump_marginal = Ppump(with group) - Ppump(other groups only)

This includes the higher head imposed on the other groups' estimated flow;
it does not pretend each AHU has a separate water pump. The assumed efficiency
0.98 is a public configuration prior, not a runtime metadata value. Other groups
may actually change their commands, so this remains a local approximation.
All arrays are copied and the learner's issued record is preserved.

The comparison uses energy proxy only; the pulse must also pass the two-step
comfort filter. It does not count a comfort-penalty reduction as an energy saving.
A new regression matches the marginal formula to the real public pump component
and checks record immutability. Latest focused check:12passed,1skipped in0.76s.
No rollout or Kaggle gain is established. R14 runtime will bind M27's source.


## M28 — backward reachable room bands and pruning

M26/M27 are retained as the earlier fixed-rise proposals, neither simulator-
scored. M28 replaces the common1K rise with the inverse passive-model interval
above, so rooms that can already coast do not receive unnecessary stored heat.
An empty interval is a mathematical infeasibility condition under the frozen
positive-coefficient model. It permits early rejection; candidate feasibility
is still checked by the forward equations. Pulse selection remains conditional
on a lower two-step fan/chiller/coil/marginal-pump energy proxy.

Latest focused check:14passed,1skipped in0.79s. The additional tests cover empty-
interval pruning without extra planner queries and inverse/forward endpoint
agreement. The declared toy system still selects a feasible pulse. There is no
claim that M28 actions equal M27: the per-room proposal is intentionally changed.
R04 accounting extraction and its128-step frozen-source replay are unchanged.
Actual runtime savings and control gain remain NOT RUN at packaging.


## Full outcome — 11/12/2026, supersedes packaging status above

VERIFIED_FULL atbc8f06a, run r14-full-20261211-01:10arms x8640steps, one
worker, wall3275.97s. A read-only re-audit checked318numerical pins, exact
inputs/runtime, all receipt/summary/diagnostic/component hashes, CSV counts
and finite totals, and recomputed the five-case means. No guarded steps.

Mean R040.011317080817151976, R140.011305208240634025: reduction0.1049085%.
Mean weighted comfort delta-1.2542449119e-5. There are82selected pulses:
44in Denver and38in Phoenix. Fairbanks, Atlanta and Singapore remain equal
to R04 in measured metrics. Denver loss decreases6.2079470047e-5, mainly
comfort (-6.2921771085e-5). Phoenix loss increases2.7165874573e-6; it exceeds
the original per-case total-loss gate. Every comfort gate passes. KEEP_R04.

Across the five cases, measured total energy cost increases0.643193914
and carbon increases2.377838796 in official exported units. Thus the full
loss benefit is comfort-led; modeled energy savings are not net measured
plant savings. This does not isolate one cause of proxy/model mismatch.
Do not promote R14 over R13 based on the Denver percentage alone.

The conditional budget-stop rule recorded after Fairbanks was not triggered:
it required no selected pulses in both full cold cases; Denver activated.
The full R14 trial therefore completed without interruption. R15 tests
combining recovery and occupied planning, with its own source and paired
trial. R13/R14 gains are not added. R14_RESULTS.json preserves the portable
result and artifact hashes. M28 control source is unchanged, no result-only
notebook copy. Kaggle NOT_SUBMITTED.
