# R16 — economic water reset on the R15 incumbent

R15 has the best aggregate mean in the completed new development comparisons:
0.011270682375057125, 0.4099859570% below its paired R04. Its Phoenix/Atlanta
loss gates still fail, so this is a research incumbent, not a default release.

Alternatives are to retain R15, first test water on the older R04, or compare
water directly on R15. R16 chooses the third to measure the incremental effect
on the current candidate. No standalone R11 result is assumed. The R11 pump/
boiler reset is reused unchanged; a full tank MPC is deferred because it needs
new state/demand estimation.

The inherited scalar objective is J(T)=1.9*Ppump(T)+UA*(T-T_R04). Increasing
water temperature can reduce the pressure/flow needed for coil duty, but costs
tank heat and standing loss. The existing algorithm searches a pressure-
feasible upward interval and retains its target until the inherited idle
timeout. R11_RESEARCH.md records the public physical equations and priors.

Implementation: compose EconomicWaterPolicy before RecoveredPulsePolicy. The
water layer calls the full R15 decision exactly once and then changes only the
water target. Cooperative reset/diagnostics include all parent states. Tests
must prove disabled-water identity to R15, one learner update per real call,
water-only instantaneous action scope, retained recovery/pulse mechanisms and
embedded/local equality under an active reset. Extend the existing evaluator,
bounded runner and notebook builder; do not copy or modify parent equations.

Freeze source and M30 before comparing R15/R16 on the same five DEV-SMALL
cases, 8640 steps per arm, one worker/thread. Keep the established numerical
gates: mean reduction at least 0.1%, each total-loss delta <=1e-7, each comfort
delta <=1e-6, valid provenance, no guarded steps, and new water activation.
KEEP_R15 is the research comparison verdict if these gates fail; it does not
replace the historical R04 release decision. No frozen holdout.

The steady objective omits tank charging and future demand, fixes the
electricity/gas coefficient, and assumes published pump/tank defaults. Water
feedback can alter R15's subsequent AHU plans and learning. Separate parent
results are not evidence for the combined controller. Source attribution and
Apache-2.0 provenance are inherited; integration, tests and packaging are
AI-assisted. Human hours unknown. Simulator and Kaggle NOT RUN at design.


## Kết quả đã audit

VERIFIED_PARTIAL: bốn arm, hai khí hậu, mỗi arm 8640 bước. Fairbanks giảm
loss 1.8606976649002127e-5 nhưng carbon tăng; Denver tăng loss
1.5641880050107707e-6, vượt gate 1e-7. Dừng sớm và loại bản R16 này.
Không có mean đủ năm ca; xem R16_RESULTS.json. Review source/package PASS
không thay thế kết quả điều khiển. Kaggle NOT_SUBMITTED.
