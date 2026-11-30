"""One declared DM demonstration using existing run_trial, not historical data."""
from pathlib import Path
import hashlib
import json
import platform
from importlib.metadata import version
import time

import brian2 as b
import numpy as np
from PyQt5.QtWidgets import QApplication
from dessine.apps import DESSiNe_DM as dm
from dessine.core.network_set import build_network

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent/'replacement_run'
OUT.mkdir(exist_ok=False)
started = time.time()
paths = ['src/dessine/core/network_set.py', 'src/dessine/apps/DESSiNe_DM.py',
         'src/dessine/core/plot_func.py']
hashes = {p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}
seed = 20261130  # Declared demonstration seed, not an original experiment seed.
b.defaultclock.dt = .1*b.ms
b.seed(seed)
app = QApplication.instance() or QApplication([])
settings = dm.MainWindow()
params = {name: getattr(settings, name+'_input').value() for name in
          ['n_E', 'n_I', 'n_NSE', 'gamma_ee', 'gamma_ei', 'gamma_ie', 'gamma_ii', 'S', 'R']}
params.update(top_down=settings.top_down_checkbox.isChecked(), n_Ctr=250)
net, _, groups, _, monitors = build_network(params)
dialog = dm.RunningTrialDialog(net=net, neuron_groups=groups, monitors=monitors, params=params)
# Use a canonical positive evidence value for a visible single-trial demonstration.
# Network sizes, weights, threshold and timing remain the actual GUI defaults.
dialog.evidence_strength_input.setValue(51.2)
run_settings = dict(BG_len_ms=dialog.bg_len_input.value(),
                    max_stimulus_ms=dialog.duration_input.value(),
                    input_amp_model_units=dialog.sensory_input_input.value(),
                    evidence_strength_percent=dialog.evidence_strength_input.value(),
                    threshold_hz=dialog.threshold_input.value(), dt_ms=.1)
events = {}
original_plot = dm.plot_data
def capture_final(**kwargs):
    for key in ['background_ms', 'stimulus_off_ms', 'EL_firing', 'ER_firing',
                'NO_decision', 'NO_decision_2_firing', 'EL_RT', 'ER_RT']:
        value = kwargs[key]
        events[key] = value.item() if isinstance(value, np.generic) else value
    return original_plot(**kwargs)
dm.plot_data = capture_final
# Skip repeated canvas repaints only; run_trial's simulation chunks, smoothing,
# decisions and input-off continuation execute without modification.
dialog.plot_widget.canvas.draw = lambda: None
print(json.dumps(dict(params=params, settings=run_settings, seed=seed)), flush=True)
dialog.run_trial()
figure = dialog.plot_widget.canvas.figure
figure.set_size_inches(13, 9)
figure.tight_layout(rect=[0, .04, 1, .94])
figure.savefig(OUT/'figure7_replacement.pdf')
figure.savefig(OUT/'figure7_replacement.png', dpi=220)
arrays = {}
for rate, membrane, spike in [('EL','L','EL'), ('ER','R','ER'),
                              ('IL','I_L','IL'), ('IR','I_R','IR'), ('NSE','NSE','NSE')]:
    arrays[rate+'_time_ms'] = np.asarray(monitors['rate_'+rate].t/b.ms)
    arrays[rate+'_raw_rate_hz'] = np.asarray(monitors['rate_'+rate].rate/b.Hz)
    arrays[rate+'_plotted_rate_hz'] = np.asarray(monitors['rate_'+rate].smooth_rate(width=10*b.ms)/b.Hz)
    arrays[rate+'_membrane_neuron0'] = np.asarray(monitors['MP_'+membrane].v[0])
    arrays[rate+'_spike_time_ms'] = np.asarray(monitors['spike_'+spike].t/b.ms)
    arrays[rate+'_spike_index'] = np.asarray(monitors['spike_'+spike].i)
    assert len(arrays[rate+'_time_ms']) == len(arrays[rate+'_plotted_rate_hz'])
np.savez_compressed(OUT/'figure7_monitors.npz', **arrays)
assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest() == h for p,h in hashes.items())
metadata = dict(kind='new illustrative replacement, not recovered Figure 7 data',
                author_research_condition=False, n_trials=1, seed=seed,
                params=params, settings=run_settings, events=events,
                protocol='existing DM run_trial: 10-ms chunks, >=200 above-threshold samples, 500-ms input-off continuation when triggered',
                classifier_note='Final displayed call uses existing 30-ms smoothing and legacy index/10 crossing; no batch RT equivalence is claimed.',
                plotted_gaussian_sigma_ms=10., membrane_unit='dimensionless model units',
                completed_simulation_ms=float(net.t/b.ms),
                last_recorded_ms=float(monitors['rate_EL'].t[-1]/b.ms),
                source_sha256=hashes,
                script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                python=platform.python_version(),
                packages={name:version(name) for name in ['Brian2','numpy','matplotlib','PyQt5']},
                started_unix=started, finished_unix=time.time(),
                files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.iterdir() if p.is_file()},
                note='Existing DM monitors exported solely as the numerical record of this new demonstration. Historical figure mapping stays awaiting_author. This is not schema-v2 PKL or a new simulation runner.')
(OUT/'manifest.json').write_text(json.dumps(metadata, indent=2)+'\n')
print(json.dumps(metadata, indent=2), flush=True)
dialog.close()
settings.close()
