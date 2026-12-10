# R05 offline audit and handoff design

The user authorized merging unit-tested R05 into main and independent work while
Kaggle runs. Main was fast-forwarded to 4480f1b. New utilities stay on
codex/r05-offline-handoff pending user-run checks. The live source is frozen.
Codex cannot observe the private trial. Runtime tests, installs, inference,
benchmarks and Kaggle submission remain user-only under AGENTS.md.

## Independent responsibilities

A reviews the frozen policy, runner and official gateway adapter. Findings must
distinguish controller risk from evidence-validation gaps. A does not modify the
running controller.

B adds audit_r05_results.py. The shared R04 auditor changes only by extracting
profile constants with original defaults. R05 binds a trusted local delivery
manifest, its notebook and source payload to the downloaded export. It reuses
the original assembly/scorer under restoring configuration contexts. No receipt
rewriting or dereferencing untrusted absolute paths. Producer-bound guards are
handled first. Both policies' trim counters and the candidate's rank counters
must satisfy exact integer/invariant checks. All six gates are checked against
recomputed results. Incomplete evidence has no mean; a complete negative trial
can be VERIFIED with KEEP_R04.

C adds report_r05_results.py. It accepts only complete verified R05 audits: five
locked cases, two policies, 8640 steps each, strict assembly and package/source/
arm hashes. Display means and decisions are recomputed from validated arm
metrics. It derives Markdown, portable JSON, two PNGs and an export manifest in
a fresh folder. Matplotlib uses Agg, saves and closes figures. It is not a new
reward scorer and must reject incomplete or inconsistent input before export.

Root adds a manual unit-check runner: fixed suites, before/after source hashes,
Git HEAD, JUnit/log hashes, timeout and error states. It clears inherited pytest
selection flags, rejects all-skipped/no-tests, and does not invoke benchmarks.
New fixtures are prepared, not executed by Codex. Static review cannot establish
runtime correctness; actual tool checks remain an explicit handoff task.

## Delivery and stopping

Version a submission notebook at this milestone. Same R05 executable-cell hash
means no new controller gain. Preserve historical notebooks, original nmindui
attribution and unknown human hours. Public Git contains portable code, fixtures
and docs, excluding datasets, raw receipts and private machine/account data.

Check shared usage limits at milestones. Avoid new delegations above 85% used;
stop and push a concrete handoff by about 90% used in the five-hour window when
observable. If independent work finishes earlier, hand off without consuming
quota merely to wait. Do not infer unavailable limits.
