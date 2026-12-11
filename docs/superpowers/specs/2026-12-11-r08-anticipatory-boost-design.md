# R08 — Anticipate water-temperature decay before pump saturation

Goal remains actual Kaggle0.00938, not a smaller substitute. R08 is one unproven candidate on frozen R04, selected after R07 full KEEP_R04. User authorized autonomous A/B/C development; user runs all new runtime tests/experiments. No holdout, automatic upload or baseline mutation.

## Evidence and alternatives

R07 full activated2016steps yet raised mean loss0.0458462%; measured electricity cost+10.07494 vs gas−0.86882. Water pressure feasibility alone is not energy optimality. Raw telemetry shows Fairbanks occupied-global median zoneT294.088K against band294..297, and4.42% unweighted zone-steps below294: no evidence of a large margin to remove blindly. Those zone counts are not official occupied-zone comfort. Local original GIN LF hashes match raw run receipts.

Reject raising recirculation above0.7: public simulator and scenario GIN cap it at0.7. Reject arbitrary margin/comfort-weight sweep, city switches and posthoc window gating. Hydronic3% pressure slack trim is not selected as the sole route to1.47% total score improvement; its leverage is limited and no such total gain is established.

Chosen mechanism: R04 computes pressure from current measured waterT, then may set target332 while actual water is still hot. As water decays, the same planned coils can require pressure>9; R04 responds only then with boost350. R08 checks the *target's* nominal pressure requirement before that decay. This is lag-aware capacity protection, NOT an official-objective optimizer or measured pump attribution.

## Algorithm and interface

Create `anticipatory_boost.py`: `required_boost_target(coil,supply,baseline_target)` and `Team3AnticipatoryBoostPolicy(Team3FlowPreservingPressurePolicy)` with flag `anticipatory_boost_enabled=True`; name `team3_anticipatory_boost_r08`.

```text
Tneed = max_i [S_i + Q_i / (COIL_WK*sqrt(9/1.03))]
T08 = max(T04, clip(Tneed,332,350))
```

Only raise when heating, original target in332..350, Tneed>original and Tneed<=350. Required above350 is infeasible: retainR04, do not claim pressure9 guarantee. Idle/no demand/disabled/incomplete metadata retainR04. All groups/zones captured exactly once; alias/missing normalization fail closed and error counters reported. Decode/ceil through normalizer and native protobuffloat32. Count only effective native target increases. Do not lower baseline350 boost, alter boost_until/heat_clock, pump/AHU/VAV actions or current observer delivered-heat histories at the same state. Future trajectory may differ.

Contract: enabled flag1, decisions=steps; heating+idle+missing=decisions; raised+infeasible<=heating; errors0; target reduction0; finite max increase<=18K+1e-4; target sum/max consistent; max predicted pressure excess<=1e-9 for applied resets. Same nominal model, no safety/comfort/energy proof.

Analytical witness: current water350,S294,Q16000W gives pressure<9, so R04 can choose332; nominal pressure at332 exceeds9, while Tneed between332 and350. This is constructed same-load algebra, not an observed R04 event or gain.

## A/B/C and acceptance

A owns formula/capture/native direction/identity contracts and tests. B owns evaluator/runner/raw auditor with exact R04/R08 names, activation on raised_steps and anticipatory_boost_contract; keep original five pairs8640, gain>=0.001, each delta loss<=1e-7 and comfort<=1e-6, source pins. C owns CPU source snapshot and standalone competitionR08_M18 with license/notices, manual guide/delivery/source hashes.

Do not reduce full scope, loosen gates, change source of prior runs, claim runtime PASS, or replace best verified notebook before full evidence. Unit/smoke/full all NOT RUN at implementation. Existing R04/R07 source/packages immutable. Full results may reject R08 too: upward heating can increase gas, delay/coils can react and hidden buildings can differ. R04 is fallback, target0.00938 not promised.
