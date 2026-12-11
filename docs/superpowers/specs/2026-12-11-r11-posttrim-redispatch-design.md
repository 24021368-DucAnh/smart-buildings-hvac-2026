# R11 post-trim airflow/coil redispatch

User delegates meaningful independent controller development toward0.00938 while R08 full runs. R09/R10 prestart pilots rejected; do not repeat preheat heuristics. Existing R04/R08/default controllers/packages and holdout remain frozen.

Source opportunity: R04 chooses a plan on a coarse pressure grid, then lowers pressure and opens dampers to preserve all zone flows. At that lower pressure the min-damper airflow floor can be lower. The original retained flow can therefore be unnecessary at floor-bound zones. R11 reruns the original dispatcher once at exactly the final R04 pressure/SAT/recirculation, then applies existing trim to its proposal. Only R04 plans that were actually trimmed are eligible; OFF and nontrimmed plans pass through.

Select proposal only if ON, same supply/setpoint/recirculation, pressure no greater, every zone conductance and requested coil no greater, every predicted zone miss no greater within1e-8, and modeled electric or requested heat strictly improves. This gives a same-state component comparison. Equal supply and smaller coil imply no greater water-loop pressure under the published R04 composition equation, but no future comfort/energy/return guarantee. Never equate requested heat with gas burned.

Evidence before implementation:48synthetic states,34monotone proxy improvements; separate39zone cases show up to2.18822%fuel-weighted watts reduction at identical inputs. Constructed examples are not real activation frequency or episode gain. Earlier27point cooling-grid prototype is preserved privately, not selected for this iteration; one fixed-point redispatch isolates the mechanism and costs less.

No new fitted/tuned controls, city IDs or future readings. Temporary grid arrays are restored with finally. Inherited R04 diagnostics describe the coarse reference computation, not all R11 actions; separate diagnostics account for the new proposal. Flag off must be exact R04, reset clears counters. At most one extra grid row, only on trimmed plans.

Pilot R04/R11 Fairbanks2016steps per arm,600s per arm/1200s total,1thread/worker,no retries; raw summary/CSV/source/input/child receipt reconciliation. If promising, test another climate and consider full5pairs8640 with original gates and available deadline budget. M21 stays experimental until full evidence. No automatic competition submission. Earlier17:30full cutoff was a conservative proposal; a new full launch must still fit14400s plus setup/audit before proposed23:00freeze and user23:59deadline.
