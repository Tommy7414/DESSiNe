# Reviewer 2 figure and provenance audit

Audit date: 2026-11-29. This audit inspects existing assets and source; it does not regenerate scientific results or modify the submitted PDF, original manuscript, raster figures, model, or simulation code.

## Reviewed artifacts and identification

The reviewed submission is `/Users/Jer_ry/Desktop/DESSiNe_main_0313_v2_2.pdf`, SHA256 `1ab68de963d65f32b456f4d703ee9663862f640207e6193f7d667b5d561f9f13`. It contains 10 physical landscape sheets, each showing two manuscript pages. The separate 20-page source PDF is `/Users/Jer_ry/Documents/神經生物學/神經計算/DESSiNe_main_source/paper_tex/DESSiNe_main_0313_v2.pdf`, SHA256 `3137083362cf5486dad01acfca5473ba092d85ce284b0aedf3c9aa81529e451d`.

The inspected LaTeX is `/Users/Jer_ry/Documents/神經生物學/神經計算/DESSiNe_main_source/paper_tex/main.tex`, SHA256 `08281084c5dc2ceaabc62c0a9cf14518ed7669e64ead6c0a12e88b26a8997b19`. Its `fig0` is displayed Figure 1; `fig1` through `fig5` are displayed Figures 7 through 11. Their captions agree in substance with the reviewed PDF. This identification does not establish a historical software commit or prove the entire source tree is the exact build input of the submission.

All six PNGs below were opened visually. Their decoded RGB pixel SHA256 hashes exactly match the embedded PDF images, independently of PNG container encoding. This verifies figure-to-image identity. It does not verify figure-to-trial-data identity.

| Displayed figure | LaTeX label | Image under `DESSiNe_main_source/` | Reviewed physical PDF page | Source PDF page | Image SHA256 |
| --- | --- | --- | --- | --- | --- |
| 1 | `fig0` | `fig1.png` | 2, left | 3 | `315a6ae410132856c0945db774a53e41bbaf28a1e371a606e27bda2c2d7b8607` |
| 7 | `fig1` | `Fig1_DESSiNe_EL.png` | 7, upper left | 13 | `9f1ba11521280b682e389c9569a44711faa5513ee0d7cf9fd6b625ac3f95da75` |
| 8 | `fig2` | `Fig2_DESSiNe_EL.png` | 7, lower left | 13 | `88711e0b573a97ac2bd200c9e39f6af99e76147fe4bbd9dd62503f9e523d63bc` |
| 9 | `fig3` | `Fig3_DESSiNe_EL.png` | 7, lower right | 14 | `0c89ebbb7cf57abc145ee3398af85701fb8f4641d4ca09478734eda31eb90a46` |
| 10 | `fig4` | `Fig4_DESSiNe_EL.png` | 7, upper right | 14 | `74694d12090b7ee72e59bb240a21a702bbbcc74e9a6d8482faff4dcc0861f508` |
| 11 | `fig5` | `Fig5_DESSiNe_EL.png` | 8, upper left | 15 | `1b8e42d51d43688a2f794cf065d247529afe4517b70aebea2f8fbca92749e048` |

Rendered full-page evidence is under `validation/2026-11-29/reviewer2/figure-evidence/` (`pdf-02.png`, `pdf-07.png`, `pdf-08.png`). Machine-readable observations, including RGB hashes, are in `validation/2026-11-29/reviewer2/figure-observations.json`.

## Minimal figure corrections and caption drafts

These drafts deliberately contain only image-supported descriptions and explicitly disclosed provenance gaps. Author actions below each draft are necessary to turn them into reproducible final figure legends. A default from a present-day GUI must not be substituted for an unrecorded historical setting.

### Figure 1

**Direct observations.** Population labels are `Exc_L`, `Exc_R`, `Inh_L`, `Inh_R`, and `ExcBg`; controller labels are `Ctr1` through `Ctr4`. Black triangle-headed and red bar-headed top-down connections are solid. The caption's reference to dashed top-down arrows is incorrect. Blue arrows depict sensory input and downward output/readout paths. Controller-to-left and controller-to-right connections are distinct from the recurrent network's arrows.

**Minimum correction.** Standardize the five population labels to `E_L`, `E_R`, `I_L`, `I_R`, and `NSE`, or supply their exact mapping in the caption if the source diagram cannot be edited. Correct “dashed” to “solid” while preserving the existing excitatory/inhibitory arrowheads. No editable vector source was found in the inspected manuscript source tree; an author-supplied original is needed for an editable label correction. Avoid a generative raster redraw of a scientific circuit.

**Caption replacement draft, valid with the current raster:**

