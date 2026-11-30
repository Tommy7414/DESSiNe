"""Four exploratory fixed-event probes; production model files are never edited.

The reference noise law is Bernoulli(rate*0.1ms), not continuous Poisson.
Exactly the same voltage jumps are replayed at the same 0.1-ms times for
both integration steps. One seed per condition is not population inference.
"""
import hashlib
import json
import multiprocessing as mp
from pathlib import Path
import time
import numpy as np

OUT=Path(__file__).resolve().parent
SEED=20261130
GROUPS=[('E_L',60,1200.,.000723),('E_R',60,1200.,.000723),
        ('NSE',280,1200.,.000723),('Inh_L',50,2400.,.000727),('Inh_R',50,2400.,.000727)]


def inputs():
    result={}
    for index,(name,n,rate,weight) in enumerate(GROUPS):
        result[name]=(np.random.default_rng(SEED+index).random((25000,n))<rate*.0001).astype(np.uint8)
    return result


def run(job):
    import brian2 as b
    from dessine.core.network_set import build_network
    from dessine.validation.experiment import parameters,runtime_identity
    from dessine.validation.simulation import online_decision_from_raw
    started=time.monotonic();condition,dt=job
    before=runtime_identity();b.defaultclock.dt=dt*b.ms;b.seed(SEED)
    net,_,groups,syn,mon=build_network(parameters(1.25,condition),record_state=False,record_spikes=False)
    assert sum(isinstance(s,b.PoissonInput) for s in net.objects)==5
    for obj in net.objects:
        if isinstance(obj,b.PoissonInput):obj.active=False
    fixed=inputs();hashes={}
    runners=[]
    for name,n,rate,weight in GROUPS:
        data=fixed[name];hashes[name]=hashlib.sha256(data.tobytes()).hexdigest()
        g=groups[name];g.namespace.update(frozen_counts=b.TimedArray(data,dt=.1*b.ms),frozen_weight=weight)
        runner=g.run_regularly('v += frozen_counts(t,i)*frozen_weight',dt=.1*b.ms,when='synapses',order=0)
        net.add(runner);runners.append(runner)
    for g in groups.values():g.I=0.
    net.run(300*b.ms);groups['E_R'].I=.00156;groups['E_L'].I=.00156
    net.run(2000*b.ms);groups['E_R'].I=0.;groups['E_L'].I=0.;net.run(200*b.ms)
    raw={side:np.array(mon['rate_'+side].rate/b.Hz,copy=True) for side in ['ER','EL','IR','IL']}
    decision=online_decision_from_raw(raw['ER'],raw['EL'],dt_ms=dt,bg_ms=300,threshold=60,stimulus_ms=2000)
    finite=all(np.isfinite(np.asarray(g.v)).all() for g in groups.values())
    for s in syn.values():
        for var in ['s_AMPA','s_NMDA','s_GABA']:
            if var in getattr(s,'variables',{}):finite &= bool(np.isfinite(np.asarray(getattr(s,var))).all())
    assert runtime_identity()==before
    result=dict(condition=condition,dt_ms=dt,seed=SEED,choice=decision['choice'],
        rt_ms=decision['decision_time_ms'],observed_at_ms=decision['observed_at_ms'],finite_state=bool(finite),
        input_sha256=hashes,input_count={k:int(v.sum()) for k,v in fixed.items()},runtime_identity=before,
        input_delivery_dt_ms=.1,bg_ms=300,stimulus_ms=2000,post_ms=200,threshold_hz=60,
        wall_seconds=time.monotonic()-started,interpretation='One matched seed only; neither a convergence test nor causal attribution of the earlier population-mean difference.')
    name=f'fixed_{condition}_dt{dt}'
    np.savez_compressed(OUT/(name+'.npz'),t_ms=np.array(mon['rate_ER'].t/b.ms),**raw)
    (OUT/(name+'.json')).write_text(json.dumps(result,indent=2))
    print(json.dumps({k:result[k] for k in ['condition','dt_ms','choice','rt_ms','finite_state','wall_seconds']}),flush=True)
    return result


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(OUT/'fixed_input_counts.npz',**inputs())
    jobs=[(c,dt) for c in ['unselective','mapped_selective'] for dt in [.1,.05]]
    pool=mp.get_context('spawn').Pool(2);start=time.time()
    try:
        results=pool.map_async(run,jobs).get(timeout=1200)
        assert len({json.dumps(r['input_sha256'],sort_keys=True) for r in results})==1
        assert len({json.dumps(r['input_count'],sort_keys=True) for r in results})==1
        status='complete'
    except mp.TimeoutError:
        results=[json.loads(p.read_text()) for p in OUT.glob('fixed_*_dt*.json')]
        status='budget_exhausted'
    finally:
        pool.terminate();pool.join()
    (OUT/'fixed_event_summary.json').write_text(json.dumps(dict(status=status,seed=SEED,
        requested=4,completed=len(results),elapsed_seconds=time.time()-start,results=results),indent=2))
