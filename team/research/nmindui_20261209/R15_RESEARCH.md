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
