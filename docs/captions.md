# Adopted figure captions

These captions match the exact 11 supplied PNGs adopted in `paper/main.tex`. The current figure manifest records sources, analysis settings and missing historical metadata. Original caption-reference notes are retained in the integration backup.

## Figure 1: `fig0`

```latex
\textbf{Circuit schematic of the DESSiNe decision network.} The model comprises two choice-selective excitatory populations ($E_L$ and $E_R$), two inhibitory populations ($I_L$ and $I_R$), and a nonselective excitatory population (NSE). Blue arrows indicate sensory input to $E_L$ and $E_R$ and the corresponding decision-output pathways. Black arrowheads denote excitatory projections, whereas red bar-ended connections denote inhibitory projections. When top-down modulation is enabled, Ctr1 and Ctr2 provide AMPA-mediated excitation and GABA-mediated inhibition, respectively, to $E_L$; Ctr3 and Ctr4 provide the corresponding inputs to $E_R$. Their relative drive is controlled through the balanced-synaptic-input (BSI) parameters $S$ and $R$. The enclosing outline labelled NSE schematically represents the nonselective excitatory background population rather than an additional Poisson noise source. Although its individual projections are omitted for clarity, NSE sends AMPA- and NMDA-mediated excitation to $E_L$, $E_R$, $I_L$, and $I_R$. Independent Poisson background inputs additionally drive these four populations and NSE. The choice variable is $x=r_{E_R}-r_{E_L}$, where $r$ denotes population firing rate.
\label{fig0}
```

## Figure 2: `demo_workflow`

```latex
\textbf{Scientific foundations and software workflows of DESSiNe.} The decision-circuit model draws on the balanced-synaptic-input and top-down-modulation framework of Wang et al. (2013) and selective inhibitory connectivity described by Liu et al. (2021). A shared Brian2 simulation core implements neuronal dynamics, synaptic interactions, and trial execution. \texttt{DESSiNe\_DM} supports real-time inspection of single-trial population activity (Fig.~\ref{fig1}), whereas \texttt{DESSiNe\_EL} supports batch generation, loading saved results, and analyzing effective energy landscapes and behavioral measures (Figs.~\ref{fig2}--\ref{fig5}).
\label{demo_workflow}
```

## Figure 3: `demo_DM`

```latex
\textbf{Parameter configuration and trial execution in DESSiNe\_DM.} The Parameter Setting dialog (left) specifies the excitatory, inhibitory, and NSE population sizes; four connectivity parameters ($\gamma_{EE}$, $\gamma_{EI}$, $\gamma_{IE}$, $\gamma_{II}$); and optional top-down input controlled by $S$ and $R$. After confirmation, the Running Trial window (right) allows users to set background and trial durations, sensory input amplitude, evidence strength, and the decision threshold before starting real-time visualization. The displayed values illustrate GUI operation and are not the configuration of the example trial in Fig.~\ref{fig1}.
\label{demo_DM}
```

## Figure 4: `demo_EL_1`

```latex
\textbf{Loading and analyzing existing results in DESSiNe\_EL.} Selecting \emph{Load data and plot} (left) opens an interface for choosing saved \texttt{.pkl} files. Compatible trials at a given evidence strength can be combined for full-scale or window-dependent effective-potential estimation (upper right), whereas performance/decision-time analysis organizes results from multiple evidence strengths under compatible network settings (lower right). The illustrated selections of three and eighteen files are examples, not fixed file-count requirements; the current performance interface specifies six evidence-strength levels.
\label{demo_EL_1}
```

## Figure 5: `demo_EL_2`

```latex
\textbf{Configuring an energy-landscape batch in DESSiNe\_EL.} After choosing \emph{Run new trials (energy landscape)} (upper left), users configure optional top-down parameters $S$, $R$, and the control population size (lower left), followed by neuronal populations, connectivity, trial count, timing, input amplitude, and decision threshold (upper right). The execution dialog (lower right) specifies the evidence strength for the batch. The screenshot shows an illustrative five-trial run at 3.2\% evidence with top-down control enabled. Five trials demonstrate the workflow but are not sufficient to establish a numerically converged landscape.
\label{demo_EL_2}
```

## Figure 6: `demo_EL_3`

```latex
\textbf{Performance/decision-time batch workflow in DESSiNe\_EL.} The user selects \emph{Run new trials (performance/RT)} (left), configures the simulation parameters, and launches trial execution (upper right). The application offers to save the generated results as \texttt{.pkl} files with metadata (lower panels), allowing subsequent loading and comparison across evidence strengths. Only representative stages of the GUI workflow are displayed; intermediate parameter dialogs are omitted.
\label{demo_EL_3}
```

## Figure 7: `fig1`

