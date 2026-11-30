"""Exercise actual EL GUI plot routes with independent controlled-rate fixtures.

Only modal exec/user answers and the expensive trial generator are bypassed.
All grouping, file reading, statistics, estimators, plotting and Qt drawing are real.
This is engineering validation, not a new stochastic scientific experiment.
"""
from pathlib import Path
import hashlib
import json
import os
import pickle
import tempfile
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import numpy as np
from PyQt5.QtWidgets import QApplication,QDialog,QMessageBox,QWidget,QLabel,QProgressBar,QDoubleSpinBox
from dessine import __version__
from dessine.apps import DESSiNe_EL as el

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
app=QApplication.instance() or QApplication([])
OWNED=['src/dessine/apps/DESSiNe_EL.py','src/dessine/core/functions.py',
       'tests/test_gui_analysis_controls.py','src/dessine/core/validation_analysis.py','src/dessine/__init__.py']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
before={p:sha(ROOT/p) for p in OWNED}
report={'version':__version__,'kind':'controlled real GUI route and physical-unit validation',
 'source_sha256_before':before,'routes':{},'simulation_run':False,
 'bypasses':['modal exec/user choices','trial generator returns declared independent fixtures'],
 'energy_reference':'delta(t)=0.1*(t-80) Hz, so v=0.1 Hz/ms and U(x)=-0.1*x Hz^2/ms',
 'behavior_reference':{'BG_len_ms':30.,'right_crossing_absolute_ms':80.,'left_crossing_absolute_ms':180.,
                       'p_right_given_decision':.5,'mean_rt_ms':100.,'population_sd_ms':50.}}

def trials():
 t=np.arange(0.,200.,.1);x=.1*(t-80.);rr=100+x/2;rl=100-x/2
 return {i:[1,0,130.,None,t,x,rr,rl,rr,rl] for i in range(10)}

def metadata(group=0,strength=3.2):
 return dict(gamma_ee=1.1,gamma_ei=.25+group*.1,gamma_ie=.75-group*.1,gamma_ii=.4,
  evidence_strength=strength,top_down=True,S=.3,R=1.,n_Ctr=5,
  BG_len=30.,trial_len=200.,threshold=60.,input_amp=.00156,num_trial=10)


def capture(dialog,name,energy=True,derivative=.1):
 dialog.show();app.processEvents();dialog.plot_widget.canvas.draw()
 fig=dialog.plot_widget.get_figure();renderer=dialog.plot_widget.canvas.get_renderer()
 assert f'DESSiNe_EL v{__version__}' in dialog.windowTitle()
 row={'window_title':dialog.windowTitle(),'axis_titles':[a.get_title() for a in fig.axes],
      'axis_ylabels':[a.get_ylabel() for a in fig.axes],'axes':len(fig.axes)}
 for ax in fig.axes:
  for label in [ax.xaxis.label,ax.yaxis.label,ax.title]:
   if label.get_text():
    box=label.get_window_extent(renderer)
    assert box.x0>=0 and box.y0>=0 and box.x1<=fig.bbox.width and box.y1<=fig.bbox.height,(name,label.get_text(),box.bounds,fig.bbox.bounds)
 if energy:
  assert len(fig.axes)==1 and 'Hz²/ms' in fig.axes[0].get_ylabel()
  assert 'a.u.' not in fig.axes[0].get_ylabel()
  errors=[]
  for line in fig.axes[0].lines:
   x,u=np.asarray(line.get_xdata()),np.asarray(line.get_ydata());mask=np.isfinite(u)
   assert mask.any()
   error=float(np.max(np.abs(u[mask]+derivative*x[mask])))
   assert error<1e-9,(name,error)
   errors.append(error)
  assert errors
  row.update(lines=len(errors),max_analytic_potential_error=max(errors),x_limits=list(fig.axes[0].get_xlim()))
  if isinstance(dialog,el.EnergyBoundaryDialog):
   row['controls']={'bound_hz':dialog.spinB.value(),'alignment':dialog.alignment_combo.currentData(),
    'bin_width_hz':dialog.bin_width_spin.value(),'min_distinct_trials':dialog.min_trials_spin.value(),
    'lag_ms':dialog.lag_spin.value(),'pre_decision_only':dialog.pre_decision_check.isChecked()}
 else:
  assert len(fig.axes)==2 and fig.axes[1].get_xlim()[0]==0
  assert not any(t.get_visible() for t in fig.axes[0].get_xticklabels())
  central_choice=[l for l in fig.axes[0].lines if l.get_marker()=='o' and len(l.get_xdata())==6]
  central_rt=[l for l in fig.axes[1].lines if l.get_marker()=='s' and len(l.get_xdata())==6]
  assert central_choice and len(central_choice)==len(central_rt)
  for line in central_choice:
   np.testing.assert_allclose(line.get_ydata(),[.5]*6)
   assert float(line.get_xdata()[0])==0.
  for line in central_rt:np.testing.assert_allclose(line.get_ydata(),[100.]*6)
  for collection in fig.axes[1].collections:
   for segment in collection.get_segments():np.testing.assert_allclose(segment[:,1],[50.,150.])
  row.update(groups=len(central_choice),zero_visible=True,rt_mean_ms=100.,rt_sd_ms=50.,automatic_fit=False)
 assert not fig.texts and not any(a.tables for a in fig.axes)
 fig.savefig(OUT/(name+'.png'),dpi=150,bbox_inches='tight')
 dialog.plot_widget.canvas.draw();app.processEvents()
 dialog.grab().save(str(OUT/(name+'_window.png')))
 report['routes'][name]=row
 dialog.hide()
 return QDialog.Accepted

