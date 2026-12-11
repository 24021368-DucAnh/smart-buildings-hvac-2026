# R09 zonal heating prestart — isolated experiment

User asks for meaningful controller development toward0.00938 while R08 full runs. Routine implementation choices and bounded local experiments are delegated. This is a new optional R04 subclass, not an edit to R04/R08/defaults or their frozen Kaggle package.

Evidence: audited old R04 gas-loss accounting puts23.98% of Fairbanks gas loss in the weekday3h calendar window before comfort starts. This is not proof of waste. Current `_targets` uses the maximum zone gap to engage preheat building-wide; warm zones then receive comfort lower targets too.

Chosen mechanism: retain the inherited global prestart and ramp, but compute each zone's lead from its own current gap using the same inherited formula/constants and learned lead_scale. If a zone's own lead has not started, relax only its heating lower target toward the inherited idle lower target. Never raise a lower target, change the cooling upper target, modify scheduled comfort-mode target logic or change the last30min before start (inherited minimum lead0.5h). Hot zones needing precooling retain the baseline. No future readings, city IDs, training fit or new tuning constants.

Alternatives rejected for this iteration: blind comfort-margin reduction (risk; occupied temperatures already close to lower band), more water target tuning (plant-only experiment shows limited/negative greedy results), another R04/R08 run (duplicate). Risk: postponing heat can increase morning shortfall and alter all future trajectories even with occupied target logic unchanged.

Pilot: R04 vs R09, Fairbanks2016steps/arm, one process/thread,600s/arm and1200s total, no retries. Report PILOT_ONLY; never substitute this for full5pairs×8640 or promotion gates. Require zero guards/errors, activation, same inputs/source and finite aligned reward/components. Stop candidate progression for clear comfort or total-loss regression. If promising, package actual changed controller as M19 experimental notebook plus CPU full comparison; R04 remains release fallback.

Files: new `zonal_prestart.py`, evaluator/runner/pilot modules and focused tests. Reuse pinned notebook bootstrap/adapter to package, with executable-cell replay checks. No official simulator/reward or existing controller edits. Source/AI attribution, Notion/log/git updated; no promised score.

Final: pilot rejected; no full progression. Per standing user request for milestone files, package only a conspicuously RESEARCH_ONLY_PILOT_REJECTED archival notebook, not a promoted submission.
