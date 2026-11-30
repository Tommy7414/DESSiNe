# Figure 7 revision: a traceable DM demonstration

This is a **new illustrative replacement**, not recovered data for the submitted
Figure 7 and not an author-confirmed research condition. The historical
[figure mapping](figure_data_mapping.md) remains `awaiting_author`. One trial was
run with the existing `DESSiNe_DM.RunningTrialDialog.run_trial` method, recording
its actual monitors and event times. No neuron equations, weights, decision rule
or simulation continuation was changed.

## Declared configuration and result

| Item | Recorded value |
| --- | --- |
| Populations | Each E = 60, each I = 50, NSE = 280; top-down off. |
| Connectivity | gammaEE = 1.2; gammaEI = gammaIE = gammaII = 0. These are the actual DM GUI defaults, distinct from core defaults or historical figure legends. |
| Unused control settings | n_Ctr = 250, S = 0.3, R = 1; not active with top-down off. |
| Input | Model amplitude 0.00156; canonical positive evidence 51.2%, explicitly chosen for this demonstration. |
| Timing/threshold | Background 400 ms; maximum stimulus duration 1000 ms; threshold 60 Hz; dt = 0.1 ms. |
| Seed/count | New declared seed 20261130; one trial. |
| Actual stimulus events | Onset 400 ms; input off 690 ms from simulation start. |
| Displayed DM call | E_R; displayed crossing 676.3 ms from simulation start (276.3 ms from stimulus onset). |
| Continuation/support | Existing 500-ms input-off continuation; simulation ends at 1190 ms, last recorded sample 1189.9 ms. |
| Display | Five population rates use Gaussian sigma 10 ms; membrane state is in dimensionless model units. |

The final DM readout uses its existing 30-ms smoothing and legacy index/10
crossing convention at this 0.1-ms step. It differs from the online stopping
condition and from the batch choice/RT classifier. Input off at 690 ms is an
actual event, not inferred from the displayed 676.3-ms crossing. The end-of-trace
smoothing boundary must not be interpreted as neural relaxation. A single
demonstration does not establish a speed–accuracy effect or validate an attractor
mechanism.

## Files and provenance

- [Generation script](../validation/2026-11-30/reviewer23/figure7/generate_replacement.py): calls the existing DM method, suppressing only repeated canvas repaints.
- [Run manifest](../validation/2026-11-30/reviewer23/figure7/replacement_run/manifest.json): all settings, source/environment hashes, events and output hashes.
- [Recorded monitors](../validation/2026-11-30/reviewer23/figure7/replacement_run/figure7_monitors.npz): raw/plotted population rates, shared time grids, representative membrane traces, and spikes used in the figure. This is a separate demonstration archive, not a change to PKL schema version 2.
- [Original plot export](../validation/2026-11-30/reviewer23/figure7/replacement_run/figure7_replacement.pdf): unmodified output from the existing plotter.
- [Publication rendering](../validation/2026-11-30/reviewer23/figure7/publication/figure7_publication.pdf) and [render manifest](../validation/2026-11-30/reviewer23/figure7/publication/manifest.json): larger text and shorter axis labels with a shared time-origin note, plotted from the same saved arrays without a simulation rerun.

Monitor archive SHA256:
`60162ba96b9d9a28387cf7b0ab93264e1cde0f0d034064053742074952a9e9f0`.
The publication renderer asserts that every rate curve equals its stored array.
The final manuscript uses that vector rendering; its caption identifies the
replacement and its configuration rather than substituting it for the old run.

For rerunning, use the recorded Python/dependency versions and script in a fresh
checkout where `replacement_run/` is absent, or set `OUT` to a new unused
directory and retain the new script hash. The script refuses to overwrite an
existing run. No claim of cross-platform bit identity or independent repeat
verification is made. Published monitor and run-manifest copies are now linked in the
[public data access guide](figure_data_access.md), with immutable data URLs and
an anonymous-access check. This does not establish independent simulation replication.


## Final integration

The adopted figure is copied into `paper/figures/Fig1_DESSiNe_EL.png`. Its small recorded monitors and run manifest are included under `examples/figure_data/`; see the current figure manifest and `docs/figure_audit.md`. Earlier rendering paths in this note refer to the historical workspace evidence.
