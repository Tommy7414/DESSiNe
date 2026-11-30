# DM annotation and layout verification

The actual DM application now preserves labels after each live axes clear and renders all nine final panels with population legends, panel titles, model-voltage units, firing-rate units and time labels. Recorded stimulus onset, qualifying prefix crossings, the online acceptance chunk endpoint and actual input offset remain distinct from the final 30-ms-smoothed readout. A missing online acceptance does not acquire a marker from a later-smoothed crossing. Both qualifying populations are retained if the existing stop condition is met by both. Model equations, thresholds, above-threshold sample counts and final classification logic were not changed. Main and trial window titles include the package version.

The final trial dialog uses a screen-bounded window and a scrollable plot container. Its original form plus 600-pixel plot previously overflowed an 800-pixel-high window; an exported figure alone did not reveal the inaccessible footer. The new regression checks the actual widget geometry and access to the canvas bottom. On small screens, scroll to inspect the remaining panels and event legend without forcing a window larger than the display.

- `tests-before.log`: five intended annotation/layout assertions fail on the preceding implementation.
- `layout-before.log`: reproduces the separate canvas overflow (859-pixel canvas bottom in an 800-pixel dialog).
- `tests-after.log`: all six focused regressions pass. The parent runs the whole suite after the shared source freeze.
- `verify_dm_gui.py`: executes the actual Qt GUI on deterministic recorded-rate fixtures and a bounded real Brian2 trial; exports live phase views, final views and actual monitors.
- `verification.json`: real-run parameters/events, source identities and image/data hashes. The real trial used seed 20261130, E4/I3 per side, NSE8, 40-ms background, at most 200-ms stimulus, 0.006 model-unit amplitude, 51.2% evidence and a 60-Hz threshold. It stopped at 80 ms and completed 580 ms with the existing 500-ms continuation. The retained prefix first crossed in E_R at 46.7 ms. The unchanged final 30-ms classifier reported no decision, demonstrating why the final readout must not replace the accepted-prefix event.
- `bounded_actual_monitors.npz`: finite rate, membrane and spike arrays from that one real trial.
- `recheck_layout.py` and `layout-verification.json`: replay those saved arrays in the final scrollable GUI without another stochastic simulation. Reconstructing the earlier DM source hash proves that only constructor/layout code changed after the real trial; plot/annotation and model sources are unchanged.
- `actual-final-nine-panels.png`: final complete figure exported from the recorded real trial.
- `actual-final-window-top.png` / `actual-final-window.png`: actual offscreen Qt viewport at the top / bottom scroll positions. The latter confirms the complete event legend is visible on the 800-by-600 available display.

These are bounded software/GUI checks, not a scientific benchmark, convergence result or native packaged-app verification. The parent owns the final whole-suite test, original-project installation and both PyInstaller builds.

## Final lifecycle follow-up

`lifecycle-before.log` records three failing regressions for a second Start reusing monitor history, nested Start/Reset during Qt event processing, and exception cleanup. `lifecycle-after.log` records all nine DM regressions passing. The real Qt timer callback attempts both actions while the first trial is active.

The public run wrapper disables both buttons and rejects reentry while running. After any attempted trial, including an exception, Reset is enabled and Start remains disabled until a successful explicit Reset Network. The model is not automatically reset. `lifecycle-verification.json` records the final source hashes and proves that the complete trial-body AST is identical to the previously installed body after its method-name normalization; timing, threshold, input and classifier statements are unchanged. This follow-up supersedes earlier DM source hashes for the final build. No additional stochastic trial was needed for these UI lifecycle gates.