> Circuit schematic of DESSiNe. The labels Exc_L, Exc_R, Inh_L, Inh_R, and ExcBg correspond to E_L, E_R, I_L, I_R, and the non-selective excitatory population NSE, respectively. Black triangle-headed connections are excitatory and red bar-headed connections are inhibitory. The solid connections from Ctr1/Ctr2 to Exc_L and Ctr3/Ctr4 to Exc_R represent excitatory and inhibitory top-down inputs. Blue arrows indicate sensory inputs and output/readout paths. The decision variable is the firing-rate difference x = r_ER - r_EL. This schematic does not specify a numerical simulation condition.

**Author action.** Confirm the schematic-to-implementation population mapping, provide the editable diagram if available, and relabel it consistently. If relabeled, simplify the first two caption sentences accordingly. Do not state numerical S or R values for this schematic.

### Figure 7

**Direct observations.** The image is a 3-by-3 monitor summary: representative membrane traces in the left column, spike rasters in the center, and population rates in the right. Rows are excitatory, inhibitory, and NSE. Tick values are visible, but every axis lacks a descriptive label and unit. Left-column values span -0.08 to 0.00; right-column axes span 0 to 120. Time ticks include 0, 500, 1000, and 1500. The decision text is clipped at the right edge after the visible string `E_R Firing, RT = 1160.9...`. No threshold line, stimulus-onset marker, stimulus-offset marker, or phase shading is present. The image alone cannot locate the background/stimulus transition or certify how much recorded time follows stimulus offset. A falling final sample can also be a smoothing boundary effect and must not be interpreted as relaxation.

**Source-supported labels, not historical settings.** `src/dessine/core/plot_func.py` plots monitor time divided by `ms`, raw membrane state `v`, and population firing rates. `src/dessine/core/network_set.py` declares `v` dimensionless (`: 1`); the plot applies no volt conversion. The supported axis labels are therefore `Time (ms)`, `Membrane potential (model units)`, `Neuron index`, and `Firing rate (Hz)`. Physical V/mV calibration requires author confirmation and must not be inferred from the numerical range. The current caller passes a 10-ms smoothing width; that does not prove this historical figure used it. The final DM decision calculation also differs from the caption's simple “first threshold crossing” description and uses a 30-ms smoothed trace; the exact historical routine needs confirmation.

**Minimum correction.** Regenerate this existing monitor layout from identified monitors/records with labels, an unclipped decision annotation, and event markers using actual run timings. Do not infer event times from the raster or assume that an apparent 500-ms tail proves a particular offset time. If no run record can be recovered, preserve it as an explicitly historical illustration and remove claims that all three phases or relaxation are demonstrated. The present live DM axis-label issue is separate: labels set once before subsequent `ax.cla()` calls are cleared by those calls.

**Caption replacement draft, valid with the current raster:**

> Historical single-trial monitor summary. Rows show the excitatory populations E_L/E_R, inhibitory populations I_L/I_R, and NSE. Columns show a representative neuron's membrane trace, population spike raster, and population firing rates. The visible readout indicates an E_R decision; its reaction-time annotation is clipped. The archived image omits axis labels and event markers, so the background, stimulus, and post-decision intervals cannot be identified independently from this figure. The original run settings and event times have not yet been recovered.

**Author action.** Supply population sizes, all four gamma values, top-down status/S/R, input amplitude, evidence strength, threshold, background/stimulus/post-decision durations, simulation dt, smoothing widths, decision definition, seed, and source version. Confirm the physical calibration of the dimensionless membrane state before labeling it in V or mV. Supply the actual recorded monitor state or a reproducible replacement run; DM's no-file-output design means a missing `.pkl` is not by itself evidence of an export failure. A replacement caption can then state the verified units and phase timings with the measured decision time.

### Figure 8

**Direct observations.** One dashed curve is labeled `gammaEE=1.25, gammaEI=1.25, gammaIE=1.25, gammaII=0.0 / strength=0.0`. The x-axis is `Delta E rate (Hz)` and visible ticks run -40 to 40. The y-axis is `U(x) (a.u.)`; the curve is approximately zero near x=0 and falls to about -530/-545 at the domain edges. This is a central maximum over the displayed domain; it does not display two bounded potential minima. No S/R, trial count, input amplitude, threshold, lag, or source-file identifier appears in the image.

**Caption replacement draft:**

> Historical full-scale potential estimate for the legend condition (gamma_EE, gamma_EI, gamma_IE, gamma_II) = (1.25, 1.25, 1.25, 0.0) at 0% evidence strength. The horizontal axis is x = r_ER - r_EL in Hz, displayed over approximately -40 to 40 Hz; the vertical axis is U(x) in the arbitrary units used by the original plot. The plotted curve is referenced to approximately U(0)=0 and has a central maximum over this domain. The exact source-file subset, contributing trial count, software version, and original analysis settings remain unverified.

