# Spiking-model rationale — author-review draft

**Status: proposed wording for author review, not inserted into the manuscript.**
This addresses Reviewer 2's question about what the spiking implementation adds
when a rate model might reproduce similar average behavior. It does not report a
new spiking-versus-rate comparison.

## Proposed manuscript paragraph

DESSiNe provides a task-specific spiking-network implementation for examining
two-choice decision dynamics. Individual neurons emit threshold-triggered spikes,
and their interactions retain AMPA, NMDA and GABA synaptic dynamics with
connection-specific weights. This representation supports inspection of
neuron-level stochastic activity alongside population firing rates and decision
summaries, while allowing researchers to modify particular connection classes in
the source model. It is intended as a transparent research and teaching starting
point for that level of description. Reduced rate-based or mean-field models may
capture similar population dynamics and average behavioral outcomes using
lower-dimensional descriptions. DESSiNe does not establish that explicit
spiking is necessary for every phenomenon illustrated here, or that it is
generally more accurate than a suitable rate model. A matched comparison of the
two model classes has not been performed in this revision.

## Proposed response-letter paragraph

We acknowledge that a suitably constructed rate-based model may reproduce
similar mean activity and choice/decision-time summaries. Our intended
contribution is accessible, extensible software for studying the existing
spiking decision-network formulation, including its neuron-level spike events,
synaptic dynamics and connectivity manipulations. The spiking representation
allows those microscopic events to be examined together with population-level
readouts; it is not presented as a proof that rate descriptions are inadequate.
We therefore propose to clarify the scope and avoid a general superiority claim.
This revision does not include a controlled spiking-versus-rate benchmark.

Use future/proposed tense until the authors approve and integrate the wording.
This draft must not be cited as evidence that the manuscript has already changed.

## Evidence and citation placement

| Proposed claim | Evidence / appropriate qualification |
| --- | --- |
| Explicit neuron-level spikes | `create_neuron_groups` uses Brian2 `NeuronGroup` with threshold, reset and refractory rules. |
| Receptor dynamics and pathway-specific manipulation | `create_synapses` defines AMPA/NMDA/GABA state updates and distinct E→E, E→I, I→E, I→I, NSE and optional control projections. Coefficients and normalized units are audited in [model provenance](model_provenance.md). |
| Microscopic and population readouts | `init_monitors` creates spike/state/population-rate monitors. Headless callers may disable spike/state retention; existing PKLs are not claimed to contain all spike events. |
| Stochastic activity | Current background inputs use Brian2 `PoissonInput`; this establishes a stochastic input mechanism, not validated biological noise statistics. |
| Rate/mean-field models can capture relevant population behavior | [Wong and Wang (2006), abstract and Figure 1](https://pubmed.ncbi.nlm.nih.gov/16436619/) describe a reduction from a spiking decision circuit to a two-variable model. This supports the general possibility; it does not prove equivalence to this DESSiNe implementation. |
| Selective inhibition also has reduced-model formulations | Indexed [Liu et al. (2021), v2](https://www.biorxiv.org/content/10.1101/2021.10.05.463257v2.full) describes mean-field reductions. Direct v2 full-text/XML retrieval was blocked, so numerical lineage remains unverified. |
| No comparative superiority demonstrated | No matched rate-model benchmark was carried out in this revision. Do not infer its outcome from software tests or demonstration figures. |

The verified source hash and primary-source access record are in the
[provenance audit evidence](../validation/2026-11-30/reviewer23/model-provenance/README.md).
Citation placement should follow the manuscript's existing bibliography style;
the literature sentence can cite Wong and Wang, while implementation claims
should reference this software's Methods/API description.

## Author approval required

- Confirm that neuron-level spiking, synaptic dynamics and connectivity-specific
  exploration express the intended research/teaching purpose.
- Confirm that the claimed readouts correspond to the demonstrated workflow;
  avoid implying that batch PKLs export spikes by default.
- Decide the final location and wording of the scope statement in the manuscript
  and response letter.
- If a future rate comparison is desired, specify matched inputs, noise,
  population readouts, decision rules and fitting criteria before interpreting
  performance differences. That comparison is outside this revision.
