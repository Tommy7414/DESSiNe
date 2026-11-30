"""Inventory and analyze archived data without modifying any original file."""
from __future__ import annotations

import gc
import hashlib
import json
import pickle
from pathlib import Path
import numpy as np
from dessine.core.validation_analysis import metadata_signature,summarize_records,drift_statistics
from .data_io import check_output_directory,sha256_file,legacy_record,write_json


def audit_legacy(source,output):
    source=Path(source).resolve(); output=check_output_directory(output,source)
    output.mkdir(parents=True,exist_ok=True); cache=output/'cache'; cache.mkdir(exist_ok=True)
    files=sorted(source.glob('*.pkl'))
    if not files: raise ValueError(f'No original PKL files in {source}')
    manifest=[]; groups={}; seen=set(); total=0
    for i,path in enumerate(files):
        digest=sha256_file(path)
        stat=path.stat()
        entry=dict(path=str(path),sha256=digest,size=stat.st_size,mtime_ns=stat.st_mtime_ns)
        if digest in seen:
            entry['duplicate_file_skipped']=True; manifest.append(entry); continue
        seen.add(digest)
        with path.open('rb') as f: data=pickle.load(f)
        meta=data['metadata']; raw=data['result_list']
        if 'num_trial' in meta and int(meta['num_trial'])!=len(raw):
            raise ValueError(f'Declared trial count differs from stored trials: {path}')
        signature=metadata_signature(meta)
        group_id=hashlib.sha256(signature.encode()).hexdigest()[:12]
        if group_id not in groups:
            groups[group_id]=dict(id=group_id,signature=signature,metadata=meta,files=[],records=[],cache_files=[])
        group=groups[group_id]; group['files'].append(path.name)
        summaries=[]; sums=[]; counts=[]
        zero=float(meta['evidence_strength'])==0
        for trial_id,trial in raw.items():
            rec=legacy_record(trial,meta)
            summary={k:v for k,v in rec.items() if not isinstance(v,np.ndarray) and k not in ['t_ms','delta']}
            summary.update(file=path.name,trial_id=str(trial_id))
            summaries.append(summary)
            if zero:
                by_lag=[drift_statistics([rec],lag_ms=lag,min_trials=1,stop_at_decision=True) for lag in [10.,20.,40.]]
                sums.append([s['sums'] for s in by_lag]); counts.append([s['counts'] for s in by_lag])
            del rec
        group['records'].extend(summaries); total+=len(summaries)
        if zero:
            target=cache/f'{group_id}_{digest[:12]}.npz'
            np.savez_compressed(target,sums=np.asarray(sums),counts=np.asarray(counts,dtype=np.int32))
            group['cache_files'].append(str(target))
        entry.update(group=group_id,metadata=meta,trials=len(summaries),
            unknown_provenance=[k for k in ['seed','n_E','n_I','n_NSE','dt_ms','schema_version','source_sha256'] if k not in meta])
        if sha256_file(path)!=digest or path.stat().st_mtime_ns!=stat.st_mtime_ns:
            raise RuntimeError(f'Original source changed while being read: {path}')
        manifest.append(entry)
        print(f'audit {i+1}/{len(files)}: {len(summaries)} trials; source hash unchanged',flush=True)
        del data,raw,summaries,sums,counts
        gc.collect()
    for group in groups.values():
        m=group['metadata']
        group['summary']=summarize_records(group['records'],m['evidence_strength'],m['trial_len'])
        group['inhibitory_length_mismatch_count']=sum(r.get('inhibitory_tail_trimmed',False) for r in group['records'])
        group['unverified_time_count']=sum(bool(r.get('warnings')) for r in group['records'])
    result=dict(source=str(source),file_count=len(files),total_trials=total,
                source_integrity_verified=True,manifest=manifest,groups=list(groups.values()),
                limitations=['Historical seed, network sizes, source version, smoothing and classifier identity are not recorded.',
                    'None trials have no recoverable historical trajectory.',
                    'Exact duplicate files are excluded; independence of different historical files cannot be proved.',
                    'Sampling sensitivity is conditional on available pre-decision trajectories, not an independent convergence proof.'])
    write_json(output/'legacy_audit.json',result)
    return result


def verify_originals(audit):
    results=[]
    for entry in audit['manifest']:
        p=Path(entry['path'])
        ok=sha256_file(p)==entry['sha256'] and p.stat().st_mtime_ns==entry['mtime_ns']
        results.append(dict(path=str(p),unchanged=ok))
    if not all(r['unchanged'] for r in results): raise RuntimeError('Original archive integrity verification failed')
    return results