**Author action.** Identify the actual `.pkl` paths/hashes and included trial IDs, then confirm lag, smoothing, bin width, endpoint inclusion, integration normalization, baseline, and handling of unsupported bins. The available baseline source uses 20-ms finite increments and 0.1-Hz bins, but this is evidence of that source's behavior, not proof of the historical image's generating version. Do not silently change the vertical unit/normalization while retaining this raster.

### Figure 9

**Direct observations.** The six legend intervals are 650-850, 700-900, 750-950, 800-1000, 850-1050, and 900-1100 ms. These are overlapping 200-ms windows advanced by 50 ms. The GUI control reads `Boundary value B (integrate from x = -B): 15.0`. The x-axis is `Delta E rate (Hz)`, about -15 to 15; y-axis is `U(x) (a.u.)`. Curves start near zero on the left, consistent with a left-boundary reference, and do not satisfy U(0)=0. Central heights rise from the first window to the second/third, then fall for later windows. The claim “later windows deepen” is not a monotonic description of this picture. There is no visible parameter legend or evidence-strength indicator, so “the same parameter set” as Figure 8 cannot be verified from this image.

**Critical alignment limit.** The image says “ms” but does not display the time origin. The baseline GUI analysis function has candidate RT scaling and an absolute-time fallback. The separately recorded cohort audit (`legacy_alignment_audit.json`) found zero properly decision-aligned contributors for these positive 650-1100-ms windows in one archived 0%-evidence cohort: 700 requested, 422 recorded, maximum retained tail about 29.9 ms after stored RT. All 422 recorded traces instead contributed through that baseline function's absolute-time fallback. This is not proof that this screenshot used those nine files; no figure-to-file manifest was recovered. It does show why the submitted claim of RT alignment cannot be accepted solely from window labels.

**Caption replacement draft:**

> Historical time-window potential display with six overlapping 200-ms windows, starting at 650, 700, 750, 800, 850, and 900 ms. The displayed integration boundary is B=15 Hz and the horizontal axis is x = r_ER - r_EL; U(x) is shown in the original plot's arbitrary units and is referenced near the left boundary. The curves vary non-monotonically across these windows. The window time origin, parameter condition, source trials, and generating analysis version have not yet been verified; the image alone does not establish decision alignment.

**Author action.** Supply the exact data subset, time origin and allowed intervals, contributing-trial counts for every window/bin, lag, bin width, and baseline. Regenerate with an explicit alignment policy if decision alignment is intended. Do not present an unavailable positive post-decision window as successful evidence of post-decision dynamics or automatically replace it with stimulus-aligned data without labeling that change.

### Figure 10

**Direct observations.** Three dashed curves at `strength=0.0` are labeled (gamma_EE,gamma_EI,gamma_IE,gamma_II) = blue (1.25,1.25,1.25,0.0), orange (1.25,0.0,0.0,0.0), and green (1.25,0.5,0.5,0.0). The x-axis is `Delta E rate (Hz)`, approximately -30 to 30. The y-axis is `U(x) (a.u.)`; each curve starts near zero at the left boundary and has a positive central maximum (roughly 260, 330, and 350-360 a.u.). This baseline differs visibly from Figure 8's near-zero central value. No S/R values appear. The caption's `Fig. 2` reference targets the GUI/workflow figure rather than Figure 8.

**Caption replacement draft:**

> Historical full-scale potential comparison at 0% evidence strength for three legend conditions: (gamma_EE,gamma_EI,gamma_IE,gamma_II) = (1.25,1.25,1.25,0.0), (1.25,0.0,0.0,0.0), and (1.25,0.5,0.5,0.0). The horizontal axis is x = r_ER - r_EL over approximately -30 to 30 Hz; the vertical axis is U(x) in the original plot's arbitrary units. Each displayed curve is referenced near its left boundary. Exact source-file subsets, trial counts, top-down settings, and generating analysis versions remain unverified.

**Author action.** Confirm each curve's manifest and analysis parameters, especially bound/baseline and normalization. Do not claim identical settings to Figure 8 until the difference in displayed domain and potential reference is documented. Remove the misleading `Fig. 2` cross-reference or replace it with an actual LaTeX reference to Figure 8 when a verified methodological comparison is intended.

### Figure 11

**Direct observations.** Two vertically stacked panels compare two groups: blue (gamma_EE,gamma_EI,gamma_IE,gamma_II)=(1.25,0,0,0.0), orange (1.25,1.25,1.25,0.0). The upper y-axis is `Performance`; the lower y-axis is `Reaction Time (ms)`. The common x-axis is `Evidence Strength (%)`, logarithmically spaced from 1 to 100. Visible data markers occur at 3.2, 6.4, 12.8, 25.6, and 51.2%; there is no displayed 0% marker. Smooth performance lines, dashed RT lines, square RT markers, and RT error bars are visible. The image has no title bar or GUI controls, so it does not establish the exact export/capture route. No trial counts, S/R, background length, or source identifiers appear.

