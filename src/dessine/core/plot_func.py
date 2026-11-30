# Plot_func.py

"""
## Introduction:
This file contains the `plot_data` function used for visualizing the simulation results of the neural network. The plots display various metrics such as membrane potentials, spike rastergrams, and firing rates for different neuron groups, including excitatory (E_L, E_R), inhibitory (I_L, I_R), and non-specific excitatory (NSE) neurons.

### Function Overview:
- `plot_data`: Creates a 3x3 grid of subplots:
  1. Membrane potentials of E_L and E_R neurons.
  2. Spike rastergrams for E_L and E_R neurons.
  3. Firing rates of E_L and E_R neurons.
  4. Membrane potentials of inhibitory neurons I_L and I_R.
  5. Spike rastergrams for inhibitory neurons.
  6. Firing rates of inhibitory neurons.
  7. Membrane potential of NSE neurons.
  8. Spike rastergrams for NSE neurons.
  9. Firing rates of NSE neurons.
  
The function also displays decision outcomes such as "E_L Firing", "E_R Firing", "No Decision", or "Both Firing", along with reaction times (RT) when applicable.
"""

import numpy as np
from brian2 import *
import matplotlib.pyplot as plt


def annotate_trial_events(axis, *, stimulus_on_ms=None, stimulus_off_ms=None,
                          accepted_decision_ms=None, accepted_crossings_ms=None,
                          final_readouts_ms=None, end_ms=None, trial_start_ms=0.,
                          label_events=False):
    """Draw recorded events without inferring an online stop from a final trace.

    Crossing times come from the prefix that satisfied the existing DM stopping
    rule. Acceptance is the chunk endpoint; input offset is a separate event.
    A later, differently smoothed readout can legitimately have another crossing.
    """
    handles = []
    def marker(when, role, label, color, style, width=1.):
        if when is None or not np.isfinite(when):
            return
        line = axis.axvline(float(when), color=color, linestyle=style,
                           linewidth=width, alpha=.85,
                           label=label if label_events else '_nolegend_')
        line.set_gid('event-'+role)
        handles.append((line, label))

    if stimulus_on_ms is not None and end_ms is not None:
        patch = axis.axvspan(trial_start_ms, min(stimulus_on_ms, end_ms),
                            color='.6', alpha=.10, zorder=-2)
        patch.set_gid('phase-background')
    if stimulus_off_ms is not None and end_ms is not None and end_ms > stimulus_off_ms:
        patch = axis.axvspan(stimulus_off_ms, end_ms, color='#56B4E9',
                            alpha=.09, zorder=-2)
        patch.set_gid('phase-post-decision')
    marker(stimulus_on_ms, 'stimulus-on',
           f'Stimulus on: {stimulus_on_ms:.1f} ms' if stimulus_on_ms is not None else '',
           '.30', ':')
    marker(accepted_decision_ms, 'decision-accepted',
           f'Decision accepted: {accepted_decision_ms:.1f} ms' if accepted_decision_ms is not None else '',
           '#D55E00', '-.', 1.2)
    marker(stimulus_off_ms, 'stimulus-off',
           f'Stimulus off: {stimulus_off_ms:.1f} ms' if stimulus_off_ms is not None else '',
           '.15', '--')
    for side, when in (accepted_crossings_ms or {}).items():
        marker(when, 'accepted-crossing-'+side,
               f'Accepted crossing {side}: {when:.1f} ms', '#0072B2', '-', .9)
    for side, when in (final_readouts_ms or {}).items():
        marker(when, 'final-readout-'+side,
               f'Final readout {side}: {when:.1f} ms', '#CC79A7', ':', 1.2)
    return handles


