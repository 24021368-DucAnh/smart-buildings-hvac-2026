# R11 — pump and boiler loss tradeoff

## Problem and alternatives

R07's full Fairbanks pair lowered gas cost by 1.61 but raised electricity cost
by 18.19, increasing total loss by 0.1594%. A pressure reference alone did not
balance water-pump electricity against boiler loss. This motivates an explicit
physical objective; it does not establish that higher water temperature wins.

Alternatives: leave R04 unchanged; optimize a steady pump/boiler proxy; build a
multi-step tank model with future coil demand. R11 tests the steady proxy first.
The multi-step model needs additional tank/demand estimation and validation.

## Equations and implementation

For each active coil i, q_i is the last issued delivered-heat estimate in W,
S_i is its supply air temperature in K, and T is a candidate water temperature:

    lift_i = T - S_i
    p(T) = 1.03 * max_i(q_i / (K_coil * lift_i))^2             [bar]
    Vdot(T) = sum_i(q_i / (rho_water * cp_water * lift_i))     [m3/s]
    Ppump(T) = 100000 * p(T) * Vdot(T) / eta_pump             [W]
    J(T) = 1.9 * Ppump(T) + UA * (T - T_R04)                  [gas-equivalent W]

K_coil uses the inherited coil coefficient. eta_pump=0.98 and the cylindrical
tank UA use the published simulator defaults. UA=2*pi*L /
(log(Rout/Rin)/k_insulation + 1/(h*Rout)); L=2 m, Rin=0.5 m,
Rout=0.56 m, k=0.067 W/(m K), h=5.6 W/(m2 K).
At common S, Ppump is proportional to (T-S)^-3, so lower T can raise pump
power quickly. This is why a lower boiler setpoint need not lower total loss.

Minimize J over [T_R04,350 K] with the pressure-feasible lower bound and
28 golden-section iterations. Positive heat and lift make this steady proxy
convex. Preserve the original issued air/valve/pump action, changing only the
water-temperature target. Retain the highest recommendation until R04's
existing two-hour no-heat timeout; then restore the inherited idle target.
The observer continues to see the actual online temperature feedback.

## Limits

This is an upward-only active reset, not a full plant MPC or general guarantee.
It omits tank charging, future demand, changing coil demand and nondefault tank
parameters. Default pump efficiency and fixed electricity/gas weight are
published priors, not hidden runtime configuration. Estimates of delivered coil
heat can be inaccurate. Retaining a high target can incur later losses. A
negative closed-loop result rejects the candidate regardless of proxy savings.
There is no access to simulator internals in inference and no new observation.

## Small verification and next experiment

Actual focused check:13passed,1skipped in0.91s. Pump W and tank-loss slope match
real public component classes; optimizer agrees with a dense feasible search;
flag-off, reset, action bounds and notebook/local equality were checked. Initial
embedding fixture did not activate the change; a declared synthetic heating
observation now verifies activation. Optional nbformat schema check is skipped.
These are software checks, not a rollout or measured control gain.

Package M23, then run paired R04/R11 after R10 with one worker/thread. Use the
same five DEV-SMALL cases,8640steps per arm and original promotion gates.
Stop on a decisive failed gate if useful; preserve partial results and do not
report a full-suite mean. Frozen holdout stays closed. Kaggle only within quota.

## Sources and attribution

- Official local pump.py: P=Vdot*rho*g*head/eta. Its cited derivation:
  https://www.engineeringtoolbox.com/pumps-power-d_505.html
- Official local boiler.py: cylindrical tank heat-loss equation and
  C*dT/dt=Qburner-Qcoils-Qloss. The latter explains the omitted storage term.
- Inherited nmindui V2 and R04: PROVENANCE.json, Apache-2.0. New algorithm and
  integration assisted by Codex. Human hours unknown.
- BOPTEST overview (read 11/12/2026):
  https://github.com/ibpsa/project1-boptest. Its separate cost/discomfort KPIs
  motivate reporting both outcomes rather than equating model savings and score.

Simulator/Kaggle status: NOT RUN at packaging.
