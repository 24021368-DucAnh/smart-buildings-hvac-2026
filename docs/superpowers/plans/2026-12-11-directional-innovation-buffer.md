# Directional innovation buffer implementation plan

User authorizes autonomous implementation and bounded DEV experiments; prior manual-run language is superseded for these runs. No competition submission or holdout access.

Spec: ../specs/2026-12-11-directional-innovation-buffer-design.md.

1. RED/GREEN tests of saved-innovation decomposition, startup/support/release isolation, invalid data, disabled identity/reset. Implement one R04 subclass with directional, symmetric_half and off modes.
2. Independent source review, then fixed three-arm accounting/activation runner; verify loss decomposition and rejection gates with meaningful synthetic checks.
3. Freeze all source in Git; one Fairbanks2016×3 screen, 600s/arm and1800s total, one worker/thread, no retries. Source/input pins, exact CSV cadence/occupancy, finite actions and zero guards required. Preserve failed outputs.
4. Audit independently. Apply original design gates without adjustment. Only a pass permits Atlanta; only both screens and budget permit full. A failure stops runtime for this candidate.
5. Preserve exact run source and private raw evidence, publish sanitized aggregate results and attribution, versioned experimental notebook if predictions change. Keep R04 selected until actual promotion evidence. Update existing dossier if accessible; no duplicate root. AI assistance disclosed, person-hours unknown.

Completed:77focusedchecks and independent reviews; Fairbanks STOP_NO_PROMOTION. OriginalFAILEDroundoff plus continuation disclosed, no armretry. Atlanta/full NOTRUN_GATE_FAILED. M35 archive only; KEEP_R04.