def plot_data(canvas,
              monitors,
              n_E,
              n_I,
              n_NSE,
              v_threshold=-0.05,    # Membrane potential threshold for spike generation
              window_size=5,        # Smoothing window size for firing rates
              EL_firing=False,      # Whether E_L neurons fired to make a decision
              ER_firing=False,      # Whether E_R neurons fired to make a decision
              NO_decision=False,    # Whether no decision occurred
              NO_decision_2_firing=False,  # Whether both populations fired simultaneously
              EL_RT=0.0,            # Reaction time for E_L decision (in ms)
              ER_RT=0.0,            # Displayed DM crossing time (legacy convention)
              background_ms=None,
              stimulus_off_ms=None,
              accepted_decision_ms=None,
              accepted_crossings_ms=None,
              decision_threshold_hz=None,
              trial_start_ms=0.):
    """
    Parameters:
    - canvas: Matplotlib canvas to draw the plots.
    - monitors: Dictionary containing all Brian2 monitors (StateMonitor, SpikeMonitor, PopulationRateMonitor).
    - n_E, n_I, n_NSE: Number of excitatory, inhibitory, and NSE neurons, respectively.
    - v_threshold: Membrane potential threshold for spike generation (default -0.05).
    - window_size: Time window size for smoothing firing rates (default 5 ms).
    - EL_firing, ER_firing: Flags indicating whether the left or right excitatory neurons fired to make a decision.
    - NO_decision: Flag indicating no decision.
    - NO_decision_2_firing: Flag indicating simultaneous firing of both populations.
    - EL_RT, ER_RT: Reaction times (RT) for E_L and E_R decisions.
    - background_ms: Actual stimulus-onset time from simulation start, in ms.
    - stimulus_off_ms: Actual input-off/post-decision start time in ms, if reached.
      These event markers do not infer phases from the displayed crossing time.
    - accepted_decision_ms: Actual chunk endpoint when the online stop was accepted.
    - accepted_crossings_ms: Qualifying population crossings in that 10-ms-smoothed
      prefix, keyed by E_L/E_R. Both are retained if both qualified.
    - decision_threshold_hz: Population-rate threshold, distinct from v_threshold.
    """

    # Clear the existing figure for new plots
    fig = canvas.figure
    fig.clear()

    y_min = -0.08  # Minimum y-axis value for membrane potential plots
    y_max = 0      # Maximum y-axis value for membrane potential plots

    # Vertical line range for marking spikes in the membrane potential plots
    spike_bottom = v_threshold
    spike_top = spike_bottom + 50.0

    # Load the monitors for different neuron groups
    MP_L = monitors['MP_L']     # StateMonitor for E_L neurons
    MP_R = monitors['MP_R']     # StateMonitor for E_R neurons
    spike_EL = monitors['spike_EL']  # SpikeMonitor for E_L neurons
    spike_ER = monitors['spike_ER']  # SpikeMonitor for E_R neurons
    rate_EL = monitors['rate_EL']    # PopulationRateMonitor for E_L neurons
    rate_ER = monitors['rate_ER']    # PopulationRateMonitor for E_R neurons

    MP_I_L = monitors['MP_I_L']  # StateMonitor for I_L neurons
    MP_I_R = monitors['MP_I_R']  # StateMonitor for I_R neurons
    spike_IL = monitors['spike_IL']  # SpikeMonitor for I_L neurons
    spike_IR = monitors['spike_IR']  # SpikeMonitor for I_R neurons
    rate_IL = monitors['rate_IL']    # PopulationRateMonitor for I_L neurons
    rate_IR = monitors['rate_IR']    # PopulationRateMonitor for I_R neurons

    MP_NSE = monitors['MP_NSE']  # StateMonitor for NSE neurons
    spike_NSE = monitors['spike_NSE']  # SpikeMonitor for NSE neurons
    rate_NSE = monitors['rate_NSE']    # PopulationRateMonitor for NSE neurons

    ## Plot 1: Membrane potentials of E_L and E_R neurons
    ax = fig.add_subplot(331)
    ax.plot(MP_L.t/ms, MP_L.v[0], 'darkblue', label='E_L Neuron 0')
    ax.plot(MP_R.t/ms, MP_R.v[0], 'indigo', label='E_R Neuron 0')

    # Add vertical lines for spike times of the 0th neuron in E_L and E_R
    t_spikes = spike_EL.t[spike_EL.i == 0]
    if len(t_spikes) > 0:
        ax.plot([t_spikes/ms, t_spikes/ms], [spike_top, spike_bottom], color='darkblue', linewidth=1.0)

    t_spikes = spike_ER.t[spike_ER.i == 0]
    if len(t_spikes) > 0:
        ax.plot([t_spikes/ms, t_spikes/ms], [spike_top, spike_bottom], color='indigo', linewidth=1.0)

    ax.set_ylim([y_min, y_max])
    ax.legend()

    ## Plot 2: Spike rastergrams for E_L and E_R neurons
    ax = fig.add_subplot(332)
    ax.scatter(spike_EL.t/ms, spike_EL.i, s=0.125, color='darkblue', label='E_L')
    ax.scatter(spike_ER.t/ms, spike_ER.i + n_E, s=0.125, color='indigo', label=f'E_R (+{n_E})')
    ax.set_ylim([-0.5, n_E * 2 - 0.5])

    ## Plot 3: Firing rates of E_L and E_R neurons
    ax = fig.add_subplot(333)
    ax.plot(rate_EL.t/ms, rate_EL.smooth_rate(width=window_size*ms)/Hz, color="darkblue", label='E_L')
    ax.plot(rate_ER.t/ms, rate_ER.smooth_rate(width=window_size*ms)/Hz, color="indigo", label='E_R')
    if decision_threshold_hz is not None:
        ax.axhline(decision_threshold_hz, color='.4', linestyle='--', linewidth=.8,
                   label=f'Threshold {decision_threshold_hz:g} Hz')
    ax.set_ylim([0, 120])
    ax.grid(True)

    ## Plot 4: Membrane potentials of I_L and I_R neurons
    ax = fig.add_subplot(334)
    ax.plot(MP_I_L.t/ms, MP_I_L.v[0], color='royalblue', label='I_L Neuron 0')
    ax.plot(MP_I_R.t/ms, MP_I_R.v[0], color='mediumorchid', label='I_R Neuron 0')

    # Add vertical lines for spike times of the 0th neuron in I_L and I_R
    t_spikes = spike_IL.t[spike_IL.i == 0]
    if len(t_spikes) > 0:
        ax.plot([t_spikes/ms, t_spikes/ms], [spike_top, spike_bottom], color='royalblue', linewidth=1.0)
    t_spikes = spike_IR.t[spike_IR.i == 0]
    if len(t_spikes) > 0:
        ax.plot([t_spikes/ms, t_spikes/ms], [spike_top, spike_bottom], color='mediumorchid', linewidth=1.0)
    ax.set_ylim([y_min, y_max])
    ax.legend()

    ## Plot 5: Spike rastergrams for inhibitory neurons
    ax = fig.add_subplot(335)
    ax.scatter(spike_IL.t/ms, spike_IL.i, s=0.125, color='royalblue', label='I_L')
    ax.scatter(spike_IR.t/ms, spike_IR.i + n_I, s=0.125, color='mediumorchid', label=f'I_R (+{n_I})')
    ax.set_ylim([-0.5, n_I * 2 - 0.5])

    ## Plot 6: Firing rates of inhibitory neurons
    ax = fig.add_subplot(336)
    ax.plot(rate_IL.t/ms, rate_IL.smooth_rate(width=window_size*ms)/Hz, color="royalblue", label='I_L')
    ax.plot(rate_IR.t/ms, rate_IR.smooth_rate(width=window_size*ms)/Hz, color="mediumorchid", label='I_R')
    ax.set_ylim([0, 120])
    ax.grid(True)

    ## Plot 7: Membrane potentials of NSE neurons
    ax = fig.add_subplot(337)
    ax.plot(MP_NSE.t/ms, MP_NSE.v[0], color='green', label='NSE Neuron 0')

    # Add vertical lines for spike times of the 0th neuron in NSE
    t_spikes = spike_NSE.t[spike_NSE.i == 0]
    if len(t_spikes) > 0:
        ax.plot([t_spikes/ms, t_spikes/ms], [spike_top, spike_bottom], color='green', linewidth=1.0)
    ax.set_ylim([y_min, y_max])
    ax.legend()

    ## Plot 8: Spike rastergrams for NSE neurons
    ax = fig.add_subplot(338)
    ax.scatter(spike_NSE.t/ms, spike_NSE.i, s=0.125, color='g', label='NSE')
    ax.set_ylim([-0.5, n_NSE - 0.5])

    ## Plot 9: Firing rates of NSE neurons
    ax = fig.add_subplot(339)
    ax.plot(rate_NSE.t/ms, rate_NSE.smooth_rate(width=window_size*ms)/Hz, color="green", label='NSE')
    ax.set_ylim([0, 120])
    ax.grid(True)

    # The final classifier is unchanged; its readout is not an online event.
    final_readouts = {}
    if EL_firing:
        title = f'Final DM readout: E_L; displayed crossing = {EL_RT:.1f} ms'
        final_readouts['E_L'] = EL_RT
    elif ER_firing:
        title = f'Final DM readout: E_R; displayed crossing = {ER_RT:.1f} ms'
        final_readouts['E_R'] = ER_RT
    elif NO_decision:
        title = 'Final DM readout: no decision'
    elif NO_decision_2_firing:
        title = 'Final DM readout: both firing'
    else:
        title = 'Final DM readout unavailable'
    if accepted_decision_ms is None:
        title += '\nNo accepted online stop is recorded'
    else:
        title += f'\nOnline stop accepted at {accepted_decision_ms:.1f} ms'
    fig.suptitle(title, fontsize=11, y=.99)
    end_ms = float(rate_EL.t[-1]/ms) if len(rate_EL.t) else None
    event_handles = []
    for index, axis in enumerate(fig.axes):
        population = ['Excitatory', 'Inhibitory', 'NSE'][index//3]
        measure = ['membrane', 'spikes', 'rates'][index % 3]
        axis.set_title(f'{population}: {measure}', fontsize=10)
        axis.set_xlabel('Time (ms)', fontsize=9)
        axis.set_ylabel(['v (model units)', 'Neuron index\n(stacked pools)',
                         'Firing rate (Hz)'][index % 3], fontsize=9)
        axis.tick_params(labelsize=8)
        if index == 7:
            axis.set_ylabel('Neuron index', fontsize=9)
        axis.legend(loc='upper left', fontsize=7, framealpha=.8)
        handles = annotate_trial_events(axis, stimulus_on_ms=background_ms,
            stimulus_off_ms=stimulus_off_ms, accepted_decision_ms=accepted_decision_ms,
            accepted_crossings_ms=accepted_crossings_ms if index == 2 else None,
            final_readouts_ms=final_readouts if index == 2 else None,
            end_ms=end_ms, trial_start_ms=trial_start_ms)
        if index == 2:
            event_handles = handles
    if event_handles:
        fig.legend([h for h, _ in event_handles], [label for _, label in event_handles],
                   loc='lower center', bbox_to_anchor=(.5, .005), ncol=3,
                   fontsize=8, frameon=False,
                   title=f'Times from simulation start; rates: {window_size:g}-ms smoothing; final readout: 30-ms smoothing',
                   title_fontsize=8)
    fig.tight_layout(rect=[0, .14, 1, .90], h_pad=1.5, w_pad=1.2)
    canvas.draw()  # Refresh the canvas
