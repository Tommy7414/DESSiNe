# Core Python API

These are the existing entry points for generating and reusing DESSiNe data. Install the project in a Python environment as described in the repository README. Examples use ordinary numeric milliseconds and Hz at the core interface; direct Brian2 operations use quantities such as `10 * ms`. Importing `dessine.core.functions` sets Brian2's code-generation target to `numpy`.

## Generate, load, and summarize

```python
from brian2 import seed
from dessine.core.network_set import init_parameters
from dessine.core.data_generator import data_generator
from dessine.core.functions import (
    load_and_merge_data_with_metadata,
    calculate_performance,
    calculate_fail_rate,
)

params = init_parameters(
    n_E=60, n_I=50, n_NSE=280,
    gamma_ee=1.25, gamma_ei=1.25, gamma_ie=1.25, gamma_ii=0.0,
    top_down=False,
)
seed(7)  # Record this seed and the environment separately; PKL does not add it.
paths = data_generator(
    params, mode="energy", energy_strength=6.4, num_trial=1,
    threshold=60.0, trial_len=2000.0, bg_len=300.0,
    input_amp=0.00156, output_dir="data/example",
)
trials, metadata = load_and_merge_data_with_metadata(paths)
p_right, mean_ms, sd_ms = calculate_performance(
    trials, BG_len=metadata["BG_len"], trial_len=metadata["trial_len"],
)
print(len(trials), p_right, mean_ms, sd_ms, calculate_fail_rate(trials))
```

The parameters above demonstrate a call, not a validated experiment or promised decision. A timeout gives `None` for the three decision summaries. The model is stochastic; standard PKL metadata does not contain trial seeds. See [data_format.md](data_format.md) for time origins, records, provenance, and grouping.

### `init_parameters`

```python
from dessine.core.network_set import init_parameters

init_parameters(n_E=60, n_I=50, n_NSE=280,
                gamma_ei=0, gamma_ie=0, gamma_ee=1, gamma_ii=0,
                top_down=0, n_Ctr=125, S=0, R=0)
```

Returns a parameter dictionary; it does not build or validate a network. `n_E` and `n_I` are positive integer counts per selective side, `n_NSE` is the total nonspecific population, and `n_Ctr` is the size of each of four optional control populations. All gamma values, `S`, and `R` are dimensionless. The executed synapse formulas use `gamma_ei` for E→I and `gamma_ie` for I→E. Gamma values modify weights through `1 + gamma` and its inverse; `-1` is singular, and values above `-1` are needed for positive weight multipliers. This algebraic condition is not scientific validation of a parameter regime; ranges are not checked here. Top-down is enabled by a truthy `top_down`; `S` scales excitatory control and `R` its relative inhibitory control. A complete parameter dictionary is preferable to constructing a partial dictionary manually: the synapse builder reads `S` and `R` even with top-down off.

### `data_generator` (primary file-writing entry point)

```python
from dessine.core.data_generator import data_generator

data_generator(params, mode="energy", energy_strength=0.0,
               strength_list=None, num_trial=50, threshold=60.0,
               trial_len=2000.0, bg_len=300.0, input_amp=0.00156,
               output_dir="data", use_timestamp_naming=True,
               trial_n="0", verbose=True)
```

Returns a list of saved PKL path strings and creates the output directory. `mode="energy"` runs one strength; `mode="perf"` writes one file per supplied strength. With `strength_list=None`, the list is `[0, 3.2, 6.4, 12.8, 25.6, 51.2]`. Strength is a signed percentage in `[-100, 100]`, scaled once as `strength/100`; positive favors `E_R`. `input_amp` must be finite and nonnegative and uses the model's dimensionless `I`, not amperes. Threshold is finite positive Hz; background/deadline are numeric ms. Use a positive integer trial count, a positive deadline, and nonnegative background long enough for the smoothing widths; these arguments do not have a comprehensive front-end validator.

`params` is copied. With top-down off, unused `n_Ctr` is removed and absent `S`/`R` are filled with zero. Timestamp naming is the default. With it disabled, `trial_n` contributes to the filename. A reused filename is opened for writing and can overwrite an existing file. `verbose=False` suppresses wrapper messages; `DataGeneration` still prints trial progress. Running `python -m dessine.core.data_generator` uses the module's configured constants and can launch many trials; the import/call form gives explicit control.

