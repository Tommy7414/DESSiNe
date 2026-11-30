"""Recorded-fixture and bounded actual-model verification of the DM GUI."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('MPLCONFIGDIR', '/tmp/dessine-submission-dm-mpl')
from pathlib import Path
from types import MethodType
import hashlib
import importlib.util
import json
import sys
import time
import numpy as np
from brian2 import defaultclock, ms, Hz, seed, start_scope, prefs
from PyQt5.QtWidgets import QApplication
from dessine.apps.DESSiNe_DM import RunningTrialDialog
from dessine.core.network_set import build_network, init_parameters

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
measured=['src/dessine/apps/DESSiNe_DM.py','src/dessine/core/plot_func.py',
          'src/dessine/core/network_set.py','src/dessine/__init__.py']
before={p:sha(ROOT/p) for p in measured}
app=QApplication.instance() or QApplication([])
spec=importlib.util.spec_from_file_location('dm_annotation_fixtures',ROOT/'tests/test_dm_annotations.py')
fixtures=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixtures)

def attach_capture(dialog,stem):
    original=dialog._draw_live_rates
    seen=set()
    def capture(self,ax,times,left,right,title,threshold=None):
        original(ax,times,left,right,title,threshold)
        phase='background' if title.startswith('Background') else 'post-decision' if title.startswith('Post-') else 'stimulus'
        if phase not in seen:
            seen.add(phase)
            self.plot_widget.canvas.figure.savefig(OUT/f'{stem}-live-{phase}.png',dpi=150)
            self.plot_widget.canvas.draw();app.processEvents()
            self.grab().save(str(OUT/f'{stem}-window-{phase}.png'))
    dialog._draw_live_rates=MethodType(capture,dialog)
    return seen

recorded=fixtures.RecordedNetwork({'ER':30.},{'ER':25.})
dialog=fixtures.dialog_for(recorded)
dialog.show();app.processEvents();attach_capture(dialog,'deterministic')
dialog.run_trial()
dialog.plot_widget.canvas.figure.savefig(OUT/'deterministic-final-nine-panels.png',dpi=180)
dialog.plot_widget.canvas.draw();app.processEvents()
dialog.plot_scroll.verticalScrollBar().setValue(dialog.plot_scroll.verticalScrollBar().maximum())
app.processEvents()
dialog.grab().save(str(OUT/'deterministic-final-window.png'))
deterministic_events=dict(dialog.trial_events)
assert deterministic_events['accepted_crossings_ms']=={'E_R':30.}
assert deterministic_events['accepted_decision_ms']==50.
assert deterministic_events['stimulus_off_ms']==50.
dialog.close()

start_scope();prefs.codegen.target='numpy';defaultclock.dt=.1*ms;seed(20261130)
params=init_parameters(n_E=4,n_I=3,n_NSE=8,gamma_ee=1.2,
    gamma_ei=0.,gamma_ie=0.,gamma_ii=0.,top_down=False)
net,_,groups,_,monitors=build_network(params)
net.store('default')
dialog=RunningTrialDialog(net=net,neuron_groups=groups,monitors=monitors,params=params)
dialog.bg_len_input.setValue(40);dialog.duration_input.setValue(200)
dialog.sensory_input_input.setValue(.006);dialog.evidence_strength_input.setValue(51.2)
dialog.threshold_input.setValue(60)
dialog.show();app.processEvents();seen=attach_capture(dialog,'actual')
started=time.time();dialog.run_trial();elapsed=time.time()-started
fig=dialog.plot_widget.canvas.figure
fig.savefig(OUT/'actual-final-nine-panels.png',dpi=180)
dialog.plot_widget.canvas.draw();app.processEvents()
dialog.plot_scroll.verticalScrollBar().setValue(dialog.plot_scroll.verticalScrollBar().maximum())
app.processEvents()
dialog.grab().save(str(OUT/'actual-final-window.png'))
events=dict(dialog.trial_events)
assert len(fig.axes)==9
assert events['stimulus_on_ms']==40.
assert float(net.t/ms)<=740.00001
for axis in fig.axes:
    assert axis.get_xlabel() and axis.get_ylabel() and axis.get_title()
    assert axis.get_legend() is not None
arrays={}
for rate,membrane in [('EL','L'),('ER','R'),('IL','I_L'),('IR','I_R'),('NSE','NSE')]:
    arrays[rate+'_time_ms']=np.asarray(monitors['rate_'+rate].t/ms)
    arrays[rate+'_plotted_rate_hz']=np.asarray(monitors['rate_'+rate].smooth_rate(width=10*ms)/Hz)
    arrays[rate+'_membrane_neuron0']=np.asarray(monitors['MP_'+membrane].v[0])
    arrays[rate+'_spike_time_ms']=np.asarray(monitors['spike_'+rate].t/ms)
    arrays[rate+'_spike_index']=np.asarray(monitors['spike_'+rate].i)
    assert np.isfinite(arrays[rate+'_plotted_rate_hz']).all()
    assert np.isfinite(arrays[rate+'_membrane_neuron0']).all()
np.savez_compressed(OUT/'bounded_actual_monitors.npz',**arrays)
dialog.close();app.processEvents()
after={p:sha(ROOT/p) for p in measured};assert before==after
record=dict(status='pass',python=sys.executable,seed=20261130,params=params,
    settings=dict(background_ms=40,maximum_stimulus_ms=200,input_amplitude_model_units=.006,
                  evidence_percent=51.2,threshold_hz=60,dt_ms=.1),
    deterministic_events=deterministic_events,actual_events=events,
    actual_completed_ms=float(net.t/ms),actual_wall_seconds=elapsed,
    actual_phases_captured=sorted(seen),source_sha256_before=before,source_sha256_after=after,
    sources_unchanged=True,model_equations_changed=False,decision_algorithm_changed=False,
    scope='Offscreen actual Qt GUI plus one bounded real Brian2 trial; illustrative tiny network, not a scientific benchmark or packaged/native-app verification.',
    files={p.name:sha(p) for p in sorted(OUT.glob('*')) if p.suffix in ['.png','.npz']})
(OUT/'verification.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k!='files'},indent=2))
