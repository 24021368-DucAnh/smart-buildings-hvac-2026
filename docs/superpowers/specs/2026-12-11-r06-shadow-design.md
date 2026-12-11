# R06 shadow diagnostics

User approved the shadow approach on 11/12/2026: explain R06 rejections and downstream pump effects while keeping R04 actions. Implement inline in the existing isolated worktree; preserve all frozen controller, evaluator, gate and benchmark payload files.

## Chosen approach

Wrap an instrumented R04 and a separate unmodified R04 reference. Both receive independent copies of each observation. Compare action arrays exactly at every step before returning the authoritative R04 action. An observational subclass calls the original R04 dispatch first and returns that exact plan. A disposable R06 probe reads copied controller fields and copied dispatch inputs; it calls the frozen R06 selector and records arrays without changing its winner. Shadow errors are recorded, never used to select an action; any diagnostic error, fallback, incomplete collection or identity mismatch prevents a successful receipt.

An alternative was returning the native winner from an R05 dispatcher. Rejected because that would substitute an implementation for the authoritative R04 dispatcher. Adding another pump guard was also rejected: it does not explain zero activation.

## Diagnostic contract

For all ranked decisions, aggregate native/OFF, unrestricted and R06 winners, strict-improvement counts, component rejection reasons and their overlap. Preserve exact <= and tie-floor semantics of R06; report magnitudes and zone indices for saved examples. Count grid rows separately from decision-level proposals. Save reference, unrestricted, R06-selected and stable top-K proxy rows, bounded by a first-N informative-decision sample cap. Aggregates continue after the sample cap.

After all AHUs have returned their actual R04 plans, compute baseline global pump command with the frozen composition formula. Substitute one alternative AHU at a time, leaving every other AHU on R04. Record global pressure delta, threshold crossing and whether water-slot metadata exists. These are same-state formula counterfactuals, not physical energy, actual boost execution or trajectory predictions. No simulated reward gain claim.

## Delivery

CLI defaults to one known dev_small case, 288 steps, one child process/thread, 900-second per-case timeout and 3600-second total simulation budget. Allow five fixed cases and up to 2016 steps for diagnosis; no holdout or full benchmark modes. Fresh output directory only. Preserve failed/timeout outputs and write status continuously after each case. Export bounded JSONL, summary JSON, source/input/runtime pins, log and results ZIP. Run the official evaluator in a child process with staged scenario assets; never write metadata into original scenario folders.

Package a frozen source archive, exact local commands and a CPU Kaggle notebook using the existing Python 3.12/uv setup helper. Do not generate a new leaderboard notebook: prediction code is unchanged. Dataset/source archive stays in ignored artifacts, not Git. Setup has a separate notebook-level time allowance; simulator execution uses the explicit CLI budget.

## Validation and ownership

Write tests before implementation: component/overlap/tie/OFF logic, actual frozen selector agreement, whole-building pump masking, action identity over multiple observations, observation nonmutation, error containment, cap/aggregate behavior, fresh outputs/CLI bounds and portable packaging. User runs tests and runtime diagnostics per AGENTS.md; RED/GREEN execution by agent is explicitly deferred. Perform AST/hash/package checks and independent static review before pushing. Mark runtime checks NOT RUN until received.

A: grid/tradeoffs and reason schema. B: collection/identity/provenance. C: global pump composition and delivery/report. Codex assists implementation/tests/docs; no human hours or score effect inferred.
