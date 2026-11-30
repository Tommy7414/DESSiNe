import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import gc, json, hashlib, pickle
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PyQt5.QtWidgets import QApplication, QDialog, QMessageBox, QWidget, QLabel, QProgressBar
from dessine.apps import DESSiNe_EL as el
from dessine.core.functions import load_and_merge_data_with_metadata

ROOT=Path.cwd(); OUT=ROOT/'validation/2026-11-30/gui_analysis_integration'; OUT.mkdir(parents=True,exist_ok=True)
(OUT/'replay_public_gui.py').write_bytes(Path(__file__).read_bytes())
m=json.loads((ROOT/'manuscript/figures_minimal/figure_data_manifest.json').read_text())
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(2**20),b''):h.update(b)
 return h.hexdigest()
sources=['src/dessine/apps/DESSiNe_EL.py','src/dessine/core/functions.py','src/dessine/core/validation_analysis.py','tests/test_gui_analysis_controls.py']
before={p:sha(p) for p in sources}
app=QApplication.instance() or QApplication([])
report={'source_sha256_before':before,'data_files_verified':0,'settings':dict(lag_ms=20.,bin_width=.1,min_trials=10,alignment='absolute',stop_at_decision=True),'outputs':{},'routes':{}}
# Verify the complete declared archive manifest without changing source files.
for f in m['source_files']:
 p=Path(f['path']);assert p.stat().st_mtime_ns==f['mtime_ns'] and sha(p)==f['sha256']
 report['data_files_verified']+=1
print('archive verified',report['data_files_verified'],flush=True)

def save(dialog,stem):
 dialog.show();app.processEvents();dialog.plot_widget.canvas.draw()
 fig=dialog.plot_widget.get_figure();dialog.grab().save(str(OUT/(stem+'_window.png')));fig.savefig(OUT/(stem+'.png'),dpi=150,bbox_inches='tight')
 report['outputs'][stem]={'axes':len(fig.axes),'lines':[len(a.lines) for a in fig.axes]}
 return fig

selected,meta=load_and_merge_data_with_metadata(m['datasets']['ARCH-S-0']['files'])
full=el.EnergyBoundaryDialog(None,[(selected,None,None,meta)],[],True)
fig=save(full,'public_gui_Fig8')
with np.load(ROOT/'manuscript/figures_minimal/data/landscape_gamma1.25.npz') as ref:
 np.testing.assert_allclose(fig.axes[0].lines[0].get_ydata(),ref['potential'],equal_nan=True,atol=1e-10)
print('Fig8 matches archive',flush=True)
full.close()
windows=[(s,s+200) for s in range(650,901,50)]
window=el.EnergyBoundaryDialog(None,[(selected,None,None,meta)],windows,False)
fig=save(window,'public_gui_Fig9_B40')
assert len(fig.axes[0].lines)==6 and fig.axes[0].get_xlim()==(-40.,40.)
# The old B15 domain is still a reproducible explicit GUI choice.
window.spinB.setValue(15.);window.redraw()
for line,(start,end) in zip(window.plot_widget.get_figure().axes[0].lines,windows):
 with np.load(ROOT/f'manuscript/figures_minimal/data/window_{start}_{end}.npz') as ref:
  np.testing.assert_allclose(line.get_ydata(),ref['potential'],equal_nan=True,atol=1e-10)
report['window_200ms_B15_reference_agrees']=True
print('Fig9 B40 and B15 checked',flush=True)
window.close()
landscape_sources=[]
for c,key in [(0.,'ARCH-U-0'),(.5,'ARCH-M-0'),(1.25,'ARCH-S-0')]:
 data,md=(selected,meta) if c==1.25 else load_and_merge_data_with_metadata(m['datasets'][key]['files'])
 landscape_sources.append((data,f'gammaEI=gammaIE={c:g}',None,md))
coarse=el.EnergyBoundaryDialog(None,landscape_sources,[],True,bin_width=.4)
coarse.spinB.setValue(30.);coarse.redraw()
fig=save(coarse,'public_gui_Fig10_bin0p4')
for line,c in zip(fig.axes[0].lines,[0.,.5,1.25]):
 with np.load(ROOT/f'manuscript/figures_minimal/review2/data/landscape_bin0.4_gamma{c}.npz') as ref:
  mask=np.abs(ref['x'])<30.
  np.testing.assert_allclose(line.get_ydata(),ref['potential'][mask],equal_nan=True,atol=1e-9)
report['coarse_0p4_reference_agrees']=True
print('Fig10 bin .4 matches archive',flush=True)
coarse.close();del coarse,window,full,selected,meta,data,landscape_sources;gc.collect()
# Exercise the actual file grouping/loading/metrics route, bypass only modal exec.
files=[f['path'] for f in m['source_files'] if f['metadata']['gamma_ei'] in [0.,1.25]]
figures=[]
def capture(dialog):
 dialog.show();app.processEvents();dialog.plot_widget.canvas.draw()
 fig=dialog.plot_widget.get_figure();renderer=dialog.plot_widget.canvas.get_renderer()
 assert not any(t.get_visible() for t in fig.axes[0].get_xticklabels())
 for ax in fig.axes:
  for label in [ax.xaxis.label,ax.yaxis.label,ax.title]:
   if label.get_text():
    b=label.get_window_extent(renderer)
    assert b.x0>=0 and b.y0>=0 and b.x1<=fig.bbox.width and b.y1<=fig.bbox.height
 dialog.grab().save(str(OUT/('behavior_route_'+str(count)+'_window.png')))
 figures.append(fig);dialog.hide();return QDialog.Accepted
