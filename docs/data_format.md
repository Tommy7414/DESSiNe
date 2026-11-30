# Saved data format

This document describes the PKL files written by the core generator and the energy-landscape (EL) GUI. See [api.md](api.md) for calls. A `.pkl` file contains Python pickle data; load files only from a trusted source because unpickling can execute code.

```python
{
    "metadata": {...},
    "result_list": {0: trial_or_None, 1: trial_or_None},  # ... more trials
}
```

`result_list` is a dictionary of trial identifiers to ten-slot records or `None`. The generators use integer identifiers starting at zero. Dictionary keys are identifiers, not time samples or evidence strengths.

## Trial record and time units

| Slot | Name | Type and meaning |
| --- | --- | --- |
| 0 | `ER_flag` | Integer 0 or 1; right choice. |
| 1 | `EL_flag` | Integer 0 or 1; left choice. Exactly one flag is 1 in a saved decision record. |
| 2 | `ER_RT` | Float milliseconds from simulation start for a right choice; otherwise `None`. |
| 3 | `EL_RT` | Float milliseconds from simulation start for a left choice; otherwise `None`. |
| 4 | `times` | One-dimensional list of sample times, milliseconds from simulation start. |
| 5 | `difference_ER_EL` | One-dimensional list of `rateER - rateEL`, Hz. |
| 6 | `rateER` | One-dimensional list of smoothed right excitatory population rates, Hz. |
| 7 | `rateEL` | One-dimensional list of smoothed left excitatory population rates, Hz. |
| 8 | `rateIL` | One-dimensional list of smoothed left inhibitory population rates, Hz. |
| 9 | `rateIR` | One-dimensional list of smoothed right inhibitory population rates, Hz. |

The stored RT is an **absolute crossing time in ms**, not a sample index. Stimulus-relative decision time is `stored_RT - metadata["BG_len"]`. For example, 350 ms stored with a 300 ms background means a 50 ms decision time. Do not multiply the stored RT by the integration step.

This definition applies to current writers. Some archived pre-v2 core/EL implementations stored `first_spike_idx / 10.0`, which represents milliseconds only at a 0.1-ms sampling interval. Before interpreting such historical RTs, verify the producing version and sampling interval from independent provenance. The current loader/adapter treats the numeric slot as absolute ms; it neither detects nor converts older index-based conventions. With unknown or incompatible provenance, keep historical RT interpretation unverified rather than guessing a conversion or rewriting the original file.

Core decisions are checked after each 10 ms simulation chunk using 10 ms Gaussian excitation smoothing of the available prefix. After stimulus onset, the selected population must reach `threshold`; fewer than 30% of its above-threshold samples may overlap samples where the competitor reaches half threshold. The right branch is tested first. RT is the first eligible threshold crossing in that accepted prefix, which can precede the chunk endpoint.

The core generator preserves time, excitatory rates, and their difference from the prefix where that online decision is accepted. The simulation then continues for 150 ms with sensory input and 200 ms with input off. Inhibitory rates use the existing 30 ms smoothing of that completed simulation and are truncated to the preserved prefix length. All six saved arrays therefore share prefix timestamps, while inhibition retains later smoothing context. Continuation samples themselves are **not included in the core PKL**. A prefix can end a few milliseconds after the stored crossing. The EL GUI instead switches input off immediately on acceptance, runs 500 ms more, and saves the full trajectory. Its final smoothed trace has future context; the accepted online choice and RT remain frozen. A later smoothing pass need not reproduce the online crossing exactly.

`None` means no accepted decision before the stimulus deadline. Core/EL PKL outputs do not retain a trajectory for that trial. They cannot recover timeout trajectories or absent post-decision samples. The fixed-stimulus validation protocol stores per-trial `.npz` records, including timeout trajectories, through `dessine.validation.data_io.save_trial`; these are a different format and protocol. The DM display also uses a distinct threshold-sample rule (at least 200 above-threshold samples on either side), so its display behavior must not be assumed equivalent to the core/EL classifier.

## Metadata written by current generators

