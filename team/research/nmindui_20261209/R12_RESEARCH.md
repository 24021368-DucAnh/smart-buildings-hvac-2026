# R12 — continuous economizer mixing points

## Question, alternatives and chosen test

R04 searches recirculation fractions0,0.25,0.50,0.70. In cooling, a fraction
between these can match the supply target without mechanical cooling or an
unnecessarily cold mixed-air stream. Options are a denser uniform grid, adding
analytic mixing breakpoints, or jointly optimizing all HVAC controls. R12 adds
breakpoints because it reuses the existing decision equations and bounds with
few additional candidates. It does not claim a global continuous optimum.

## Equations

For estimated return temperature R, outdoor temperature O, supply target S and
recirculation fraction r:

    mixed = r*R + (1-r)*O
    r_star = (S-O)/(R-O)

When0<r_star<0.70, this places mixed air exactly at an existing supply target.
For each original pressure and target S, retain the original candidates and add
this point unless its fraction already exists. When R and O coincide, skip the
new point. The dispatch grid is restored even if dispatch raises an error.

For fixed flow and supply, fan and chiller proxy costs are affine in r on each
side of mixed=S. The chiller term is air_conductance*max(mixed-S,0)/COP;
the fan term is flow*pressure*(2-r)/efficiency. Their competition explains why
an interior breakpoint or an endpoint can be best. Conductance, reheat and
comfort also change in the real dispatcher, so this argument does not prove
joint optimality. The existing objective selects among all old and new points.

R12 inherits R04's observer, target bands, water loop and pressure trim. It is
separate from R10/R11, with no implicit combination. Post-trim fan cost is still
not used in ranking; R05's failed experiment is preserved rather than silently
combined. No hidden simulator inputs or new observations are used.

## Sources and real-system limits

- Official local air_handler.py and pid_plus.py, PIDEconomizerPolicy, publish
  the same sensible mixed-air and fan/chiller breakeven equations.
- LBNL Buildings library, G36 economizer Controller.mo, read11/12/2026:
  https://github.com/lbl-srg/modelica-buildings/blob/master/Buildings/Controls/OBC/ASHRAE/G36/AHUs/MultiZone/VAV/Economizers/Controller.mo
  Documents ASHRAE G36 May2020 sections5.16.2.3,5.16.4–5.16.7 and separates
  outdoor-air minima, enable/freeze protection and damper modulation. This is
  a conceptual reference; its Modelica code is not copied into this candidate.
- The competition enforces70% recirculation, minimum running pressure and10%
  dampers. R12 preserves these. Real systems also require humidity/enthalpy,
  frost protection and calibrated airflow; this sensible-air model does not
  implement a field-ready G36 sequence or certify indoor-air quality.
- Upstream nmindui V2: PROVENANCE.json, Apache-2.0. New adaptation assisted by
  Codex. Human hours unknown.

## Verification and next step

Actual combined R11/R12/packaging checks:18passed,1skipped in1.02s. R12 checks
cover preservation of original rows, the mixing identity, bounds, selection of
an interior point in a synthetic case, restoration on exception, disabled
identity and notebook/local action equality. Optional nbformat check skipped.
No simulator or Kaggle score is established by these checks.

Package M24 and queue paired R04/R12 after R11. Five fixed cases,8640steps per
arm, one worker/thread, existing provenance/time budget and unchanged gates.
Report activation and physical comfort/cost/carbon separately. No holdout.
Kaggle NOT RUN at packaging.


## Resumed screening result — 11/12/2026

M33 reuses the unchanged R12 algorithm from clean committed source f157124.
Five focused checks passed in0.65s. Six full-length arms completed and were
audited: Fairbanks unchanged; Denver delta loss+8.916274897205999e-7 and
Phoenix+8.253330103494185e-7. Both changed cases exceed the1e-7 loss gate,
despite2439/2568selected new mixing plans. Stopped before completing Atlanta;
Singapore not run. No five-case mean, no global-inferiority claim, no submission.
The analytic mixing identity holds, but additional choices under the approximate
objective did not improve the measured total loss on these three cases.
See R12_RESULTS.json for metrics, provenance and the six-arm audit.
