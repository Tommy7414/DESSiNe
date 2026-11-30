# Public data and reproduction of Figures 7–11

The numerical inputs for the adopted manuscript Figures 7–11 are publicly
available in [Tommy7414/DESSiNe](https://github.com/Tommy7414/DESSiNe).
The [current manifest](../paper/figure_data_manifest.json) maps manuscript figure
numbers to datasets in `figure_access`, lists the exact archived input files in
`source_files`, and records their SHA256 and byte size. Each raw-file entry now
has a repository-relative path, GitHub link and direct payload download URL.
The data URLs are pinned to immutable commit `dfeb6ff8d1098048e1b2d41c80b89fbfa0caa92e`, where
these data were already present. They do not depend on the author's filesystem.

## Find the figure, numerical arrays and raw input

All small arrays and CSVs below are under [examples/figure_data/](../examples/figure_data/).
The [PNG directory](../paper/figures/) contains the adopted manuscript exports.
Figures 1–2 are schematics and Figures 3–6 are workflow screenshots; they do not
have simulation cohorts in this manifest.

| Manuscript figure | Adopted image | Small data files | Raw input |
|---|---|---|---|
| 7 | [Fig1_DESSiNe_EL.png](../paper/figures/Fig1_DESSiNe_EL.png) | `figure7_monitors.npz`, `dm_demo_manifest.json` | Recorded monitors (NPZ) |
| 8 | [Fig2_DESSiNe_EL.png](../paper/figures/Fig2_DESSiNe_EL.png) | `landscape_gamma1.25.npz` | 9 PKLs; 0.93 GB |
| 9 | [Fig3_DESSiNe_EL.png](../paper/figures/Fig3_DESSiNe_EL.png) | `window_B40_*.npz` (six windows) | 9 PKLs; 0.93 GB |
| 10 | [Fig4_DESSiNe_EL.png](../paper/figures/Fig4_DESSiNe_EL.png) | `landscape_bin0.4_gamma*.npz` (three conditions) | 20 PKLs; 2.12 GB |
| 11 | [Fig5_DESSiNe_EL.png](../paper/figures/Fig5_DESSiNe_EL.png) | `behavior.csv`, `decisions.csv` | 75 PKLs; 5.95 GB |

The file counts overlap: Figures 8 and 9 use the same nine ARCH-S-0 files;
Figure 10 also uses that cohort. The union for Figures 8–11 is **77 PKLs,
6,245,095,700 bytes (6.25 GB)**. Do not add the table rows to estimate a download.
Figure 7's recorded monitors are ordinary Git files; its
[run manifest](../examples/figure_data/dm_demo_manifest.json) declares the new
illustrative trial and its settings. They are not the recovered source of the
historical screenshot. The [Figure 7 note](figure7_replacement.md) and [archived render script](../validation/2026-11-30/reviewer23/figure7/render_publication.py) explain that separate export. `publication_figures.py` handles
Figures 8–11, not Figure 7.

**Use the current Figure 9 files with `window_B40_` in their names.** The
`window_*.csv` and `window_*.npz` files without `B40` describe an earlier B15
export retained for provenance; they are not the adopted Figure 9 inputs.
Figure 10 uses the `landscape_bin0.4_` files, not the older 0.1-Hz estimates.

## Quick replot: no large data download or simulation

From a fresh source checkout, install DESSiNe as described in the
[tutorial](tutorial.md). To avoid downloading the large archive during cloning:

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/Tommy7414/DESSiNe.git
cd DESSiNe
python -m pip install -e .
python examples/publication_figures.py --output publication-output
```

The last command generates Figures 8–11 as PNG and PDF from the supplied
estimates and summaries. It checks potential integration but does not re-estimate
drift from raw trajectories. It records the mode and input manifest hash in
`publication-output/generation.json`. Layout can differ from the adopted PNGs;
use the PNG links above when the exact manuscript image is needed.

## Raw reanalysis: fetch only the files for the chosen figures

With Git LFS installed, run the following inside the repository. Change the
`selected` tuple to choose one or more manuscript figure numbers. Figure 7
needs no LFS files. The default below fetches all 77 files used by Figures 8–11.

```bash
git lfs install --local
include=$(python - <<'PYCODE'
import json
m = json.load(open('paper/figure_data_manifest.json'))
selected = (8, 9, 10, 11)
paths = sorted({p for n in selected
                for ident in m['figure_access'][str(n)]['raw_dataset_ids']
                for p in m['datasets'][ident]['files']})
print(','.join(paths))
PYCODE
)
if [ -n "$include" ]; then
  git lfs pull --include="$include" --exclude=""
fi
python examples/publication_figures.py --raw --data-dir data --output publication-reanalysis
```

If fetching a subset, pass the same selection to the final command, for example
`--figures 9`. The raw route verifies each PKL's full SHA256 before loading it,
then recalculates with the shared analysis functions. GitHub's source ZIP can
contain small LFS pointer text instead of the PKL payload; pointer files are
not usable simulation results. Each manifest `download_url` is an alternative
anonymous direct link to the actual payload. No author account is required for
these public data.

## What the public evidence does and does not cover

On 1 December 2026 (Asia/Taipei), an anonymous audit received download offers for
all 77 LFS objects; all 77 public payload URLs returned HTTP 200 with exactly the
manifest byte sizes. A separate full-content download of one PKL and the Figure 7
monitor archive was checked by SHA256. See the
[machine-readable access audit](figure_data_access_audit.json). This is a
point-in-time availability check; it is not a fresh full download of all 6.25 GB.

The separate **360 confirmation plus 82 finer-step validation trials** publish
[442 trial-level scalar records and analysis](../validation/reviewer-final/science/),
not all raw rate trajectories. Their behavioral scalar calculations can be
checked with `python examples/recompute_validation_scalars.py`; this does not
reproduce their landscape analysis from raw traces. Do not describe those new
trajectories as publicly archived or confuse them with the 77 historical PKLs.

The manifest retains historical generation hashes and workspace paths in fields
such as `source_archive` and `scalar_summary_source`. Those describe the original
internal audit; they are not download targets. The actionable paths are
`source_files[].path`, `datasets[].files`, `figure7.monitor_path`, and
`figure7.original_run_manifest`. Missing historical seeds, population sizes,
integration steps and generating versions remain unknown; access to the archived
data does not establish a fully specified independent simulation replication.

Data and figures remain subject to the repository's [license](../LICENSE).
