# Proposed next experiment: recoverable vacancy setback on exact R04

Status: DESIGN_PROPOSAL / BLOCKED_ON_METADATA_AND_CAPACITY_WITNESS / NOT IMPLEMENTED / NOT RUN. AI-assisted. This supersedes
R18-first priority only after the source-reachability finding and audited zero-
activation pilot. It does not change the R18 specification, gates or artifacts.

## Question and alternatives

Does the inherited fixed 3 K departure setback leave avoidable heating demand,
and can a causal recovery calculation permit deeper setback without harming
occupied comfort or next-morning recovery? Pilot R04 has 536 release-target
zone-steps, so this opportunity exists; it does not establish avoidable watts.

Recommended: test a model-limited depth on these already released zones. Backup:
bounded local dispatch mesh, whose opportunity exists but whose proxy is close
to failed R05 and weak R11. Defer a new observer until residual evidence names a
specific error. No fixed-constant change alone will be claimed as a novel module.

## Inheritance and scope

New optional subclass of Team3FlowPreservingPressurePolicy, proposed file
team/research/nmindui_20261209/recoverable_vacancy.py. Keep R04 source immutable.
Only change heating lower targets for zones the inherited classifier has already
released. Do not alter classification, cooling targets, empty-day confirmation,
observer update, schedule, dispatch objective/grid, pump/boiler, or official code.
No composition with R18/R15. Branch and policy name must accompany any Rxx label.

The non-return premise must come from occupancy metadata actually supplied to
inference: ordered disjoint arrival/departure windows, common usable timezone,
and observed time beyond the last arrival hour. Never load a GIN, scenario ID,
occupancy generator, seed, future count or hidden temperatures in the policy.
If metadata is absent/ambiguous, retain R04 and record structural ineligibility.
A deployment with another occupancy model needs separate evidence, not silent
reuse of this premise. Correct vacancy attribution is still not guaranteed.

## Mechanism and model assumptions

Let l0_i be R04's released lower target and lidle_i its ordinary idle lower
bound. Choose a target in [lidle_i,l0_i] only in the eligible departure window.
The inherited air model is

T'=(T+g*(Q+G*S+load+c*M))/(1+g*(G+c)), M'=M+alpha*(T'-M).

T,M,S are K; Q/load W; G,c W/K; g K/W per 300 s step. The recovery screen rolls
this same model to the next scheduled occupied start, using the current observed
weather/load held constant, an unconditioned phase followed by the inherited
prestart window, and capacity limited by public airflow/coil/discharge/pump bounds
available at the current state. Store no extra learned thermal coefficients.

Candidate lower bounds are bracketed between lidle and l0, with at most six
bisection evaluations. Use the deepest one whose predicted recovery reaches the
same R04 comfort band at the next start. Recompute at most once per 12 steps;
revalidate eligibility every call. Nonfinite prediction, no feasible bound,
unknown capacity, missing metadata or failed sensing returns exact R04 targets.
Never add predicted delivered heat into actual observer history.

This is a heuristic feasibility screen, not robust MPC or a comfort guarantee:
future weather/load, shared-plant availability and false vacancy are unresolved.
Capacity implementation must be checked against actual parent plant composition;
if a conservative usable bound cannot be specified, stop before implementation
rather than treating an optimistic full-coil bound as a certificate.

## Identifiability and ablation

Compare three separately flagged arms on the SAME source/inputs/runtime:

1. R04 unchanged.
2. Fixed deep setback: same structural eligibility, use lidle directly.
3. Recovery-limited setback: same eligibility and bounds, model screen enabled.

The second arm is essential: gain shared by arms2/3 is a deeper-setback effect,
not evidence for the adaptive calculation. Claim an adaptive contribution only
if it changes decisions beyond the constant rule and improves the measured
energy/comfort tradeoff. If arm3 is identical to arm2, simplify/drop the adaptive
module. If all remain R04, report no opportunity and stop rather than loosen gates.

Record released-zone opportunity, eligible target changes, restored R04 targets,
model screen accepts/rejects, actual action differences, guards, runtime, weighted
loss/comfort/cost/carbon, and next-morning occupied windows. Target changes alone
are not meter savings; shared-AHU floor flow may keep energy unchanged.

## Predeclared progression (proposal, not executed authorization evidence)

First finish a source-level reachable witness, capacity mapping and disabled/reset
identity tests. A static module that only substitutes 12 for 3 fails the design.
Independent review must check metadata availability and model/capacity consistency.

Proposed Fairbanks2016 three-arm screen:600s/arm,1800s total,1worker/thread,no
retries. Relative loss reduction of adaptive vs R04 >=0.1%; delta total loss
<=1e-7, delta weighted comfort<=1e-6; zero guards, exact source/input receipts,
meaningful actuator activation and nontrivial adaptive-vs-fixed behavior.
Atlanta is regression-only after Fairbanks passes; no extra gain threshold.
The three-arm pilot does not establish across-building generalization.

Full five-case comparison remains8640steps/arm; choose the arm(s) in advance
from pilot evidence, never after viewing full results. At least R04/adaptive;
include fixed-depth full if claiming the adaptive calculation's benefit.
One thread/worker, maxwall7200s; start only if runtime and remaining deadline
budget fit. Do not trim scenario membership or lower gates to make it fit.
No holdout or competition submission; experimental notebook only after actual
prediction source changes, with exact manifest/hash and honest validation status.

## Ownership and next decision

A owns target module and identity/reset/capacity witnesses; B owns three-arm
source-bound ablation and component/recovery accounting; C owns packaging and
release status. Ownership is not a personal-authorship or hours claim. Source
and tests are not yet written. Approval of this proposal is not evidence of a
successful pilot, correct occupancy, or a path guaranteed to Kaggle0.00938.

## Independent builder review: do not implement this version

The current participant metadata returned by smart_buildings/evaluate.py:451–469
has schedule metadata but no occupancy model/windows. The required eligibility
therefore fails everywhere; Environment.json_metadata is a different interface.
Do not enrich it with hidden simulator state to manufacture eligibility.

The shared AHU/pump allocation is not specified by per-zone actuator maxima;
recovery capacity has no conservative usable bound yet. Candidate-floor-to-heat
mapping and monotonicity needed by bisection are also undefined. Finally536
released-target zone-steps need not be heating-constrained, so avoidable power
has not been established. The author accepts these blockers. Preserve this
proposal as a rejected/incomplete research direction; no code, new runner,
notebook or simulation is justified by this document. Fixed-deep ablation would
remain required for any future redesign to separate adaptation from a constant.