for count in [1,2]:
 print('starting loaded route',count,flush=True)
 receiver=el.PlotExistingDialog()
 receiver.file_paths=[f['path'] for f in m['source_files'] if f['metadata']['gamma_ei'] in ([1.25] if count==1 else [0.,1.25])]
 figures.clear()
 with patch.object(el.PlotDialog,'exec_',capture),patch.object(QMessageBox,'question',return_value=QMessageBox.Yes):
  receiver.on_plot_perf_clicked()
 assert len(figures)==1
 fig=figures[0];assert len(fig.axes)==2
 # Each group yields central lines and caps; identify central curves by six points.
 perf_lines=[l for l in fig.axes[0].lines if len(l.get_xdata())==6 and l.get_marker()=='o']
 rt_lines=[l for l in fig.axes[1].lines if len(l.get_xdata())==6 and l.get_marker()=='s']
 assert len(perf_lines)==count and len(rt_lines)==count
 rows=[]
 for pl,rl,c in zip(perf_lines,rt_lines,[1.25] if count==1 else [0.,1.25]):
  ref=sorted([r for r in m['behavior'] if r['gamma_ei']==c],key=lambda r:r['evidence_percent'])
  np.testing.assert_allclose(pl.get_ydata(),[r['p_right_given_decision'] for r in ref],atol=1e-12)
  np.testing.assert_allclose(rl.get_ydata(),[r['mean_decision_ms'] for r in ref],atol=1e-10)
  # Error-bar line collections provide the actual plotted Wilson interval and SD.
  ci=fig.axes[0].collections[len(rows)].get_segments()
  sd=fig.axes[1].collections[len(rows)].get_segments()
  for j,r in enumerate(ref):
   np.testing.assert_allclose(ci[j][:,1],[r['p_right_wilson_lower'],r['p_right_wilson_upper']],atol=1e-12)
   np.testing.assert_allclose(sd[j][:,1],[r['mean_decision_ms']-r['std_decision_ms'],r['mean_decision_ms']+r['std_decision_ms']],atol=1e-10)
  rows.append(dict(gamma_ei=c,choice=pl.get_ydata().tolist(),rt=rl.get_ydata().tolist()))
 assert fig.axes[1].get_xlim()[0]==0 and not fig.texts and not any(a.tables for a in fig.axes)
 fig.savefig(OUT/f'public_gui_behavior_{count}groups.png',dpi=150,bbox_inches='tight')
 report['routes'][f'loaded_{count}_groups']={'verified':True,'rows':rows}
 receiver.close();gc.collect()
 print('loaded behavior groups',count,'agrees',flush=True)
# Controlled live runner exercises actual aggregation/plotting with both sides and
# an out-of-deadline decision. Only the network generation and modal exec are bypassed.
receiver=QWidget();receiver.label_info=QLabel();receiver.label_title=QLabel('Controlled route verification')
receiver.progress_bar=QProgressBar();receiver.evidence_strength_list=[0.,3.2,6.4,12.8,25.6,51.2]
receiver.num_trial=3;receiver.BG_len=300.;receiver.trial_len=400.
receiver.run_single_trial_live=lambda strength,i: ([1,0,400.,None] if i==0 else [0,1,None,600.] if i==1 else [1,0,900.,None])
saved=[];receiver.ask_to_save_perf_files=lambda:saved.append(True)
count='live'
figures.clear()
with patch.object(el.PlotDialog,'exec_',capture),patch.object(el.time,'sleep',lambda s:None):
 el.ExecDialog.run_perf_mode(receiver)
fig=figures[0]
fig.savefig(OUT/'public_gui_live_fixture.png',dpi=150,bbox_inches='tight')
np.testing.assert_allclose(fig.axes[0].lines[0].get_ydata(),[.5]*6)
np.testing.assert_allclose(fig.axes[1].lines[0].get_ydata(),[200.]*6)
for segment in fig.axes[1].collections[0].get_segments():np.testing.assert_allclose(segment[:,1],[100.,300.])
assert saved==[True]
report['routes']['live_both_sides_and_deadline']={'verified':True,'BG_len_ms':300,'deadline_ms':400,'p_right':.5,'mean_rt_ms':200.,'sd_rt_ms':100.}
receiver.close()
for f in m['source_files']:assert Path(f['path']).stat().st_mtime_ns==f['mtime_ns']
report['source_sha256_after']={p:sha(p) for p in sources}
assert report['source_sha256_before']==report['source_sha256_after']
report['source_unchanged_during_replay']=True
report['output_sha256']={p.name:sha(p) for p in OUT.glob('*.png')}
(OUT/'public_gui_replay.json').write_text(json.dumps(report,indent=2))
print('public GUI replay passed',OUT,flush=True)
