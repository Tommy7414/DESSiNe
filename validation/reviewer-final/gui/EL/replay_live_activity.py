"""Call REAL EL run_single_trial_live with deterministic clocks/rate monitors.

The observer changes are compared with the immutable pre-fix method's inputs,
run durations, accepted outputs and every returned sample. No network equations,
decision classifier or input/stopping protocol are replaced in the real method.
"""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
from types import SimpleNamespace
import ast,copy,hashlib,json
import numpy as np
from brian2 import ms,Hz
from PyQt5.QtWidgets import QApplication
from dessine.apps import DESSiNe_EL as el
ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent/'live-activity';OUT.mkdir(exist_ok=True)
app=QApplication.instance() or QApplication([])
tracked=['src/dessine/apps/DESSiNe_EL.py','src/dessine/core/plot_func.py','tests/test_gui_analysis_controls.py']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
before={p:sha(ROOT/p) for p in tracked}
state=json.loads((ROOT/'validation/2026-11-30/submission-release/wheel-before-live-activity-fix/clean_install_state.json').read_text())
old_source=Path(state['verification_source_root'])/'src/dessine/apps/DESSiNe_EL.py'
old_tree=ast.parse(old_source.read_text())
klass=next(n for n in old_tree.body if isinstance(n,ast.ClassDef) and n.name=='ExecDialog')
fn=copy.deepcopy(next(n for n in klass.body if isinstance(n,ast.FunctionDef) and n.name=='run_single_trial_live'))
fn.name='baseline_run_single_trial_live'
namespace=dict(el.__dict__)
exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),str(old_source),'exec'),namespace)
baseline=namespace[fn.name]
report={'status':'running','scope':'Real live EL method; deterministic network/monitor instruments, no stochastic scientific simulation',
 'source_sha256_before':before,'baseline_source':str(old_source),'baseline_source_sha256':sha(old_source),'outcomes':{}}

def make(winner):
 d=el.ExecDialog(None,mode='b');d.spin_str.setValue(3.2);d.label_title.setText('Controlled live-method validation; simulation start in ms')
 d.threshold,d.BG_len,d.trial_len,d.input_amp=60.,25.,45.,.00156
 groups={n:SimpleNamespace(I=0.) for n in ['E_L','E_R','Inh_L','Inh_R','NSE']}
 class Net:
  elapsed=0.
  def __init__(self):self.runs=[]
  @property
  def t(self):return self.elapsed*ms
  def restore(self,name):self.elapsed=0.;self.runs=[]
  def run(self,duration):
   self.runs.append([self.elapsed,float(duration/ms),float(groups['E_L'].I),float(groups['E_R'].I)])
   self.elapsed+=float(duration/ms)
 net=Net()
 class Rate:
  def __init__(self,side):self.side=side
  @property
  def t(self):return np.arange(0.,net.elapsed,.5)*ms
  def smooth_rate(self,**kwargs):
   t=self.t/ms
   if self.side in ['IL','IR']:return np.full(t.size,10.)*Hz
   crossing=32.5 if net.elapsed>45. else 37.5
   return np.where((t>=crossing)&(self.side==winner),70.,0.)*Hz
 d.net,d.neuron_groups=net,groups;d.monitors={'rate_'+s:Rate(s) for s in ['EL','ER','IL','IR']}
 return d,net,groups

for winner in ['ER','EL',None]:
 name=winner or 'timeout'
 reference,reference_net,reference_groups=make(winner)
 expected=baseline(reference,3.2,0)
 expected_runs=reference_net.runs;expected_inputs={k:float(v.I) for k,v in reference_groups.items()}
 reference.close()
 d,net,groups=make(winner);d.show();app.processEvents()
 original_draw=d.plot_widget.draw;frames=[];saved=set()
 def save(phase):
  original_draw();app.processEvents()
  fig=d.plot_widget.get_figure();fig.savefig(OUT/f'{name}_{phase}.png',dpi=150,bbox_inches='tight')
  original_draw();app.processEvents();d.grab().save(str(OUT/f'{name}_{phase}_window.png'))
 def observe():
  original_draw();app.processEvents()
  ax=d.plot_widget.get_figure().axes[0]
  events={l.get_gid():float(l.get_xdata()[0]) for l in ax.lines if l.get_gid() and l.get_gid().startswith('event-')}
  row={'title':ax.get_title(),'xlabel':ax.get_xlabel(),'ylabel':ax.get_ylabel(),'events':events,
       'patches':[p.get_gid() for p in ax.patches],'net_time_ms':net.elapsed}
  assert row['xlabel']=='Time (ms)' and row['ylabel']=='Firing Rate (Hz)'
  frames.append(row)
  if ax.get_title().startswith('BG'):phase='background'
  elif ax.get_title().startswith('Post-decision'):phase='post'
  elif events.get('event-decision-accepted') is not None:phase='accepted'
  else:phase='stimulus'
  if phase not in saved:saved.add(phase);save(phase)
 d.plot_widget.draw=observe
 actual=el.ExecDialog.run_single_trial_live(d,3.2,0)
 np.testing.assert_array_equal(net.runs,expected_runs)
 assert {k:float(v.I) for k,v in groups.items()}==expected_inputs
 if expected is None:assert actual is None
 else:
  assert actual[:4]==expected[:4]
  for a,b in zip(actual[4:],expected[4:]):np.testing.assert_array_equal(a,b)
 save('final')
 if winner:
  side='E_R' if winner=='ER' else 'E_L'
  assert frames[-1]['events']=={'event-stimulus-on':25.,'event-decision-accepted':45.,
    'event-stimulus-off':45.,'event-accepted-crossing-'+side:37.5}
  assert d.trial_events['accepted_crossings_ms']=={side:37.5}
  assert set(saved)=={'background','stimulus','accepted','post'}
  assert 'phase-post-decision' in frames[-1]['patches']
 else:
  assert frames[-1]['events']=={'event-stimulus-on':25.}
  assert d.trial_events['stimulus_off_ms'] is None and d.trial_events['accepted_decision_ms'] is None
  assert set(saved)=={'background','stimulus'}
  assert not any('phase-post-decision' in f['patches'] for f in frames)
 report['outcomes'][name]={'protocol_run_log_matches_baseline':True,'all_returned_samples_match_baseline':True,
  'final_inputs_match_baseline':True,'events':d.trial_events,'frames':frames,'run_log':net.runs,
  'final_time_ms':net.elapsed,'returned_choice_flags':actual[:4] if actual else None}
 d.close()
report['source_sha256_after']={p:sha(ROOT/p) for p in tracked}
report['source_unchanged_during_replay']=before==report['source_sha256_after']
assert report['source_unchanged_during_replay']
report['output_sha256']={p.name:sha(p) for p in OUT.glob('*.png')}
report['status']='pass'
(OUT/'live_activity.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':'pass','outcomes':list(report['outcomes']),
 'all_protocol_and_output_comparisons_pass':True,'source_unchanged':True,'outputs':len(report['output_sha256'])},indent=2))