### `load_and_merge_data_with_metadata`

```python
from dessine.core.functions import load_and_merge_data_with_metadata

trials, metadata = load_and_merge_data_with_metadata(
    file_paths, initial_offset=0, step=100,
)
```

Accepts a nonempty sequence of trusted PKL paths and returns a merged dictionary plus the first file's unchanged metadata. It requires `metadata`, `result_list`, and an explicit `evidence_strength`. It rejects mismatched model/protocol/source signatures, including different evidence strengths. Input trial identifiers are replaced with nonoverlapping sequential blocks in insertion order. Use `len(trials)` for the merged count. The loader does not validate every record; compatibility and legacy unknowns are described in [data_format.md](data_format.md).

### Decision summaries

```python
from dessine.core.functions import calculate_performance, calculate_fail_rate

calculate_performance(result_list, BG_len=0.0, trial_len=2000.0)
calculate_fail_rate(result_list)
```

`calculate_performance` returns `(p_right_given_decision, mean_rt_ms, std_rt_ms)`, combining both choice sides for RT and excluding unusable/out-of-deadline RTs. Stored crossing times are absolute ms, so pass the actual saved `BG_len`; its default of zero is appropriate only for a zero-origin stimulus. SD is descriptive population SD, not a confidence interval. Undefined quantities are `None`. `calculate_fail_rate` returns the fraction of entries equal to `None`, and returns `None` for empty input. These lightweight summaries do not check full trajectory integrity. A right-choice fraction is conditional accuracy only for positive evidence; at negative evidence use its complement, and at zero evidence accuracy has no defined correct side.

## Advanced generation and network access

### `DataGeneration` and `save_result_with_metadata`

```python
from dessine.core.functions import DataGeneration, save_result_with_metadata

DataGeneration(params, num_trial=100, evidence_strength=0.0,
               threshold=60.0, trial_len=2000.0, BG_len=300.0,
               input_amp=0.00156)

save_result_with_metadata(file_path, params, evidence_strength, num_trial,
                          threshold, trial_len, BG_len, input_amp, result_list)
```

`DataGeneration` builds/restores a Brian2 network and returns `(result_list, total_EL_RT, total_ER_RT, NO_decision, EL_firing, ER_firing)`. The two RT lists contain **absolute milliseconds from simulation start** for their respective choices. The last three values are integer 0/1 arrays of length `num_trial`. Settings and units match the primary wrapper, with capitalized `BG_len`. The function prints trial progress and does not save files or accept a seed argument. Its records preserve time/excitation/difference from online acceptance, then run the original 150 ms stimulus extension plus 200 ms input-off continuation. Inhibition is smoothed over the completed simulation and truncated to that same prefix grid; continuation samples are not saved. Excitation and inhibition therefore have different smoothing contexts near the saved endpoint. Compare these records to GUI full traces with that context and the time origin in mind.

For example, save an in-memory batch to an explicit path:

```python
from pathlib import Path
from dessine.core.functions import DataGeneration, save_result_with_metadata

settings = dict(evidence_strength=6.4, num_trial=1, threshold=60.0,
                trial_len=2000.0, BG_len=300.0, input_amp=0.00156)
trials, *_ = DataGeneration(params, **settings)
path = Path("data/manual.pkl")
path.parent.mkdir(parents=True, exist_ok=True)
save_result_with_metadata(path, params, result_list=trials, **settings)
```

The save helper returns `None`, requires the parent directory to exist, and writes current schema/provenance metadata using the settings supplied by the caller. It does not validate that those settings actually generated `result_list`. It overwrites an existing destination. Save promptly with the generating source/environment unchanged; hashes are computed when saving.

### `build_network`

```python
from dessine.core.network_set import build_network

net, eqs, neuron_groups, synapses, monitors = build_network(
    params, record_state=True, record_spikes=True,
)
```

