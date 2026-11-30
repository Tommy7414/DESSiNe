# Exploring how selective inhibitory connectivity shapes the speed–accuracy trade-off and underlying decision dynamics.

This tutorial connects three DESSiNe views: single-trial activity in **DM**, choice and reaction-time summaries in **EL**, and an effective potential estimated from population-rate trajectories. You can analyze supplied results without running a simulation, or generate a small local demonstration. Neither route assumes that selective inhibition must improve accuracy or shorten reaction time.

## Scientific question and scope

Roach, Churchland, and Engel (2023) show in mean-field and trained recurrent-network models that selective inhibition can promote competition or stabilize recurrent activity. Inhibitory output specificity changes saddle-point dynamics and the speed–accuracy trade-off. This motivates asking whether a controlled connectivity change in DESSiNe alters the pace and separation of competing population activity. [Original paper](https://doi.org/10.1038/s41467-023-35822-8).

Yan and Wang (2025) relate selective inhibition to stronger resting states, improved decision accuracy, and weaker working-memory resistance to distractors in their model, using a landscape-and-flux analysis. This motivates examining dynamics alongside behavior, while distinguishing decision accuracy from memory robustness. Their Fig. 3 correction specifies that transition times and barrier heights decrease as **w increases**. [Original paper](https://doi.org/10.1038/s41540-025-00520-2); [author correction](https://doi.org/10.1038/s41540-025-00634-7).

These papers motivate questions; this tutorial does not reproduce either paper's model or parameterization. DESSiNe's projected drift potential is not the full nonequilibrium landscape-and-flux calculation in Yan and Wang, and it does not measure metabolic energy. A directional prediction requires a specified parameter regime and adequate trials.

Use this comparison question: **with recurrent excitation and the task protocol held fixed, how does changing selective inhibitory connectivity affect conditional accuracy, decision time, timeouts, and supported features of the projected dynamics?**

## Prepare the software and comparison

From the checkout root, install the package and its declared dependencies in your Python environment:

```bash
python -m pip install -e .
```

Python 3.11 is the verified environment; `pyproject.toml` requires Python >=3.11 and reads the pinned runtime dependencies from `requirements.txt`. Launch each GUI separately:

```bash
python src/dessine/apps/DESSiNe_DM.py
```

```bash
python src/dessine/apps/DESSiNe_EL.py
```

Define **Condition A** and **Condition B** before comparing results. Record all four `gamma_*` values, population sizes, top-down settings, background duration, stimulus deadline, input amplitude, threshold, sampling interval, generator/protocol, trial count, and available random-seed provenance. Hold the task, classifier, smoothing, and recording protocol constant across A and B. DM and EL have different initial defaults, so copy the intended values explicitly between windows. DM fixes each top-down control population at 250 neurons; use `n_Ctr=250` in EL if you intend to match that setting.

In the implemented synapse formulas, `gamma_ei` controls E→I connectivity and `gamma_ie` controls I→E connectivity; `gamma_ee` and `gamma_ii` control E→E and I→I connectivity. Consult the implemented weights before equating these settings with the papers' symbols. For an exploratory comparison, keep `gamma_ee`, `gamma_ii`, sizes, and top-down settings fixed, and document the selected E↔I changes.

The revision supplies small identified publication arrays and summaries in `examples/figure_data/`, with an exact figure manifest. Run `python examples/publication_figures.py --output publication-output` for a complete no-simulation/no-LFS replot. This is a recorded-result worked example, not a new controlled model benchmark. The archived comparison uses gammaEE1.25/gammaII0/top-downoff, with EI=IE0 (ARCH-U) versus1.25 (ARCH-S), plus0.5 for the landscape overlay. Missing historical population, seed, timestep and generating-version information remains unknown. For controlled new experiments use fully specified matching protocols; do not append new-version trials to old cohorts merely because gamma values match.

## Route 1: Analyze provided data

### 1. Identify compatible files

Obtain the author-provided `.pkl` files and manifest. For each condition, the manifest should identify the exact network/task settings, producing software version and generator, trial counts, available seed information, evidence sign convention, and recording extent. Confirm that each file contains `metadata` and `result_list`, and that metadata supplies all four gamma fields and `evidence_strength` for EL; see [data format](data_format.md). Verify the RT convention of historical writers: some stored a sample index divided by 10, equivalent to milliseconds only at 0.1-ms sampling. Do not assign verified RTs to unknown producing versions or time steps. A filename or an LFS pointer is not a substitute for the actual result file.

For this workflow, select:

| Analysis | Required data for each condition |
| --- | --- |
| Full-scale landscape comparison | Matched **0%** evidence files |
| Performance/RT comparison | A complete set at **0, 3.2, 6.4, 12.8, 25.6, 51.2%** |
| RT-aligned landscapes | One consistent parameter group with samples covering the requested windows |

Files merge by embedded metadata. Differences in recorded protocol information can create separate groups even when the four gamma values match. Missing legacy metadata does not establish that two datasets used the same protocol.

### 2. Compare full-scale landscapes at 0%

1. In EL, click **Start**, select **Load data and plot**, and click **OK**.
2. Click **choose files** and select the compatible 0% files for A and B.
3. Click **Plot Energy_Landscape (full scale)**. Accept the comparison prompt to overlay the groups; the GUI supports up to five groups.
4. Use the same **State bound B (U(0)=0):** setting for both curves and click **Regenerate** after changing it. A value of zero uses the default plotting domain; a positive value restricts the state range.

Compare only the supported state interval. Note the shape near zero and any supported extrema; do not infer an absent basin or barrier from a gap. Here, “full scale” pools the available recording from stimulus onset within the state domain. It does not establish a stationary distribution or include an unrecorded post-decision trajectory.

### 3. Compare choice, accuracy, reaction time, and timeouts

Select all six evidence strengths for both conditions through **choose files**, then click **Plot Performance (6 strengths required)**. Each plotted parameter group needs its own complete six-strength set. Keep the protocol fixed across strengths and conditions.

First inspect outcome counts. If a strength has no accepted decision, its summaries are undefined: Performance/RT leaves a gap, and an entirely undefined RT panel is labeled. All groups show observed points without fitted curves; actual counts produce nominal Wilson95% intervals and decision times have descriptive SD bars. All six strength files are still required, even when a file contains only no-decision entries. Do not replace missing RTs with zero or drop timeouts to make a curve.

Interpret the outputs with their denominators:

- **P(right | decision)** is the fraction of accepted decisions that choose right. The GUI's performance calculation uses this quantity.
- **Accuracy given a decision** counts the evidence-favored choice. Positive evidence favors right; negative evidence favors left. At **0%**, accuracy has no defined correct side: report choice balance instead. The standard six-strength GUI sweep is nonnegative, so its positive-strength right-choice fraction equals conditional accuracy.
- **Decision time/RT** uses both left and right decisions, measured in milliseconds from stimulus onset. Stored tuple crossing times are absolute simulation milliseconds; analysis subtracts the file's `BG_len`.
- **No-decision fraction** counts trials without an accepted decision by the deadline over all requested trials. Such trials contribute neither a choice nor a decided-trial RT. Report them alongside conditional metrics; a faster mean among the remaining decisions can accompany more timeouts.

Use [the API reference](api.md) for `calculate_performance` and `calculate_fail_rate` when tabulating these quantities. Report trial counts and uncertainty with research comparisons; an apparent change from a small sample is descriptive.

### 4. Choose an explicit time-window origin

Select one compatible group, click **Plot Energy_Landscape changes by time**, and enter the desired start times. Each start creates a200-ms window; negative starts support pre-decision-relative inspection. In the analysis controls choose **Time-window origin:** explicitly: **Absolute** (simulation start), **Stimulus** (stimulus onset), or **Decision**. Default: Absolute. For the archived examples keep **Drift lag (ms):20**, **Minimum distinct trials per bin:10** and **Pre-decision pairs only** checked.

For manuscript Figure9 use starts650,700,750,800,850,900ms, Absolute,0.1-Hz bins and B=40 (B=0 uses the full40-Hz bound). These are absolute windows, not positive post-decision windows. Figure10 uses0.4-Hz bins and display bound30Hz; Figure8 uses0.1Hz and40Hz. Bin width is an estimator setting, not extra trials.

Both pair endpoints must lie within the window, recorded support and selected pre-decision interval. Missing post-decision activity is not reconstructed. Unsupported bins stay missing and unsupported windows produce a message. For decision-relative inspection, select Decision and intervals actually covered by the recording.

## Route 2: Generate a small local demonstration

### 1. Inspect a single trial in DM

1. In **Parameter Setting**, enter the recorded A settings and click **Confirm**.
2. In **Running Trial**, set **Background Length:**, **Duration:**, **Sensory Input:**, **Evidence Strength(%):**, and **Threshold:**. Start with **0%** to inspect unbiased competition, or **3.2%** for a weak rightward input bias.
3. Click **Start Running**. Observe the E_L/E_R firing-rate traces, their separation, threshold crossing, and subsequent activity. Use **Reset Network** before another inspection.
4. Return to the parameter window, enter B, and repeat at the same evidence strength and with the same trial settings.

For a software exercise, A can use the displayed defaults and B can use explicitly recorded exploratory E↔I settings. These are user-selected illustrative settings, not author-confirmed research conditions. A single stochastic trajectory establishes neither an accuracy change nor a speed–accuracy trade-off. **DM does not save PKLs**; use EL or the scripted example for saved batches. Its interactive decision display should not replace the batch classifier for quantitative comparisons.

### 2. Generate a batch in EL

Start with energy mode for a small GUI exercise. A live Performance/RT sweep calls its plotter **before** offering to save; its missing-summary display now permits undefined values without treating them as zero. The headless script also retains these missing values. For a GUI sweep, the existing steps are:

1. Click **Start** and choose **Run new trials (energy landscape)** for a 0% batch, or **Run new trials (performance/RT)** for the six-strength sweep. Click **OK**.
2. Set **Use top-down**, **S value:**, **R value:**, and, when enabled, **n_Ctr:**; click **Next**.
3. Enter the same network and task settings used in your comparison, including **num_trial:**, **threshold:**, **trial_len (ms):**, **BG_len (ms):**, and **input_amp:**. The displayed small trial-count default is suitable for checking the workflow, not estimating a research effect. Click **Go to Execution**.
4. For energy mode, set **Energy-mode Evidence Strength(%):** to **0**. Click **Run**. Performance/RT mode automatically sweeps the six strengths.
5. After plotting, accept the save prompt to choose output paths. Energy mode saves one PKL; performance/RT mode offers one PKL per strength. Repeat for B with the same protocol, then load the saved files using Route 1.

### 3. Run the headless example

From the checkout root:

```bash
python examples/batch_simulation.py
```

This script has no command-line options. Review its configuration constants before running; the checked-in small batch is an illustrative demonstration, not an author-confirmed A/B experiment. It generates the six evidence strengths and writes to a timestamped directory under `examples/output/`. Inspect the saved PKLs, `summary.json` and `trials.csv`, and use `performance_rt.png` and `energy_landscape.png` when the data support those plots. The [CSV specification](data_format.md#trial-level-csv-from-the-example) explains choice, stimulus-relative RT, missing values and retained metadata for external analysis. A landscape can be unavailable in a small batch; inspect the reported support rather than expecting a particular curve.

To make an exploratory A/B comparison, record two explicit configurations, change only the intended connectivity settings, and run both with the same script protocol. Keep the configuration and output directory with each result. The script's own settings, output metadata, and available seed information are the provenance for this exercise; they are not a replacement for the missing author protocol.

### 4. Respect the recording protocol

Core batches and EL share the PKL container and ten-field trial layout, but differ in stimulus and recording extent:

- The core runner saves the historical excitatory **decision-prefix** time, rate, and difference arrays. It subsequently simulates another **150 ms with stimulus** and **200 ms after stimulus removal**. Inhibitory rates retain their final **30-ms smoothing** over that longer recording and are truncated to the excitatory prefix length. The saved arrays align in time and length, but excitatory and inhibitory smoothing use different recording extents; later samples are not appended to the saved time grid.
- EL removes the stimulus at the accepted decision and saves trajectories including its **500-ms post-decision** phase.
- Accepted batch choices and crossing times are frozen online. Later samples do not revise them. A no-decision entry is `None` and contains no trajectory for landscape analysis.

Consequently, do not pool core and EL trials as one experimental protocol or directly attribute differences in their full-scale landscapes to connectivity. The headless example generally cannot support the same positive RT windows as an EL recording. Check the arrays and metadata before selecting windows; see [data format](data_format.md).

## Read the landscape as an estimate

For the excitatory state `x = rateER - rateEL`, the estimator bins finite-lag increments `(x(t + lag) - x(t)) / lag` to obtain conditional mean drift `v(x)`, then integrates its negative: **U(x) = -∫₀ˣ v(z) dz**, with **U(0)=0**. Rate is in Hz, lag/time in ms, drift in Hz/ms, and potential in Hz²/ms. This one-dimensional projection does not establish Markovian dynamics or identify the full circuit's fixed points.

The GUI adapter currently defaults to a **20-ms lag**, **0.1-Hz state bins**, a **±40-Hz domain**, and **ten distinct contributing trials per bin**. The low-level API retains a one-trial default for compatibility. These plotting settings do not establish statistical reliability. Use the same lag, binning, state bounds, smoothing, alignment, and minimum trial support across conditions; inspect sample and trial support through the analysis API. The lag must be an integer multiple of the saved sampling interval. Changes in lag or bin width can change the estimated shape.

Empty or insufficiently supported bins remain undefined. Integration retains the contiguous supported region spanning zero, rather than drawing across missing support. More trials may help, but do not guarantee coverage of every state. A potential minimum may be consistent with local restoring drift in the projection; interpreting it as a decision or resting attractor requires additional dynamical evidence. Barrier comparisons require supported extrema and matched estimation settings.

For each comparison, retain the source manifest, exact A/B configurations, outcome counts, conditional metrics, timeout fraction, and analysis settings. Describe what the observations support: changed behavior, changed projected dynamics, both, or an inconclusive small sample. Establishing a speed–accuracy trade-off requires evidence of the relationship between speed and accuracy under the controlled manipulation, rather than assuming it from inhibitory selectivity or a landscape's appearance.

For installation or workflow problems, follow [Support and Reporting Issues](../README.md#support-and-reporting-issues), including the version/source identity, settings and reproduction steps.


In DM1.2.4, Start Running is disabled after each attempt until Reset Network succeeds. Both buttons are disabled while the trial runs, including during Qt event processing. Reset clears recorded event annotations and restores the default network. The final nine-panel view can be scrolled on smaller displays so its event legend remains reachable.