**GUI distinction.** `src/dessine/apps/DESSiNe_EL.py:604` constructs two stacked axes for multi-group comparison; `:655-660` embeds that Matplotlib figure in a GUI `PlotDialog`. The single-group helper in `src/dessine/core/functions.py:672` instead constructs one plot with dual y-axes. Therefore the submitted two-panel layout is compatible with the multi-group GUI. Panel layout does not prove that it was created by a standalone script. The generating route/version is still unverified.

**Statistics distinction.** The archived baseline `calculate_performance` computes P(E_R | decided), with RT mean/population SD for E_R choices only and no background subtraction. The currently inspected implementation documents stimulus-relative RT over both decision sides. The screenshot cannot distinguish these definitions, and its original caption cannot be used to backfill them as independently verified facts. Error bars are visible; their SD interpretation requires source/version confirmation.

**Caption replacement draft:**

> Historical two-group performance and reaction-time comparison. Blue denotes (gamma_EE,gamma_EI,gamma_IE,gamma_II)=(1.25,0,0,0.0), and orange denotes (1.25,1.25,1.25,0.0). The upper panel shows performance with smooth connecting curves; the lower panel shows reaction-time summaries in ms with error bars. Evidence strength is displayed on a logarithmic axis from 1 to 100%, with visible markers at 3.2, 6.4, 12.8, 25.6, and 51.2%; 0% is not displayed. This layout is supported by the multi-group DESSiNe_EL GUI. The exact source trials, generating version, performance denominator, RT time origin/population, fit settings, and error-bar definition remain to be confirmed.

**Author action.** Identify the generating GUI branch or standalone command and its exact version; specify requested/decided/no-decision counts by group and evidence strength, denominator, RT population, time origin, SD versus SEM/CI, and fit algorithm. State whether 0% data enter a fit despite being hidden on the logarithmic axis. To claim a six-condition empirical display, either add a clearly labeled 0% inset/separate position or describe explicitly that only five positive-strength markers are visible. Do not infer trial counts from similar archived cohorts.

## Provenance and reproducibility boundary

The original manuscript says corresponding example `.pkl` files are provided in the repository but gives no file identifiers or figure-to-file selection manifest. During this review the user confirmed that no source filenames or plotting records are known; the numerical data mapping must remain pending. The existing audit covers 85 archived files / 4,906 requested trials and excludes exact duplicates; it establishes metadata of that archive, not which files produced any individual screenshot. Matching gamma values and evidence strength are insufficient to assign a figure to an archived cohort, since multiple runs/versions may share them. Historical seeds, network sizes and source versions are already reported unknown by that audit.

For Figures 7-11, source numerical record IDs, included trial counts, historical seed, full numerical settings, and exact generating version are unresolved unless explicitly visible above. PNG modification times, PDF creation metadata, manuscript version numbers, and a release mentioned in Availability do not establish the generating software version. Figure 1 is a conceptual schematic; numerical trial counts are not applicable to it.

Before asserting full reproducibility, obtain for every numerical figure: (1) exact source paths and immutable hashes; (2) included/excluded trial identifiers and requested/decided counts per condition/window; (3) complete simulation and timing parameters; (4) exact code commit/release and environment; and (5) plotting/analysis command with alignment, smoothing, lag, binning, normalization, boundaries, missing-data policy and statistical definitions. If unavailable, state that this is a historical screenshot and regenerate a separately identified replacement rather than inventing the missing provenance.

## Diagnostic gate record

**Most likely cause:** the figure legends contain generic/default descriptions that are incompletely matched to the embedded historical plots (high confidence for directly visible mismatches; exact generating code/data remain unverified).

**Evidence:** full-page PDF renders; visual review of all six source PNGs; exact RGB pixel matches between PDF embeddings and PNGs; original LaTeX captions; baseline and current plotting paths; existing archive and alignment audit summaries.

**Uneliminated possibilities:** historical GUI/script revisions, undocumented source subsets, different backgrounds/RT conventions, exported/cropped GUI figures, and changes in integration baseline. These can explain some mismatches but cannot be assigned without records.

**Verification SOP:** recover a figure manifest, verify hashes, execute its exact plotting path against identified source data, and compare axes/legends/numerical summaries to the original image; record any replacement figure as a new version. Verify phase markers against recorded stimulus events and window membership against retained time support.

**Next gate:** author source/metadata confirmation and visual review of any regenerated figures. No model change is implied by this audit.
