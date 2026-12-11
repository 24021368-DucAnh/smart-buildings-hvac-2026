# R22 — Economic MPC over continuous AHU trajectories

## Decision and source recovery — 12/12/2026

The user resumed autonomous whole-system research, tests, bounded simulations,
notebook packaging, commits/push and eligible Kaggle trials. Earlier pauses and
manual-only notes do not block this round. No holdout or official-code edits.
Fetched all origin refs. Research checkout starts at b300f9f, the latest team
M39–M41 observer handoff. Main remains at1725eb3; newer work lives on branches.
The hydraulic/earned-hydraulic branches1830adc/11908c3 are separate prepared
experiments, not merged or measured gains of R22. R20/M36 still showed Notebook
Running in the direct Kaggle check; verified displayed baseline remains0.00952.

M39–M41 tested observer/decision separation but did not pass all pilot gates.
R19 changed preheat targets without solving energy allocation. R14 considered
only heat-then-OFF over two steps. None is a 60-minute trajectory optimizer.

Alternatives considered: identify a new thermal model; train a policy by RL;
optimize trajectories with the existing learned model. Select the last because
it changes the decision horizon while keeping train/inference and attribution
clear. This selection is delegated engineering judgement, not a promised gain.

## Controller and equations

One optional Team3EconomicHorizonPolicy on R04. During the settled occupied
period with at least one hour remaining, optimize three 20-minute blocks over
12 future five-minute steps. Each block has continuous pressure, supply-air
setpoint, recirculation and a band-reserve fraction. Zone flows/reheat follow
inherited closed-form feasibility equations. OFF remains a candidate through
its stage-cost comparison. Replan after every real observation; execute only
first action. Keep inherited preheat, online learner, occupancy and water loop.

    T_next = (T + gain*(coil + conductance*supply + coupling*M + load))
             / (1 + gain*(conductance + coupling))
    M_next = M + MASS_RATE*(T_next-M)
    J = sum_t [1.9*(fan + chiller + marginal_pump) + sum(coil)
               + 30000*sum(gap_to_original_R04_targets)]

Fan power uses the pressure after R04 trim; pump proxy includes other groups'
last issued heat, not future hidden actions. Units are gas-equivalent W-steps;
this is a surrogate, not official normalized reward or measured energy. Water,
weather and disturbance are held at current estimates over the horizon. No tank
charging state is added; water-command logic remains inherited. Multi-step
model error and this missing plant state can defeat the optimization.

Use CEM with32 samples,3 iterations,4 elites and deterministic reset seed0.
Search pressure200–2000Pa, SAT285–305K, recirculation0–0.7 and reserve0–0.5
of the existing per-zone band width. Smooth elite mean/std updates; warm-start
from the preceding plan. No TensorFlow/new dependency or parameter sweep.
Reference is the exact R04 first plan followed by fixed-operating-point
feedback, NOT the full future R04 dispatcher. Require modeled cost improvement,
per-zone first-step comfort no worse under nominal/+noise/-noise, and terminal
comfort gap no worse than this reference. Price terminal air/mass energy debt
instead of requiring every room to dominate reference storage:

    debt = sum_z fuel_z * [max(dir*(T_ref-T_end),0)/gain
                         + coupling/MASS_RATE*max(dir*(M_ref-M_end),0)]

Here dir=+1 for passive cooling (heating demand), otherwise -1; fuel is1 for
heating and1.9/COP for cooling. This follows C_air/dt=1/gain and
C_mass/dt=coupling/MASS_RATE in the inherited model. Only regular occupied
bands receive this terminal penalty. No optimistic credit for overcharging.
A pre-simulator synthetic check found hard per-room storage dominance too
restrictive in the12/60zone fixtures; this formulation was revised before any
closed-loop observation, not after inspecting benchmark results.
These are model guards, not a comfort guarantee or a terminal stability proof.
Predictions never update the real observer/occupancy/applied history.

## Implementation plan and proof

- [x] Add economic_horizon.py: pure batched stage/rollout plus optional CEM
  dispatcher; reset clears planner state, flag-off matches R04 bytes/state.
- [x] Reuse evaluator/runner pattern as evaluate_nmindui_r22 and run_nmindui_r22;
  add r22 to existing milestone builder with attribution and source pins.
- [x] Focused tests: closed-form heat balance, OFF/limits, terminal/uncertainty
  guards, no learner mutation, deterministic reset, disabled parity, embedded
  equality and wiring. Measure synthetic planning wall/CPU before simulator.
- [x] Independent source/package review via the authorized reviewer chat.
- [ ] Commit clean source, package a new notebook, then one-worker smoke288 and
  Fairbanks8640 first-pair screen with fresh IDs and1200s/arm, wall3000s. Stop if guards,
  decisive loss regression or prohibitive runtime. A short pilot is not a score.
- [ ] If promising, same-source paired five-case8640 protocol. Original gates:
  mean gain>=0.1%, per-case total delta<=1e-7, comfort delta<=1e-6, activation,
  complete provenance. No retrospective relaxation. Kaggle only with adequate
  evidence and displayed quota. Record every outcome and push milestones.

