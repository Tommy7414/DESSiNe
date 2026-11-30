# Current manuscript figure audit

The final `paper/main.tex` uses the exact 11 PNG assets supplied under Desktop/plot, copied without raster editing into `paper/figures/`. Captions are in [captions.md](captions.md); source checksums, settings, counts and limitations are in [current_figure_data_mapping.json](current_figure_data_mapping.json) and `paper/figure_data_manifest.json`.

| Figures | Adopted assets and scope |
|---|---|
| 1-2 | Simplified circuit/workflow schematics. NSE is a simulated excitatory population, distinct from independent Poisson input. Ctr1/3 excite E pools; Ctr2/4 inhibit E pools. The circuit is not a complete connectome. |
| 3-6 | Supplied GUI workflow screenshots, not the scientific conditions or sessions of Figures7-11. New analysis controls are documented in the API/tutorial rather than inferred from old screenshots. |
| 7 | Identified DM-DEMO, seed20261130, E60/I50 per side,NSE280,gamma=(1.2,0,0,0),top-downoff,51.2% evidence. Input on/off400/690ms; displayed crossing676.3ms uses the DM final readout. Saved monitors and run manifest are supplied under examples/figure_data/. |
| 8 | ARCH-S-0:422 recorded/700 requested; lag20ms,bins0.1Hz,min10 distinct stored trials/bin,pre-decision pairs,U0=0,Hz²/ms. |
| 9 | ARCH-S-0:B40Hz, six200ms absolute windows650-1100ms,step50ms,bins0.1Hz. All422 retained trajectories have some eligible pairs in each window, but supported state domains vary. No extrapolation. |
| 10 | ARCH-U/M/S:EI=IE0/.5/1.25; recorded/requested520/550,199/200,422/700. Bins0.4Hz. Orange shares Figure8's source cohort, not its bin width. |
| 11 | ARCH-U/S six strengths including0%; conditional right probability with nominal Wilson95% intervals; both-choice stimulus-relative mean decision time±descriptiveSD. Counts/timeouts in examples/figure_data/behavior.csv. No embedded table or fitted curve. |

These are new identified exports, not recovered numerical sources of the submitted historical screenshots. Historical population sizes, seeds, integration steps, generating versions and rate-smoothing widths remain unknown. Matching metadata does not prove identical historical experiments. Exact duplicate files were excluded; further independence is unverified. The figures do not establish whole-network convergence, physiological BSI calibration or complete published-model replication.

The old screenshot audit remains in [figure_audit_historical.md](figure_audit_historical.md). Legacy `figure_data_mapping.json` intentionally continues to describe unidentified historical screenshot sources; it is not the adopted manuscript map.

## Public data and reproduction

Use the [per-figure data access guide](figure_data_access.md) for direct image/data links, the exact selective LFS commands and the public-data boundaries. The union of the raw archived inputs is 77 PKLs (6.25 GB).

```bash
python examples/publication_figures.py --output publication-output
python examples/publication_figures.py --raw --data-dir data --output publication-reanalysis
```

The default replots small supplied estimates/summaries without simulation or raw LFS downloads. It checks potential integration but does not re-estimate drift from trajectories. The raw route uses checksum-verified original PKLs and current shared analysis. Pixel layout need not match the supplied publication exports; the declared numerical quantities do.