Returns a Brian2 `Network`, equation tuple, and dictionaries of groups, synapses, and monitors. It calls Brian2 `start_scope()`. Group keys are `E_L`, `E_R`, `Inh_L`, `Inh_R`, `NSE`, plus `Ctr1`…`Ctr4` if enabled. Population-rate monitors (`rate_EL`, `rate_ER`, `rate_IL`, `rate_IR`, `rate_NSE`) remain available when state/spike recording is disabled; control-rate monitors are added when enabled. Reducing state/spike recording can reduce memory use. The batch generator uses the default recording settings.

```python
from brian2 import ms, Hz
from dessine.core.network_set import build_network

net, eqs, groups, synapses, monitors = build_network(
    params, record_state=False, record_spikes=False,
)
net.run(100 * ms)
times_ms = monitors["rate_ER"].t / ms
right_hz = monitors["rate_ER"].smooth_rate(width=10 * ms) / Hz
```

This low-level example only runs background dynamics. An investigator controlling inputs, clocks, decision/stopping rules, recording, or random seeds must retain those settings and use matching metadata rather than label an arbitrary run as the standard protocol.

### Small research-copy modification: GABA decay

There is no public `tau_GABA` parameter. To explore a changed decay constant in a separate local research copy, locate `create_synapses` in `src/dessine/core/network_set.py` and change its single `tau_GABA = 5*ms` assignment to, for example, `tau_GABA = 10*ms`. Restart Python/GUI and ensure that copy is the imported project. This is an illustrative model modification, not a scientifically validated setting or a requested change to the baseline model. It affects all uses of that local constant, including recurrent inhibitory projections and enabled top-down GABA synapses; changing only one projection requires a different, explicitly scoped edit.

Build the alternative network and inspect its assigned time constant:

```python
net, eqs, groups, synapses, monitors = build_network(
    params, record_state=False, record_spikes=False,
)
print(synapses["S_ilel_GABA"].taus_GABA[:] / ms)
```

The synaptic equation `ds_GABA/dt = -s_GABA/tau` has isolated analytic decay `s(t)=s(0)*exp(-t/tau)`; the implemented Euler step approximates it with multiplier `1-dt/tau`. At 10 ms after an isolated event, a 5 ms constant gives `exp(-2)` of the initial value and a 10 ms constant gives `exp(-1)`. This explains the direction of the change, not its network-level behavioral effect. Check the affected synapses and rerun relevant validation for the experiment. Saving from the changed source changes `source_sha256`, so ordinary merging rejects pooling that model with a hashed baseline. Unavailable/legacy hashes require separate provenance checks.

## Plot existing results

### Energy-landscape adapter

```python
from dessine.core.functions import plot_energy_landscapes_on_figure

plot_energy_landscapes_on_figure(
    Result_list, fig, ax, time_window, plot_full_scale,
    EXC=True, lim=40, color=None, label=None, reset_ax=True,
    boundary_value=None, delta_ms=20., metadata=None,
    alignment="decision", bin_width=.1, min_trials=1, stop_at_decision=False,
)
```

Draws onto caller-owned Matplotlib axes and returns `None`. `time_window` is a list of `(start_ms, end_ms)` pairs relative to `alignment` (`"decision"`, `"stimulus"`, or `"absolute"`); negative decision-relative windows inspect pre-decision activity. `plot_full_scale=True` adds a curve using the recorded interval from stimulus onset, independent of window alignment. Always provide saved metadata: without it, background defaults to zero and the full-scale interval uses absolute time.

`EXC=True` uses `rateER-rateEL`; `False` uses `rateIR-rateIL`. `lim` and optional `boundary_value` set symmetric state limits in Hz; a nonzero boundary restricts them to the smaller magnitude. `delta_ms` is the positive finite-difference lag in ms, which must be an integer multiple of the sample interval. `bin_width` is in Hz and must divide the state span; `min_trials` is the required number of distinct stored contributing trials per bin. `stop_at_decision=True` requires both increment endpoints before the accepted decision. Invalid/absent trajectories are skipped. Unsupported windows warn and draw no substitute curve. Current core records provide no saved continuation for post-decision window analysis.

