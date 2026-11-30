"""Seeded, resumable simulation schedule with a global wall-clock deadline."""
from __future__ import annotations

import os
import queue
import traceback
import hashlib
import json
import multiprocessing
import time
from pathlib import Path
import numpy as np
from .data_io import load_trial,save_trial,write_json,sha256_file

STRENGTHS=[0.,3.2,6.4,12.8,25.6,51.2]


def parameters(ee,condition):
    return dict(n_E=60,n_I=50,n_NSE=280,gamma_ee=float(ee),
        gamma_ei=float(1/np.sqrt(.6)-1) if condition=='mapped_selective' else 0.,
        gamma_ie=float(np.sqrt(.7)-1) if condition=='mapped_selective' else 0.,
        gamma_ii=0.,top_down=False,S=0.,R=0.,n_Ctr=250)


def confirmation_jobs(ee,trials_per_seed=10,phase='confirmation',dt_ms=.1):
    jobs=[]
    strengths=STRENGTHS if phase=='confirmation' else [0.,3.2]
    for repeat in range(trials_per_seed):
        for batch in range(3):
            for strength_index,strength in enumerate(strengths):
                for condition in ['unselective','mapped_selective']:
                    seed=10000+batch*100000+strength_index*1000+repeat
                    jobs.append(dict(condition=condition,params=parameters(ee,condition),
                        strength=strength,batch=batch,repeat=repeat,seed=seed,phase=phase,dt_ms=dt_ms))
    return jobs


def _job_name(job):
    return f"{job['phase']}_{job['condition']}_ee{job['params']['gamma_ee']:.8f}_c{job['strength']}_b{job['batch']}_r{job['repeat']}_dt{job['dt_ms']}.npz"


def runtime_identity():
    root=Path(__file__).parents[1]
    return {rel:sha256_file(root/rel) for rel in ['core/network_set.py','core/validation_analysis.py','validation/simulation.py']}


def _execute(job,path,identity):
    if runtime_identity()!=identity:
        raise RuntimeError('Simulation sources changed; refusing mixed-version run')
    from .simulation import simulate_trial
    record=simulate_trial(job['params'],job['seed'],dt_ms=job['dt_ms'],strength=job['strength'])
    meta=dict(job,job_spec=job,runtime_identity=identity,schema_version=2,
        protocol='fixed_stimulus_2000ms_plus_200ms_post',BG_len=300.,trial_len=2000.,
        input_amp=.00156,threshold=60.,source_sha256=identity['core/network_set.py'],
        smoothing_exc_sigma_ms=10.,smoothing_inh_sigma_ms=30.,decision_time_origin='stimulus_onset_ms')
    save_trial(path,record,meta)
    return dict(path=str(path),choice=record['choice'],rt_ms=record['rt_ms'],
                valid=record['valid'],wall_seconds=record['wall_seconds'],job=job)


def _serve(input_queue,output_queue,identity):
    while True:
        item=input_queue.get()
        if item is None:return
        index,job,path=item
        try: output_queue.put((index,_execute(job,path,identity),None))
        except BaseException: output_queue.put((index,None,traceback.format_exc()))


def stop_workers(processes,force=False):
    for process in processes:
        if force and process.is_alive():process.terminate()
    for process in processes:
        process.join(timeout=.5)
        if process.is_alive():
            process.kill();process.join(timeout=.5)


def initialize_budget(output,max_hours,workers,trials_per_seed):
    path=Path(output)/'experiment.json'
    if path.exists():
        info=json.loads(path.read_text())
        if info['max_hours']!=max_hours:raise ValueError('Resume cannot change the original time budget')
        info.setdefault('deadline_unix',info['started_unix']+max_hours*3600)
    else:
        start=time.time()
        info=dict(started_unix=start,deadline_unix=start+max_hours*3600,max_hours=max_hours,
            workers=workers,target_trials_per_seed=trials_per_seed,pilot=[],selected_ee=None)
    write_json(path,info)
    return info


