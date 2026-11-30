"""Fixed-stimulus validation using the unmodified production model equations."""
from __future__ import annotations

import json
import time
import numpy as np
from dessine.core.validation_analysis import detect_decision,stimulus_amplitudes

_NETWORK_CACHE={}


def smooth_raw(rate,dt_ms,width_ms=10.):
    rate=np.asarray(rate,float)
    radius=int(np.round(2*width_ms/dt_ms))
    window=np.exp(-np.arange(-radius,radius+1,dtype=float)**2/(2*(width_ms/dt_ms)**2))
    window/=window.sum()
    # Same zero-padding as Brian2. Explicit slice preserves length on short tests.
    return np.convolve(rate,window,mode='full')[radius:radius+len(rate)]


def online_decision_from_raw(raw_right,raw_left,dt_ms=.1,bg_ms=300.,threshold=60.,
                             stimulus_ms=None):
    """Replay 10-ms online prefixes, never using samples beyond each observation.

    Bulk simulation is valid here because this protocol does not change inputs
    when a choice is detected. Outcomes equal prefix-by-prefix online analysis.
    """
    r,l=np.asarray(raw_right,float),np.asarray(raw_left,float)
    if r.shape!=l.shape: raise ValueError('Raw rates must align')
    stimulus_ms=(len(r)*dt_ms-bg_ms) if stimulus_ms is None else stimulus_ms
    end=min(len(r),int(round((bg_ms+stimulus_ms)/dt_ms)))
    first=int(round(bg_ms/dt_ms)); chunk=max(1,int(round(10/dt_ms)))
    times=np.arange(len(r))*dt_ms
    decision=dict(choice=0,time_absolute_ms=None,decision_time_ms=None,observed_at_ms=None)
    stops=list(range(first+chunk,end+1,chunk))
    if not stops or stops[-1]!=end: stops.append(end)
    for stop in stops:
        d=detect_decision(times[:stop],smooth_raw(r[:stop],dt_ms),smooth_raw(l[:stop],dt_ms),threshold,bg_ms)
        if d['choice']:
            return dict(d,observed_at_ms=stop*dt_ms)
    return decision


def simulate_trial(params,seed,dt_ms=.1,bg_ms=300.,stimulus_ms=2000.,post_ms=200.,
                   strength=0.,threshold=60.):
    import brian2 as b
    from dessine.core.network_set import build_network
    if min(dt_ms,stimulus_ms)<=0 or min(bg_ms,post_ms)<0:
        raise ValueError('Invalid simulation durations')
    start=time.monotonic(); b.defaultclock.dt=dt_ms*b.ms
    key=json.dumps(dict(params=params,dt_ms=dt_ms),sort_keys=True)
    if key not in _NETWORK_CACHE:
        _NETWORK_CACHE.clear()
        net,_,groups,synapses,monitors=build_network(params,record_state=False,record_spikes=False)
        net.store('validation_initial')
        _NETWORK_CACHE[key]=(net,groups,synapses,monitors)
    net,groups,synapses,monitors=_NETWORK_CACHE[key]
    net.restore('validation_initial',restore_random_state=False); b.seed(int(seed))
    for group in groups.values(): group.I=0
    net.run(bg_ms*b.ms)
    right,left=stimulus_amplitudes(.00156,strength)
    groups['E_R'].I=right; groups['E_L'].I=left
    net.run(stimulus_ms*b.ms)
    groups['E_R'].I=0; groups['E_L'].I=0
    net.run(post_ms*b.ms)
    times=np.array(monitors['rate_ER'].t/b.ms,copy=True)
    raw={side:np.array(monitors['rate_'+side].rate/b.Hz,copy=True) for side in ['ER','EL','IR','IL']}
    decision=online_decision_from_raw(raw['ER'],raw['EL'],dt_ms,bg_ms,threshold,stimulus_ms)
    finite=all(np.isfinite(np.asarray(g.v)).all() for g in groups.values())
    for syn in synapses.values():
        for var in ['s_AMPA','s_NMDA','s_GABA']:
            if var in getattr(syn,'variables',{}): finite &= bool(np.isfinite(np.asarray(getattr(syn,var))).all())
    rr=smooth_raw(raw['ER'],dt_ms,10.); rl=smooth_raw(raw['EL'],dt_ms,10.)
    return dict(choice=decision['choice'],rt_ms=decision['decision_time_ms'],
                online_observed_absolute_ms=decision['observed_at_ms'],
                decision_time_source='10ms_online_prefix_replay',t_ms=times,delta=rr-rl,
                rate_right=rr,rate_left=rl,rate_ir=smooth_raw(raw['IR'],dt_ms,30.),
                rate_il=smooth_raw(raw['IL'],dt_ms,30.),raw_rate_right=raw['ER'],
                raw_rate_left=raw['EL'],raw_rate_ir=raw['IR'],raw_rate_il=raw['IL'],
                bg_ms=bg_ms,dt_ms=dt_ms,valid=bool(finite),finite_state=bool(finite),
                wall_seconds=time.monotonic()-start)
