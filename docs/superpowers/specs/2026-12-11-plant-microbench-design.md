# Independent plant research while R08 full runs

User asks for useful independent research/simulation rather than waiting. Existing authorization permits bounded local experiments; controller/package freeze and no duplicate full remain in force. Prior instruction delegates routine implementation choices, so this offline study proceeds without another design approval round.

Question: for identical synthetic delivered coil heat, when does reducing tank temperature save or waste combined gas/pump energy? Is a fixed pressure threshold an economic optimum?

Alternatives considered: another building rollout (duplicates pending evidence); blindly change gas proxy/margin (unjustified and changes controller); isolate the published Boiler/HotWaterSystem/WaterPump classes (selected, seconds rather than hours, explicitly not a control score).

Use official classes unchanged, defaults matching the published plant configuration: tank 1.5 m3, heating 0.5 K/min, pump efficiency .98, header resistance zero, valve Kv .108 m3/h, dt300 s. Only synthetic exogenous coils/supply/ambient are used. No scenario IDs, private simulator state or future features are added to inference.

Static frontier uses pump electricity plus boiler standing loss and identical useful coil heat. Dynamic profiles use actual burner energy and storage balance. All variants receive the same initial temperature and a common final 16-step segment with setpoint350 and zero draw; require identical terminal temperature. Report both gas as billed and storage-corrected energy. Any unmet requested heat invalidates an energy-saving comparison. Never treat initial tank discharge as free gas saving.

Hypotheses, fixed before runs: higher water reduces pump at fixed heat; low-load standby can favor lower water; the optimum depends on load and fuel weights rather than always being pressure9. Synthetic conditions do not establish real-episode frequency, comfort or leaderboard gain.

Deliverable: standalone tool/tests, small source-bound synthetic results and explanation for A/B/C, existing Notion/log/git updated. No R09 controller, new leaderboard notebook, release, holdout, data fitting or additional full run. R04 remains baseline and R08/M18 stay byte-for-byte unchanged.
