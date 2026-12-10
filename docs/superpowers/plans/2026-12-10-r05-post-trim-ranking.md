# R05 post-trim ranking implementation plan

> Use subagent-driven development or executing-plans. User runs all runtime checks.

Goal: experimental one-factor ranking improvement over verifiedR04, not promote
an untested controller. Spec: ../specs/2026-12-10-r05-post-trim-ranking-design.md.

- A: add rank_trim.py and focusedtests. KeepR04filesunchanged; disabledflagsparity;
  preservethermalvectors/weights/grid,priceposttrimfan beforeargmin+OFF.
- B: add newwrapper and boundedpairedentrypoint reusingoldstrictcore inrestoring
  context; pinnewmodules; R04/R05 keys; KEEP_R04; rank_changedactivationgate.
- C: optionalR05milestonebuilder mode(defaultR04unchanged), separateKaggleCPU
  researchpackager,guide/tests, noR05gainclaim. Freeze source beforebuilding.
- Root: static review/sourcechecks only; commitcandidatebranch; preparemanual
  unitcommands anduserKagglepair. RuntimechecksNOTRUN, noautomaticsubmit.

Constraints: originalR04/official/reward/lock/default unchanged;5x2x8640,
288preflightonly;1800sarm/14400total,1worker/thread,0retry,freshIDs,no partial
mean. Addsource-boundR05tests tosidecar withoutrewritingoriginalreceipts.
Experimentalrank change may alterSAT/recirc/ON/OFF and closedloopcomfort. Do not
infer gain fromlowerproxyfan cost, baseline.121%belongsR04vsR01only.
