# R13 — recovery after early empty-building confirmation

## Evidence and hypothesis

The completed full Fairbanks pair of R09 reduces loss from0.04234605172315174
to0.042258023057700954 (-0.2078793%), but increases weighted comfort loss by
2.2849736861492854e-5. Both arms contain8640steps and2964steps with positive
official reward occupancy. The episode sum of weighted comfort increases by
0.1974217264832996;2023-01-17 contributes0.19464382251044343 (about98.6%).
These are differences of official reward components, not temperature units.
The paired source is a5c374b; run r09-full-20261211-01, arms001/002.

This concentration immediately after an empty day suggests a recovery problem.
It is descriptive evidence, not proof that more preheat improves the score.
Alternatives are to retain R04, revert R09, change the thermal model, or allow
a longer recovery window after an observed early-confirmed empty day. R13 tests
the last while keeping the existing model and the normal-day behavior.

## Method and rationale

At the scheduled day's end, mark recovery pending only if R09 actually
confirmed emptiness early and no occupant was observed that day. Before the
next occupied period, temporarily increase the inherited maximum preheat lead
ceiling to the larger of its current ceiling and one mass time constant:

    mass_next = mass + beta * (air - mass)
    tau_hours = -1 / (12 * log(1-beta))
    recovery_ceiling = max(original_ceiling, ceil(tau_hours))

With the inherited beta0.022 this gives4hours, compared with R04's3hours.
The existing lead request from temperature gap and lead_scale still controls
whether to start: this does not force a four-hour preheat. The existing ramp
and actuator optimization remain. Restore the original ceiling after each call,
including exceptions. Clear the pending flag on a valid positive headcount.
No calendar lookup, future occupancy or simulator state is used in inference.

The one-time-constant ceiling is a model-derived development prior; it is not
an identified recovery-time optimum. A mass-temperature estimate is not a
measured slab temperature. Extra conditioning may cost more than the comfort
it recovers. Transfer requires new paired evidence.

## Sources and relation to the Chen paper

- EnergyPlus24.1 engineering reference, System Availability Managers, Optimum
  Start Controls (read11/12/2026):
  https://bigladdersoftware.com/epx/docs/24-1/engineering-reference/system-availability-managers.html
  Describes adaptive recovery from prior days and separate heating/cooling
  equations. R13 is a limited recovery prior, not its adaptive ASHRAE/RLS method.
- Chen et al.2026, sections4.2–4.3:
  https://arxiv.org/html/2611.33946v1
  Their MPC uses a one-step heat model and holds warm-up rules fixed. In their
  official-weight comparison, low comfort penalties sacrifice comfort and can
  transfer poorly. The reported up-to28% soft-constraint advantage is a
  re-scoring with comfort weight0.006, not the competition's0.6. Their T30
  score0.00850 is not a verified Kaggle score or our five-case DEV-SMALL result.
  This supports checking real reward and startup effects instead of assuming a
  lower penalty is an improvement. R13 does not reproduce their MPC solver.
- Inherited nmindui V2 and R09: PROVENANCE.json, Apache-2.0. New adaptation
  assisted by Codex; human hours unknown.

## Validation plan and status

Actual focused software checks22passed,1skipped in0.81s, including R09 checks,
observed-day gating, original behavior on normal days, temperature-driven start,
arrival clearing, restoration after failure and embedded/local equality during
recovery. Optional nbformat schema check is skipped. No control gain established.

Package M25, then use the same paired five-case R04/R13 protocol and unchanged
promotion gates. Queue after the existing trials, within the sprint deadline;
if budget is insufficient, mark NOT RUN rather than invent a suite score.
Frozen holdout remains closed. Kaggle NOT RUN at packaging.


## Full result — 11/12/2026, supersedes packaging status above

VERIFIED_FULL, run r13-full-20261211-01 at7650b0e. Ten full arms,8640steps
each; wall3260.08s, one worker. The frozen producer/artifact audit was rerun
without simulator execution:317numerical source pins, exact inputs/runtime,
all ten receipt/summary/diagnostic/component hashes, finite reward CSVs and
full means verified. No guarded fallback.

Mean R040.011317080817151976; R130.011282618344901931, reduction0.3045173%.
Mean weighted comfort delta-2.5606139982e-6. Three cases improve loss, Singapore
is identical, Atlanta increases8.5590782301e-7 (0.0212777%). Atlanta exceeds
the original1e-7 total-loss gate; every comfort gate passes. KEEP_R04 remains
the original promotion decision. R13 is the lowest mean among the completed
R09/R10/R13 development trials, not a promoted or Kaggle-verified controller.

The Fairbanks reward CSVs contain2964positive-occupancy steps per arm. R13
reduces episode weighted comfort sum by0.1083759615 versus R04; on17January
the reduction is0.1029010655. Against R09, the total comfort sum is lower by
0.3057976879, including0.2975448880 on17January. Episode weighted cost and
carbon sums also decrease versus R09. The R04 reward CSVs from the R09 and
R13 trials are byte-identical. These comparisons support the recovery
hypothesis on this development case; they do not prove generalization.
The sums are reward units, not temperature or energy units.

Portable metrics and CSV hashes: R13_RESULTS.json. M25 source/compile/hash
checks passed; the immutable GitHub copy matches local bytes. Kaggle remains
NOT_SUBMITTED while the Mac is locked. No new notebook is generated for the
result-only documentation update. Next: finish the already-frozen R14 trial
and compare its measured activation, comfort, plant cost and runtime.
