"""Public GUI/adapter regression checks; no simulations or dialogs are mocked."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import numpy as np
import pytest


def trajectory_trials(n=10):
    t = np.arange(0., 200., .1)
    x = (t-80.)*.1
    rr = 100.+x/2
    rl = 100.-x/2
    trial = [1, 0, 130., None, t, x, rr, rl, rl, rl]
    return {i: trial for i in range(n)}


@pytest.fixture(scope='module')
def app():
    from PyQt5.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_energy_adapter_truncates_pairs_at_decision_without_changing_default():
    from matplotlib.figure import Figure
    from dessine.core.functions import plot_energy_landscapes_on_figure
    def draw(**kw):
        fig = Figure(); ax = fig.subplots()
        plot_energy_landscapes_on_figure(trajectory_trials(), fig, ax, [], True,
            bin_width=.4, min_trials=10, **kw)
        return ax.lines[0]
    legacy = draw()
    trimmed = draw(stop_at_decision=True)
    xx, yy = trimmed.get_xdata(), trimmed.get_ydata()
    assert np.max(xx[np.isfinite(yy)]) == pytest.approx(3.0)
    assert np.max(legacy.get_xdata()[np.isfinite(legacy.get_ydata())]) > 9.
    np.testing.assert_allclose(yy[np.isfinite(yy)], -.1*xx[np.isfinite(yy)], atol=1e-10)


def test_energy_dialog_exposes_origin_and_support_and_redraws_real_curves(app):
    from dessine.apps.DESSiNe_EL import EnergyBoundaryDialog
    dialog = EnergyBoundaryDialog(None, [(trajectory_trials(), None, None,
        dict(BG_len=30., trial_len=200.))], [(40, 170)], False)
    try:
        # Absolute positive windows have a supported zero component before RT.
        assert len(dialog.plot_widget.get_figure().axes[0].lines) == 1
        assert dialog.plot_widget.get_figure().axes[0].get_xlim() == (-40., 40.)
        dialog.bin_width_spin.setValue(.4)
        dialog.spinB.setValue(15.)
        dialog.redraw()
        line = dialog.plot_widget.get_figure().axes[0].lines[0]
        assert np.diff(line.get_xdata()) == pytest.approx(.4)
        assert np.nanmax(line.get_ydata()) > 0
        # Moving the same window beyond the recorded decision removes support.
        dialog.alignment_combo.setCurrentText('Decision')
        with pytest.warns(RuntimeWarning, match='No supported landscape'):
            dialog.redraw()
        assert not dialog.plot_widget.get_figure().axes[0].lines
        dialog.alignment_combo.setCurrentText('Absolute')
        dialog.min_trials_spin.setValue(11)
        with pytest.warns(RuntimeWarning, match='No supported landscape'):
            dialog.redraw()
        assert not dialog.plot_widget.get_figure().axes[0].lines
        dialog.min_trials_spin.setValue(10)
        dialog.pre_decision_check.setChecked(False)
        dialog.redraw()
        assert np.nanmin(dialog.plot_widget.get_figure().axes[0].lines[0].get_ydata()) < -.4
    finally:
        dialog.close()



def test_energy_dialog_reports_invalid_bin_domain_without_raising(app):
    from dessine.apps.DESSiNe_EL import EnergyBoundaryDialog
    dialog = EnergyBoundaryDialog(None, [(trajectory_trials(), None, None)], [], True)
    try:
        dialog.bin_width_spin.setValue(.37)
        dialog.redraw()
        assert 'divisible' in dialog.status_label.text()
        assert not dialog.plot_widget.get_figure().axes[0].lines
        dialog.bin_width_spin.setValue(.4)
        dialog.redraw()
        assert dialog.plot_widget.get_figure().axes[0].lines
        assert 'divisible' not in dialog.status_label.text()
    finally:
        dialog.close()


def test_time_windows_accept_negative_decision_relative_starts(app, monkeypatch):
    from dessine.apps.DESSiNe_EL import TimeWindowInputDialog
    from PyQt5.QtWidgets import QMessageBox
    warnings = []
    monkeypatch.setattr(QMessageBox, 'warning', lambda *args: warnings.append(args))
    dialog = TimeWindowInputDialog()
    dialog.edit_line.setText('-200, -50, 0')
    dialog.on_ok()
    assert not warnings
    assert dialog.time_window == [(-200, 0), (-50, 150), (0, 200)]
    dialog.close()


def test_behavior_summary_uses_both_sides_and_nominal_wilson_95():
    from dessine.core.functions import calculate_behavior_summary
    summary = calculate_behavior_summary({0: [1,0,400,None], 1: [0,1,None,600],
        2: None}, BG_len=300., trial_len=2000.)
    assert summary['n_requested'] == 3
    assert summary['n_decided'] == 2
    assert summary['p_right_given_decision'] == .5
    assert summary['mean_decision_ms'] == 200.
    assert summary['std_decision_ms'] == 100.
    assert summary['p_right_wilson_lower'] == pytest.approx(.0945312057342307)
    assert summary['p_right_wilson_upper'] == pytest.approx(.9054687942657693)


def test_behavior_plot_preserves_zero_and_raw_points_with_two_panels():
    from matplotlib.figure import Figure
    from dessine.core.functions import calculate_behavior_summary, plot_behavioral_summary_on_figure
    first = calculate_behavior_summary({0:[1,0,400,None],1:[0,1,None,600]}, BG_len=300.)
    second = calculate_behavior_summary({0:None,1:None}, BG_len=300.)
    fig, ax, ax_rt = plot_behavioral_summary_on_figure([0.,3.2],
        [dict(label='condition', summaries=[first,second])], fig=Figure())
    assert len(fig.axes) == 2
    assert ax_rt.get_xscale() == 'symlog'
    assert ax_rt.get_xlim()[0] == 0.
    np.testing.assert_equal(ax.lines[0].get_xdata(), [0.,3.2])
    np.testing.assert_equal(ax.lines[0].get_ydata(), [.5,np.nan])
    np.testing.assert_equal(ax_rt.lines[0].get_ydata(), [200.,np.nan])
    assert len(ax.collections[0].get_segments()) == 2
    np.testing.assert_allclose(ax.collections[0].get_segments()[0],
        [[0.,.0945312057342307],[0.,.9054687942657693]])
    assert not fig.texts
    assert not ax.tables and not ax_rt.tables


def test_plot_dialog_all_undefined_cells_remain_undefined(app):
    from dessine.apps.DESSiNe_EL import PlotDialog
    dialog = PlotDialog()
    dialog.draw_perf_rt([0.,3.2], [None,None], [None,None], [None,None])
    try:
        axes = dialog.plot_widget.get_figure().axes
        assert len(axes) == 2
        assert axes[0].get_position().y0 > axes[1].get_position().y0
        assert axes[1].get_xlim()[0] == 0.
        assert any('undefined' in text.get_text() for text in axes[0].texts)
        assert any('undefined' in text.get_text() for text in axes[1].texts)
    finally:
        dialog.close()


def test_energy_dialog_keeps_axis_labels_visible_after_show_and_resize(app):
    from dessine.apps.DESSiNe_EL import EnergyBoundaryDialog
    dialog = EnergyBoundaryDialog(None, [(trajectory_trials(), 'Condition', None)], [], True)
    try:
        dialog.show()
        for width, height in [(900,650), (1000,600)]:
            dialog.resize(width, height)
            app.processEvents()
            canvas = dialog.plot_widget.canvas
            canvas.draw()
            fig = canvas.figure
            ax = fig.axes[0]
            renderer = canvas.get_renderer()
            for label in [ax.xaxis.label, ax.yaxis.label, ax.title]:
                box = label.get_window_extent(renderer)
                assert box.x0 >= 0 and box.y0 >= 0
                assert box.x1 <= fig.bbox.width and box.y1 <= fig.bbox.height
    finally:
        dialog.close()


def test_single_group_gui_shows_evidence_labels_only_on_bottom_panel(app):
    from dessine.apps.DESSiNe_EL import PlotDialog
    dialog = PlotDialog()
    try:
        dialog.draw_perf_rt([0.,3.2], [.5,.8], [200.,150.], [20.,10.])
        dialog.show()
        app.processEvents()
        dialog.plot_widget.canvas.draw()
        top, bottom = dialog.plot_widget.get_figure().axes
        assert not any(label.get_visible() for label in top.get_xticklabels())
        assert [label.get_text() for label in bottom.get_xticklabels()] == ['0', '3.2']
    finally:
        dialog.close()


def test_plot_dialog_energy_accepts_explicit_gui_estimator_settings(app):
    from dessine.apps.DESSiNe_EL import PlotDialog
    dialog = PlotDialog()
    try:
        dialog.draw_energy_landscape(trajectory_trials(), [(40.,170.)],
            metadata=dict(BG_len=0.,trial_len=200.), bin_width=.4,
            min_trials=10, delta_ms=20.)
        ax = dialog.plot_widget.get_figure().axes[0]
        assert 'Hz²/ms' in ax.get_ylabel()
        line = ax.lines[0]
        x, u = line.get_xdata(), line.get_ydata()
        assert np.max(x[np.isfinite(u)]) == pytest.approx(3.)
        np.testing.assert_allclose(u[np.isfinite(u)], -.1*x[np.isfinite(u)], atol=1e-10)
    finally:
        dialog.close()


def test_single_energy_window_title_uses_supplied_condition_metadata(app):
    from dessine.apps.DESSiNe_EL import EnergyBoundaryDialog
    meta = dict(BG_len=30.,trial_len=200.,gamma_ee=1.1,gamma_ei=.2,
                gamma_ie=.7,gamma_ii=.4,evidence_strength=12.8,
                top_down=True,S=.3,R=2.)
    dialog = EnergyBoundaryDialog(None, [(trajectory_trials(),None,None,meta)],
        [(40.,170.)], False)
    try:
        title = dialog.plot_widget.get_figure().axes[0].get_title()
        assert 'γEE=1.1' in title and 'γEI=0.2' in title
        assert 'γIE=0.7' in title and 'γII=0.4' in title
        assert '12.8%' in title and 'S=0.3' in title and 'R=2' in title
    finally:
        dialog.close()


def test_live_energy_full_scale_uses_same_controls_and_metadata_as_loaded_data(app, monkeypatch):
    from PyQt5.QtWidgets import QWidget, QLabel, QProgressBar, QDoubleSpinBox, QDialog, QMessageBox
    from dessine.apps import DESSiNe_EL as el
    receiver = QWidget()
    receiver.label_info = QLabel()
    receiver.progress_bar = QProgressBar()
    receiver.spin_str = QDoubleSpinBox(); receiver.spin_str.setValue(3.2)
    receiver.num_trial = 10
    receiver.BG_len,receiver.trial_len,receiver.threshold = 30.,200.,60.
    receiver.input_amp = .00156
    receiver.top_down,receiver.S,receiver.R = True,.3,1.
    receiver.params = dict(gamma_ee=1.1,gamma_ei=.25,gamma_ie=.75,gamma_ii=.4,
                           top_down=True,S=.3,R=1.,n_Ctr=5)
    receiver.result_dict = {}
    trials = trajectory_trials()
    receiver.run_single_trial_live = lambda strength,i: trials[i]
    saved = []
    receiver.ask_to_save_file_energy = lambda strength: saved.append(strength)
    dialogs = []
    def capture(dialog):
        dialogs.append(dialog)
        return QDialog.Accepted
    monkeypatch.setattr(el.EnergyBoundaryDialog,'exec_',capture)
    monkeypatch.setattr(el.PlotDialog,'exec_',capture)
    monkeypatch.setattr(QMessageBox,'question',lambda *args: QMessageBox.No)
    try:
        el.ExecDialog.run_energy_mode(receiver)
        assert len(dialogs) == 1 and isinstance(dialogs[0],el.EnergyBoundaryDialog)
        dialog = dialogs[0]
        assert dialog.min_trials_spin.value() == 10
        assert dialog.pre_decision_check.isChecked()
        assert dialog.spinB.value() == 40.
        metadata = dialog.sources[0][3]
        assert metadata['BG_len'] == 30. and metadata['evidence_strength'] == 3.2
        ax = dialog.plot_widget.get_figure().axes[0]
        assert 'Hz²/ms' in ax.get_ylabel()
        assert 'γEI=0.25' in ax.get_title() and 'γIE=0.75' in ax.get_title()
        assert '3.2%' in ax.get_title() and 'S=0.3' in ax.get_title()
        assert saved == [3.2]
    finally:
        for dialog in dialogs: dialog.close()
        receiver.close()


@pytest.mark.parametrize('window_kind', ['main','start','load','plot','energy'])
def test_el_workflow_windows_expose_installed_version(app, window_kind):
    from dessine import __version__
    from dessine.apps import DESSiNe_EL as el
    if window_kind == 'energy':
        window = el.EnergyBoundaryDialog(None, [(trajectory_trials(),None,None)], [], True)
    else:
        window = {'main':el.MainWindow,'start':el.ModeSelectionDialog,
                  'load':el.PlotExistingDialog,'plot':el.PlotDialog}[window_kind]()
    try:
        assert f'DESSiNe_EL v{__version__}' in window.windowTitle()
    finally:
        window.close()


@pytest.mark.parametrize('winner', ['ER','EL',None])
def test_real_live_activity_retains_labels_and_only_observed_events(app, monkeypatch, winner):
    from types import SimpleNamespace
    from brian2 import ms,Hz
    from PyQt5.QtWidgets import QWidget
    from dessine.apps import DESSiNe_EL as el
    receiver = QWidget()
    receiver.plot_widget = el.MatplotlibWidget(receiver)
    receiver.threshold,receiver.BG_len,receiver.trial_len = 60.,25.,45.
    receiver.input_amp = .00156
    groups = {name:SimpleNamespace(I=0.) for name in ['E_L','E_R','Inh_L','Inh_R','NSE']}
    class Network:
        elapsed_ms=0.
        def __init__(self): self.runs=[]
        @property
        def t(self): return self.elapsed_ms*ms
        def restore(self,name): self.elapsed_ms=0.;self.runs=[]
        def run(self,duration):
            self.runs.append((self.elapsed_ms,float(duration/ms),groups['E_L'].I,groups['E_R'].I))
            self.elapsed_ms += float(duration/ms)
    net = Network()
    active_winner = [winner]
    class Rate:
        def __init__(self,side): self.side=side
        @property
        def t(self): return np.arange(0.,net.elapsed_ms,.5)*ms
        def smooth_rate(self,**kwargs):
            t=self.t/ms
            if self.side in ['IL','IR']: return np.full(t.size,10.)*Hz
            # Completing the trace changes the final smoothed readout. The
            # accepted crossing must retain the original prefix's 37.5 ms.
            crossing=32.5 if net.elapsed_ms>45. else 37.5
            return np.where((t>=crossing) & (self.side==active_winner[0]),70.,0.)*Hz
    receiver.net,receiver.neuron_groups = net,groups
    receiver.monitors = {'rate_'+side:Rate(side) for side in ['EL','ER','IL','IR']}
    frames=[]
    original_draw=receiver.plot_widget.draw
    def observe_draw():
        original_draw()
        ax=receiver.plot_widget.get_figure().axes[0]
        events={line.get_gid():float(line.get_xdata()[0]) for line in ax.lines
                if line.get_gid() and line.get_gid().startswith('event-')}
        frames.append(dict(title=ax.get_title(),xlabel=ax.get_xlabel(),ylabel=ax.get_ylabel(),
                           events=events,patches=[p.get_gid() for p in ax.patches]))
    monkeypatch.setattr(receiver.plot_widget,'draw',observe_draw)
    try:
        result=el.ExecDialog.run_single_trial_live(receiver,3.2,0)
        assert frames and all(f['xlabel']=='Time (ms)' and f['ylabel']=='Firing Rate (Hz)' for f in frames)
        background=[f for f in frames if f['title'].startswith('BG')]
        assert background and all(not f['events'] for f in background)
        assert all('phase-background' in f['patches'] for f in background)
        stimulus=[f for f in frames if f['title'].startswith('Stimulus')]
        assert stimulus and stimulus[0]['events']=={'event-stimulus-on':25.}
        assert receiver.trial_events['stimulus_on_ms']==25.
        np.testing.assert_allclose(net.runs[:3],[(0.,10.,0.,0.),(10.,10.,0.,0.),(20.,5.,0.,0.)],atol=1e-12)
        if winner is None:
            assert result is None and net.elapsed_ms==70.
            assert frames[-1]['events']=={'event-stimulus-on':25.}
            assert receiver.trial_events['stimulus_off_ms'] is None
            assert receiver.trial_events['accepted_decision_ms'] is None
            assert not any('phase-post-decision' in f['patches'] for f in frames)
            assert groups['E_L'].I>0 and groups['E_R'].I>0  # Existing timeout protocol.
        else:
            side='E_R' if winner=='ER' else 'E_L'
            assert result[:4]==([1,0,37.5,None] if winner=='ER' else [0,1,None,37.5])
            assert net.elapsed_ms==pytest.approx(545.)
            assert receiver.trial_events['accepted_crossings_ms']=={side:37.5}
            assert receiver.trial_events['accepted_decision_ms']==45.
            assert receiver.trial_events['stimulus_off_ms']==45.
            assert frames[-1]['events']=={'event-stimulus-on':25.,'event-decision-accepted':45.,
                                          'event-stimulus-off':45.,'event-accepted-crossing-'+side:37.5}
            assert 'phase-post-decision' in frames[-1]['patches']
            assert any(f['title'].startswith('Post-decision') for f in frames)
            assert all(left==right==0. for start,duration,left,right in net.runs if start>=45.)
        # Reuse this same real runner after restore: stale events and inputs
        # must not leak into background or create a timeout offset marker.
        active_winner[0] = None if winner else 'ER'
        receiver.BG_len = 15.
        frames.clear()
        again = el.ExecDialog.run_single_trial_live(receiver,3.2,1)
        next_background = [f for f in frames if f['title'].startswith('BG')]
        assert next_background and all(not f['events'] for f in next_background)
        assert receiver.trial_events['stimulus_on_ms'] == 15.
        np.testing.assert_allclose(net.runs[:2],[(0.,10.,0.,0.),(10.,5.,0.,0.)],atol=1e-12)
        if winner:
            assert again is None
            assert receiver.trial_events['stimulus_off_ms'] is None
            assert receiver.trial_events['accepted_decision_ms'] is None
            assert frames[-1]['events'] == {'event-stimulus-on':15.}
        else:
            assert again[:4] == [1,0,37.5,None]
            assert receiver.trial_events['accepted_crossings_ms'] == {'E_R':37.5}
    finally:
        receiver.close()
