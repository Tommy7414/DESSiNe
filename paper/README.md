# DESSiNe manuscript

The revised author manuscript is `main.tex`; `main.pdf` is the compiled review copy. The original `jors_template.tex`/PDF and alternate `main_copy_1213.tex` remain separate reference files. The author manuscript was used as the revision base and backed up before integration.

## Build

With TeX Live/MacTeX, pdfLaTeX, BibTeX and latexmk, run from the repository root:

```bash
cd paper
latexmk -norc -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex
```

The generated file is `paper/build/main.pdf`. The supplied class, bibliography and local `vancouver.bst` support the build. The final installed1.2.4 source compiled to26pages with11figures; no undefined references or overfull boxes remained. The earlier moving-caption failure was corrected in this revision. Class/font and bibliography metadata warnings are recorded separately; missing metadata was not invented.

## Adopted figures and data

- `figures/`: exact eleven PNG assets supplied by the author under Desktop/plot, without raster editing.
- `figure_data_manifest.json`: exact source cohorts/files/hashes, analysis settings and known historical metadata gaps.
- `captions.json`: adopted LaTeX captions.
- `data/`: small scalar tables and saved arrays supporting Figures 7–11; `provenance/` retains the earlier generation records.
- `../examples/publication_figures.py`: quick replot of supplied estimates, with optional checksum-verified raw-PKL reanalysis.
- [Public data access and selective downloads](../docs/figure_data_access.md): per-figure image links, current arrays, raw PKLs and availability boundaries.
- `../docs/figure_audit.md`: adopted versus historical figure scope. Figure 9 uses B40 absolute windows; Figure 10 uses 0.4-Hz bins.

Quality Control and Example Usage are distinct sections. The paper reports partial descriptive agreement and numerical sensitivity; it does not claim whole-network timestep convergence, calibrated BSI behavior, or full quantitative replication of the cited models. See `../docs/reviewer_revision_summary.md`, `../VALIDATION.md` and `../docs/final_verification.json` for the current evidence and remaining limitations.
