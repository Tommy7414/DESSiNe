"""DM event annotations exercise real Qt/Matplotlib consumers with known traces."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from types import SimpleNamespace
import numpy as np
import pytest
from brian2 import Hz, ms


@pytest.fixture(scope='module')
def app():
    from PyQt5.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


class RecordedRate:
    def __init__(self, network, side):
        self.network, self.side = network, side

    @property
    def t(self):
        return self.network.times * ms

    def smooth_rate(self, width):
        crossings = (self.network.final_crossings if float(width/ms) == 30.
                     else self.network.prefix_crossings)
        crossing = crossings.get(self.side)
        values = np.zeros(len(self.network.times))
        if crossing is not None:
            values[self.network.times >= crossing] = 100.
        return values * Hz


class RecordedMembrane:
    def __init__(self, network):
        self.network = network

    @property
    def t(self):
        return self.network.times * ms

    @property
    def v(self):
        return np.full((1, len(self.network.times)), -.06)


class RecordedNetwork:
    """Only the slow simulation boundary is replaced; GUI/classifiers stay real."""
    def __init__(self, prefix_crossings=None, final_crossings=None, end_ms=0.):
        self.prefix_crossings = prefix_crossings or {}
        self.final_crossings = final_crossings or {}
        self.t = end_ms * ms
        self.groups = {name: SimpleNamespace(I=0.) for name in
                       ['E_L', 'E_R', 'Inh_L', 'Inh_R', 'NSE']}
        self.inputs = []
        self.restore_calls = 0
        self.monitors = {}
        for name in ['EL', 'ER', 'IL', 'IR', 'NSE']:
            self.monitors['rate_'+name] = RecordedRate(self, name)
            self.monitors['spike_'+name] = SimpleNamespace(
                t=np.array([])*ms, i=np.array([], dtype=int))
        for name in ['L', 'R', 'I_L', 'I_R', 'NSE']:
            self.monitors['MP_'+name] = RecordedMembrane(self)

    @property
    def times(self):
        return np.arange(round(float(self.t/ms)*10)) / 10.

    def run(self, duration):
        self.inputs.append((float(self.t/ms), self.groups['E_L'].I,
                            self.groups['E_R'].I))
        self.t += duration

    def restore(self, name):
        assert name == 'default'
        self.restore_calls += 1
        self.t = 0.*ms
        for group in self.groups.values():
            group.I = 0.


def dialog_for(network):
    from dessine.apps.DESSiNe_DM import RunningTrialDialog
    dialog = RunningTrialDialog(net=network, neuron_groups=network.groups,
        monitors=network.monitors, params=dict(n_E=4, n_I=3, n_NSE=6))
    dialog.bg_len_input.setValue(20)
    dialog.duration_input.setValue(60)
    return dialog


def event_positions(axis):
    return {line.get_gid(): float(line.get_xdata()[0]) for line in axis.lines
            if line.get_gid() and line.get_gid().startswith('event-')}


def test_live_redraw_keeps_time_rate_labels_after_clearing_axes(app):
    network = RecordedNetwork()
    dialog = dialog_for(network)
    snapshots = []
    def capture(event):
        axes = event.canvas.figure.axes
        if len(axes) == 1:
            snapshots.append((axes[0].get_xlabel(), axes[0].get_ylabel(),
                              event_positions(axes[0])))
    dialog.plot_widget.canvas.mpl_connect('draw_event', capture)
    try:
        dialog.run_trial()
        assert len(snapshots) >= 8
        assert all('ms' in x and 'Hz' in y for x, y, _ in snapshots)
        assert any(events.get('event-stimulus-on') == 20. for _, _, events in snapshots)
        assert all('event-decision-accepted' not in events for _, _, events in snapshots)
    finally:
        dialog.close()


def test_actual_gui_preserves_prefix_crossing_acceptance_and_final_readout(app):
    # The hand-specified prefix crosses at 30 ms. Its 200th high sample is
    # 49.9 ms, so the existing 10-ms runner accepts at 50 ms and turns input off.
    # The separate final-smoothed readout first crosses at 25 ms.
    network = RecordedNetwork({'ER': 30.}, {'ER': 25.})
    dialog = dialog_for(network)
    try:
        dialog.run_trial()
        assert dialog.trial_events['accepted_decision_ms'] == 50.
        assert dialog.trial_events['accepted_crossings_ms'] == {'E_R': 30.}
        assert dialog.trial_events['stimulus_off_ms'] == 50.
        assert float(network.t/ms) == pytest.approx(550.)
        axes = dialog.plot_widget.canvas.figure.axes
        assert len(axes) == 9
        for axis in axes:
            events = event_positions(axis)
            assert events['event-stimulus-on'] == 20.
            assert events['event-decision-accepted'] == 50.
            assert events['event-stimulus-off'] == 50.
            assert axis.get_title()
            assert 'ms' in axis.get_xlabel()
            assert axis.get_legend() is not None
        assert event_positions(axes[2])['event-accepted-crossing-E_R'] == 30.
        assert event_positions(axes[2])['event-final-readout-E_R'] == 25.
        assert '25.0 ms' in dialog.plot_widget.canvas.figure._suptitle.get_text()
        assert all('model units' in axes[j].get_ylabel() for j in [0, 3, 6])
        assert all('mV' not in a.get_ylabel() and 'a.u.' not in a.get_ylabel() for a in axes)
    finally:
        dialog.close()


def test_final_smoothed_crossing_does_not_invent_an_accepted_stop(app):
    network = RecordedNetwork({}, {'ER': 25.})
    dialog = dialog_for(network)
    try:
        dialog.run_trial()
        assert dialog.trial_events['accepted_decision_ms'] is None
        assert dialog.trial_events['accepted_crossings_ms'] == {}
        assert dialog.trial_events['stimulus_off_ms'] is None
        assert float(network.t/ms) == pytest.approx(80.)
        fig = dialog.plot_widget.canvas.figure
        assert 'No accepted online stop' in fig._suptitle.get_text()
        for axis in fig.axes:
            assert 'event-decision-accepted' not in event_positions(axis)
            assert 'event-stimulus-off' not in event_positions(axis)
            assert not any(p.get_gid() == 'phase-post-decision' for p in axis.patches)
    finally:
        dialog.close()


def test_two_qualifying_pools_keep_both_prefix_crossings(app):
    network = RecordedNetwork({'EL': 28., 'ER': 30.}, {'EL': 25., 'ER': 26.})
    dialog = dialog_for(network)
    try:
        dialog.run_trial()
        assert dialog.trial_events['accepted_crossings_ms'] == {'E_L': 28., 'E_R': 30.}
        events = event_positions(dialog.plot_widget.canvas.figure.axes[2])
        assert events['event-accepted-crossing-E_L'] == 28.
        assert events['event-accepted-crossing-E_R'] == 30.
    finally:
        dialog.close()


def test_final_plot_data_route_fits_titles_labels_and_legends(app):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from dessine.core.plot_func import plot_data
    network = RecordedNetwork(end_ms=550.)
    canvas = FigureCanvasAgg(Figure(figsize=(10., 7.)))
    plot_data(canvas, network.monitors, 4, 3, 6, NO_decision=True,
              background_ms=20., stimulus_off_ms=None)
    renderer = canvas.get_renderer()
    for axis in canvas.figure.axes:
        assert axis.get_title()
        assert axis.get_legend() is not None
        for artist in [axis.title, axis.xaxis.label, axis.yaxis.label, axis.get_legend()]:
            box = artist.get_window_extent(renderer)
            assert box.x0 >= 0 and box.y0 >= 0
            assert box.x1 <= canvas.figure.bbox.width
            assert box.y1 <= canvas.figure.bbox.height


def test_running_dialog_keeps_canvas_footer_reachable_within_screen(app):
    # A valid Matplotlib bbox is insufficient if the form pushes the canvas
    # beyond its parent dialog: the event legend then disappears on screen.
    from PyQt5.QtCore import QPoint
    dialog = dialog_for(RecordedNetwork(end_ms=550.))
    try:
        dialog.show()
        app.processEvents()
        available = app.primaryScreen().availableGeometry()
        assert dialog.width() <= available.width()
        assert dialog.height() <= available.height()
        scroll = dialog.plot_scroll
        scroll.verticalScrollBar().setValue(scroll.verticalScrollBar().maximum())
        app.processEvents()
        canvas = dialog.plot_widget.canvas
        bottom = canvas.mapTo(dialog, QPoint(0, canvas.height()))
        assert bottom.y() <= dialog.height()
    finally:
        dialog.close()


def test_second_start_waits_for_manual_reset_before_reusing_monitor_history(app):
    network = RecordedNetwork({'ER': 30.}, {'ER': 25.})
    dialog = dialog_for(network)
    try:
        dialog.run_trial()
        first_events = dict(dialog.trial_events)
        calls = len(network.inputs)
        dialog.run_trial()  # Direct invocation must obey the same gate as the button.
        assert float(network.t/ms) == pytest.approx(550.)
        assert len(network.inputs) == calls
        assert dialog.trial_events == first_events
        assert not dialog.run_button.isEnabled()
        assert dialog.reset_button.isEnabled()
        dialog.reset_network()
        assert network.restore_calls == 1
        assert float(network.t/ms) == 0.
        assert dialog.run_button.isEnabled()
        dialog.run_trial()
        assert float(network.t/ms) == pytest.approx(550.)
        assert dialog.trial_events['accepted_crossings_ms'] == {'E_R': 30.}
    finally:
        dialog.close()


def test_process_events_cannot_reset_or_start_a_nested_trial(app):
    from PyQt5.QtCore import QTimer
    network = RecordedNetwork()
    dialog = dialog_for(network)
    observed = []
    def user_action():
        row = dict(start_enabled=dialog.run_button.isEnabled(),
                   reset_enabled=dialog.reset_button.isEnabled(),
                   before_ms=float(network.t/ms))
        try:
            dialog.reset_network()
            dialog.run_trial()
        except Exception as exc:
            row['error'] = repr(exc)
        row['after_ms'] = float(network.t/ms)
        observed.append(row)
    try:
        QTimer.singleShot(0, user_action)
        dialog.run_trial()
        assert len(observed) == 1
        assert observed[0]['start_enabled'] is False
        assert observed[0]['reset_enabled'] is False
        assert 'error' not in observed[0]
        assert observed[0]['before_ms'] == observed[0]['after_ms']
        assert network.restore_calls == 0
        assert float(network.t/ms) == pytest.approx(80.)
        assert not dialog.run_button.isEnabled()
        assert dialog.reset_button.isEnabled()
    finally:
        dialog.close()


def test_trial_exception_restores_reset_but_requires_successful_reset_to_start(app):
    network = RecordedNetwork()
    original_run = network.run
    dialog = dialog_for(network)
    def fail_run(duration):
        raise RuntimeError('controlled simulation failure')
    network.run = fail_run
    try:
        with pytest.raises(RuntimeError, match='controlled simulation failure'):
            dialog.run_trial()
        assert not dialog.run_button.isEnabled()
        assert dialog.reset_button.isEnabled()
        dialog.run_trial()  # Must not re-enter the still-failing simulation.
        network.run = original_run
        dialog.reset_network()
        assert dialog.run_button.isEnabled()
        dialog.run_trial()
        assert float(network.t/ms) == pytest.approx(80.)
        assert not dialog.run_button.isEnabled()
        assert dialog.reset_button.isEnabled()
    finally:
        dialog.close()