Numeric scalar fields are ordinary Python numbers; a writer preserves many supplied numeric types rather than coercing every value to a particular type. Use the meanings and units below. Current standard writers combine the run settings with `protocol_metadata(...)` and emit `schema_version=2`.

| Field | Type / units | Meaning and conditions |
| --- | --- | --- |
| `gamma_ee` | Number, dimensionless | Selectivity scaling of E→E recurrent/cross weights. |
| `gamma_ei` | Number, dimensionless | Selectivity scaling of E→I weights, following the executed synapse formulas. |
| `gamma_ie` | Number, dimensionless | Selectivity scaling of I→E weights. |
| `gamma_ii` | Number, dimensionless | Selectivity scaling of I→I weights. These gamma values are weight modifiers, not connection probabilities or percentages. |
| `evidence_strength` | Number, percent | Signed evidence in `[-100, 100]`; positive favors right. Inputs are `input_amp * (1 ± evidence_strength/100)`. |
| `num_trial` | Integer, trials | Requested count in this file, including no-decision trials. It is not updated after merging. |
| `threshold` | Number, Hz | Positive decision threshold. |
| `trial_len` | Number, ms | Maximum stimulus-phase duration before timeout; excludes background and continuation. |
| `BG_len` | Number, ms | Background duration; stimulus onset in the absolute time grid. |
| `input_amp` | Number, model units | Nonnegative base input assigned to dimensionless neuron variable `I`; not a value in amperes. |
| `timestamp` | String, local wall time | `YYYYMMDD_HHMMSS` from `data_generator` and EL GUI; local ISO text from `save_result_with_metadata` / `run_experiment`, possibly with fractional seconds. No timezone is stored. It describes saving, not a monotonic trial clock. |
| `top_down` | Boolean or 0/1 | Whether four control populations are enabled. |
| `S` | Number, dimensionless | Top-down excitatory scaling; written only when top-down is enabled. The implemented control weight uses `S / (0.3 * re)`. |
| `R` | Number, dimensionless | Relative inhibitory control scaling; written only when top-down is enabled. The implemented control weight uses `R * re * gctr_e_AMPA / ri`. |
| `n_E` | Integer, neurons | Size of **each** selective excitatory population (`E_L` and `E_R`), not their combined size. |
| `n_I` | Integer, neurons | Size of **each** inhibitory population (`Inh_L` and `Inh_R`). |
| `n_NSE` | Integer, neurons | Total size of the single nonspecific excitatory population. |
| `n_Ctr` | Integer or `"UNKNOWN"`, neurons | Size of **each** of `Ctr1`…`Ctr4` when enabled. Always added by the metadata helper; if absent from supplied parameters it is `"UNKNOWN"`. The primary generator removes this unused parameter when top-down is off. |
| `schema_version` | Integer | Currently `2`; identifies the record/metadata convention, not scientific equivalence. |
| `software_version` | String | DESSiNe package revision (currently `1.2.4`), also available in frozen App output. Old records without it remain unknown. |
| `generator` | String | `"core_batch"` or `"gui_EL_live"` for the standard writers. |
| `protocol` | String | Core: `"decision_triggered_core_150ms_stim_200ms_post"`; EL GUI: `"decision_triggered_EL_500ms_post"`. Describes simulation continuation, not a promise that continuation is saved. |
| `decision_classifier` | String | `"batch_overlap_online"`; accepted on a current prefix, excluding background crossings. |
| `smoothing_exc_sigma_ms` | Float, ms | `10.0`; Gaussian excitation smoothing width. |
| `smoothing_inh_sigma_ms` | Float, ms | `30.0`; Gaussian inhibition smoothing width. |
| `dt_ms` | Float, ms | Brian2 `defaultclock.dt` at metadata construction; the standard writer does not take a separate integration-step argument. |
| `decision_time_origin` | String | `"simulation_start_ms"`; slots 2/3 use this origin. |
| `source_sha256` | String or `None` | SHA-256 of `core/network_set.py`. |
| `analysis_source_sha256` | String or `None` | SHA-256 of `core/validation_analysis.py`. |
| `generator_source_sha256` | String or `None` | SHA-256 of `core/functions.py` for core, or `apps/DESSiNe_EL.py` for EL GUI. |
| `source_identity_status` | String | `"source_files_hashed"` if all three source files are available; otherwise `"unavailable_packaged_source"`. Each unavailable hash is `None`, as can occur in packaged applications. |

