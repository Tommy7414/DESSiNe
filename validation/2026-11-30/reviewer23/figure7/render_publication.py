"""Replot recorded DM arrays with publication-size text, without rerunning trials."""
from pathlib import Path
from types import SimpleNamespace
import hashlib
import json

import matplotlib
matplotlib.use('Agg')
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
import numpy as np
from brian2 import ms, Hz
from dessine.core.plot_func import plot_data

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
source = HERE/'replacement_run'
out = HERE/'publication'
out.mkdir(exist_ok=False)
meta = json.loads((source/'manifest.json').read_text())
data_path = source/'figure7_monitors.npz'
assert hashlib.sha256(data_path.read_bytes()).hexdigest() == meta['files'][data_path.name]
monitors = {}
with np.load(data_path, allow_pickle=False) as archive:
    arrays = {key: archive[key].copy() for key in archive.files}

class RecordedRate:
    def __init__(self, group):
        self.t = arrays[group+'_time_ms']*ms
        self.values = arrays[group+'_plotted_rate_hz']*Hz
    def smooth_rate(self, width):
        assert abs(float(width/ms)-meta['plotted_gaussian_sigma_ms']) < 1e-9
        return self.values

for rate, membrane in [('EL','L'), ('ER','R'), ('IL','I_L'), ('IR','I_R'), ('NSE','NSE')]:
    monitors['rate_'+rate] = RecordedRate(rate)
    monitors['MP_'+membrane] = SimpleNamespace(t=arrays[rate+'_time_ms']*ms,
                                              v=arrays[rate+'_membrane_neuron0'][None, :])
    monitors['spike_'+rate] = SimpleNamespace(t=arrays[rate+'_spike_time_ms']*ms,
                                              i=arrays[rate+'_spike_index'])

canvas = FigureCanvasAgg(Figure(figsize=(13, 10.5)))
params, events = meta['params'], meta['events']
plot_data(canvas, monitors, n_E=params['n_E'], n_I=params['n_I'], n_NSE=params['n_NSE'],
          window_size=10, EL_firing=events['EL_firing'], ER_firing=events['ER_firing'],
          NO_decision=events['NO_decision'], NO_decision_2_firing=events['NO_decision_2_firing'],
          EL_RT=events['EL_RT'], ER_RT=events['ER_RT'],
          background_ms=events['background_ms'], stimulus_off_ms=events['stimulus_off_ms'])
fig = canvas.figure
fig._suptitle.set_fontsize(20)
for index, axis in enumerate(fig.axes):
    axis.set_xlabel('Time (ms)', fontsize=18)
    axis.yaxis.label.set_fontsize(18)
    if index % 3 == 0:
        axis.set_ylabel('v (model units)', fontsize=18)
    axis.tick_params(axis='both', labelsize=16)
    legend = axis.get_legend()
    if legend:
        for text in legend.get_texts():
            text.set_fontsize(16)
for text in fig.texts:
    if text is not fig._suptitle:
        text.set_text('Time from simulation start; dotted: stimulus onset (400 ms)\n'
                      'Dashed: stimulus off (690 ms), followed by 500 ms recording')
        text.set_fontsize(16)
        text.set_y(.015)
fig.tight_layout(rect=[0, .11, 1, .94])
for axis, groups in [(fig.axes[2], ['EL','ER']), (fig.axes[5], ['IL','IR']), (fig.axes[8], ['NSE'])]:
    for line, group in zip(axis.lines, groups):
        np.testing.assert_array_equal(line.get_ydata(), arrays[group+'_plotted_rate_hz'])
        np.testing.assert_allclose(line.get_xdata(), arrays[group+'_time_ms'], atol=1e-10, rtol=0)
fig.savefig(out/'figure7_publication.pdf')
fig.savefig(out/'figure7_publication.png', dpi=200)
record = dict(status='pass', simulation_rerun=False, input_monitor_sha256=meta['files'][data_path.name],
              source_manifest_sha256=hashlib.sha256((source/'manifest.json').read_bytes()).hexdigest(),
              render_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              plot_source_sha256=hashlib.sha256((ROOT/'src/dessine/core/plot_func.py').read_bytes()).hexdigest(),
              rate_curves_equal_saved_arrays=True, figure_inches=[13, 10.5],
              text_sizes_pt=dict(axis_label=18, tick=16, legend=16, title=20, phase_note=16),
              note='Publication styling only. Short axis labels use the shared simulation-start time origin. Original export and all monitor arrays remain unchanged.',
              files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir()})
(out/'manifest.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record,indent=2))
