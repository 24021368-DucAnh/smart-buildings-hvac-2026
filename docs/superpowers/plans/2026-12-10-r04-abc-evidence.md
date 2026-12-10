# R04 A/B/C evidence completion plan

Goal: complete the already approved A/B/C work without changing controller behavior or running new experiments. User will run Kaggle/local/Ollama commands when needed. Do not run benchmarks, training, package installs or unit suites in this work phase; prepare commands/tests and mark them NOT RUN. Lightweight static/code/data inspection is allowed.

A: independent readable physical proof and edge/normalization/actuator limitations; extend verification only where a concrete untested physical risk exists, no policy changes. Own A_FLOW_VERIFICATION.md and optional tests/test_r04_flow_system_invariants.py.
B: offline importer/auditor for Kaggle results ZIP + summary + known source payload, reuse official scoring/component methods, fail closed on incomplete/mismatched/tampered evidence. Never execute evaluator, trust archived absolute paths, rewrite original receipts, fabricate mean or release. Own team_tools/audit_r04_results.py, tests/test_audit_r04_results.py and team/R04_RESULTS_AUDIT_GUIDE.md. Include fixtures and manual test command. Raw summary/results are not provided yet, so audit NOT RUN.
C: student-readable provisional results report and portable displayed-value JSON using supplied executed notebook only. Separate eight-decimal displayed values from raw precision, absent components null, no release/ML novelty/statistical claim. Reuse existing plot image from notebook (no local experiment) if useful, inspect it. Own research/nmindui_20261209/R04_RESULTS.md/.json and optional existing-output PNG. Raw audit PENDING. Do not edit A/B files.

Root: reconcile interfaces, static review, update team plan/current tasks, give user one bounded manual validation command and request existing Kaggle outputs (no rerun). Preserve main; work on feature branch codex/r04-abc-evidence. Code is AI-assisted; do not infer human hours or signoff. No automatic notebook default/release/Kaggle submit.


User steering: every development milestone must include a versioned real
leaderboard notebook for manual submission, not just the CPU comparison notebook.
Add builder + milestone log; first R04_M01 snapshot uses unchanged candidate
controller, exact R01 official inference handshake and embedded sources. CPU,
InternetOFF, no installers/payload/Git at inference, no automatic submit. Clearly
mark docs/tests-only snapshots as samecontrolhash, no new predicted gain. Respect
quota shown in Kaggle UI. All runtime validation remains user-run.