## Sources and attribution

- nmindui V2/R04: PROVENANCE.json, Apache-2.0. Preserve their source/NOTICE.
- Drgoňa et al., 2020, DOI10.1016/j.arcontrol.2020.09.001; publication abstract
  read at https://bies.lbl.gov/publications/all-you-need-know-about-model.
  Supports MPC architecture, uncertainty and standardized assessment; no gain
  from another building is transferred to this competition.
- Chua et al., PETS, https://arxiv.org/abs/1805.12114; official source read:
  https://github.com/kchua/handful-of-trials/blob/master/dmbrl/controllers/MPC.py
  and dmbrl/misc/optimizers/cem.py. MIT, Kurtland Chua2019. CEM/shifted-plan idea
  only; R22 is newly AI-assisted NumPy code, not a copy or reproduction of PETS,
  and has no probabilistic model ensemble. Paper full text not opened this round.

Implementation/benchmark/Kaggle R22: NOT RUN at design checkpoint. Human hours
unknown. Existing R04–R21 outcomes remain separate, including negative results.


## Software checkpoint before simulator

Focused checks: 39 passed, 1 optional nbformat schema skip in 1.00s. Checks
cover the inherited fixed-point zone solver, independent thermal equation,
terminal debt units, first/terminal comfort, state immutability, limits,
flag-off/reset, embedded equality and existing milestone builder behavior.
No simulator or Kaggle result is claimed by these checks.

Synthetic planning microbenchmark: eight dispatch calls per layout. For1,12,60
zones respectively, wall totals were0.080809,0.095288,0.129306s; CPU totals
0.070838,0.082708,0.114537s. All eight calls selected alternatives per layout
and no controller guards fired. These observations only size the next pilot,
not production runtime or evidence of savings. Independent review pending.


Review correction before simulator: the reference now applies the same inherited
pump cutoff as the candidate stage. If no group coil exceeds1W and other groups'
last issued heat leaves the pump off, modeled delivered reheat is zero. The raw
R04 proposal remains unchanged. Two regressions cover pump off/on. Other groups'
CURRENT not-yet-issued actions are not available here; the marginal-pump and
first-stage thermal model remain conditional on prior-issued other heat. The
reference is exact for the R04 AHU proposal, not a certified joint plant action.

Expanded regression initially failed collection because pytest reserves the
parameter name request. Renamed the fixture argument coil_request. The final
focused run passed45tests with1optional schema skip in1.22s. Cases cover0.5W,
exactly1W and1.5W with/without another pump user.
The first temporary M42 build is superseded before publication; rebuild from
the corrected clean source.


Before rollout, inspected the existing runner's producer/verifier contract:
its public CLI supports288/8640 and recognizes only those horizons. Reuse
that tested path: smoke288 followed by a full-length Fairbanks8640pair. Do
not add a partial-horizon runner framework just for this experiment. A brief
CLI-only prototype was removed before use; no simulator was launched with it.
This increases the first screen's coverage/cost without changing any gate.

Final independent source/package review PASS for the corrected8a1d940policy
and original288/8640runner; six cutoff regressions also passed in reviewer
checks. No remaining runtime delta. Review does not establish control gain.


## Smoke and prospective full launch

Smoke288 completed on sourcef25deb13087bfaef0300696c4920e1d740aff857. Two arms
re-audited, zero guards, wall40.386588s. Both arms had ZERO occupied steps;
horizon_evaluations/selected=0. This checks runner wiring only, not live MPC
or a gain. See R22_SMOKE_RESULTS.json.

Next run r22-full-20261212-01 uses the existing ten-arm fixed roster,8640steps
per arm, one worker/thread,1200s per arm and7200s total. First completed
Fairbanks pair is the screening gate; stop it if decisive loss/comfort
regression or first-pair runtime exceeds3000s. If Fairbanks qualifies, let the
same frozen batch continue, avoiding a duplicate baseline/candidate rerun.
Inspect each following pair and preserve partial results on stop. All original
gates remain unchanged; no mean until exactly ten complete verified arms.
This full budget is declared before full measurement, using synthetic planner
runtime and smoke overhead; it is not a retrospective threshold change.


## Completed screen and resource-priority stop

Four completed arms re-audited on a6a0310,8640steps/arm,2964occupied steps/arm.
Fairbanks loss-0.053033%, weighted comfort-3.8646948e-5, cost+7.1666194e-6,
carbon+9.0228866e-6. Denver loss-0.013126%, weighted comfort-2.9910555e-7,
cost-1.1321658e-6, carbon+9.5126097e-7. Both completed cases pass original
per-case loss/comfort constraints; no five-case mean exists.

Stopped after these two pairs to prioritize R23's normalized objective, since
observed loss gains are small and carbon rises in both cases. This is a
resource allocation decision, not an original gate failure or a proof against
MPC. Phoenix baseline was interrupted; remaining cases NOT RUN. Raw partial
receipts preserved. Total wall2162.881691s, CPU measured separately per arm.
R22/M42 is not submitted to Kaggle; no score claim. R04 retained.
