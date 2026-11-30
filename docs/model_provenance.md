# Model parameter provenance — author-review draft

**Status: source audit completed; numerical lineage and adaptation decisions
remain for the authors.** This document supports Reviewer 3's conductance
question. It is not an approved Methods section, a new parameter fit or a claim
that DESSiNe quantitatively reproduces either cited paper.

The audit uses executable assignments in
[`network_set.py`](../src/dessine/core/network_set.py), particularly
`create_synapses`, rather than its parameter-description docstring. The inspected
source SHA-256, extracted statements, primary-source downloads and arithmetic
checks are recorded in the [audit evidence](../validation/2026-11-30/reviewer23/model-provenance/README.md).
Values below are core-function defaults, not settings inferred for any figure.

## Representation and unit boundary

Brian2 declares the membrane variable and synaptic increments as dimensionless:
`v : 1`, `g_AMPA : 1`, `g_NMDA : 1`, and `g_GABA : 1`. For example,
`on_pre='s_AMPA += g_AMPA'` updates a state whose summed contribution is
`-s_AMPA*(v_post-Erev)`, and the membrane equation divides its normalized sum by
`tau`. Consequently, the raw effective coefficients below must **not** be labeled
nS or S merely because their names contain `g`. A physical-conductance comparison
requires the authors' explicit normalization and gating-state derivation.

The capacitance/leak literals have a different role: `0.5e-9 / 25e-9` and
`0.2e-9 / 20e-9` set the excitatory and inhibitory membrane time constants to
20 and 10 ms. Their literal values correspond to the stated SI capacitance/leak
parameters; they are not evidence that all synaptic coefficients use SI units.

The executable NMDA voltage-dependent denominator also needs an explicit
normalization check: it is `1 + 0.001*exp(-0.062*v_post)/3.57` with `v_post : 1`.
This must not silently be replaced in the Methods by the conventional physical
expression using membrane voltage in mV and extracellular magnesium in mM.
The placement of `3.57` outside the exponential is distinct from dividing its
exponent by `3.57`. The current code, its physical interpretation and any
calibration transfer must be distinguished; no NMDA equation was changed here.

## Constants that agree numerically with Wang et al. (2013)

