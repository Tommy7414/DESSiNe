> Historical submitted-image record. The final manuscript uses identified replacements. See [current_figure_data_mapping.json](current_figure_data_mapping.json), [figure_audit.md](figure_audit.md), and `paper/figure_data_manifest.json` for adopted figures. Pending entries below refer only to old screenshots.

# Figures 7-11: image and numerical-data provenance

The submitted PDF image assets are identified; **none of the numerical source-file associations is author-confirmed**. The author explicitly requested that these remain pending. A matching parameter cohort is not a figure-to-PKL mapping. Machine-readable records: [figure_data_mapping.json](figure_data_mapping.json). Visual audit and caption drafts: [figure_audit.md](figure_audit.md).

| Figure / TeX label | Verified image source | Numerical source file | Simulation protocol | Parameters visible in the image | Trial count | Software version | Analysis settings |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 7 / `fig1` | `Fig1_DESSiNe_EL.png` | **Pending author** | Unverified | No complete run parameters; clipped E_R time readout is not verified RT provenance. | Unverified | Unverified | 3x3 panels; no axis labels or phase markers in submitted image; post-decision extent unverified. |
| 8 / `fig2` | `Fig2_DESSiNe_EL.png` | **Pending author** | Unverified | gammaEE = gammaEI = gammaIE = 1.25; gammaII = 0; evidence = 0%. | Unverified | Unverified | Visible x range −40 to 40 Hz; U labeled a.u.; lag/binning/normalization unverified. |
| 9 / `fig3` | `Fig3_DESSiNe_EL.png` | **Pending author** | Unverified | No parameter legend; do not borrow Figure 8 settings. | Unverified | Unverified | Six overlapping 200-ms windows, 650–850 through 900–1100 ms, 50-ms step; B = 15 Hz; alignment/normalization unverified. |
| 10 / `fig4` | `Fig4_DESSiNe_EL.png` | **Pending author** | Unverified | gammaEE = 1.25, gammaII = 0, evidence = 0%; (gammaEI, gammaIE) = (1.25, 1.25), (0, 0), (0.5, 0.5). | Unverified | Unverified | Visible x range −30 to 30 Hz; U labeled a.u.; reference differs visually from Figure 8; executed estimator unverified. |
| 11 / `fig5` | `Fig5_DESSiNe_EL.png` | **Pending author** | Unverified | gammaEE = 1.25, gammaII = 0; (gammaEI, gammaIE) = (0, 0), (1.25, 1.25); visible evidence markers 3.2–51.2%. | Unverified | Unverified | Two stacked panels, 2 groups; log evidence axis 1–100%; 0% marker absent; RT population/origin/error-bar definition unverified. |

## Required completion before a reproducibility claim

For every figure, identify exact source files or, for live DM output, the original monitor/session record or a fully specified replacement run. Supply checksums, inclusion/exclusion rules, requested/decided trial counts, complete network/task settings, software commit/source hashes, smoothing, RT origin, lag, binning, state bounds and potential reference. For Figure 11 also specify the RT population and uncertainty/error-bar definition. Current default settings are not historical evidence.

The existing read-only archive audit inventories real candidate PKLs, but no candidate has been promoted to a figure source. Figure 7 is a live-monitor display; current DM does not save a PKL automatically. Figure 9 positive windows require actual recorded support; the prior archive alignment audit is cohort-specific and does not identify the image source.

The standalone example can generate new illustrative PKLs and trials.csv. Those outputs are not the original data for Figures 7-11. No author-confirmed tutorial figure-data collection is currently available for download. README lists the code-only checkout and selective LFS procedure; use only an author-confirmed manifest for the publication figures.

## New Figure 7 in the manuscript revision

The revised manuscript separately identifies a [traceable new DM demonstration](figure7_replacement.md), with its actual monitor archive, declared settings, source hashes and event times. It replaces the historical screenshot for illustration only. The table and JSON above continue to describe the submitted historical figures; none of their pending numerical source associations has been promoted to confirmed. Figures 8–11 still require author records.