The inhibitory projection is a Python plotting option, not a GUI control or an alternative choice/RT classifier. Trial slot 5 always stores the excitatory difference. Use only valid, time-aligned inhibitory arrays and retain their smoothing/protocol context; availability of a projection does not establish its interpretation as a decision variable.

```python
import matplotlib.pyplot as plt
from dessine.core.functions import plot_energy_landscapes_on_figure

fig, ax = plt.subplots()
plot_energy_landscapes_on_figure(
    trials, fig, ax, time_window=[(-200.0, 0.0)], plot_full_scale=True,
    metadata=metadata, delta_ms=20.0, min_trials=1,
)
plt.show()
```

This estimates finite-lag projected drift `v(x)` in Hz/ms and integrates its negative, `U(x) = -∫₀ˣ v(z) dz`, in Hz²/ms, with `U(0)=0`. Missing support remains missing. It is not by itself evidence of a Markov process or a physical energy; a one-trial example is not a reliable scientific estimate.

### Performance/RT plot adapter

Call signature below (the input sequences must already be supplied, so this is not a standalone executable example). For a complete script that reloads real outputs, computes these quantities and handles missing summaries, use [batch_simulation.py](../examples/batch_simulation.py).

```python
from dessine.core.functions import plot_perf_rt_on_figure

fig, ax, ax_rt = plot_perf_rt_on_figure(
    strength_list, perf, rt_mean, rt_std, fig=None, ax=None,
)
```

Accepts equally sized sequences of conditional right-choice probabilities, both-choice stimulus-relative RT means and descriptive SDs. The compatibility adapter returns two stacked axes, including when the caller supplies an axis. Undefined values remain gaps; all-undefined panels are labeled. Zero evidence is visible on the linear part of a symlog axis (0-3.2%), with logarithmic positions above3.2%; explicit limits prevent retained negative margins. No display fit is performed.

For actual counts and nominal Wilson95% intervals use:

```python
from dessine.core.functions import calculate_behavior_summary, plot_behavioral_summary_on_figure
summary = calculate_behavior_summary(trials, BG_len=metadata['BG_len'],
    trial_len=metadata['trial_len'], strength=metadata['evidence_strength'])
# Summarize each strength separately, then pass aligned summaries:
# fig, choice_ax, rt_ax = plot_behavioral_summary_on_figure(strengths,
#     [dict(label='Condition A', summaries=summaries, color='C0')])
```

The summary retains requested/decided/right/left/no-decision counts, conditional choice/accuracy, mean/SD of valid RTs and `p_right_wilson_lower/upper`. Counts are never inferred from a fraction. Legacy array-only calls cannot supply these intervals. Loaded single/multiple-group and live batch GUI paths use this shared summary/rendering route with actual background/deadline settings. The six-strength GUI grouping requirement remains; the programmatic renderer accepts an explicit strength vector.

The energy plot GUI exposes **Time-window origin:** (Absolute/Stimulus/Decision), **State bin width (Hz):**, **Minimum distinct trials per bin:**, **Drift lag (ms):**, **Pre-decision pairs only**, and **State bound B (U(0)=0):**. GUI defaults are absolute window origin,0.1Hz,10trials,20ms,and pre-decision selection; B=0 uses the full40-Hz domain. Low-level API defaults remain backward-compatible (`alignment='decision'`, `min_trials=1`, `stop_at_decision=False`), so specify research settings explicitly. Invalid or unsupported windows show a message and never substitute another origin.


## DM display events in revision 1.2.4

The actual DM live chart restores its time/rate axes after every redraw. The final nine panels label model voltage, neuron index and firing rate, retain population legends, and annotate recorded stimulus-on/off and accepted online events. The 10-ms prefix-smoothed crossing, the chunk endpoint accepting the stop, and the final 30-ms-smoothed readout are distinct quantities. The display records these events without changing the existing classifier; a no-decision run is not assigned an accepted event from a final-smoothed crossing.

The actual EL live full-scale dialog now uses the same origin/bin width/distinct-trial support/lag/pre-decision controls as loaded data. All energy routes use finite-lag drift in Hz/ms and trapezoidal state integration, giving potential in Hz²/ms with U(0)=0. Both applications display version1.2.4 in their window titles.
