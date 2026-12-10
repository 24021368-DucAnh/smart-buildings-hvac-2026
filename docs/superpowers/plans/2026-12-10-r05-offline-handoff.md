# R05 offline audit, report and handoff

Design: [approved scope](../specs/2026-12-10-r05-offline-handoff-design.md).
User delegated choices within the A/B/C workflow. No new controller change.

- [x] Merge user-tested R05 into main at 4480f1b; retain default controller.
- [x] A: independent static controller/gateway review; document evidence gaps.
- [x] B: portable R05 audit with original package binding and rank-counter validation.
- [x] C: report generator with complete verified-input checks and future figures.
- [x] Root: source-bound manual unit-check runner and negative fixtures.
- [x] Final independent static review and M07 package; staged checks and feature-branch delivery recorded in Git.
- [ ] User: run new unit checks. No new tests were executed by Codex.
- [ ] User: download live trial summary/ZIP, audit, render, inspect figures.
- [ ] Team: review actual R05 result; release only after evidence supports it.

The running Kaggle package stays frozen. No runtime tests, simulator, server,
install, automatic Kaggle submission or hidden holdout run in this work.
See [handoff](../../../team/HANDOFF_20261210.md) for exact next commands.
