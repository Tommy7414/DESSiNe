# DESSiNe manuscript

The software manuscript lives alongside the code so a commit can record matching
versions of the software, figures, and paper. Edit the files in this directory;
the original copy in `Downloads/Latex_Template` is retained separately.

## Files

- `main.tex`: default build target, retaining the imported filename.
- `main_copy_1213.tex`: alternate draft, preserved for comparison. Its filename
  alone does not establish which draft is the authoritative version.
- `dessine_refs.bib`: bibliography shared by the drafts.
- `jors.cls` and `jors_harvard.bst`: supplied journal class and bibliography style.
  `main.tex` uses the `vancouver` bibliography style from TeX Live/MacTeX.
- `figures/`: all 11 imported PNG figures, found through `\graphicspath` in both
  drafts.
- `jors_template.tex` and `jors_template.pdf`: supplied journal template reference
  files.

The import changes only the figure search path in the two drafts; it does not
revise manuscript content or merge the drafts.

## Build

Use TeX Live/MacTeX with `latexmk`, pdfLaTeX, and BibTeX. From the repository root:

```bash
cd paper
latexmk -norc -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex
```

The output is `paper/build/main.pdf` relative to the repository root. Generated
files are ignored by Git; source figures, including any future PDF figures,
remain eligible for version control. This command builds `main.tex`; the
alternate draft is retained independently.

### Import validation

On 2026-11-30 with TeX Live 2023, `main.tex` stopped at the `\path` commands in
the `demo_workflow` caption with `\url used in a moving argument`. The unchanged
Downloads original reproduced the same error when its parent figure directory
was added to `TEXINPUTS`. The import preserves these caption commands, so the
build is not yet successful in that environment.

All 18 source files were checked against the original: only the added
`\graphicspath{{figures/}}` line differs in each draft. All 11 figure references
in each draft resolve to files in `figures/`.

## Record changes

From the repository root, review and commit manuscript changes:

```bash
git add paper/
git diff --cached --stat
git commit -m "docs: revise manuscript"
```

When software and manuscript changes belong together, include their specific
paths in the same commit. Mark submission milestones with Git tags to preserve
the corresponding software and manuscript version.