The comparison source is the publisher's
[Methods: Single Neuron and Synapse Models](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0062379#s2).
Agreement establishes the listed constants, not a complete equation or model
equivalence.

| Quantity | Executable DESSiNe value | Wang 2013 | Author action |
| --- | --- | --- | --- |
| Excitatory capacitance / leak | `0.5e-9`, `25e-9`; derive `tau=20 ms` | 0.5 nF / 25 nS | Confirm intended inheritance and normalization. |
| Inhibitory capacitance / leak | `0.2e-9`, `20e-9`; derive `tau=10 ms` | 0.2 nF / 20 nS | Confirm intended inheritance. |
| Rest / reset / threshold literals | `-0.07`, `-0.055`, `-0.05` | −70 / −55 / −50 mV | Document voltage normalization. |
| Refractory period | `2*ms` | 2 ms | Cite source. |
| Excitatory / inhibitory reversal literals | `0`, `-0.07` | 0 / −70 mV | Document voltage normalization. |
| AMPA / NMDA / GABA decay | `2*ms`, `100*ms`, `5*ms` | 2 / 100 / 5 ms | Cite source; retain receptor distinctions. |
| NMDA event-update factor | `alpha=0.63` | 0.63 | Confirm the implemented gating equation's normalization separately. |

## Effective synaptic coefficients requiring lineage confirmation

`same` and `cross` refer to populations preferring the same or opposite choice.
Here `a = 1 + gamma`; the exact code key is shown for each family. The
`gamma_ee=1`, other-gamma-zero column evaluates the `init_parameters()` defaults.
All DESSiNe entries in this table are **dimensionless effective coefficients**.
The paper column contains physical conductances as published in
[Wang 2013 Table 1](https://journals.plos.org/plosone/article/figure?id=10.1371/journal.pone.0062379.t001).
Those columns are not directly convertible from the available evidence.

| Actual pathways and assignments | Formula in code | Core-default value(s) | Wang 2013, nS | Lineage / author decision |
| --- | --- | --- | --- | --- |
| E→E AMPA: `ge_AMPA_rec`, `ge_AMPA_cross` | `0.00013*a`, `0.00013/a`; `gamma_ee` | `0.00026`, `0.000065` | same/cross: 0.09 / 0.0429 | No verified conversion or tuning history. |
| E→E NMDA: `ge_NMDA_rec`, `ge_NMDA_cross` | `0.00062*a`, `0.00062/a`; `gamma_ee` | `0.00124`, `0.00031` | same/cross: 0.297 / 0.142 | Confirm base `0.00062` and selectivity transformation. |
| I→E GABA: `gie_GABA_same`, `gie_GABA_opposite` | `0.0151/a`, `0.0151*a`; `gamma_ie` | both `0.0151` | 1.398 | Confirm base `0.0151` and split-inhibition adaptation. |
| I→I GABA: `gi_GABA_rec`, `gi_GABA_cross` | `0.000108*31/a`, `0.000108*31*a`; `gamma_ii` | both `0.003348` | 1.075 | Explain multiplier `31`; no derivation located. |
| E→I AMPA: `gei_AMPA_same`, `gei_AMPA_opposite` | `0.00013*a`, `0.00013/a`; `gamma_ei` | both `0.00013` | 0.04 | Confirm normalized base and selectivity mapping. |
| E→I NMDA: `gei_NMDA_same`, `gei_NMDA_opposite` | `0.00038*a`, `0.00038/a`; `gamma_ei` | both `0.00038` | 0.13 | Confirm base `0.00038`. |
| NSE→E, E→NSE and NSE→NSE: `gnse_AMPA`, `gnse_NMDA` | `0.00005`, `0.00015` | same | NSE→E: 0.0429 / 0.142; →ExcBg: 0.05 / 0.165 | Explain reuse of one coefficient pair across these pathways. |
| NSE→I: `gnsi_AMPA`, `gnsi_NMDA` | `0.00006`, `0.00024` | same | 0.04 / 0.13 | Confirm adaptation and normalization. |
| I→NSE: `gins_GABA` | `0.000132*80` | `0.01056` | 1.398 | Explain multiplier `80`; no derivation located. |

In particular, the current docstring's `0.0006`, `0.0147` and `0.00036` do not
match the executable NMDA E→E, GABA I→E and NMDA E→I bases. The table reports the
executed `0.00062`, `0.0151` and `0.00038`. No code or historical calibration was
changed during this audit.

## BSI normalization: documented origin, pending transfer

Wang's Methods explains `0.3` as scaling the maximum working feedforward BSI
strength to approximately one; the normalization is specific to that model's
feedforward/feedback comparison. This origin is documented, rather than unknown.
It does not establish the validity of transferring that number to this code's
population sizes and normalized coefficients. [Wang 2013, BSI Methods](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0062379#s2)

The executable DESSiNe formulas are:

```python
re = 27.09627587529249
ri = 26.84231894755238
gctr_e_AMPA = params['S'] / (0.3 * re)
gctr_i_GABA = params['R'] * re * gctr_e_AMPA / ri
```

These are fixed reference literals, not firing rates measured during each run.
For nonzero `S`, the algebra gives
`gctr_i_GABA*ri/(gctr_e_AMPA*re) = R`. It does not demonstrate that actual control
population rates equal `re` and `ri`, nor that the resulting current balance
matches Wang's calibration. Optional Ctr1/Ctr3→E projections are AMPA and
Ctr2/Ctr4→E projections are GABA. The authors should supply the reference-rate
measurement, population setting, unit transformation and calibration protocol.
For `S=0`, a ratio formed by dividing the two zero inputs is undefined.

## Explicit implementation differences and unresolved sources

| Item | Current executable code | Primary comparison / evidence | Author action |
| --- | --- | --- | --- |
| Core population defaults | Each E=60, each I=50, NSE=280; optional each Ctr=125; top-down disabled | Wang Table 1: each E=240, one Inh=400, ExcBg=1120, each feedforward Ctr=500 | Explain resizing and inhibitory-population split. Numerical ratios do not prove a rescaling rule. |
| ExcBg source inconsistency | `n_NSE=280` is unambiguous as a code default | Wang body says 1100; its Table 1 says 1120 | State which original configuration was used; retain this discrepancy until resolved. |
| Background noise | E/NSE `1200*Hz`; I/control `2400*Hz`; `PoissonInput(..., target_var='v', N=1, ...)` | Wang describes 2400-Hz AMPA background | Explain rate and injection-method adaptation. |
| Background event increments | E `0.000723`, I `0.000727`, control E `0.000424`, control I `0.000746` | No verified physical-conductance conversion | Supply units/normalization and calibration evidence. |
| Liu et al. 2021 version | No numeric code-to-paper identity established | Official API confirms v2 dated 2021-11-02; direct full text and publisher XML returned HTTP 403 | Supply the exact cited v2 and supplements/source code, then map each inherited or adjusted coefficient. |

The indexed [Liu v2 primary text](https://www.biorxiv.org/content/10.1101/2021.10.05.463257v2.full)
supports the selective-inhibition and reduced-model context. It does not verify
the numerical provenance of these DESSiNe coefficients. Earlier verification of
a v1 author manuscript is not version-identical evidence for v2. The
[retrieval record](../validation/2026-11-30/reviewer23/model-provenance/README.md)
preserves these access limits.

## Required author decisions before manuscript adoption

1. Classify each effective coefficient as inherited, analytically transformed,
   empirically adjusted or unresolved. Provide a paper version, equation/table,
   original script or dated calibration record for each classification.
2. Provide the complete physical-to-normalized equation derivation, including
   membrane, receptor gating (especially the executable NMDA denominator),
   voltage and background-input conventions.
3. Explain `31`, `80`, fixed `re`/`ri`, and the retained `0.3` normalization under
   the current population sizes. State any fit target and fitting procedure;
   do not infer them from names or decimal precision.
4. Confirm which configuration generated the manuscript figures. Core defaults,
   GUI defaults, examples and historical figure settings are distinct records.
5. Approve a short Methods statement describing the model as an adaptation and
   documenting confirmed departures. Do not describe unverified weights as
   copied verbatim from Wang or Liu.