The base population count is `2*n_E + 2*n_I + n_NSE`, plus `4*n_Ctr` when top-down is enabled. The population metadata helper uses `"UNKNOWN"` for any missing `n_E`, `n_I`, `n_NSE`, or `n_Ctr`; this is a sentinel, not a measured population size. Valid network construction still requires its parameters. The standard core/EL writers do not automatically record random seeds, a per-trial seed list, dependency versions, or the full parameter/code environment. Keep these separately for reproducibility. Source hashes identify the listed files, not the whole environment. A source change can distinguish historical, full-trajectory, and current prefix-preserving outputs even when each says schema version 2.

## Loading, merging, and compatibility

The minimum checked by `load_and_merge_data_with_metadata` is a pickle mapping containing `metadata` and `result_list`, with an explicit `metadata["evidence_strength"]`. Missing evidence strength raises `ValueError`; it is never inferred from a filename or renamed from `strength`. This minimum is much weaker than the recommended metadata above. The loader is not a general schema validator and does not inspect trajectory integrity.

EL additionally accesses `gamma_ee`, `gamma_ei`, `gamma_ie`, and `gamma_ii` directly when building its groups. Passing the Python loader's minimum check alone does not make an arbitrary historical/external file GUI-compatible. Use the complete current-writer fields for new data sources.

Merging compares `metadata_signature(..., include_strength=True)`. Its exact unconditional fields are:

```text
gamma_ee, gamma_ei, gamma_ie, gamma_ii, threshold, trial_len, BG_len,
input_amp, n_E, n_I, n_NSE, dt_ms, schema_version, software_version, protocol, source_sha256,
generator, decision_classifier, smoothing_exc_sigma_ms, smoothing_inh_sigma_ms,
analysis_source_sha256, generator_source_sha256, evidence_strength
```

It also compares `bool(top_down)` (default `False`) and, only when enabled, `S`, `R`, and `n_Ctr`. Numeric values are normalized so `0` equals `0.0`. Missing compared values become `"UNKNOWN"`; explicit `None` remains `None`. Seeds, `num_trial`, `timestamp`, `decision_time_origin`, and `source_identity_status` are not signature fields. Equal missing values can group legacy files, but matching `"UNKNOWN"` or unavailable hashes does **not** establish scientific equivalence. Keep unknown legacy provenance visible rather than filling it from current defaults.

A mismatch in a compared field raises `ValueError`. Trials are enumerated in each input dictionary's insertion order and assigned new keys starting at `initial_offset`. The next file starts after `max(step, len(previous_file_results))` keys, so ordinary overlapping input identifiers are preserved as separate trials (`step=100` by default). Original keys are discarded. Use the normal nonnegative offset/step settings; this is not a general identifier reconciliation tool. Returned metadata is the first file's dictionary unchanged, so count merged trials with `len(merged)`, not `metadata["num_trial"]`.

EL energy grouping retains evidence strength. EL performance-curve grouping uses `metadata_signature(..., include_strength=False)` to place compatible strengths on one curve, then merges replicate files separately within each strength. It does not pool different strengths into a single trial summary. Different sizes, timing, protocols, generators, smoothing, weights, or available source hashes remain separate.

The loader does not deduplicate repeated runs or identical file contents. Keep an input manifest and independent-run provenance to avoid double counting.

## Historical records and summaries

`dessine.validation.data_io.legacy_record(trial, metadata)` adapts a ten-slot record for trajectory analysis. It accepts `None` as a valid no-decision record with no trajectory. Historical files can have longer inhibitory arrays than their time/excitatory arrays; the adapter trims only those inhibitory tails and reports `inhibitory_tail_trimmed=True`. It does not reconstruct unavailable samples or overwrite the PKL. Short inhibitory traces become NaNs with a warning. Invalid flags, missing/nonfinite stored RT, unaligned/nonfinite excitatory values, inconsistent differences, invalid time grids, or RT outside the stimulus/recording support mark the record invalid. Threshold verification can warn without invalidating an otherwise consistent record, because available smoothing context may differ. Malformed object types can still raise; this is a focused adapter.

