# R04 Flow-Preserving AHU Pressure Trim Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** Phát triển một can thiệp có attribution rõ và đo đủ R01/R04 từngca.
**Architecture:** R04 subclass R01, chỉ giảm pressure và tăng mọi damper tương ứng.
Runner reuse B02 và strict assembler, không viết lại simulator/reward/scorer.
**Tech Stack:** Python3.12, NumPy2.0.2, pytest, packages theo uv.lock.
**Spec:** [Protocol khóa](../specs/2026-12-10-nmindui-pressure-trim-design.md).

## Global Constraints

- Giữ R01/official simulator/reward/lockfile/holdout nguyên vẹn.
- Một can thiệp, current/past obs+metadata only; không tháng/ngàyẩn, API haytuning.
- Action float32/int32; range đúng; reset/fresh; flow rtol2e-6,atol1e-8m3/s.
- Budget full14400s,1800s/case,1worker/thread,0retry; smoke288,full8640.
- R01/R04 cùng frozenSHA, exact5ca, source/input pins, output mới, giữ failedruns.
- Gate: mean gain>=0.1%, case total regression<=1e-7, case comfort increase<=1e-6;
  no guardedsteps, activation>0. Không đổi default/release/Kaggle trước evidence.

## Review Focus

1. Chỉ active-zone preservation làm đổi return/coil: test mọizone (Task1).
2. Float32encode/floor làm mất invariance: actualVAV equation + encoded tests (Task1).
3. Parent init/reset/fallback state: fresh/reset and disabled bit parity (Task1).
4. Wrapper policy.name khác key, missing diagnostics: result-path contract (Task2).
5. Partial/source drift/timeout dẫn mean giả: exact receipts and tests (Task2).

### Task 1: Pure trim, R04 policy và kiểm chứng vật lý

**Files:** Create team/research/nmindui_20261209/pressure_trim.py;
tests/test_nmindui_pressure_trim.py. Không sửa original/policy.py/__init__.
**Consumes:** R01 super._dispatch plan, public PRESSURE_FLOOR and VAV/Fan equations.
**Produces:** trim_pressure(...) and Team3FlowPreservingPressurePolicy theo spec.

- [ ] Viết test helper P800,d[.2,.5]=>P200,d[.4,1]; lưuinput nguyên;
  copyarray, flow mỗi zone giữ, positive fan delta. P200/maxd1/OFF no-op.
- [ ] Test invalid pressure/dampers finite/range và unit m3/s; chạy RED trước code.
- [ ] Implement purehelper và subclass override_dispatch (sửa2field plan copy).
- [ ] Test enabled vs disabled; flagoff exact R01 trên nhiều bước; reset/fresh,
  badobs fallback;1AHU và multi-AHU; metadata normalizers khác và pump slot giữ.
- [ ] Test encoded float32 flow soactualVAV computation within specified tolerances;
  returnmix/coil/miss/conductance giữ; không assert bitexact khác trajectory.
- [ ] Counters reset an toàn khi constructor parent gọi reset; report modeledWh.
- [ ] Run focused tests +13nmindui tests, fullpytest một lần; selfreview, commit.

### Task 2: B02 wrapper, paired runner và report component

**Files:** Create team/evaluate_nmindui.py, team_tools/run_nmindui_pressure.py,
tests/test_nmindui_pressure_runner.py. Không đổi B02/assembler source nếu không cần.
**Consumes:** R01/R04 classes, run_batch, assemble_benchmark.assemble, manifest.
**Produces:** CLI --steps288|8640 --scenario optional --experiment-prefix NAME
--timeout-seconds1800 --max-wall-seconds14400; onlyfixed2policies/dev_small.

- [ ] Tests first: fixedroster, unique IDs, safe prefix<=48, refuseexistingoutput,
  invalidargs, source/manifest drift, fail/timeout/budget/noaggregate onpartial.
- [ ] Wrapper POLICY_MAP keys exactnames; constructor-only diagnostic wrappers
  capture instances; at process exit write JSON to parent-provided artifactpath.
  No action override for tracing. Baseline andcandidate same instrumentation.
- [ ] Driver stageoutput artifacts/nmindui-pressure/PREFIX, child runID PREFIX-001;
  scenario outer/baseline+candidate adjacent. Set rb.EVALUATOR_BOOTSTRAP to wrapper;
  use artifacts registry; restore modified rb globals/environment in finally.
- [ ] Freeze rb.numeric_source_pin plus research allpy, wrapper,driver and lockfile
  bytehashes; rb source-pin wrapper adds them to each receipt. Verify before/after
  eachjob and end. Require no uncommitted relevant numerical files beforefull.
- [ ] Check successfulchild diagnostics exist, expected policy, guardedsteps0;
  pin helper/wrappername and bootstrap exact. Keep failed receipt; no retries.
- [ ] Afterfull exact10arm, prevalidate every source/input/diag pin then reuse strict
  assemble with current frozenSHA and canonicalconfig hashes. No fabricated legacy.
- [ ] Export percase return/loss + weighted comfort/cost/carbon from officialsummary;
  sumcomponents mustmatch abs(return/steps) on per-step scale within1e-8 absolute +1e-10relative tolerance.
  Model saved fanWh separate from measured totalcost/carbon.
- [ ] Driver outputs driver.json,index.json,assembled.json,report.json; partial
  status never mean. Gate eligibility per spec, notautomaticmerge/release.
- [ ] Tests include wrapper names/bootstrap, cleanupglobals, missingdiag, wrongpins,
  duplicate/missing/wronghorizon/NaN, and all10complete path using small fixtures.
- [ ] Focused tests, fullpytest once; selfreview, commit experimentalfiles.

### Task 3: Review, activation, full pairs, evidence và quyết định

**Files:** team/research/nmindui_20261209/R04_RESULTS.json/.md;
team/README.md,team/PROJECT_KNOWLEDGE.md (decision/results only).

- [ ] Independent review Task1/2; allfindings fixed beforefreeze. Source commitclean.
- [ ] Smoke288 Fairbanks/Denver/Phoenix, botharms; confirm activation vs zero/tiny opportunity.
- [ ] If all3 valid smoke have noactivation, execute only predeclared Denver8640 diagnosticpair (1200s/arm,2400s total); no suite mean, no retries.
- [ ] If activation gate passes in smoke or that diagnosticprobe, run full10arms onexactmanifest; monitor samebudget,
  no code edits duringbatch. Technicalfailure preservesrun and no suiteclaim.
- [ ] If gates fail, KEEP_R01; if gates pass, ELIGIBLE_DEV_SMALL_REVIEW only, noKaggle.
- [ ] Table5cases baseline/candidate/delta/relative/comfort/cost/carbon; mean/worst;
  two actual charts, contribution/source/AI/runtime/limitations ledger. No rawpayload
  or internalmachinepaths public. Results to be student-readable, not finalreport.
- [ ] Fresh source-only tests ininstalledenv; stageddiff review; commitportableevidence.
- [ ] Final communicate actualpercase, scope/noholdout/noKaggle and branchstate.

## Execution decisions

User explicitly delegated choosing improvement and running comparison; do not pause
again for routine design approval. The user-selected independent checkout is isolated from
main and the old dirty HeatTrim workspace. No publicpush or
merge is implied by this protocol. Computation and researchcode are authorized.