```latex
\textbf{Single-trial neural population activity in DESSiNe\_DM.} Rows show activity of the choice-selective excitatory pools ($E_L$, $E_R$), the inhibitory pools ($I_L$, $I_R$), and NSE. Columns show representative membrane variables (model units), spike raster plots (neuron index), and smoothed population firing rates (Hz). The example contains 60 neurons in each excitatory pool, 50 in each inhibitory pool, and 280 NSE neurons, with $(\gamma_{EE},\gamma_{EI},\gamma_{IE},\gamma_{II}) =(1.2,0,0,0)$, top-down modulation disabled, input amplitude 0.00156 (model units), 51.2\% evidence, and a 60-Hz decision threshold. Times are relative to simulation start: the dotted line marks stimulus onset (400 ms), the annotated DM decision readout occurs at 676.3 ms, and the dashed line marks stimulus offset (690 ms), followed by 500 ms of continued recording. The decision readout uses the existing final 30-ms smoothing, whereas the plotted rates use 10-ms smoothing; it is distinct from the input-offset event. This is a software demonstration, not recovered historical trial data. Source: DM-DEMO, seed 20261130, as identified in \texttt{figure\_data\_manifest.json}.
\label{fig1}
```

## Figure 8: `fig2`

```latex
\textbf{Full-scale effective potential at zero evidence.} The condition uses $(\gamma_{EE},\gamma_{EI},\gamma_{IE},\gamma_{II}) =(1.25,1.25,1.25,0)$ with top-down modulation disabled. Of 700 requested trials, 422 yield recorded trajectories retained for the estimate. The projected state is the firing-rate difference $x=r_{E_R}-r_{E_L}$ (Hz). The reported analysis uses a 20-ms drift lag and 0.1-Hz state bins, with at least ten contributing trials per supported bin. The resulting effective potential $U(x)$ has units Hz$^2$/ms and is referenced to $U(0)=0$. Within the displayed domain, the profile is relatively flat near the center and decreases toward larger $|x|$; this projected profile alone does not establish the stability of distinct attractor basins. Source: ARCH-S-0 in \texttt{figure\_data\_manifest.json}.
\label{fig2}
```

## Figure 9: `fig3`

```latex
\textbf{Window-dependent effective potentials at zero evidence.} The network uses $(\gamma_{EE},\gamma_{EI},\gamma_{IE},\gamma_{II}) =(1.25,1.25,1.25,0)$ with top-down input disabled. Six overlapping 200-ms windows are analyzed at 50-ms increments: 650--850, 700--900, 750--950, 800--1000, 850--1050, and 900--1100 ms, all measured from simulation start rather than aligned to individual reaction times. The reported analysis uses a 20-ms drift lag and 0.1-Hz state bins within $|x|\leq40$ Hz, with at least ten distinct contributing trials per supported bin. Trajectories are restricted to their accepted-decision prefixes. The state variable is $x=r_{E_R}-r_{E_L}$, and each effective potential is referenced to $U(0)=0$. The changing profiles and unequal supported state ranges illustrate window-dependent estimates of the projected dynamics; they do not independently demonstrate monotonically deepening wells or the disappearance of an attractor. Source: ARCH-S-0 in \texttt{figure\_data\_manifest.json}.
\label{fig3}
```

## Figure 10: `fig4`

```latex
\textbf{Effective-potential profiles across inhibitory-connectivity settings.} At zero evidence and with top-down modulation disabled, $\gamma_{EE}=1.25$ and $\gamma_{II}=0$ remain fixed, while $\gamma_{EI}=\gamma_{IE}$ is 0 (blue), 0.5 (green), or 1.25 (orange). The respective numbers of recorded/requested trials are 520/550, 199/200, and 422/700. The potentials are estimated using a 20-ms drift lag and 0.4-Hz state bins, with at least ten distinct contributing trials per supported bin and $U(0)=0$; this bin width differs from Fig.~\ref{fig2}. The curves show connectivity-associated differences in the projected potential geometry; unequal retained-trial fractions should be considered when interpreting these contrasts. Sources: ARCH-U-0, ARCH-M-0, and ARCH-S-0 in \texttt{figure\_data\_manifest.json}.
\label{fig4}
```

## Figure 11: `fig5`

```latex
\textbf{Conditional right-choice probability and decision time across evidence strengths.} The two configurations have $\gamma_{EI}=\gamma_{IE}=0$ (blue) or $1.25$ (orange), with $\gamma_{EE}=1.25$, $\gamma_{II}=0$, and no top-down input. (a) Conditional right-choice probability, $P(E_R\mid\mathrm{decision})$, with nominal Wilson 95\% confidence intervals; at zero evidence this is a choice probability, not an accuracy measure. (b) Mean stimulus-relative decision time for completed left- and right-choice trials, with population standard-deviation bars ($\mathrm{ddof}=0$). The six evidence strengths are 0, 3.2, 6.4, 12.8, 25.6, and 51.2\%; points are joined for display without fitted curves. The horizontal axis uses a symmetric-log transform: 0--3.2\% is linear and larger positive values are logarithmic. Trial denominators and no-decision fractions are reported in Table~\ref{tab:archived_denominators} and the accompanying behavioral data. The figure is a programmatically generated analysis of saved simulation results rather than a single-group GUI screenshot. Sources: ARCH-U and ARCH-S in \texttt{figure\_data\_manifest.json}.
\label{fig5}
```
