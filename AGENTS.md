# Project working knowledge

Read `team/README.md`, `team/PROJECT_KNOWLEDGE.md`, and the task-specific plan
before changes. This repo extends the official Smart Buildings starter kit.
Preserve LICENSE/NOTICE and official simulator/reward/evaluator code.

- Keep evidence statuses explicit: VERIFIED, FAILED, INTERRUPTED, NOT RUN.
  A passed unit test is not a Kaggle submission or human G1 approval.
- Record source URL, revision, license and whether code is inherited, adapted,
  newly AI-assisted, or human-authored. Do not infer other members' AI usage.
- Record wall time and measured CPU separately. Person-hours remain unknown
  unless the member supplies a real work log. Never infer hours from commits.
- Use metadata for variable building dimensions. No hidden IDs/future sensors or
  simulator internals in inference features. Preprocessing/model fit is train-only.
- A owns VAV continuous; B owns data/evaluation and AHU/pump discrete; C owns
  plant continuous/composition/submission. Respect write ownership and flag-off
  identity. Research models are not enabled controllers by default.
- Smoke is 288 steps for workflow. Control scores require all declared scenarios
  at 8640 steps, exact membership, finite rewards and verified provenance.
- Start with one worker/thread, measure runtime, set a budget, preserve failed
  runs, never overwrite run IDs. Frozen holdout stays closed without team decision.
- Public Git contains portable code/docs/tests/small evidence. Keep datasets,
  model binaries, raw logs/receipts, secrets and internal machine paths local.
- Before delivery: meaningful tests, fresh-clone check without generated data,
  source/AI/time disclosure, independent technical review and staged diff review.
  Respect repository protection; never bypass required reviewers/checks.
- On 26/11/2026 the user explicitly authorized merging verified B work in this
  delivery. That authorization supersedes earlier session no-push notes; it does
  not authorize Kaggle submission, holdout opening or signing G1 for A/C.
- Update the project knowledge and portable evidence when a result/decision
  changes; preserve immutable historical receipts and distinguish superseded runs.

## Working agreement — 10/12/2026

- User runs new Kaggle/local/Ollama experiments and new runtime tests when given
  exact commands and purpose. Do not start benchmarks, training, installations,
  inference servers or test suites automatically. Static inspection/parsing and
  packaging already-authorized artifacts are allowed. Mark unexecuted tests NOT RUN.
- At each development milestone, provide a versioned Kaggle leaderboard notebook
  plus a short change record/control-source hash for the user to submit manually.
  Distinguish it from the CPU research/benchmark notebook. If only docs/tests/audit
  changed, state that prediction code/hash is unchanged; do not claim a new gain.
  No automatic Kaggle upload/submit; obey the account's displayed submission quota.
- Keep source/AI attribution and execution/release status accurate. Research loss
  improvements are not leaderboard scores or human release approval.

- While the user is away, independent offline tooling/review/docs may proceed.
  Preserve the frozen Kaggle experiment and manual-run rule. The earlier request
  to stop near 10% remaining in the five-hour window was explicitly revoked by
  the user on 10/12/2026; continue authorized work to completion rather than
  stopping at that threshold. Never infer unavailable quota or publish account
  identifiers in Git. The revocation does not authorize automatic runtime tests,
  training, benchmarks, installations, holdout access or Kaggle submission.

- User instruction — 10/12/2026: after each completed task, append a concise
  history entry to team/DEVELOPMENT_LOG.md with purpose, changed files/revision,
  validation source and execution status, demonstrated score effect, and next
  step. Preserve prior entries. Separate software checks, DEV-SMALL and Kaggle
  leaderboard evidence; never invent gain, authorship or human hours.

- User instruction — 10/12/2026: keep the existing Notion B dossier current
  after later work/results; update affected explanations, architecture diagrams,
  code references and evidence/status, retaining dated history. Reuse the same
  private root (navigation in local ignored Notion manifests), do not create a
  duplicate root or change sharing without instruction.


## User authorization update — 11/12/2026

- User now permits the agent to run necessary local tests/experiments when the
  user has not done so, with bounded original budgets and no duplicate runs.
  This supersedes the 10/12 manual-only rule for that scope. Record exact source,
  execution and results; do not infer a run from permission or intent.
- User also permits future Kaggle uploads. For the current R08 full comparison,
  the user chose to upload/run Kaggle themselves; do not launch a duplicate local
  full run. Future research uploads/runs may use available authorized tools and
  account access. Competition submission/release still needs its own explicit
  instruction; do not infer it from permission to upload a research notebook.
- User requested fewer chat updates because commands were getting buried.
  Group actionable instructions in one message; report meaningful results,
  failures or required action rather than routine polling narration.
