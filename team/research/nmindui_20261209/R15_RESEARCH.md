# R15 — recovery preheat and occupied two-step planning

R13 full DEV-SMALL reduces mean loss0.3045173%, with an Atlanta regression
that fails the original per-case gate. R14's first full pairs show no selected
pulse in Fairbanks and44selected plans in Denver; Denver loss decreases by
6.2079470047e-5, mostly comfort. R14 is not yet a full-suite result.

Alternatives are to retain R04, submit R13 alone, or test the combination.
R15 tests the combination because the direct interventions occur in different
schedule periods. Their learned states and thermal trajectories still interact;
individual gains must not be added or used as evidence for the combination.

Implementation plan: reuse both cooperative subclasses. Target/reset order is
R14 -> R13 -> R09 -> R04; dispatch remains R14 plus R04 selected-plan trim.
No copies of thermal equations, new learner updates, dependencies or simulator
changes. Add the matching evaluator/runner and extend the existing notebook
builder. Prove each single-feature ablation matches its parent in actions and
core learner state, both mechanisms operate in one instance, failure restores
the preheat ceiling, and embedded/local policies agree. Then freeze source,
package M29 and run paired R04/R15 with the existing five-case8640-step protocol
and unchanged gates. Prioritize this source-bound combination after R14; defer
R11/R12 if the05:04UTC deadline leaves insufficient budget.

Retain limitations from R13_RESEARCH.md and R14_RESEARCH.md: uncertain mass
estimates, one-time-constant recovery ceiling, ten-minute restricted lookahead,
constant predicted weather/load, approximate shared-pump energy and omitted
tank charging. Neither temperature feasibility nor proxy saving certifies
future comfort or Kaggle gain. Sources and Apache-2.0 attribution are inherited
from those notes and PROVENANCE.json. Composition, tests and packaging are
AI-assisted; human hours unknown. Simulator and Kaggle NOT RUN at design.


Software check:12passed,1skipped in1.26s. The skipped optional notebook
schema requires nbformat; embedded/local code parity did run. Three initial
fixture cases incorrectly assumed time-feature columns; they now exercise the
fixture's actual fallback clock. No controller change was used to fix them.
Ablation replay covers128synthetic calls over two resets for each parent,
including core learner arrays and byte-identical encoded actions. Both
mechanisms also activate within one instance. Parent controller files match
bc8f06a byte-for-byte. Evaluator CLI help/import completed successfully.
R13 full evidence is at
https://github.com/24021368-DucAnh/smart-buildings-hvac-2026/blob/233661abe78972f20bc6cf981d906519252ce8c2/team/research/nmindui_20261209/R13_RESULTS.json .


## Full result — 11/12/2026

VERIFIED_FULL, run r15-full-20261211-01 at a8ccb8f. All ten arms completed
8640 steps; one worker, wall time 3276.01 s. The last arm finished at
04:28:16 UTC, before the 05:04 UTC sprint deadline. The source-bound audit
verified 319 numerical pins, exact inputs and runtime, all ten artifact
bindings, finite reward CSVs, and full-suite arithmetic. No guarded fallback.
The R04 reward CSVs match the R13 trial byte for byte in all five cases.

Mean loss: R04 = 0.011317080817151976; R15 = 0.011270682375057125.
Relative reduction: 0.4099859570%. Mean weighted comfort delta:
-1.5064362101e-5. The controller selected 113 pulses and used 12 recovery
preheat steps. Both feature-activation gates and every comfort gate pass.
Phoenix loss increases by 2.4348653424e-6 and Atlanta by 8.5590782301e-7,
so the original per-case total-loss gate fails. Its verdict remains KEEP_R04.

R15 has the lowest aggregate mean among the completed R09/R10/R13/R14/R15
development comparisons. It is the priority candidate for an exploratory
Kaggle score, not an automatically promoted or Kaggle-verified controller.
Summed measured energy cost across the five scenario episodes decreases
17.0404658893, and carbon decreases 88.7756962571 in the official exported
units. These are scenario totals, not a forecast annual saving.

M29 remains unchanged. Current source, embedded cells, compilation, control
hash, notebook hash and the immutable GitHub bytes were rechecked.
R15_RESULTS.json contains the portable metrics and artifact hashes. Kaggle
is NOT_SUBMITTED by this sprint agent; no new leaderboard result is claimed.
The queued R11/R12 runs have no launch logs or reports and were not restarted
after the deadline. Further runtime work requires a new time window.
