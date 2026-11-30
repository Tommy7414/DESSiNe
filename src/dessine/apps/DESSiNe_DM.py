# DESSiNe_DM.py

import sys
import numpy as np
from brian2 import *
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QDialog, QFormLayout, QSpinBox, QDoubleSpinBox,
    QPushButton, QMainWindow, QApplication, QLabel, QCheckBox, QScrollArea
)
from PyQt5.QtCore import Qt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

# The function we design
from dessine.core.network_set import build_network
from dessine import __version__
from dessine.core.plot_func import plot_data, annotate_trial_events
from dessine.core.validation_analysis import stimulus_amplitudes

# ==== MatplotlibWidget ====
class MatplotlibWidget(QWidget):
    """
    A custom widget for embedding Matplotlib plots within the GUI.
    
    Functionality:
    - Initializes a `FigureCanvas` for displaying plots.
    - Configures the layout to fit within the GUI.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.canvas = FigureCanvas(Figure(figsize=(10, 8)))
        layout = QVBoxLayout()
        layout.addWidget(self.canvas)
        self.setLayout(layout)
        self.setMinimumSize(800, 600)

# ==== RunningTrialDialog ====
class RunningTrialDialog(QDialog):
    """
    A dialog window for running simulation trials and viewing the results.

    Parameters:
    - net: The Brian2 network to simulate.
    - neuron_groups: Dictionary of neuron groups (E_L, E_R, Inh_L, Inh_R, NSE).
    - monitors: Dictionary of monitors for recording network activity.
    - params: Dictionary of simulation parameters.

    GUI Elements:
    - SpinBox inputs for background phase length, stimulus duration, sensory input strength, evidence_strength, and threshold.
    - A "Start Running" button to run the simulation.
    - A "Reset Network" button to restore the network to its default state.
    """
    def __init__(self, parent=None, net=None, neuron_groups=None, monitors=None, params=None):
        super().__init__(parent)
        
        # Brian2 objects
        self.net = net
        self.neuron_groups = neuron_groups
        self.monitors = monitors
        self.params = params

        # GUI configuration
        self.setWindowTitle(f"Running Trial - DESSiNe v{__version__}")
        screen = QApplication.primaryScreen()
        available = screen.availableGeometry() if screen is not None else None
        self.setMinimumSize(min(1000, available.width()) if available else 1000,
                            min(800, available.height()) if available else 800)

        # Default parameter values
        self.bg_len_val = 400  # Background phase duration (ms)
        self.duration_val = 1000  # Stimulus phase duration (ms)
        self.sensory_input_val = 0.00156  # Sensory input strength
        self.evidence_strength_val = 0.0  # Input evidence_strength level
        self.threshold_val = 60  # Decision threshold (Hz)
        self.trial_events = {}
        self._trial_running = False
        self._trial_needs_reset = False

        # Create form layout for input fields
        form_layout = QFormLayout()
        self.bg_len_input = QSpinBox()
        self.bg_len_input.setMaximum(9999)
        self.bg_len_input.setValue(self.bg_len_val)
        self.bg_len_input.setSuffix(" ms")

        self.duration_input = QSpinBox()
        self.duration_input.setMaximum(9999)
        self.duration_input.setValue(self.duration_val)
        self.duration_input.setSuffix(" ms")

        self.sensory_input_input = QDoubleSpinBox()
        self.sensory_input_input.setDecimals(6)
        self.sensory_input_input.setValue(self.sensory_input_val)

        self.evidence_strength_input = QDoubleSpinBox()
        self.evidence_strength_input.setDecimals(6)
        self.evidence_strength_input.setValue(self.evidence_strength_val)

        self.threshold_input = QSpinBox()
        self.threshold_input.setMaximum(1000)
        self.threshold_input.setValue(self.threshold_val)
        self.threshold_input.setSuffix(" Hz")

        form_layout.addRow("Background Length:", self.bg_len_input)
        form_layout.addRow("Duration:", self.duration_input)
        form_layout.addRow("Sensory Input:", self.sensory_input_input)
        form_layout.addRow("Evidence Strength(%):", self.evidence_strength_input)
        form_layout.addRow("Threshold:", self.threshold_input)
        
        # Add buttons
        self.run_button = QPushButton("Start Running")
        self.run_button.clicked.connect(self.run_trial)
        self.reset_button = QPushButton("Reset Network")
        self.reset_button.clicked.connect(self.reset_network)
        
        self.plot_widget = MatplotlibWidget(self)
        # Keep the nine-panel canvas readable, while allowing its footer and
        # every panel to be reached on displays shorter than form + canvas.
        self.plot_scroll = QScrollArea(self)
        self.plot_scroll.setWidgetResizable(True)
        self.plot_scroll.setWidget(self.plot_widget)

        layout_v = QVBoxLayout()
        layout_v.addLayout(form_layout)
        layout_v.addWidget(self.run_button)
        layout_v.addWidget(self.reset_button)
        layout_v.addWidget(self.plot_scroll)
        self.setLayout(layout_v)

    def reset_network(self):
        """
        Restore the network to its default stored state and clear the plot.
        """
        if self._trial_running:
            return
        self.net.restore('default')
        self.trial_events = {}
        self.plot_widget.canvas.figure.clear()
        self.plot_widget.canvas.draw()
        self._trial_needs_reset = False
        self.run_button.setEnabled(True)
        self.run_button.setToolTip('')
        print("Network is restored to default.")

    def _draw_live_rates(self, ax, times, rate_EL, rate_ER, title, threshold=None):
        """Restore units and recorded events after each live axes clear."""
        ax.cla()
        ax.plot(times, rate_EL, 'b-', label='E_L')
        ax.plot(times, rate_ER, 'r-', label='E_R')
        if threshold is not None:
            ax.axhline(threshold, color='g', linestyle='--', label='Threshold')
        ax.set_ylim(0, max(100., float(threshold or 0.)*1.1))
        ax.set_xlabel('Time from simulation start (ms)')
        ax.set_ylabel('Population firing rate (Hz)')
        annotate_trial_events(ax, stimulus_on_ms=self.trial_events['stimulus_on_ms'],
            stimulus_off_ms=self.trial_events['stimulus_off_ms'],
            accepted_decision_ms=self.trial_events['accepted_decision_ms'],
            accepted_crossings_ms=self.trial_events['accepted_crossings_ms'],
            end_ms=float(times[-1]) if len(times) else None,
            trial_start_ms=self.trial_events['trial_start_ms'], label_events=True)
        ax.legend(loc='upper left', fontsize=8, ncol=2)
        ax.set_title(title)
        ax.grid(True)
        self.plot_widget.canvas.figure.tight_layout(pad=1.3)
        self.plot_widget.canvas.draw()
        QApplication.processEvents()

    def run_trial(self):
        """Run once, then require the existing explicit Reset Network action."""
        if self._trial_running or self._trial_needs_reset:
            return
        self._trial_running = True
        self._trial_needs_reset = True
        self.run_button.setEnabled(False)
        self.reset_button.setEnabled(False)
        try:
            return self._run_trial_body()
        finally:
            self._trial_running = False
            self.run_button.setEnabled(False)
            self.run_button.setToolTip('Click Reset Network before starting another trial.')
            self.reset_button.setEnabled(True)

    def _run_trial_body(self):
        """
        Run the network simulation for the specified background and stimulus phases.
        """
        # Get input values from the GUI
        BG_len_val = self.bg_len_input.value() * ms
        max_duration_val = self.duration_input.value() * ms
        sensory_input_val = self.sensory_input_input.value()
        evidence_strength_val = self.evidence_strength_input.value()
        threshold = self.threshold_input.value()
        lowthreshold = threshold / 2
        chunk = 10 * ms
        self.trial_events = dict(trial_start_ms=float(self.net.t/ms),
            stimulus_on_ms=None, stimulus_off_ms=None,
            accepted_decision_ms=None, accepted_crossings_ms={})

        # Reset network states
        self.neuron_groups['E_L'].I = 0
        self.neuron_groups['E_R'].I = 0
        self.neuron_groups['Inh_L'].I = 0
        self.neuron_groups['Inh_R'].I = 0
        self.neuron_groups['NSE'].I = 0

        time_elapsed = 0 * ms
        fig = self.plot_widget.canvas.figure
        fig.clear()
        ax = fig.add_subplot(111)
        ax.set_ylim(0, 100)
        ax.set_xlabel('Time (ms)')
        ax.set_ylabel('Firing Rate (Hz)')

        # Background phase
        while time_elapsed < BG_len_val:
            remaining = BG_len_val - time_elapsed
            this_step = chunk if remaining > chunk else remaining
            self.net.run(this_step)
            time_elapsed += this_step

            rate_EL = self.monitors['rate_EL'].smooth_rate(width=10*ms)/Hz
            rate_ER = self.monitors['rate_ER'].smooth_rate(width=10*ms)/Hz
            times = np.array(self.monitors['rate_EL'].t/ms)
            
            # to make sure the length of rate and time are the same
            if len(times) > len(rate_EL):
                times = times[:len(rate_EL)]
            elif len(rate_EL) > len(times):
                rate_EL = rate_EL[:len(times)]
                rate_ER = rate_ER[:len(times)]

            self._draw_live_rates(ax, times, rate_EL, rate_ER,
                f"Background running... {int(time_elapsed/ms)} / {int(BG_len_val/ms)} ms")

        # Stimulus phase
        time_elapsed = 0 * ms
        decision_made = False
        stimulus_on_ms = float(self.net.t / ms)
        stimulus_off_ms = None
        self.trial_events['stimulus_on_ms'] = stimulus_on_ms
        
        input_right, input_left = stimulus_amplitudes(sensory_input_val, evidence_strength_val)
        self.neuron_groups['E_L'].I = input_left
        self.neuron_groups['E_R'].I = input_right

        while time_elapsed < max_duration_val and not decision_made:
            remaining = max_duration_val - time_elapsed
            this_step = chunk if remaining > chunk else remaining
            self.net.run(this_step)
            time_elapsed += this_step

            rate_EL = self.monitors['rate_EL'].smooth_rate(width=10*ms)/Hz
            rate_ER = self.monitors['rate_ER'].smooth_rate(width=10*ms)/Hz
            times = np.array(self.monitors['rate_EL'].t/ms)
            
            # to make sure the length of rate and time are the same
            if len(times) > len(rate_EL):
                times = times[:len(rate_EL)]
            elif len(rate_EL) > len(times):
                rate_EL = rate_EL[:len(times)]
                rate_ER = rate_ER[:len(times)]

            self._draw_live_rates(ax, times, rate_EL, rate_ER,
                f"Stimulus running... {int(time_elapsed/ms)} / {int(max_duration_val/ms)} ms", threshold)

            # Check thresholds
            indices_high_EL = (rate_EL >= threshold).nonzero()[0]
            indices_high_ER = (rate_ER >= threshold).nonzero()[0]

            if len(indices_high_EL) >= 200 or len(indices_high_ER) >= 200: # after decision, run for 20 ms to make sure the desicion is stable
                decision_made = True
                stimulus_off_ms = float(self.net.t / ms)
                self.trial_events['accepted_decision_ms'] = stimulus_off_ms
                self.trial_events['stimulus_off_ms'] = stimulus_off_ms
                # Annotation-only capture of the existing stopping prefix. Do
                # not replace it with the later 30-ms-smoothed DM readout.
                if len(indices_high_EL) >= 200:
                    self.trial_events['accepted_crossings_ms']['E_L'] = float(times[indices_high_EL[0]])
                if len(indices_high_ER) >= 200:
                    self.trial_events['accepted_crossings_ms']['E_R'] = float(times[indices_high_ER[0]])
                print(f"Threshold reached at t (after sensory)= {time_elapsed/ms} ms")
                self.neuron_groups['E_L'].I = 0
                self.neuron_groups['E_R'].I = 0
                
                # Post-decision phase with real-time plotting
                post_time = 0 * ms
                while post_time < 500 * ms:
                    remaining = 500*ms - post_time
                    this_step = chunk if remaining > chunk else remaining
                    self.net.run(this_step)
                    post_time += this_step

                    rate_EL = self.monitors['rate_EL'].smooth_rate(width=10*ms)/Hz
                    rate_ER = self.monitors['rate_ER'].smooth_rate(width=10*ms)/Hz
                    times = np.array(self.monitors['rate_EL'].t/ms)
                    
                    if len(times) > len(rate_EL):
                        times = times[:len(rate_EL)]
                    elif len(rate_EL) > len(times):
                        rate_EL = rate_EL[:len(times)]
                        rate_ER = rate_ER[:len(times)]

                    self._draw_live_rates(ax, times, rate_EL, rate_ER,
                        f"Post-decision recording... {int(post_time/ms)} / 500 ms", threshold)

        if not decision_made:
            print(f"No decision by the end of max_duration = {max_duration_val}")

        rate_arrayEL = self.monitors['rate_EL'].smooth_rate(width=30 * ms) / Hz
        rate_arrayER = self.monitors['rate_ER'].smooth_rate(width=30 * ms) / Hz

        indices_high_EL = (rate_arrayEL >= threshold).nonzero()[0]
        indices_high_ER = (rate_arrayER >= threshold).nonzero()[0]
        indices_low_EL  = (rate_arrayEL >= lowthreshold).nonzero()[0]
        indices_low_ER  = (rate_arrayER >= lowthreshold).nonzero()[0]

        EL_firing = False
        ER_firing = False
        NO_decision = False
        NO_decision_2_firing = False
        EL_RT = None
        ER_RT = None

        print('high EL:', len(indices_high_EL))
        print('low EL:', len(indices_low_EL))
        print('high ER:', len(indices_high_ER))
        print('low ER:', len(indices_low_ER))

        # Decision making
        if len(indices_high_EL) == 0 and len(indices_high_ER) == 0:
            NO_decision = True
            print("No decision.")
        elif len(indices_high_EL) != 0:
            # if E_L reaches threshold
            if len(indices_low_ER) == 0:
                # E_R does not rea
                # ch lowthreshold
                EL_firing = True
                EL_RT = indices_high_EL[0] / 10.0
                print('EL firing', EL_RT)
            else:
                # E_R reaches lowthreshold
                LhighRlow = list(set(indices_high_EL).intersection(indices_low_ER))
                if len(LhighRlow) / len(indices_high_EL) < 0.3:
                    EL_firing = True
                    EL_RT = indices_high_EL[0] / 10.0
                    print('EL firing', EL_RT)
                else:
                    NO_decision = True
                    print("No Semi decision.")
        elif len(indices_high_ER) != 0:
            # if E_R reaches threshold
            if len(indices_low_EL) == 0:
                ER_firing = True
                ER_RT = indices_high_ER[0] / 10.0
                print('ER firing', ER_RT)
            else:
                RhighLlow = list(set(indices_high_ER).intersection(indices_low_EL))
                if len(RhighLlow) / len(indices_high_ER) < 0.3:
                    ER_firing = True
                    ER_RT = indices_high_ER[0] / 10.0
                    print('ER firing', ER_RT)
                else:
                    NO_decision = True
                    print("No Semi decision.")
        else:
            NO_decision_2_firing = True
            print("Both sides firing.")

        # Final plot update
        plot_data(
            canvas=self.plot_widget.canvas,
            monitors=self.monitors,
            n_E=self.params['n_E'],
            n_I=self.params['n_I'],
            n_NSE=self.params['n_NSE'],
            v_threshold=-0.05,
            window_size=10,
            EL_firing=EL_firing,
            ER_firing=ER_firing,
            NO_decision=NO_decision,
            NO_decision_2_firing=NO_decision_2_firing,
            EL_RT=EL_RT,
            ER_RT=ER_RT,
            background_ms=stimulus_on_ms,
            stimulus_off_ms=stimulus_off_ms,
            accepted_decision_ms=self.trial_events['accepted_decision_ms'],
            accepted_crossings_ms=self.trial_events['accepted_crossings_ms'],
            decision_threshold_hz=threshold,
            trial_start_ms=self.trial_events['trial_start_ms']
        )

# ==== MainWindow ====
class MainWindow(QMainWindow):
    """
    The main application window for entering network parameters and launching the simulation.
    """
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Parameter Setting - DESSiNe v{__version__}")

        # default parameters
        self.n_E_val = 60
        self.n_I_val = 50
        self.n_NSE_val = 280
        self.gamma_ei_val = 0.0
        self.gamma_ie_val = 0.0
        self.gamma_ee_val = 1.2
        self.gamma_ii_val = 0.0
        self.top_down_val = False  # if top-down
        self.S_val = 0.3
        self.R_val = 1.0

        # GUI configuration
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        form_layout = QFormLayout()
        
        self.n_E_input = QSpinBox()
        self.n_E_input.setMaximum(9999)
        self.n_E_input.setValue(self.n_E_val)

        self.n_I_input = QSpinBox()
        self.n_I_input.setMaximum(9999)
        self.n_I_input.setValue(self.n_I_val)

        self.n_NSE_input = QSpinBox()
        self.n_NSE_input.setMaximum(9999)
        self.n_NSE_input.setValue(self.n_NSE_val)

        self.gamma_ei_input = QDoubleSpinBox()
        self.gamma_ei_input.setValue(self.gamma_ei_val)

        self.gamma_ie_input = QDoubleSpinBox()
        self.gamma_ie_input.setValue(self.gamma_ie_val)

        self.gamma_ee_input = QDoubleSpinBox()
        self.gamma_ee_input.setValue(self.gamma_ee_val)

        self.gamma_ii_input = QDoubleSpinBox()
        self.gamma_ii_input.setValue(self.gamma_ii_val)

        ### if top_down_checkbox is checked, show S, R SpinBox ###
        self.top_down_checkbox = QCheckBox("Use top-down")
        self.top_down_checkbox.setChecked(self.top_down_val)
        self.top_down_checkbox.stateChanged.connect(self.on_top_down_changed)

        ### (A) S, R SpinBox ###
        self.S_input = QDoubleSpinBox()
        self.S_input.setValue(self.S_val)
        self.S_input.setDecimals(3)
        self.S_input.setVisible(self.top_down_val)

        self.R_input = QDoubleSpinBox()
        self.R_input.setValue(self.R_val)
        self.R_input.setDecimals(3)
        self.R_input.setVisible(self.top_down_val)

        form_layout.addRow("n_E:", self.n_E_input)
        form_layout.addRow("n_I:", self.n_I_input)
        form_layout.addRow("n_NSE:", self.n_NSE_input)
        form_layout.addRow("gamma_ei:", self.gamma_ei_input)
        form_layout.addRow("gamma_ie:", self.gamma_ie_input)
        form_layout.addRow("gamma_ee:", self.gamma_ee_input)
        form_layout.addRow("gamma_ii:", self.gamma_ii_input)
        form_layout.addRow("top_down:", self.top_down_checkbox)
        form_layout.addRow("S:", self.S_input)
        form_layout.addRow("R:", self.R_input)

        self.confirm_button = QPushButton("Confirm")
        self.confirm_button.clicked.connect(self.update_parameters_and_run)
        
        layout_v = QVBoxLayout()
        layout_v.addLayout(form_layout)
        layout_v.addWidget(self.confirm_button)
        
        central_widget.setLayout(layout_v)

        self.net = None
        self.neuron_groups = None
        self.monitors = None
        self.params = None

    def on_top_down_changed(self, state):
        """Show/hide S and R controls when 'Use top‑down' is toggled."""
        self.top_down_val = (state == Qt.Checked)
        self.S_input.setVisible(self.top_down_val)
        self.R_input.setVisible(self.top_down_val)

    def update_parameters_and_run(self):
        """
        Collect GUI parameters → build network via build_network(params) → store 'default'
        open RunningTrialDialog for live visualization.
        """
        n_E = self.n_E_input.value()
        n_I = self.n_I_input.value()
        n_NSE = self.n_NSE_input.value()
        gamma_ei = self.gamma_ei_input.value()
        gamma_ie = self.gamma_ie_input.value()
        gamma_ee = self.gamma_ee_input.value()
        gamma_ii = self.gamma_ii_input.value()
        n_Ctr = 250 # default
        
        self.S_val = self.S_input.value()
        self.R_val = self.R_input.value()

        # Store the parameters in a dictionary
        self.params = {
            'n_E': n_E,
            'n_I': n_I,
            'n_NSE': n_NSE,
            'gamma_ei': gamma_ei,
            'gamma_ie': gamma_ie,
            'gamma_ee': gamma_ee,
            'gamma_ii': gamma_ii,
            'top_down': self.top_down_val,
            'n_Ctr': n_Ctr,
            'S': self.S_val,
            'R': self.R_val
        }

        # Build the network
        self.net, eqs, self.neuron_groups, self.synapses, self.monitors = build_network(self.params)
        self.net.store('default')


        # Open the dialog window for running the simulation
        dialog = RunningTrialDialog(
            self,
            net=self.net,
            neuron_groups=self.neuron_groups,
            monitors=self.monitors,
            params=self.params
        )
        dialog.exec_()

# ==== Start the application ====
if __name__ == "__main__":
    app = QApplication(sys.argv)
    try:
        restore('default')
    except KeyError:
        print("No stored state found, building new network.")
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