`calculate_performance` returns `(P(right | decision), mean_decision_ms, std_decision_ms)`. RT mean and population SD (`ddof=0`) include **both** decision sides and exclude timeouts and out-of-deadline/nonfinite RTs. Pass the saved background and deadline explicitly. No usable decisions yields `(None, None, None)`. This summary reads flags/RT, not full trajectories; use the adapter when checking trace integrity.

The first value is a right-choice fraction, not general accuracy: it agrees with conditional accuracy for positive evidence only. At negative evidence, left is correct, so conditional accuracy is `1 - P(right | decision)` when defined. At zero evidence, a correct side is undefined. `calculate_fail_rate` separately returns the fraction of entries equal to `None`, or `None` for an empty dictionary; it is not a count of every malformed or invalid record. Reporting conditional RT alone omits the cost of no-decision trials.

The updated Performance/RT plotting layer retains undefined summaries as gaps, rather than zero RT/probability. This changes neither these definitions nor the six-strength GUI grouping requirement. Energy plots retain strength in each group; performance curves associate compatible groups across strengths and summarize each strength separately.

Slot 5 is always `rateER-rateEL`. The Python plotting argument `EXC=False` instead forms an inhibitory projection from aligned slots 8/9; it does not change stored choice flags, crossings or RT definitions, and is not an additional GUI choice mechanism.

## Trial-level CSV from the example

The existing [batch example](../examples/batch_simulation.py) also writes `trials.csv`, one row per requested trial, using Python's standard CSV writer. This is a scalar export for external analysis; it does not replace or change the PKL schema and contains no trajectories.

| CSV field | Meaning |
| --- | --- |
| `source_file`, `trial_id` | Generated PKL basename and reloaded dictionary key. The example reloads one file at a time, with keys starting at zero; the loader can renumber original identifiers. Use both columns to identify a row. |
| `choice` | `right`, `left`, or `no_decision`. No-decision trials remain in the table. |
| `rt_ms` | Accepted choice's stored crossing minus saved `BG_len`, in ms from stimulus onset. Empty for no decision. |
| `crossing_time_ms` | Original absolute crossing, in ms from simulation start. Empty for no decision. |
| `evidence_strength_percent` | Signed evidence strength in percent. |
| `schema_version`, `generator`, `protocol` | The corresponding saved metadata, retaining protocol differences. |
| `BG_len_ms`, `trial_len_ms`, `threshold_hz` | Saved timing and decision settings with explicit units. |
| `gamma_ee`, `gamma_ei`, `gamma_ie`, `gamma_ii`, `n_E`, `n_I`, `n_NSE`, `top_down` | Saved connectivity and population settings. |
| `seed`, `seed_scope` | The example's single seed for the whole batch stream; not an independently assigned per-trial seed. |
| `metadata_json` | Complete saved metadata as JSON, including conditional S/R fields, source hashes and other fields not expanded into columns. |

Empty values mean missing/undefined, never zero RT. Choice is not correctness: at negative evidence left is correct, and at zero evidence accuracy is undefined. Calculate conditional summaries over decided rows and report the no-decision fraction separately. The helper targets the example's current outputs; it is not a general legacy-PKL conversion tool or a GUI export command.

## Current shared plotting summaries

`calculate_behavior_summary` retains requested/decided/right/left/no-decision counts and nominal Wilson95% bounds conditional on valid decisions. Both choices contribute stimulus-relative mean/SD. Single-group, multi-group and live six-strength GUI routes use this common summary with actual saved/background settings. Raw points are shown without a fitted curve. These plotting changes do not rewrite legacy PKLs, fill missing trajectories or make GUI and headless protocols identical. Identified archived scalar rows and plot arrays are in `examples/figure_data`; their manifest distinguishes them from schema-v2 outputs and the separate fixed-stimulus validation protocol.
