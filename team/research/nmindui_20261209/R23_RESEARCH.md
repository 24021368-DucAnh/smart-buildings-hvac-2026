# R23 — Expected normalized-regret MPC

**Latest:** [R23_RESULTS.json](R23_RESULTS.json) is VERIFIED_PARTIAL for two
full-length paired cases. M43 was submitted and is awaiting leaderboard
scoring. R04 remains selected; the checkpoints below preserve design history.

## Why a second formulation

R22's completed Fairbanks pair improved total loss0.0530% and comfort, but
increased measured energy cost/carbon. Keep that experiment/source frozen.
Its objective still penalizes an unweighted sum of target-band gaps with
30000W/K. Official comfort instead averages per-person shortfall; energy has
building-scaled denominators. This is a structural objective mismatch, not an
argument for selecting another arbitrary coefficient. R17 changed only the
hourly electricity/gas ratio and retained30000W/K; its negative result stays.

Source base is R22 a6a0310 in an isolated worktree. R22's benchmark directory,
controller bytes and Git HEAD remain unchanged. No R23 gain is inferred from it.

## Formulation, evidence and assumptions

Official public loss, with public Pmax300/Pmin0, is:

    L = .6*sum_z q_z*psi(deviation_z) + a_e*P_e + a_g*P_g
    psi(d) = d/5 for0<=d<=5; otherwise1+((d-5)/5)^2
    a_f = .2*p_f/D_cost + .2*c_f/D_carbon
    D_cost = na*(80000*p_e +205000*p_g)
    D_carbon = na*(80000*c_e +205000*c_g)

q_z is a conditional occupied share, not E[n_z]/E[N] with random N. Freeze
current observed aggregate N across this short horizon; infer expected room
shares from capacity/departures and released rooms, conditioned on that N.
When N=0 set all shares to0. This is an occupancy approximation, not hidden
room labels. Separating shares from thermal-error expectations additionally
assumes conditional independence, even though occupancy can drive innovations.

The in-knee gas-equivalent slope is .6*q_z/(5*a_g). Illustrative39rooms/4AHUs,
weekday price.18USD/kWh,carbon.101kg/kWh and annual gas-price prior gives
11576.724W/K per uniformly occupied room, rather than30000. This arithmetic
was independently checked against public scorer equations. Published
normalizers/weights are priors; do not read hidden reward instances/configs.

Use one common reference a_g(now) for the whole sum of future normalized
losses; do not divide each step by a different a_g(t). Forecast known weekday/
hour electricity/carbon, annual-average gas price because month is unavailable.
Unknown holidays, nondefault normalization and tank transients remain limits.

Replace fixed target-margin penalties with analytic E[psi(d)] for an assumed
Gaussian temperature error about predicted mean. Use sigma_proxy = capped
EWMA(abs innovation)*sqrt(pi/2), then sqrt(horizon_step) growth. This is an
uncalibrated scale under zero-mean/independent-error assumptions, not measured
Gaussian sigma or a chance guarantee; capped residuals understate large tails.
Avoid five-point Gauss–Hermite: review found16.48% underestimation exactly at
a band edge with sigma.2K. Use truncated-normal first/second moments instead,
checked against independent numerical integration, including the5K knee.
The official curve is continuous but nonconvex at that knee; CEM needs no
convexity claim. SciPy special functions are already installed; no installation.

Search settled occupied mean targets inside the true metadata comfort band;
keep inherited startup/preheat and released-room setbacks. Reference first
command remains the original R04 proposal with its safety margin. Use expected
regret over the horizon; first/terminal NOMINAL comfort may not worsen relative
to reference. No first-step ±noise hard gate: uncertainty is priced explicitly.
Terminal air/mass debt keeps units through the common normalization coefficient.
Water-loop commands remain inherited; coil heat is still a gas proxy, not a
full burner/tank forecast. Fixed-setting reference continuation is approximate.

## Minimal implementation and test plan

- [x] Reuse R22 CEM/rollout, adding owned hooks for base proposal, comfort cost
  and time-indexed energy. Default R22 behavior must remain byte-identical on
  source-bound synthetic replay; historical M42 notebook remains unchanged.
