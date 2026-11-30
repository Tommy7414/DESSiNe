# Parameter-provenance and scientific-rationale evidence

Author-review drafts:

- [`docs/model_provenance.md`](../../../../docs/model_provenance.md): actual
  constants/formulas, bounded primary-paper comparison and pending author decisions.
- [`docs/scientific_rationale_draft.md`](../../../../docs/scientific_rationale_draft.md):
  proposed manuscript/response-letter wording, separated from approved text.

No model, parameter, manuscript or historical dataset was changed for this audit.
No spiking-versus-rate benchmark or new scientific validation was performed.

## Executable source evidence

[`source-audit.json`](source-audit.json) records the inspected
`src/dessine/core/network_set.py` hash, function-default arguments, assignment
line numbers and exact executable statements. `audit_sources.py` parses the AST
and does not import Brian2. The parameter-description docstring was not used as
the authority for effective coefficients.

```bash
python3 validation/2026-11-30/reviewer23/model-provenance/audit_sources.py > validation/2026-11-30/reviewer23/model-provenance/source-audit.log 2>&1
python3 validation/2026-11-30/reviewer23/model-provenance/derive_values.py > validation/2026-11-30/reviewer23/model-provenance/derived-values-success.log 2>&1
```

[`derived-values.json`](derived-values.json) evaluates approved arithmetic AST
nodes only. It records `init_parameters()` defaults, effective-weight values and
membrane time constants. `ms=1` and `Hz=1` mean numeric magnitudes in those units
for this arithmetic check. They do not convert dimensionless synaptic increments
into physical conductances. Source hashes in both JSON files must agree; the
final integration manifest remains a separate artifact.

The initial `derived-values.log` records a strict float-equality assertion
failure: the inhibitory time-constant arithmetic produced
`10.000000000000002`, a difference of about `1.78e-15` from 10. The recorder's
check now uses an absolute tolerance of `1e-12`; the successful run is retained
separately in `derived-values-success.log`. The model arithmetic was unchanged.

## Primary-source access and limits

| Source | Actual access in this session | Allowed use |
| --- | --- | --- |
| [Wang et al. 2013 publisher Methods](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0062379) | Publisher JATS XML and Table 1 page fetched with HTTP 200; payload hashes in `source-audit.json`; original files retained as `wang2013.xml` and `wang2013-table.html`. | Exact listed constants and Table 1 values; source-specific 0.3 explanation. Not a proven DESSiNe coefficient conversion. |
| [Liu et al. 2021 v2](https://www.biorxiv.org/content/10.1101/2021.10.05.463257v2.full) | Direct full text HTTP 403. Official DOI API returned v1/v2 metadata; its v2 XML link also returned HTTP 403. Indexed text from this primary v2 page was inspected through web search. | Selective-inhibition/reduced-model context only. No v2 numerical coefficient match established. |
| [Wong and Wang 2006](https://pubmed.ncbi.nlm.nih.gov/16436619/) | Publisher full text HTTP 403. PubMed abstract/Figure 1 text inspected through the web tool. A direct HTTP 203 response saved locally was a browser-check page, not the article. | The primary abstract/Figure 1 supports the existence of a two-variable reduction of a spiking decision circuit, not equivalence to current DESSiNe. |

The first bioRxiv API URL omitted the DOI prefix and returned an application
error despite HTTP 200; it is retained as `liu2021-api.json` and is not treated
as version metadata. The corrected official API response is
[`liu2021-doi-api.json`](liu2021-doi-api.json). Retrievals for that corrected URL,
PubMed and the version-specific XML are recorded in
[`followup-sources.json`](followup-sources.json).

Source-reading observations requiring particular care:

- Wang's body and Table 1 disagree about ExcBg count (1100 versus 1120).
  The draft preserves the discrepancy.
- Wang documents the 0.3 normalization's purpose. The unverified step is its
  calibration transfer to current DESSiNe, including fixed reference-rate
  literals and resized populations.
- Current source uses effective synaptic increments declared `: 1` and injects
  Poisson background into `v`; decimal similarity to a literature conductance
  is not a unit conversion.
- Earlier v1 verification recorded in `validation/2026-11-29/review_sources.json`
  does not establish version-identical numerical evidence for v2.

Most likely interpretation: DESSiNe retains several identifiable constants from
the cited modeling family but uses an adapted parameterization (**high confidence
for source facts; unknown confidence for numerical lineage**). Uneliminated
possibilities include a valid undocumented normalization, empirical calibration,
or inherited changes from intermediate code. The audit does not choose among
them. Verification requires the authors' original equations, script/version and
calibration records. The next gate is author scientific review before adopting
the draft wording or declaring provenance resolved.