# Public compatibility drawing methods use the same physical estimator.
for full,exc,name in [(True,True,'compat_full'),(False,True,'compat_window'),(True,False,'compat_inhibitory')]:
 d=el.PlotDialog();d.draw_energy_landscape(trials(),[] if full else [(40.,170.)],
  plot_full_scale=full,EXC=exc,metadata=metadata(),bin_width=.4)
 capture(d,name,derivative=.1 if exc else -.1);d.close()

with tempfile.TemporaryDirectory(prefix='dessine-el-routes-') as tmp:
 tmp=Path(tmp)
 energy_paths=[]
 for group in [0,1]:
  p=tmp/f'energy{group}.pkl'
  with p.open('wb') as f:pickle.dump(dict(metadata=metadata(group),result_list=trials()),f)
  energy_paths.append(str(p))
 def time_input(d):d.time_window=[(40.,170.),(50.,160.)];return QDialog.Accepted
 for paths,full,name in [(energy_paths[:1],True,'loaded_full_single'),
                         (energy_paths,True,'loaded_full_multi'),
                         (energy_paths[:1],False,'loaded_windows')]:
  d=el.PlotExistingDialog();d.file_paths=paths
  with patch.object(el.EnergyBoundaryDialog,'exec_',lambda w:capture(w,name)),\
       patch.object(el.TimeWindowInputDialog,'exec_',time_input),\
       patch.object(QMessageBox,'question',return_value=QMessageBox.Yes):
   d.on_plot_energy_clicked(full)
  assert name in report['routes'];d.close()
 # Loaded behavioral single/multi routes with both choices and a timeout.
 behavior_paths=[]
 for group in [0,1]:
  for strength in [0.,3.2,6.4,12.8,25.6,51.2]:
   p=tmp/f'behavior{group}_{strength}.pkl'
   with p.open('wb') as f:pickle.dump(dict(metadata=metadata(group,strength),
       result_list={0:[1,0,80.,None],1:[0,1,None,180.],2:None}),f)
   behavior_paths.append(str(p))
 for n,name in [(1,'behavior_loaded_single'),(2,'behavior_loaded_multi')]:
  d=el.PlotExistingDialog();d.file_paths=behavior_paths[:6*n]
  with patch.object(el.PlotDialog,'exec_',lambda w:capture(w,name,energy=False)),\
       patch.object(QMessageBox,'question',return_value=QMessageBox.Yes):d.on_plot_perf_clicked()
  assert name in report['routes'];d.close()

# The real batch methods receive fixtures instead of launching a network.
receiver=QWidget();receiver.label_info=QLabel();receiver.label_title=QLabel('Controlled actual condition')
receiver.progress_bar=QProgressBar();receiver.spin_str=QDoubleSpinBox();receiver.spin_str.setValue(3.2)
receiver.num_trial=10;receiver.BG_len=30.;receiver.trial_len=200.;receiver.threshold=60.
receiver.input_amp=.00156;receiver.top_down=True;receiver.S=.3;receiver.R=1.
receiver.params={k:v for k,v in metadata().items() if k not in ['BG_len','trial_len','threshold','input_amp','num_trial','evidence_strength']}
receiver.result_dict={};tt=trials();receiver.run_single_trial_live=lambda strength,i:tt[i]
saved=[];receiver.ask_to_save_file_energy=lambda strength:saved.append(strength)
# Patch the descriptor with a function so the real dialog is passed as self.
live_energy_count=[0]
def live_energy(w):
 name=['live_full','live_windows'][live_energy_count[0]];live_energy_count[0]+=1
 return capture(w,name)
with patch.object(el.EnergyBoundaryDialog,'exec_',live_energy),\
     patch.object(el.TimeWindowInputDialog,'exec_',time_input),\
     patch.object(QMessageBox,'question',return_value=QMessageBox.Yes):el.ExecDialog.run_energy_mode(receiver)
assert saved==[3.2] and live_energy_count==[2]
receiver.num_trial=3;receiver.evidence_strength_list=[0.,3.2,6.4,12.8,25.6,51.2]
receiver.run_single_trial_live=lambda strength,i:([1,0,80.,None] if i==0 else [0,1,None,180.] if i==1 else None)
receiver.ask_to_save_perf_files=lambda:saved.append('behavior')
with patch.object(el.PlotDialog,'exec_',lambda w:capture(w,'behavior_live',energy=False)),\
     patch.object(el.time,'sleep',lambda seconds:None):el.ExecDialog.run_perf_mode(receiver)
assert saved==[3.2,'behavior'];receiver.close()
for kind,constructor in [('main',el.MainWindow),('start',el.ModeSelectionDialog)]:
 d=constructor();assert f'DESSiNe_EL v{__version__}' in d.windowTitle()
 report['routes'][kind]={'window_title':d.windowTitle()};d.close()
# Record actual call routing and the estimator's dimensional normalization.
source=(ROOT/'src/dessine/apps/DESSiNe_EL.py').read_text()
report['legacy_energy_units_label_present']='a.u.' in source
report['legacy_energy_cumsum_present']='cumsum' in source or 'cumsum' in (ROOT/'src/dessine/core/functions.py').read_text()
report['source_sha256_after']={p:sha(ROOT/p) for p in OWNED}
report['source_unchanged_during_replay']=before==report['source_sha256_after']
assert report['source_unchanged_during_replay']
report['output_sha256']={p.name:sha(p) for p in OUT.glob('*.png')}
report['status']='pass'
(OUT/'gui_routes.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':'pass','version':__version__,'routes':list(report['routes']),
 'source_unchanged':True,'evidence':str(OUT/'gui_routes.json')},indent=2))