- [x] Add expected_regret.py with public coefficient priors, analytic Gaussian
  shortfall, conditional shares and an optional Team3ExpectedRegretPolicy.
  Flag-off matches R22; horizon-off matches R04; no extra observer updates.
- [x] Scalar formula check against official reward primitives, Gaussian integral
  checks at both band edges/knee, zero occupancy, future-time normalization,
  real-clock tariff boundaries, parent replay/reset and embedded equality.
- [ ] Review source/package, clean commit and a versioned notebook; one simulator
  worker only after R22 ends. Fairbanks full-length first screen, then fixed
  roster if promising. Timeout1200/arm, full budget7200s, fresh IDs.

Prospective exploratory gates BEFORE R23 measurement: mean loss gain>=0.1%,
per-case total-loss delta<=1e-7; per-case comfort increase<=max(5% of baseline
comfort,1e-5); full-roster mean comfort must not worsen, and mean cost/carbon
must decrease. Activation/provenance/full membership required. This bounded
comfort tradeoff is an engineering choice for this new reward-informed trial,
not the original R20/R22 pass rule, not a competition rule or human release
signoff. Do not retrospectively relabel earlier results. Stop failed cases,
preserve partial evidence, do not tune these thresholds on results. Kaggle only
with an evidence-supported candidate and available displayed quota.

Sources: official setpoint_energy_carbon_regret.py and
base_setpoint_energy_carbon_reward.py (formula/normalization), public electricity
and natural-gas cost tables; R17_RESEARCH.md for the earlier ratio-only trial;
R22_RESEARCH.md for MPC/CEM literature and inherited Apache-2.0 provenance.
Implementation, equations/tests and documentation have Codex assistance.
Human hours unknown. R23 simulator, gateway, leaderboard: NOT RUN at design.

Independent mathematical review PASS WITH CONDITIONS: apply occupancy shares
conditional on fixed observed N, document conditional independence, and use
one common gas reference across the horizon. The inherited noise is capped
absolute EWMA, not Gaussian sigma. Implementation uses analytic truncated-normal
moments and explicitly calls its scale a proxy, avoiding quadrature edge bias.


Software checkpoint: 38 passed, 1 optional nbformat schema skip in4.16s.
The analytic expected shortfall matches independent piecewise numerical
integration to1e-10 at band edges and the5K knee; deterministic values match
the official productivity primitive. Public cost-model calculations verify
normalizers/units; caller checks verify per-person group decomposition, zero
occupancy and fixed-reference horizon weights. Active synthetic replay matches
historical M42 after the default hook extraction. R23 flag-off and embedded
parity also pass. These are not closed-loop gains.

SciPy1.16.3 is already a pinned direct dependency in pyproject.toml/uv.lock.
Synthetic eight-dispatch wall totals for1/12/60zones were0.247647/0.135937/
0.278310s; CPU totals0.119472/0.126275/0.214334s. All eight planning calls
selected alternatives in each fixture. First-call startup and concurrent
non-simulator work affect wall time; use the forthcoming real run for budget.
Independent source review pending; R22 continues unchanged in its own checkout.


Pre-simulator review correction: AUTO ON/OFF comparison now calls the same
comfort objective as rollout, rather than discarding OFF under the old30000
proxy before expected-regret evaluation. R23 also searches an explicit binary
ON/OFF mode per block using Bernoulli CEM, so it can retain a first ON action
whose benefit occurs later. R22 keeps its original four controls/RNG path.
R23 adds a fifth mode control; its neutral initial probability is.5 and elite
probabilities are bounded.05–.95 for search coverage. These are optimizer
sampling settings, not a tuned comfort budget. Reference continuation strips
this mode and uses AUTO; the exact R04 first proposal remains overridden.


