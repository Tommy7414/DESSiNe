"""Missing decision summaries remain missing in existing EL plotting paths."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import pickle

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pytest


@pytest.mark.parametrize('missing', [0, 2, 'all', 'none_values'])
def test_combined_plot_keeps_missing_values_and_finite_axes(missing):
    from dessine.core.functions import plot_perf_rt_on_figure
    strengths = [0., 3.2, 6.4, 12.8, 25.6, 51.2]
    perf, means, deviations = [.5]*6, [100.]*6, [10.]*6
    indices = range(6) if missing in ('all', 'none_values') else [missing]
    for index in indices:
        perf[index] = means[index] = deviations[index] = None if missing == 'none_values' else np.nan
    fig, ax, ax_rt = plot_perf_rt_on_figure(strengths, perf, means, deviations)
    try:
        fig.canvas.draw()
        assert np.isfinite(ax_rt.get_ylim()).all()
        plotted = np.asarray(ax_rt.lines[0].get_ydata(), dtype=float)
        assert all(np.isnan(plotted[index]) for index in indices)
        if missing in ('all', 'none_values'):
            assert any('undefined' in text.get_text().lower() for text in ax_rt.texts)
        else:
            assert plotted[1] == 100.
    finally:
        plt.close(fig)


@pytest.fixture(scope='module')
def qt_app():
    from PyQt5.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.mark.parametrize('support', ['one_point', 'positive_strengths', 'all_missing'])
def test_el_multiple_groups_plot_without_decisions_or_identifiable_fit(tmp_path, monkeypatch, qt_app, support):
    from PyQt5.QtWidgets import QDialog, QMessageBox
    from dessine.apps import DESSiNe_EL as el
    strengths = [0., 3.2, 6.4, 12.8, 25.6, 51.2]
    paths = []
    for group in range(2):
        for strength in strengths:
            path = tmp_path/f'{group}_{strength}.pkl'
            metadata = dict(gamma_ee=1.25, gamma_ei=float(group), gamma_ie=0., gamma_ii=0.,
                            evidence_strength=strength, BG_len=300., trial_len=2000.)
            # Scalar fixture suffices for the summary path. Neither file claims trajectories.
            defined = group == 1 and ((support == 'one_point' and strength == 3.2)
                                      or (support == 'positive_strengths' and strength > 0))
            trial = [1, 0, 400., None] if defined else None
            with path.open('wb') as stream:
                pickle.dump(dict(metadata=metadata, result_list={0: trial}), stream)
            paths.append(str(path))
    captured = []
    monkeypatch.setattr(QMessageBox, 'question', lambda *args, **kwargs: QMessageBox.Yes)
    def capture(dialog):
        captured.append(dialog.plot_widget.canvas.figure)
        return QDialog.Accepted
    monkeypatch.setattr(el.PlotDialog, 'exec_', capture)
    # Exercise the actual file grouping, loading, summaries and multi-group draw method.
    receiver = el.PlotExistingDialog()
    receiver.file_paths = paths
    receiver.on_plot_perf_clicked()
    assert len(captured) == 1
    fig = captured[0]
    try:
        fig.canvas.draw()
        ax_perf, ax_rt = fig.axes
        assert any(np.isnan(np.asarray(line.get_ydata(), float)).all() for line in ax_rt.lines)
        if support == 'all_missing':
            assert any('undefined' in text.get_text().lower() for text in ax_rt.texts)
        else:
            assert any(np.isclose(np.asarray(line.get_ydata(), float), 100.).any() for line in ax_rt.lines)
        assert np.isfinite(ax_rt.get_ylim()).all()
    finally:
        plt.close(fig)
        receiver.close()
    assert qt_app is not None


def test_live_no_decision_sweep_reaches_existing_save_prompt(monkeypatch, qt_app):
    from PyQt5.QtWidgets import QWidget, QLabel, QProgressBar, QDialog
    from dessine.apps import DESSiNe_EL as el
    receiver = QWidget()
    receiver.label_info = QLabel()
    receiver.label_title = QLabel('Controlled no-decision fixture')
    receiver.progress_bar = QProgressBar()
    receiver.evidence_strength_list = [0., 3.2, 6.4, 12.8, 25.6, 51.2]
    receiver.num_trial, receiver.BG_len, receiver.trial_len = 1, 300., 2000.
    receiver.run_single_trial_live = lambda strength, trial_id: None
    saved = []
    receiver.ask_to_save_perf_files = lambda: saved.append(receiver.result_dict)
    monkeypatch.setattr(el.time, 'sleep', lambda seconds: None)
    figures = []
    def capture(dialog):
        figures.append(dialog.plot_widget.canvas.figure)
        return QDialog.Accepted
    monkeypatch.setattr(el.PlotDialog, 'exec_', capture)
    try:
        el.ExecDialog.run_perf_mode(receiver)
        assert len(saved) == 1
        assert len(saved[0]) == 6
        assert all(trials == {0: None} for trials in saved[0].values())
        assert any('undefined' in text.get_text().lower()
                   for axis in figures[0].axes for text in axis.texts)
    finally:
        for figure in figures:
            plt.close(figure)
        receiver.close()