def run_jobs(jobs,output,deadline_monotonic,workers=2,initial_trial_seconds=180.):
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    identity=runtime_identity();results=[];remaining=[]
    for job in jobs:
        target=output/_job_name(job)
        if target.exists():
            record,meta=load_trial(target)
            if meta.get('runtime_identity')!=identity or meta.get('job_spec')!=job:
                raise ValueError(f'Checkpoint identity mismatch: {target}')
            results.append(dict(path=str(target),choice=record['choice'],rt_ms=record['rt_ms'],
                valid=record['valid'],wall_seconds=record['wall_seconds'],job=job,resumed=True))
        else:remaining.append((job,target))
    if not remaining:return dict(completed=len(results),status='complete',results=results)
    if time.monotonic()>=deadline_monotonic:
        return dict(completed=len(results),status='budget_exhausted',results=results)
    ctx=multiprocessing.get_context('spawn');outbox=ctx.Queue()
    inboxes=[ctx.Queue() for _ in range(workers)]
    processes=[ctx.Process(target=_serve,args=(inbox,outbox,identity),daemon=True) for inbox in inboxes]
    for process in processes:process.start()
    index=0;active={};idle=list(range(workers));duration=initial_trial_seconds
    try:
        while (index<len(remaining) or active) and time.monotonic()<deadline_monotonic-3:
            while index<len(remaining) and idle:
                if time.monotonic()+max(.05,duration*1.4)>deadline_monotonic-3:break
                worker=idle.pop(0);job,target=remaining[index]
                active[index]=(worker,job);inboxes[worker].put((index,job,str(target)));index+=1
            if not active:break
            try:done,result,error=outbox.get(timeout=min(10,max(.01,deadline_monotonic-time.monotonic()-3)))
            except queue.Empty:
                if any(not process.is_alive() for process in processes):raise RuntimeError('Simulation worker exited unexpectedly')
                continue
            worker,job=active.pop(done);idle.append(worker)
            if error:raise RuntimeError(error)
            results.append(result);duration=max(float(result['wall_seconds']),duration*.8)
            write_json(output.parent/f"progress_{job['phase']}.json",dict(completed=len(results),requested=len(jobs),last=result,
                remaining_budget_seconds=max(0,deadline_monotonic-time.monotonic())))
            print(json.dumps(dict(phase=job['phase'],completed=len(results),requested=len(jobs),condition=job['condition'],
                strength=job['strength'],choice=result['choice'],rt_ms=result['rt_ms'],wall_seconds=result['wall_seconds'])),flush=True)
    finally:
        for inbox in inboxes:inbox.put(None)
        stop_workers(processes,force=bool(active))
        for q in [*inboxes,outbox]:q.cancel_join_thread();q.close()
    return dict(completed=len(results),status='complete' if len(results)==len(jobs) else 'budget_exhausted',results=results,
                interrupted_trials=len(active))


def run_experiment(output,max_hours=12.,workers=2,trials_per_seed=10):
    import fcntl
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    with (output/'.controller.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        return _run_experiment_locked(output,max_hours,workers,trials_per_seed)


def _run_experiment_locked(output,max_hours,workers,trials_per_seed):
    info=initialize_budget(output,max_hours,workers,trials_per_seed)
    if info.get('status') in ('finished_with_recorded_sample_counts','no_viable_pair_in_preregistered_pilot'):
        return info
    if time.time()>=info['deadline_unix']:
        info['status']='budget_exhausted'
        write_json(output/'experiment.json',info)
        return info
    deadline=time.monotonic()+max(0,info['deadline_unix']-time.time())
    info['controller_pid']=os.getpid();info['runtime_identity']=runtime_identity();info['pilot']=[];info['status']='running'
    write_json(output/'experiment.json',info)
    for pair_index,ee in enumerate([1.25,float(np.sqrt(2)-1)]):
        jobs=[dict(condition=c,params=parameters(ee,c),strength=3.2,batch=0,repeat=r,seed=101+r,
                   phase=f'pilot{pair_index}',dt_ms=.1) for r in range(6) for c in ['unselective','mapped_selective']]
        result=run_jobs(jobs,output/'trials',min(deadline,time.monotonic()+3600),workers)
        fractions={}
        for c in ['unselective','mapped_selective']:
            rows=[r for r in result['results'] if r['job']['condition']==c]
            fractions[c]=sum(r['valid'] and r['choice']!=0 for r in rows)/len(rows) if rows else None
        info['pilot'].append(dict(ee=ee,decision_fractions=fractions,result=result))
        write_json(output/'experiment.json',info)
        if result['status']!='complete':
            info['status']='budget_exhausted_during_pilot';write_json(output/'experiment.json',info);return info
        if min(fractions.values())>=.5:info['selected_ee']=ee;break
    if info['selected_ee'] is None:
        info.update(status='no_viable_pair_in_preregistered_pilot',elapsed_seconds=time.time()-info['started_unix'])
        write_json(output/'experiment.json',info);return info
    ee=info['selected_ee'];reserve=min(3.5*3600,max_hours*3600*.3)
    write_json(output/'experiment.json',info)
    info['confirmation']=run_jobs(confirmation_jobs(ee,trials_per_seed),output/'trials',deadline-reserve,workers)
    write_json(output/'experiment.json',info)
    info['sensitivity']=run_jobs(confirmation_jobs(ee,7,phase='dt_sensitivity',dt_ms=.05),output/'trials',deadline-300,workers,initial_trial_seconds=360.)
    info.update(status='finished_with_recorded_sample_counts',elapsed_seconds=time.time()-info['started_unix'])
    write_json(output/'experiment.json',info);return info