Final pre-simulator source checkpoint (12/12): independent ON/OFF review PASS.
The regression fails with the historical stage and passes after the correction.
Focused suite: 41 passed, 1 optional schema skip in 2.49s; git diff --check clean.
The earlier 38-test/runtime paragraph is historical, before explicit-mode CEM.
Final eight-call wall totals for 1/12/60 zones: 0.096665/0.120088/0.193344s;
CPU totals: 0.091856/0.113807/0.176021s. Selected plans: 8/7/7 out of 8.
These fixtures measure software overhead, not closed-loop control benefit.
Runtime hashes: economic_horizon.py 70dd6d39606ffd0ba3053c53635d18fab9104f133c2a8c9a7136ec4a1b2ce59e;
expected_regret.py 784a772369c8df6858556aae68ace3dcd1dda669b75354a81bb8137183042ef1.
Next: immutable source/package M43, then first full-length paired screen.
Simulator, gateway and leaderboard remain NOT RUN at this checkpoint.

R22 screen has now stopped after two full pairs, rather than continuing.
Fairbanks/Denver relative loss changes: -0.053033%/-0.013126%; carbon rose
in both. No five-case mean. R22 results are on codex/r22-economic-horizon
commit 383c331, with benchmark source a6a0310; they do not establish R23 gain.


## Kết quả chốt để review, 12/12/2026

[Portable evidence](R23_RESULTS.json): VERIFIED_PARTIAL, source c3916a8,
4 completed arms, each8640 steps and2964 occupied steps. Source/input/runtime/
receipt/reward bindings audited before changing HEAD. One worker/thread.
Batch wall2477.740674s; Phoenix baseline interrupted after the user's stop
request, partial evidence retained. No simulator process remains.

| Case | Relative loss change | Weighted comfort change | Weighted cost change | Weighted carbon change |
|---|---:|---:|---:|---:|
| Fairbanks | -0.1938926% | -5.8165854% | -0.0838572% | -0.1027412% |
| Denver | -0.0371702% | +0.2871131% | -0.0843022% | -0.0247886% |

Both completed cases satisfy the declared per-case loss/comfort bounds,
including the original strict comfort limit. No full-roster mean/gates.
KEEP_R04_R23_STOPPED_FOR_USER_REVIEW is a partial decision, not rejection
of the formulation or approval to replace R04. Fairbanks candidate wall/CPU
478.292/429.809402s; Denver968.671/879.821318s.

M43 version1, scriptVersionId381420745, passed the Kaggle gateway in848.1s
(8641 reported steps of building_train_1/atlanta_2, episode reward-23.2780215).
Submitted at02:03:38 Asia/Ho_Chi_Minh; the new row and Submission Details
bind the entry to that version. Status observed NOTEBOOK RUNNING, score null.
This is an exploratory submission before completing the roster. R04 retained.
Editor showed InternetOFF/CPU None; imported version-preview metadata still
says isInternetEnabled=true, so actual network state is not inferred from JSON.

## Follow-up hypotheses, NOT IMPLEMENTED

The completed Fairbanks reward/AHU logs were joined by identical timestamps.
Baseline: zero-occupancy/any-AHU-ON726steps contribute93.3584849 loss-sum;
zero-occupancy/all-AHU-OFF4950steps contribute0.0631051. Thus almost all
zero-occupancy loss lies in ON periods, not passive night temperature drift.
Outside engagement the dispatcher already returns OFF, so lowering the night
setback alone has no heating-saving mechanism. The idle water310K target is
already the public lower action bound; recirculation above0.7 is clipped by
the public AHU default. These observations do not prove any avoidable saving.

Two distinct directions remain: partial heat allocation per room (analytic
cold-hinge marginal proposal reviewed; full pump/horizon/knee must be priced)
and deadline MPC for startup sequences. The latter must gate on observed
zero occupancy, define delay/deadline once, preserve both-band/mass recovery,
handle fixed-water uncertainty and keep actual R04 fallback. An all-ON anchor
is not the future R04 policy, and model feasibility is not a comfort guarantee.
Do not use observed holidays or detailed posthoc occupancy as inference inputs.
No R24/startup implementation or experiment started in this closing iteration.

Source read12/12: https://www.kaggle.com/competitions/neurips-2026-smart-buildings/discussion/759041
The author explicitly attributes0.00944 to a separate private controller,
not the paper's public supervisory layer. The public comfort rules showed
no gain or a loss on the leaderboard. This resource supports decomposition
and controlled testing, not transplanting a claimed0.00944 controller.
