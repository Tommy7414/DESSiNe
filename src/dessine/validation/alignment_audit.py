"""Replay the OLD positive-window selection policy for the submitted Fig. 9.

This is a diagnostic of the baseline, not an alternative production estimator.
The new estimator never substitutes an absolute-time window for an RT window.
"""
from __future__ import annotations
import argparse
from collections import Counter
import gc
import json
from pathlib import Path
import pickle
import numpy as np
from .data_io import check_output_directory,sha256_file,write_json


def legacy_window_selection(times,delta,stored_rt,window,lag_ms=20.,bound=15.):
    t,a=np.asarray(times,float),np.asarray(delta,float)
    length=min(len(t),len(a));t,a=t[:length],a[:length]
    finite=np.isfinite(a);t,a=t[finite],a[finite];length=len(a)
    if length<2:return dict(alignment='skipped',increments=0)
    dt=float(np.median(np.diff(t)));step=max(1,int(round(lag_ms/dt)))
    if length<=step:return dict(alignment='skipped',increments=0)
    scores=[]
    if stored_rt is not None:
        for candidate in [float(stored_rt),float(stored_rt)*10.]:
            index=int(round((candidate-t[0])/dt));index=max(0,min(index,length-1-step))
            valid=max(0,min(index+int(round(200/dt)),length-step)-max(0,index))
            scores.append((valid,index))
    rt_index=sorted(scores,reverse=True)[0][1] if scores else None
    start=int(round(window[0]/dt))+(rt_index if rt_index is not None else 0)
    end=int(round(window[1]/dt))+(rt_index if rt_index is not None else 0)
    mode='decision' if rt_index is not None else 'absolute_fallback'
    if start>=length-step:
        start=int(round(window[0]/dt));end=int(round(window[1]/dt));mode='absolute_fallback'
    if start>=length-step:return dict(alignment='skipped',increments=0)
    indices=np.arange(max(0,start),min(end,length-step))
    valid=np.isfinite(a[indices+step]-a[indices])&(abs(a[indices])<=bound)
    return dict(alignment=mode,increments=int(valid.sum()),n_time_pairs=len(indices))


def audit_submitted_windows(output):
    output=Path(output);audit=json.loads((output/'legacy_audit.json').read_text())
    check_output_directory(output,audit['source'])
    windows=[(650,850),(700,900),(750,950),(800,1000),(850,1050),(900,1100)]
    counts=[Counter(decision=0,absolute_fallback=0,skipped=0,effective_increments=0,contributing_trials=0) for _ in windows]
    requested=missing=recorded=0;files=[];max_post=-float('inf')
    for entry in audit['manifest']:
        m=entry.get('metadata',{})
        if not (m.get('gamma_ee')==1.25 and m.get('gamma_ei')==1.25 and m.get('gamma_ie')==1.25
                and m.get('gamma_ii')==0 and m.get('evidence_strength')==0 and m.get('BG_len')==300):continue
        path=Path(entry['path']);before=sha256_file(path)
        if before!=entry['sha256']:raise RuntimeError('Original source hash changed')
        with path.open('rb') as f:data=pickle.load(f)
        files.append(path.name)
        for trial in data['result_list'].values():
            requested+=1
            if trial is None:missing+=1;continue
            recorded+=1;rt=trial[2] if trial[2] is not None else trial[3]
            t=np.asarray(trial[4],float);delta=np.asarray(trial[5],float)
            max_post=max(max_post,float(t[-1]-rt))
            for i,window in enumerate(windows):
                row=legacy_window_selection(t,delta,rt,window)
                counts[i][row['alignment']]+=1;counts[i]['effective_increments']+=row['increments']
                counts[i]['contributing_trials']+=int(row['increments']>0)
        if sha256_file(path)!=before:raise RuntimeError('Original changed during alignment audit')
        print('alignment audit:',path.name,flush=True)
        del data;gc.collect()
    result=dict(configuration=dict(gamma_ee=1.25,gamma_ei=1.25,gamma_ie=1.25,gamma_ii=0,evidence_strength=0,BG_len=300),
        n_requested=requested,n_missing_no_decision_traces=missing,n_recorded=recorded,
        maximum_recording_time_after_stored_rt_ms=max_post if recorded else None,source_files=files,
        windows=[dict(start_ms=w[0],end_ms=w[1],**dict(c)) for w,c in zip(windows,counts)],
        interpretation='Exact baseline window-selection replay for this archived cohort, not proof that a particular screenshot used these exact files. The original policy may change both alignment and contributing-trial populations.',
        original_files_unchanged=True,drift_lag_ms=20.,state_bound_hz=15.,
        baseline_analysis_source_sha256=sha256_file(output/'baseline/src/dessine/core/functions.py')
            if (output/'baseline/src/dessine/core/functions.py').is_file() else None)
    write_json(output/'legacy_alignment_audit.json',result);return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',default='validation/2026-11-29')
    args=parser.parse_args();audit_submitted_windows(args.output)
