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

A pulse proposes a1K higher heating target for ordinary comfort rooms. Released
rooms keep their own targets. The pulse may be selected only when both its
predicted temperatures are inside the original operational bands and
J_pulse+1e-7<J_base. The OFF prediction also reserves another inherited
MARGIN_SIGMA*noise buffer. This buffer is a conservative heuristic, not a
calibrated two-step coverage guarantee. The initial R04 plan must be feasible.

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

Next: M26 and paired R04/R14 through the existing five-case8640-step protocol,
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
