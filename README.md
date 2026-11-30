# DESSiNe 1.2.4 reviewer revision

[Versioned Zenodo source archive: DOI 10.5281/zenodo.24691968](https://doi.org/10.5281/zenodo.24691968). This archive contains source; App downloads and large figure data are linked separately below.

**[Download verified version 1.2.4](https://github.com/Tommy7414/DESSiNe/releases/tag/release-1.2.4)** — macOS ARM64 DM/EL archives, Python wheel, source snapshot and SHA256 checksums. Release tag: `release-1.2.4`; runtime matches `reviewer-v1.2.4-r2`. See [release verification and remaining limits](docs/release_1.2.4.md).

For file roles and current versus historical outputs, see [the file guide](docs/files_guide.md). Both current macOS apps are placed directly in `dist/`; use the version shown in their window titles.

Start with the [worked tutorial](docs/tutorial.md), [core API](docs/api.md), [versioned data format](docs/data_format.md), [current figure audit](docs/figure_audit.md), and [deployment guide](docs/deployment.md).

Quick replot of identified publication results without simulation or raw LFS downloads:

```bash
python -m pip install -e .
python examples/publication_figures.py --output publication-output
```

Use `--raw --data-dir data` for current-engine reanalysis of checksum-verified original PKLs. The small estimates are separate from a new simulation. Scientific limits and reviewer-response scope are in [VALIDATION.md](VALIDATION.md); software tests do not establish whole-network convergence or complete published-model replication.

---

# A Brian2-based Spiking Neural Network Model for Decision-Making

This repository implements a spiking neural network model of **two-choice decision-making**, exploring how **balanced inhibition** and **selective inhibition** can shape decision dynamics. The model follows ideas from:

> **[1]** Wang, C.-T., Lee, C.-T., Wang, X.-J., & Lo, C.-C. (2013). *Top-Down Modulation on Perceptual Decision with Balanced Inhibition through Feedforward and Feedback Inhibitory Neurons*. PLOS ONE, 8(4): e62379. [Link](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0062379)

> **[2]** Liu, B., Lo, C.-C., & Wu, K.-A. (2021). *Choose carefully, act quickly: Efficient decision making with selective inhibition in attractor neural networks*. bioRxiv. [Link](https://www.biorxiv.org/content/10.1101/2021.10.05.463257v2)

---

## Overview

A **biologically plausible** spiking neural network model for decision-making tasks, implemented using [Brian2](https://brian2.readthedocs.io/). This model features:

* **Adjustable selective inhibitory connections**
* **Configurable top-down control signals**
* **Two separate PyQt5-based GUI tools** for:
  * Running simulations and visualizing results (`DESSiNe_DM.py`)
  * Advanced analysis of performance, reaction times, and “energy landscapes” (`DESSiNe_EL.py`)
* **Real-time** or **post-hoc** visualization of network dynamics and decision outcomes
* **Precompiled macOS Applications** (`DESSiNe_DMApp`, `DESSiNe_ELApp`) that allow users to run the full system without needing to install Python or any packages.

---

## Repository Structure

The codebase is organized under a `src/` package layout:

### `src/dessine/apps/` — GUI entry points
- **`DESSiNe_DM.py`**  
  A PyQt5 GUI for **single-session, real-time inspection** of the spiking decision network.  
  It is intended for interactive exploration (live traces and rasters) and **does not save** `.pkl` result files.

- **`DESSiNe_EL.py`**  
  A PyQt5 GUI for **batch runs and plotting**. It supports:
  (i) loading existing `.pkl` files to plot energy landscapes (full-scale or RT-aligned time-windowed) and Performance/RT;  
  (ii) running new batches to generate `.pkl` files; and  
  (iii) comparing parameter groups via metadata-based grouping/merging.

### `src/dessine/core/` — simulation, analysis, and plotting core
- **`network_set.py`**  
  Brian2 network construction: neuron groups, synapses, inputs, and monitors.  
  Includes optional top-down control (BSI parameters `S`, `R`, and `n_Ctr` if enabled).

- **`functions.py`**  
  Core simulation + analysis utilities used by the GUIs, including:
  - multi-trial simulation (e.g., `DataGeneration`)
  - data loading/merging by embedded metadata
  - energy landscape plotting (full-scale and time-windowed)
  - Performance/RT plotting

- **`plot_func.py`**  
  Lightweight plotting utilities primarily used for the DM live display (rasters/rates/traces).

- **`data_generator.py`**  
  A headless (no-GUI) runner for scripted batch generation of GUI-compatible `.pkl` files via `data_generator(...)`.  
  Output files follow the same metadata schema as the EL GUI and can be loaded/merged/visualized in `DESSiNe_EL.py`.

### `src/dessine/assets/` — GUI resources
- icons and images used by the GUIs and PyInstaller builds.

### `paper/` — manuscript and adopted figures
- The revised author manuscript is `paper/main.tex`; `jors_template.tex` remains the original template.
- See `paper/README.md` and `paper/figure_data_manifest.json` for build instructions and exact figure sources.

### `data/` — archived result files (Git LFS)
- The current figure manifest identifies the archived files used for the revised figures; unknown historical settings remain unknown.
- Small saved estimates in `examples/figure_data/` support a quick replot without downloading the raw archive. Obtain actual PKLs rather than LFS pointer text for raw reanalysis.
---

## Documentation and programmatic use

- [Research workflow tutorial](docs/tutorial.md): DM inspection, EL batches, landscapes and Performance/RT, with provided-data and local-demonstration routes.
- [Core Python API](docs/api.md): supported entry points, units, return values and a small research-copy GABA-decay modification.
- [Data-format specification](docs/data_format.md): schema version 2, metadata, trial records, time origins, grouping and legacy limitations.
- [Executable headless example](examples/batch_simulation.py): seed, small batch, PKL reload, summaries, trial-level CSV export and noninteractive figures. After installation, run `python examples/batch_simulation.py` from the checkout root; edit its illustrative constants for your study. One trial per strength checks the workflow, not a scientific effect.
- [Public figure data and download/replot instructions](docs/figure_data_access.md): per-figure images, small arrays and the 77 archived raw PKLs; includes exact selective Git LFS commands and availability limits.
- [Current figure audit](docs/figure_audit.md), [captions](docs/captions.md) and [source manifest](docs/current_figure_data_mapping.json): the identified replacement figures and their analysis settings. The [historical mapping](docs/figure_data_mapping.md) describes the earlier screenshots separately.
- [New Figure 7 demonstration](docs/figure7_replacement.md): recorded monitor arrays, declared settings, event timings and a publication rendering, explicitly separate from the historical figure.
- [Executable deployment](docs/deployment.md): DM/EL PyInstaller builds and the signing/notarization boundary.
- Author-review drafts: [parameter provenance](docs/model_provenance.md) and [spiking-model scope](docs/scientific_rationale_draft.md). These do not establish the history of unverified coefficients or a spiking-versus-rate benchmark.

**GUI-readable format and identical simulation protocol are different claims.**
Core and EL files share the container/schema and can be opened in EL. Core
continues sensory input for 150 ms after acceptance and then simulates 200 ms
without input; its saved E trajectories retain the accepted prefix, with final
smoothed I rates truncated to that grid. EL instead removes sensory input at
acceptance and saves its 500-ms post-decision recording. Metadata distinguishes
these generators/protocols; do not merge them as one experiment. DM's interactive
decision display also differs from the batch classifier.


## Installation and Dependencies

* **Python 3.11 is the verified environment**; package metadata requires Python >=3.11. Other Python versions/platforms require their own verification.
* **[Brian2](https://brian2.readthedocs.io/)** for the spiking neural network simulation
* **PyQt5** for the GUI
* **Matplotlib**, **NumPy** and the other pinned runtime packages in `requirements.txt`; `pickle` and CSV support are part of Python's standard library.

For a code-only checkout that skips automatic downloads of large Git LFS objects:

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/Tommy7414/DESSiNe.git
cd DESSiNe
```

These instructions also work with a supplied revised checkout. Local revisions
must be published before cloning the public repository retrieves them. From the
checkout root, create a Python 3.11 environment and build/install a standard wheel
using a new, empty wheel directory:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip wheel --no-deps --wheel-dir wheelhouse .
python -m pip install wheelhouse/dessine-*.whl
python -m pip check
```

On Windows, activate `.venv\Scripts\activate` instead. `requirements.txt` is the
single source of the existing pinned runtime dependencies: `pyproject.toml`
reads it when building package metadata, so installing the package installs those
dependencies. For tests, additionally run `python -m pip install -r requirements-validation.txt`
and `python -m pytest`. The existing CI job also uses Python 3.11. Editable
installation (`python -m pip install -e .`) remains useful when modifying source.
No PyPI release is required. The [reviewer revision summary](docs/reviewer_revision_summary.md) and [final verification record](docs/final_verification.json) identify the final tests and app checks. Prior installation records describe earlier sources and do not establish that later edits pass.

---
## How to Use the GUIs

For Linux, use Python 3.11 and the [Linux installation guide](docs/linux_install.md),
which separates Qt/X11 libraries, offscreen startup and Agg headless use. The
pinned PyQt5 release provides a glibc x86_64 Linux wheel, with no native Linux
ARM64 wheel. The local Linux retest was blocked because the existing
Docker daemon was unreachable; the numerical-QC workflow is a separate offscreen/headless check, and interactive Linux remains unverified; see the [actual diagnostic log](validation/2026-11-30/reviewer23/linux/README.md).

### Option A: Prebuilt apps and release verification

Use the **[1.2.4 release](https://github.com/Tommy7414/DESSiNe/releases/tag/release-1.2.4)**, which provides the corrected macOS archives.
The old 1.2.3 macOS ZIP lost Qt symbolic links; its retained historical assets
should not be used to evaluate this revision.

| Download | Verified scope |
|---|---|
| [DM for macOS ARM64](https://github.com/Tommy7414/DESSiNe/releases/download/release-1.2.4/DESSiNe_DMApp-1.2.4-macos-arm64-adhoc.zip) | macOS 14.4.1 ARM64 local native launch; strict signatures and ZIP round trip |
| [EL for macOS ARM64](https://github.com/Tommy7414/DESSiNe/releases/download/release-1.2.4/DESSiNe_ELApp-1.2.4-macos-arm64-adhoc.zip) | Same verification as DM |
| [Python wheel, source and SHA256SUMS](https://github.com/Tommy7414/DESSiNe/releases/tag/release-1.2.4) | Fresh wheel installation; Ubuntu numerical/offscreen CI |

Both App archives are **ad-hoc signed, not Developer ID signed or notarized**.
Strict signature integrity does not imply Gatekeeper approval. See
[deployment and diagnostics](docs/deployment.md) before launch. Source/wheel
installation remains available for systems that cannot use these bundles.
New Windows/Linux standalone binaries are not included in this verified release;
use source/wheel installation rather than old binary assets.

> The DM app is for real-time inspection (single trial).  
> The EL app is for batch runs and plotting (multi-trial summaries, with optional `.pkl` saving/loading).

---

### Option B: Run from source (developers)
Create a Python environment and install dependencies, then run the entry scripts under `src/dessine/apps/`.

(Example)
```bash
python -m pip install -e .
python src/dessine/apps/DESSiNe_DM.py
python src/dessine/apps/DESSiNe_EL.py
```

---

### Download example data (Git LFS)

The revised figures use the identified cohorts in [the current manifest](docs/current_figure_data_mapping.json). The public [data directory](https://github.com/Tommy7414/DESSiNe/tree/main/data) contains the legacy archive; use the manifest included with this revision, since older releases do not include it. Historical seeds, population sizes, timestep and generating versions remain incomplete, so these files are not a fully specified controlled tutorial experiment. Use the supplied small arrays for the quick replot, checksum-verified PKLs for raw reanalysis, or the separate local simulation example for new data.

**Start with [the figure-by-figure data access guide](docs/figure_data_access.md).**
It links the exact manuscript images, Figure 7 monitors, small plot arrays and
copy-paste selective Git LFS commands. The 77 archived PKLs used for Figures
8–11 total 6.25 GB; anonymous access was checked on 1 December 2026. The supplied
small arrays support replotting without downloading them. GitHub source ZIPs can
contain LFS pointers rather than PKL payloads. The separate 442 new validation
trials publish scalar records, not their full rate trajectories.

Open verified files in EL via **Load data and plot** → **choose files**. Fetching
LFS objects alone does not establish which runs produced a publication figure.

---

## 1) Real-time single-trial inspection (DM)

**DM** is designed for **interactive, single-session visualization**.
It streams live signals (rates/rasters/traces) during one trial and is best for quickly understanding how parameter changes affect the decision process.
**DM does not save `.pkl` files.**

Run:

```bash
python src/dessine/apps/DESSiNe_DM.py
```

Typical steps:

1. Set population sizes (`n_E`, `n_I`, `n_NSE`), selectivity parameters (`gamma_ee`, `gamma_ei`, `gamma_ie`, `gamma_ii`), and optional top-down control (`S`, `R`).
2. Configure trial settings (e.g., background/stimulus duration, `input_amp`, `evidence_strength (%)`, and decision `threshold`).
3. Start running and inspect the real-time dynamics.

---

## 2) Batch runs + plotting (EL)

**EL** is designed for **multi-trial analysis and visualization**.
It can (a) **run batches** to generate results and optionally save `.pkl` files, and (b) **load existing `.pkl` files** (including files you generated locally) to plot energy landscapes and Performance/RT summaries.

Run:

```bash
python src/dessine/apps/DESSiNe_EL.py
```

EL provides three common workflows:

### (a) Load data and plot

* Load one or more `.pkl` files.
* Files are grouped/merged by **embedded metadata** (filenames do not matter).
* Supported plots:

  * **Energy landscape (full-scale)**: can overlay up to **5** parameter groups.
  * **Energy landscape (time-windowed / RT-aligned)**: requires a **single** consistent parameter group.
  * **Performance/RT**: requires a complete set of **six evidence strengths**: `0, 3.2, 6.4, 12.8, 25.6, 51.2 (%)`.

### (b) Run new trials (energy landscape)

* Choose a single evidence strength and run **N trials**.
* The energy landscape estimate becomes more stable with larger N (more decision trails).
* Optionally save the aggregated results as **one** `.pkl`.

### (c) Run new trials (Performance/RT)

* Run batches across the six evidence strengths (`0, 3.2, 6.4, 12.8, 25.6, 51.2 (%)`).
* Optionally save **six** `.pkl` files (one per evidence strength), which can later be loaded and compared.

> Note: All `.pkl` saving/loading is handled in EL (or via `src/dessine/core/data_generator.py` for headless batch generation).

---

## Model Architecture

1. **Neuron Model**
   * Spiking neuron implementation with AMPA, NMDA, and GABA synaptic currents.
   * Each neuron’s membrane potential follows equations defined in `src/dessine/core/network_set.py`.
2. **Network Structure**
   * Two excitatory populations (E\_L, E\_R) competing to make a **decision**.
   * Inhibitory populations (I\_L, I\_R) providing balanced or selective inhibition.
   * Non-specific excitatory neurons (NSE) contributing background drive.
   * Optional top-down input to modulate excitatory/inhibitory populations differently.
3. **Key Features**
   * **Selective Inhibition**: Configurable inhibitory connectivity for investigating competition and stability; behavioral effects depend on the parameter regime.
   * **Top-Down**: Additional input for biasing or speeding up decisions.
   * **Evidence Strength**: Stimulus bias that drives one excitatory population more than the other.
   * **Energy Landscapes**: Effective potentials from finite-lag population-rate drift, used to explore projected dynamics; identifying circuit attractors requires additional evidence.

---

## Saving & Loading Results

**Pickle files (`.pkl`).** Results are saved **by `DESSiNe_EL`, `data_generator()`, or helpers in `src/dessine/core/functions.py`** (e.g., `save_result_with_metadata`). `DESSiNe_DM` is live-only and does **not** save files. The EL app can load **multiple** `.pkl` files, group them by **internal metadata**, merge compatible trials automatically, and make combined plots.

**Schema version 2 metadata.** Current standard writers include:

```
gamma_ee, gamma_ei, gamma_ie, gamma_ii,
evidence_strength (%), num_trial, threshold, trial_len, BG_len, input_amp,
timestamp, top_down [and S, R if enabled], schema_version,
n_E, n_I, n_NSE, n_Ctr, dt_ms, generator, protocol, decision_classifier,
smoothing_exc_sigma_ms, smoothing_inh_sigma_ms, decision_time_origin,
source_sha256, analysis_source_sha256, generator_source_sha256, source_identity_status
```

Population sizes, simulation settings, protocols, smoothing and available source
hashes participate in grouping. `n_Ctr` participates only when top-down is enabled.
Missing population fields can be `"UNKNOWN"`; packaged-source hashes can be `None`.
Unknown legacy provenance is not replaced with current defaults. See the
[complete specification](docs/data_format.md) for exact rules and conditional fields.

**Result data (`result_list`).**
Each trial stores the decision flags and RT plus arrays used for energy-landscape analysis, in the format:
`[ER_flag, EL_flag, ER_RT, EL_RT, times, (ER-EL), rateER, rateEL, rateIL, rateIR]` (or `None` if no decision).

Times and stored crossings are absolute milliseconds; subtract the saved
`BG_len` for stimulus-relative RT. Rates are Hz. Current core outputs preserve
the original excitatory prefix and crop inhibitory tails to its time grid;
they do not save the continuation. The performance summary is
`P(right | decision)`, with both-choice mean/SD RT; report no-decision fraction
separately. Zero-evidence accuracy is undefined. No-decision PKLs contain no
trajectory for that trial.

---

## Example: Generating and Plotting Performance Curves (revised)

1. **Run New Trial (performance/RT)** in `DESSiNe_EL.py`
   Choose **Run new trials (performance/RT)** → set (optional) top-down `S, R` and network/simulation parameters → click **Run**. The app sweeps the six evidence strengths **\[0, 3.2, 6.4, 12.8, 25.6, 51.2] (%)**, then plots **Performance vs. Evidence Strength** and **Reaction Time**. You can optionally save **six** `.pkl` files (one per evidence strength), each with the metadata above.
2. **Post-hoc plotting**
   Later, choose **Load data and plot** in EL, select your `.pkl` files, and regenerate Performance/RT or Energy-landscape figures. For Performance/RT, a parameter group is plotted **only if** all six evidence strengths files are present.

Undefined choice/RT summaries remain gaps in Performance/RT plots; a completely
undefined RT panel is labeled accordingly. Loaded single/multiple groups and live
batches share two panels of connected raw summaries without fitted curves.
All six evidence-strength files are still required for GUI grouping;
a present file with no decisions differs from an absent file. Live plotting
still precedes the save prompt. See the tutorial before interpreting legacy RTs.

---

## Notes on Packaged Apps (revised)

If you distribute compiled apps, use consistent names such as:

* **`DESSiNe_DM.app`** – packaged live visualization (`DESSiNe_DM.py`)
* **`DESSiNe_EL.app`** – packaged analysis/batch runner (`DESSiNe_EL.py`)

These bundles embed Python and dependencies (no separate install). Double-click to launch. For platforms beyond your build target, re-package with PyInstaller on that OS.

---

### Numerical validation

DM and batch simulation share the percentage conversion `amp * (1 ± evidence_strength/100)`. Reproducible analytic tests, actual Brian2 checks, read-only archived-data analysis and the bounded headless study are described in [VALIDATION.md](VALIDATION.md). Reports distinguish conditional accuracy, both-choice stimulus-relative decision time, and no-decision probability. Actual118-pass remote numerical testing and both macOS builds are recorded in [the final verification record](docs/final_verification.json); local tests alone do not establish remote success.

---

## Support and Reporting Issues

Search [existing GitHub Issues](https://github.com/Tommy7414/DESSiNe/issues) first.
To report a bug or ask a usage question, choose **New issue** and describe the
smallest sequence of commands or GUI actions that reproduces it. Repository
Issues were confirmed enabled on 2026-11-30. The included bug-report form becomes
available after these revisions are published.

Please include:

- OS version and CPU architecture; DESSiNe release/commit or recorded source hash.
- For a downloaded app, its exact asset filename and the full launch/error text.
- For source or wheel use, Python version and relevant dependency versions
  (`python -m pip freeze` provides a reproducible list).
- Expected and observed behavior, full traceback/log, and reproduction steps.
- Relevant population sizes, gamma/top-down values, evidence, timing, threshold,
  seed if known, generator/protocol and metadata or analysis-window settings.
  Mark unavailable provenance as unknown.

Include screenshots when they clarify the problem. The
[tutorial](docs/tutorial.md), [API](docs/api.md) and [data format](docs/data_format.md)
describe the supported workflow and definitions. Model changes still require
source edits and renewed validation: DESSiNe is task-specific research software,
without a general neuron-model plugin or arbitrary GUI grouping interface.

## References

For theoretical background on balanced and selective inhibition, attractor neural networks, and top-down modulation, please see:

1. Wong KF, Huk AC, Shadlen MN, Wang XJ. Neural Circuit Dynamics Underlying Accumulation of Time-Varying Evidence during Perceptual Decision Making. Frontiers in Computational Neuroscience. 2007;1:6. Available from: https://doi.org/10.3389/neuro.10.006.2007.
2. O’Connell RG, Shadlen MN, Wong-Lin K, Kelly SP. Bridging Neural and Computational Viewpoints on Perceptual Decision-Making. Trends in Neurosciences. 2018;41(11):83852. Available from: https://doi.org/10.1016/j.tins.2018.06.005.
3. O’Connell RG, Kelly SP. Neurophysiology of Human Perceptual Decision-Making. Annual Review of Neuroscience. 2021;44:495-516. Epub 2021-05-04. Available from: https://doi.org/10.1146/annurev-neuro-092019-100200.
4. Okazawa G, Kiani R. Neural Mechanisms That Make Perceptual Decisions Flexible. Annual Review of Physiology. 2023;85:191-215. Epub 2022-11-07. Available from: https://doi.org/10.1146/annurev-physiol-031722-024731.
5. Wong KF, Wang XJ. A recurrent network mechanism of time integration in perceptual decisions. The Journal of Neuroscience. 2006;26(4):1314-28. Available from: https://doi.org/10.1523/JNEUROSCI.3733-05.2006.
6. Wang X. Decision Making in Recurrent Neuronal Circuits. Neuron. 2008 Oct;60(2):215-34. Available from: https://doi.org/10.1016/j.neuron.2008.09.034.
7. Rubin R, Abbott LF, Sompolinsky H. Balanced Excitation and Inhibition Are Required for High-Capacity, Noise-Robust Neuronal Selectivity. Proceedings of the National Academy of Sciences. 2017 Oct;114(44):E9366-75. Available from: https://doi.org/10.1073/pnas.1705841114.
8. Pettine WW, Louie K, Murray JD, Wang X. Excitatory–Inhibitory Tone Shapes Decision Strategies in a Hierarchical Neural Network Model of Multi-Attribute Choice. PLOS Computational Biology. 2021 Mar;17(3):e1008791. Available from: https://doi.org/10.1371/journal.pcbi.1008791
9. Roach JP, Churchland AK, Engel TA. Choice Selective Inhibition Drives Stability and Competition in Decision Circuits. Nature Communications. 2023 Jan;14(1):147. Available from: https://doi.org/10.1038/s41467-023-35822-8.
10. Roxin A, Ledberg A. Neurobiological Models of Two-Choice Decision Making Can Be Reduced to a One-Dimensional Nonlinear Diffusion Equation. PLOS Computational Biology. 2008 Mar;4(3):1-13. Available from: https://doi.org/10.1371/journal.pcbi.1000046.
11. Ye L, Li C. Quantifying the Landscape of Decision Making From Spiking Neural Networks. Frontiers in Computational Neuroscience. 2021;15:740601. Available from: https://www.frontiersin.org/articles/10.3389/fncom.2021.740601.
12. Finkelstein A, Fontolan L, Economo MN, Li N, Romani S, Svoboda K. Attractor Dynamics Gate Cortical Information Flow During Decision-Making. Nature Neuroscience. 2021;24(6):843-50. Available from: https://doi.org/10.1038/s41593-021-00840-6.
13. Liu B, White AJ, Lo CC. Augmenting flexibility: mutual inhibition between inhibitory neurons expands functional diversity. iScience. 2025;28(2):111718. Available from: https://www.sciencedirect.com/science/article/pii/S2589004224029456.
14. Wang S, Falcone R, Richmond B, Averbeck BB. Attractor dynamics reflect decision confidence in macaque prefrontal cortex. Nature Neuroscience. 2023;26(11):1970-80. Available from: https://doi.org/10.1038/s41593-023-01445-x.
15. Albantakis L, Deco G. Changes of Mind in an Attractor Network of Decision-Making. PLOS Computational Biology. 2011;7(6):e1002086. Available from: https://doi.org/10.1371/journal.pcbi.1002086.
16. Berlemont K, Nadal J. Perceptual Decision-Making: Biases in Post-Error Reaction Times Explained by Attractor Network Dynamics. Journal of Neuroscience. 2019;39(5):833-53. Available from: https://doi.org/10.1523/JNEUROSCI.1015-18.2018.
17. Parmelee C, Moore S, Morrison K, Curto C. Core Motifs Predict Dynamic Attractors in Combinatorial Threshold-Linear Networks. PLOS ONE. 2022 Mar;17(3):e0264456. Available from: https://doi.org/10.1371/journal.pone.0264456.
18. Bhatia A, Moza S, Bhalla US. Precise excitation–inhibition balance controls gain and timing in the hippocampus. eLife. 2019;8:e43415. Available from: https://doi.org/10.7554/eLife.43415.
19. Wang CT, Lee CT, Wang XJ, Lo CC. Top-Down Modulation on Perceptual Decision with Balanced Inhibition through Feedforward and Feedback Inhibitory Neurons. PLOS ONE. 2013;8(4):e62379. Available from: https://doi.org/10.1371/journal.pone.0062379.
20. Lo CC, Wang CT, Wang XJ. Speed-accuracy tradeoff by a control signal with balanced excitation and inhibition. Journal of Neurophysiology. 2015;114(1):650-61. Available from: https://doi.org/10.1152/jn.00845.2013.
21. Hennequin G, Agnes EJ, Vogels TP. Inhibitory Plasticity: Balance, Control, and Codependence. Annual Review of Neuroscience. 2017;40:557-79. Available from: https://doi.org/10.1146/annurev-neuro-072116-031005.
22. Reppert TR, Heitz RP, Schall JD. Neural mechanisms for executive controlof speed-accuracy trade-off. Cell Reports. 2023;42(11):113422. Available from: https://doi.org/10.1016/j.celrep.2023.113422.
23. Machens CK, Romo R, Brody CD. Flexible Control of Mutual Inhibition: A Neural Model of Two-Interval Discrimination. Science. 2005;307(5712):1121-4. Available from: https://doi.org/10.1126/science.1104171.
24. Jovanic T, Schneider-Mizell CM, Shao M, Masson JB, Denisov G, Fetter RD, et al. Competitive Disinhibition Mediates Behavioral Choice and Sequences in Drosophila. Cell. 2016;167(3):858-70.e19. Available from: https://doi.org/10.1016/j.cell.2016.09.009.
25. Mahajan NR, Mysore SP. Donut-like Organization of Inhibition Underlies Categorical Neural Responses in the Midbrain. Nature Communications. 2022;13(1):1680. Available from: https://doi.org/10.1038/s41467-022-29318-0.
26. Liu B, Lo CC, Wu KA. Choose Carefully, Act Quickly: Efficient Decision Making with Selective Inhibition in Attractor Neural Networks. bioRxiv. 2021. Preprint. Available from: https://www.biorxiv.org/content/10.1101/2021.10.05.463257.
27. Najafi F, Elsayed GF, Cao R, Pnevmatikakis E, Latham PE, Cunningham JP, et al. Excitatory and Inhibitory Subnetworks Are Equally Selective during Decision-Making and Emerge Simultaneously during Learning. Neuron.2020;105(1):165-79.e8. Available from: https://doi.org/10.1016/j.neuron.2019.09.045.
28. Shinn MW. PyDDM: A drift-diffusion modeling (DDM) framework for Python(software); 2018. GitHub repository, MIT License, accessed 30 July 2025. https://github.com/mwshinn/pyddm.
29. Gast R, Rose D, Salomon C, M¨oller H, Weiskopf N, Kn¨osche T. PyRates —A Python framework for rate-based neural simulations. PLOS ONE.2019;14(12):e0225900. Available from: https://doi.org/10.1371/journal.pone.0225900.
30. Chandrasekaran C, Hawkins G. ChaRTr: An R toolbox for modeling choices and response times in decision-making tasks. Journal of Neuroscience Methods. 2019;328:108432. Available from: https://doi.org/10.1016/j.jneumeth.2019.108432.
31. Stimberg M, Brette R, Goodman DF. Brian 2, an intuitive and efficient neural simulator. eLife. 2019 Aug;8:e47314.
32. Gewaltig MO, Diesmann M. NEST (NEural Simulation Tool). Scholarpedia. 2007;2(4):1430
