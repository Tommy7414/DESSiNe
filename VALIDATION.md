# Validation scope and reviewer conclusions

Software verification, sampling sensitivity, whole-network timestep sensitivity and original-model replication are separate claims. Passing the test suite or replotting the manuscript does not establish all four.

## Supported evidence

- Automatic checks cover analytic drift/integration references, real short Brian2 simulations, metadata/merging, trajectory alignment, choice/RT origins, missing decisions, CSV export and the worked example.
- GUI analysis now explicitly selects window origin, bin width, distinct-trial support, lag and pre-decision restriction. Actual public GUI routes are replayed against identified archived numerical outputs.
- The small publication example reproduces saved estimates without downloading multi-GB LFS data; raw reanalysis and a separate headless generation example are also provided.
- Archived sampling is cohort-specific. At the existing practical q95NRMSE≤0.20 and≥160/200 usable-replicate rule, EI=IE1.25 met the criterion at requested bootstrap sizes100/200 (q95≈0.082/0.057); unselective did not at200 (≈0.687). These overlap a finite full-cohort reference and are not convergence to known truth.
- A separate held-out360-trial confirmation showed descriptive stronger-positive-evidence accuracy/decision-time trends. Its mapped-selective configuration differs from the archived gamma1.25/1.25 figures and is not pooled with them.

## Limits retained in the revision

- Halving dt0.1→0.05ms changed zero-evidence conditional mean decision time by about29%/35%. Whole-network convergence is not established. PoissonInput count variance also depends on dt.
- Four one-seed fixed-input diagnostics used identical reference-grid Bernoulli event counts; mapped-selective RT still changed477.0→627.05ms. This is not a continuous-Poisson convergence or population-causality result.
- The dimensionless NMDA expression differs from the printed reference equation; physical-unit/gating calibration is unresolved. Neuronal and synaptic equations are not silently changed.
- Nominal BSI S/R controls and the implemented feedforward projections do not establish calibrated physiological current ratios, feedback BSI or verified BSI behavioral modulation.
- Selective-inhibition efficiency improvement was not reproduced in the tested mapping; temporal opposing-attractor disappearance remained unresolved because common-state support was insufficient.
- Historical screenshot provenance remains separate from the new identified figure exports. Missing historical simulation metadata is not filled from current defaults.
- Remote Numerical QC, public release availability and Developer ID notarization are not inferred from local tests/builds. Current same-source results are recorded in docs/final_verification.json after execution.

## Re-run checks

```bash
python -m pip install -e . -r requirements-validation.txt
python scripts/run_qc_tests.py --output validation/latest
```

The runner saves command/environment, JUnit, coverage and before/after source hashes, and rejects source changes during execution. Coverage scope is core/validation; it is not complete GUI coverage. GUI route probes separately inspect actual public dialogs. See docs/figure_audit.md for manuscript sources and docs/deployment.md for package checks.


## Recompute recorded quantitative endpoints

`python examples/recompute_validation_scalars.py` checks16 archived behavior cells from360 confirmation and82 fine-step scalar records. It compares trial counts, both-choice mean/SD, conditional accuracy and no-decision rates at tight arithmetic tolerances. It does not load raw trajectories, generate new stochastic trials, or establish external-model quantitative replication.
