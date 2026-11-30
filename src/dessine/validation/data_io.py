"""Read-only legacy adapters; all derived writes go to a separate output tree."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import numpy as np


def check_output_directory(output, source):
    out, src=Path(output).resolve(),Path(source).resolve()
    if out == src or src in out.parents or out in src.parents:
        raise ValueError('Output tree and read-only input tree must be disjoint')
    return out


def sha256_file(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(2**20),b''): digest.update(block)
    return digest.hexdigest()


def json_ready(obj):
    if isinstance(obj,dict): return {str(k):json_ready(v) for k,v in obj.items()}
    if isinstance(obj,(tuple,list)): return [json_ready(v) for v in obj]
    if isinstance(obj,np.ndarray): return json_ready(obj.tolist())
    if isinstance(obj,np.generic): return json_ready(obj.item())
    if isinstance(obj,float) and not np.isfinite(obj): return None
    if isinstance(obj,Path): return str(obj)
    return obj


def write_json(path,obj):
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(p.suffix+'.tmp')
    tmp.write_text(json.dumps(json_ready(obj),indent=2,ensure_ascii=False,allow_nan=False))
    tmp.replace(p)


def legacy_record(trial, metadata):
    bg=float(metadata.get('BG_len',0)); deadline=float(metadata.get('trial_len',2000))
    result=dict(choice=0,rt_ms=None,bg_ms=bg,t_ms=None,delta=None,valid=True,
                inhibitory_tail_trimmed=False,warnings=[])
    if trial is None: return result
    if len(trial)<10: return dict(result,valid=False,warnings=['short_trial_record'])
    flags=tuple(trial[:2])
    if flags not in ((1,0),(0,1)):
        return dict(result,valid=False,warnings=['invalid_decision_flags'])
    choice=1 if flags==(1,0) else -1
    stored=trial[2] if choice==1 else trial[3]
    if stored is None or not np.isfinite(stored):
        return dict(result,valid=False,warnings=['missing_stored_time'])
    t,delta,rr,rl=[np.asarray(a,float) for a in trial[4:8]]
    if t.size<2 or any(a.shape!=t.shape for a in [delta,rr,rl]):
        return dict(result,valid=False,warnings=['unaligned_excitatory_arrays'])
    dt=float(np.median(np.diff(t)))
    if dt<=0 or not np.isfinite(t).all() or not np.allclose(np.diff(t),dt,atol=1e-6):
        return dict(result,valid=False,warnings=['invalid_time_grid'])
    if not np.isfinite([delta,rr,rl]).all() or not np.allclose(delta,rr-rl,atol=1e-6):
        return dict(result,valid=False,warnings=['invalid_excitatory_values'])
    rt=float(stored)-bg
    if rt < -1e-6 or rt > deadline+1e-6 or stored>t[-1]+dt:
        return dict(result,valid=False,warnings=['time_outside_stimulus_or_recording'])
    winner=rr if choice==1 else rl
    candidates=np.flatnonzero((t>=bg-1e-7)&(winner>=float(metadata.get('threshold',60))))
    warnings=[]
    if not candidates.size or abs(t[candidates[0]]-float(stored))>30+dt:
        warnings.append('stored_time_not_verified_by_available_smoothed_trace')
    il,ir=[np.asarray(a,float) for a in trial[8:10]]
    if min(il.size,ir.size)<t.size:
        il=ir=np.full(t.size,np.nan); warnings.append('inhibitory_trace_shorter_than_time_grid')
    trimmed=max(il.size,ir.size)>t.size
    return dict(result,choice=choice,rt_ms=max(0.,rt),t_ms=t,delta=delta,rate_right=rr,
                rate_left=rl,rate_il=il[:t.size],rate_ir=ir[:t.size],dt_ms=dt,
                inhibitory_tail_trimmed=trimmed,warnings=warnings,
                time_verified=not warnings)


def save_trial(path, record, metadata):
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists(): raise FileExistsError(p)
    arrays={k:np.asarray(v) for k,v in record.items() if isinstance(v,np.ndarray)}
    scalars={k:v for k,v in record.items() if k not in arrays}
    tmp=p.with_suffix('.npz.tmp')
    with tmp.open('wb') as f:
        np.savez_compressed(f,**arrays,record_json=json.dumps(json_ready(scalars)),
                            metadata_json=json.dumps(json_ready(metadata)))
    tmp.replace(p)


def load_trial(path):
    with np.load(path,allow_pickle=False) as z:
        record=json.loads(str(z['record_json'])); metadata=json.loads(str(z['metadata_json']))
        for k in z.files:
            if k not in ('record_json','metadata_json'): record[k]=z[k].copy()
    return record,metadata


def protocol_metadata(params,generator='core_batch'):
    from dessine import __version__
    from brian2 import defaultclock,ms
    root=Path(__file__).parents[1]
    gui=generator=='gui_EL_live'
    paths=[root/'core/network_set.py',root/'core/validation_analysis.py',
           root/('apps/DESSiNe_EL.py' if gui else 'core/functions.py')]
    hashes=[sha256_file(p) if p.is_file() else None for p in paths]
    return dict(schema_version=2,software_version=__version__,generator=generator,
        protocol='decision_triggered_EL_500ms_post' if gui else 'decision_triggered_core_150ms_stim_200ms_post',
        decision_classifier='batch_overlap_online',smoothing_exc_sigma_ms=10.,smoothing_inh_sigma_ms=30.,
        dt_ms=float(defaultclock.dt/ms),decision_time_origin='simulation_start_ms',
        **{k:params.get(k,'UNKNOWN') for k in ['n_E','n_I','n_NSE','n_Ctr']},
        source_sha256=hashes[0],analysis_source_sha256=hashes[1],generator_source_sha256=hashes[2],
        source_identity_status='source_files_hashed' if all(hashes) else 'unavailable_packaged_source')
