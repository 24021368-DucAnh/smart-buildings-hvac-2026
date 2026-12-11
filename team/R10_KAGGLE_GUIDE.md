# R10 — mass-aware heating prestart experiment

R04 remains baseline. R10 uses the inherited observer's smoothed temperature history to veto some air-only R09 prestart delays. This is an estimated thermal-memory proxy, not a measured structural temperature or a guarantee. Only scheduled pre-comfort lower targets may relax; actual future comfort/actions can differ.

The Fairbanks2016 pilot is integrity-reconciled and REJECTED: loss worse0.79763% than R04. Do not start a full R10 run or treat M20 as a recommended submission. Check `team/report/R09_R10_RESULTS_20261211.md` for its final disposition before running or submitting anything. A pilot cannot replace full five pairs8640; do not infer0.00938 from it. The earlier R09 pilot was rejected.

Two distinct artifacts:

- `Team3_R10_M20_20261211.ipynb`: self-contained experimental competition notebook, CPU/Internet OFF, official competition inputs. Never auto-submitted by the builder. Check the accompanying status/reference before choosing to submit.
- `kaggle-r10-cpu.ipynb` and `r10-source.zip.bin`: research comparison, CPU None/Internet ON, private source Dataset attached; `MODE=full` runs R04/R10, five pairs at8640. Save Version/Run All, then download `r10-summary.json` and `r10-results.zip` for raw audit. Do not upload this comparison notebook as the competition policy.

Builders require a clean committed numerical source and fresh output directory. `python -B -m team_tools.build_r10_milestone --output artifacts/my-new-r10-milestone`; `python -B -m team_tools.build_kaggle_r10_cpu --output artifacts/my-new-r10-cpu`. These commands package only, without evaluating, uploading or submitting.

Full research audit: `python -B -m team_tools.audit_r10_results --help` uses exact downloaded summary/results plus original source payload/manifest. Preserve the source snapshot used by the run. Original gain/comfort/provenance/activation gates remain mandatory. R04 fallback stays available.
