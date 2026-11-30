"""Recheck the final scrollable GUI using the already recorded real trial."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
os.environ.setdefault('MPLCONFIGDIR','/tmp/dessine-submission-dm-mpl')
from pathlib import Path
from types import SimpleNamespace
import hashlib,json
import numpy as np
from brian2 import ms,Hz
from PyQt5.QtCore import QPoint
from PyQt5.QtWidgets import QApplication
from dessine.apps.DESSiNe_DM import RunningTrialDialog
from dessine.core.plot_func import plot_data

OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
record=json.loads((OUT/'verification.json').read_text())
arrays=dict(np.load(OUT/'bounded_actual_monitors.npz'))
class Rate:
    def __init__(self,name):
        self.t=arrays[name+'_time_ms']*ms
        self.values=arrays[name+'_plotted_rate_hz']*Hz
    def smooth_rate(self,width):
        assert float(width/ms)==10.
        return self.values
monitors={}
for rate,membrane in [('EL','L'),('ER','R'),('IL','I_L'),('IR','I_R'),('NSE','NSE')]:
    monitors['rate_'+rate]=Rate(rate)
    monitors['MP_'+membrane]=SimpleNamespace(t=arrays[rate+'_time_ms']*ms,
        v=arrays[rate+'_membrane_neuron0'][None,:])
    monitors['spike_'+rate]=SimpleNamespace(t=arrays[rate+'_spike_time_ms']*ms,
        i=arrays[rate+'_spike_index'])

# Confirm that the only DM changes since the bounded real run concern layout.
current=(ROOT/'src/dessine/apps/DESSiNe_DM.py').read_text()
before=current.replace('QCheckBox, QScrollArea','QCheckBox')
before=before.replace('''        screen = QApplication.primaryScreen()
        available = screen.availableGeometry() if screen is not None else None
        self.setMinimumSize(min(1000, available.width()) if available else 1000,
                            min(800, available.height()) if available else 800)''',
                      '        self.setMinimumSize(1000, 800)')
before=before.replace('''        # Keep the nine-panel canvas readable, while allowing its footer and
        # every panel to be reached on displays shorter than form + canvas.
        self.plot_scroll = QScrollArea(self)
        self.plot_scroll.setWidgetResizable(True)
        self.plot_scroll.setWidget(self.plot_widget)
''','')
before=before.replace('layout_v.addWidget(self.plot_scroll)','layout_v.addWidget(self.plot_widget)')
assert hashlib.sha256(before.encode()).hexdigest()==record['source_sha256_after']['src/dessine/apps/DESSiNe_DM.py']
assert sha(ROOT/'src/dessine/core/plot_func.py')==record['source_sha256_after']['src/dessine/core/plot_func.py']
app=QApplication.instance() or QApplication([])
dialog=RunningTrialDialog(monitors=monitors,params=record['params'])
dialog.bg_len_input.setValue(40);dialog.duration_input.setValue(200)
dialog.sensory_input_input.setValue(.006);dialog.evidence_strength_input.setValue(51.2)
dialog.threshold_input.setValue(60)
dialog.show();app.processEvents()
events=record['actual_events'];canvas=dialog.plot_widget.canvas
plot_data(canvas,monitors,4,3,8,NO_decision=True,window_size=10,
          background_ms=events['stimulus_on_ms'],stimulus_off_ms=events['stimulus_off_ms'],
          accepted_decision_ms=events['accepted_decision_ms'],
          accepted_crossings_ms=events['accepted_crossings_ms'],decision_threshold_hz=60.)
canvas.figure.savefig(OUT/'actual-final-nine-panels.png',dpi=180)
canvas.draw();app.processEvents()
dialog.grab().save(str(OUT/'actual-final-window-top.png'))
scroll=dialog.plot_scroll
scroll.verticalScrollBar().setValue(scroll.verticalScrollBar().maximum());app.processEvents()
dialog.grab().save(str(OUT/'actual-final-window.png'))
legend=canvas.figure.legends[0].get_window_extent(canvas.get_renderer())
corners=[canvas.mapTo(scroll.viewport(),QPoint(round(x),round(canvas.height()-y)))
         for x,y in [(legend.x0,legend.y0),(legend.x1,legend.y1)]]
assert all(scroll.viewport().rect().contains(p) for p in corners)
available=app.primaryScreen().availableGeometry()
assert dialog.width()<=available.width() and dialog.height()<=available.height()
sources={p:sha(ROOT/p) for p in ['src/dessine/apps/DESSiNe_DM.py',
    'src/dessine/core/plot_func.py','tests/test_dm_annotations.py']}
result=dict(status='pass',source_sha256=sources,
    actual_record_source_sha256=record['source_sha256_after'],
    only_layout_changed_since_actual_trial=True,simulation_rerun=False,
    saved_monitor_sha256=sha(OUT/'bounded_actual_monitors.npz'),
    window_title=dialog.windowTitle(),window_size=[dialog.width(),dialog.height()],
    available_screen=[available.width(),available.height()],
    vertical_scroll_max=scroll.verticalScrollBar().maximum(),
    entire_event_legend_visible_at_scroll_bottom=True,
    event_legend_viewport_corners=[[p.x(),p.y()] for p in corners],
    files={p.name:sha(p) for p in sorted(OUT.glob('*.png'))})
(OUT/'layout-verification.json').write_text(json.dumps(result,indent=2)+'\n')
record['layout_followup']='layout-verification.json'
record['final_source_sha256']=sources
record['layout_replay_only_no_second_simulation']=True
(OUT/'verification.json').write_text(json.dumps(record,indent=2)+'\n')
dialog.close();print(json.dumps({k:v for k,v in result.items() if k!='files'},indent=2))
