"""Numerical contracts shared by the simulator, GUI adapters and QC pipeline.

Time is in milliseconds; rates are in Hz. v_delta is a finite-lag drift
(Hz/ms), NOT an assertion that the projected stochastic process is Markovian.
"""
from __future__ import annotations

import json
import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.optimize import minimize


def stimulus_amplitudes(input_amp, evidence_strength):
    amp, strength = float(input_amp), float(evidence_strength)
    if not np.isfinite([amp, strength]).all() or amp < 0 or abs(strength) > 100:
        raise ValueError('Expected finite nonnegative amplitude and evidence in [-100, 100] percent')
    return amp * (1 + strength/100), amp * (1 - strength/100)


def detect_decision(times, rate_right, rate_left, threshold=60., bg_ms=300.):
    """Existing batch competition confirmation; right-first branch is preserved.

    Call on the CURRENT prefix for online decisions, never a future-smoothed
    trace. Pre-stimulus samples cannot count towards the confirmation rule.
    """
    t, r, l = [np.asarray(a, dtype=float) for a in (times, rate_right, rate_left)]
    if t.ndim != 1 or t.shape != r.shape or t.shape != l.shape:
        raise ValueError('Decision arrays must be aligned one-dimensional arrays')
    if threshold <= 0 or not np.isfinite(threshold):
        raise ValueError('Threshold must be finite and positive')
    if not np.isfinite(t).all() or np.any(np.diff(t) <= 0):
        raise ValueError('Times must be finite and strictly increasing')
    if not np.isfinite(r).all() or not np.isfinite(l).all():
        raise ValueError('Rates must be finite')
    eligible = t >= float(bg_ms) - 1e-8
    high_r, high_l = eligible & (r >= threshold), eligible & (l >= threshold)
    low_r, low_l = eligible & (r >= threshold/2), eligible & (l >= threshold/2)
    for choice, high, other_low in [(1, high_r, low_l), (-1, high_l, low_r)]:
        if high.any() and np.count_nonzero(high & other_low)/np.count_nonzero(high) < .3:
            when = float(t[np.flatnonzero(high)[0]])
            return dict(choice=choice, time_absolute_ms=when,
                        decision_time_ms=max(0., when-float(bg_ms)))
    return dict(choice=0, time_absolute_ms=None, decision_time_ms=None)


def summarize_records(records, strength, deadline_ms=2000.):
    if deadline_ms <= 0 or not np.isfinite(deadline_ms):
        raise ValueError('Deadline must be finite and positive')
    n = len(records)
    valid = [r for r in records if r.get('valid', True)]
    decided = [r for r in valid if r['choice'] in (-1, 1) and r.get('rt_ms') is not None
               and np.isfinite(r['rt_ms']) and 0 <= r['rt_ms'] <= deadline_ms+1e-6]
    nr = sum(r['choice'] == 1 for r in decided); nl = len(decided)-nr
    correct_side = int(np.sign(strength))
    correct = [r for r in decided if r['choice'] == correct_side] if correct_side else []
    wrong = [r for r in decided if r['choice'] != correct_side] if correct_side else []
    rt = np.array([r['rt_ms'] for r in decided], dtype=float)
    capped = np.array([r['rt_ms'] for r in decided]+[deadline_ms]*(n-len(decided)))
    def avg(rows):
        return float(np.mean([r['rt_ms'] for r in rows])) if rows else None
    return dict(n_requested=n, n_valid=len(valid), n_invalid=n-len(valid),
                n_decided=len(decided), n_right=nr, n_left=nl,
                n_no_decision=sum(r['choice'] == 0 for r in valid),
                no_decision_fraction=sum(r['choice'] == 0 for r in valid)/n if n else None,
                p_right_given_decision=nr/len(decided) if decided else None,
                accuracy_given_decision=len(correct)/len(decided) if decided and correct_side else None,
                n_correct=len(correct) if correct_side else None,
                mean_decision_ms=float(rt.mean()) if rt.size else None,
                std_decision_ms=float(rt.std()) if rt.size else None,
                mean_correct_ms=avg(correct), mean_error_ms=avg(wrong),
                q90_decision_ms=float(np.quantile(rt,.9)) if rt.size else None,
                q90_capped_ms=float(np.quantile(capped,.9)) if capped.size else None,
                mean_capped_ms=float(capped.mean()) if capped.size else None,
                correct_per_second=len(correct)/(capped.sum()/1000) if correct_side and capped.size and capped.sum()>0 else None)


def integrate_potential(x, drift):
    """Integrate only the finite contiguous component containing x=0."""
    x, v = np.asarray(x, float), np.asarray(drift, float)
    if x.ndim != 1 or x.shape != v.shape or np.any(np.diff(x) <= 0):
        raise ValueError('Expected aligned increasing state coordinates')
    out = np.full(x.size, np.nan)
    good = np.isfinite(x) & np.isfinite(v)
    indices = np.flatnonzero(good)
    for run in np.split(indices, np.flatnonzero(np.diff(indices) != 1)+1):
        if run.size >= 2 and x[run[0]] <= 0 <= x[run[-1]]:
            u = cumulative_trapezoid(-v[run], x[run], initial=0.)
            out[run] = u - np.interp(0., x[run], u)
            break
    return out


def drift_roots(x, drift):
    x, v = np.asarray(x, float), np.asarray(drift, float)
    roots = []
    for j in range(len(x)-1):
        if not np.isfinite(v[j:j+2]).all():
            continue
        if v[j] == 0 and 0 < j < len(x)-1 and np.isfinite(v[j-1]):
            root, slope = x[j], (v[j+1]-v[j-1])/(x[j+1]-x[j-1])
        elif v[j]*v[j+1] < 0:
            root = x[j]-v[j]*(x[j+1]-x[j])/(v[j+1]-v[j])
            slope = (v[j+1]-v[j])/(x[j+1]-x[j])
        else:
            continue
        if not roots or abs(root-roots[-1]['x']) > 1e-8:
            roots.append(dict(x=float(root), stable=bool(slope<0), slope=float(slope)))
    return roots


def drift_statistics(records, lag_ms=20., bin_width=.1, bounds=(-40.,40.),
                     window_ms=None, alignment='stimulus', min_trials=10,
                     stop_at_decision=False, return_per_trial=False):
    if lag_ms <= 0 or bin_width <= 0 or bounds[1] <= bounds[0]:
        raise ValueError('Expected positive lag/bin width and ordered state bounds')
    if alignment not in ('stimulus', 'decision', 'absolute'):
        raise ValueError('Unknown alignment')
    n_bins = int(round((bounds[1]-bounds[0])/bin_width))
    if not np.isclose(n_bins*bin_width,bounds[1]-bounds[0]):
        raise ValueError('State range must be divisible by bin width')
    x = bounds[0]+(np.arange(n_bins)+.5)*bin_width
    sums=np.zeros(n_bins); counts=np.zeros(n_bins,dtype=np.int64)
    trial_counts=np.zeros(n_bins,dtype=np.int64)
    per_sums=[]; per_counts=[]; contributing=skipped=0
    for rec in records:
        ss=np.zeros(n_bins); cc=np.zeros(n_bins,dtype=np.int64)
        if rec.get('t_ms') is None or not rec.get('valid',True):
            if return_per_trial: per_sums.append(ss); per_counts.append(cc)
            continue
        t=np.asarray(rec['t_ms'],float); a=np.asarray(rec['delta'],float)
        if t.size != a.size or t.size < 2 or not np.isfinite(t).all():
            raise ValueError('Unaligned or invalid trajectory time grid')
        dt=float(np.median(np.diff(t)))
        if dt<=0 or not np.allclose(np.diff(t),dt,rtol=1e-5,atol=1e-7):
            raise ValueError('Drift requires a uniform time grid')
        step=int(round(lag_ms/dt))
        if step < 1 or not np.isclose(step*dt,lag_ms,atol=1e-6):
            raise ValueError('Lag must be an integer multiple of sample interval')
        origin = float(rec.get('bg_ms',0.))
        if alignment == 'absolute': origin=0.
        elif alignment == 'decision':
            if rec.get('rt_ms') is None:
                skipped+=1
                if return_per_trial: per_sums.append(ss); per_counts.append(cc)
                continue
            origin += float(rec['rt_ms'])
        start=origin+(window_ms[0] if window_ms else 0.)
        end=origin+window_ms[1] if window_ms else t[-1]+dt
        if stop_at_decision and rec.get('rt_ms') is not None:
            end=min(end,float(rec.get('bg_ms',0))+float(rec['rt_ms']))
        if t.size > step:
            now=a[:-step]; future=a[step:]
            mask=(t[:-step]>=start-1e-7)&(t[step:]<end-1e-7)
            mask &= np.isfinite(now)&np.isfinite(future)&(now>=bounds[0])&(now<bounds[1])
            if mask.any():
                idx=np.floor((now[mask]-bounds[0])/bin_width+1e-9).astype(int)
                cc=np.bincount(idx,minlength=n_bins)[:n_bins]
                ss=np.bincount(idx,weights=(future[mask]-now[mask])/lag_ms,minlength=n_bins)[:n_bins]
                contributing+=1
            elif window_ms is not None:
                skipped+=1
        else:
            skipped+=1
        sums+=ss; counts+=cc; trial_counts+=(cc>0)
        if return_per_trial: per_sums.append(ss); per_counts.append(cc)
    v=np.divide(sums,counts,out=np.full(n_bins,np.nan),where=(counts>0)&(trial_counts>=min_trials))
    result=dict(x=x, drift=v, potential=integrate_potential(x,v), sums=sums,
                counts=counts, trial_counts=trial_counts, roots=drift_roots(x,v),
                n_contributing_trials=contributing,n_skipped_windows=skipped,
                lag_ms=lag_ms,bin_width=bin_width,alignment=alignment)
    if return_per_trial:
        result.update(per_trial_sums=np.asarray(per_sums).reshape(-1,n_bins),
                      per_trial_counts=np.asarray(per_counts).reshape(-1,n_bins))
    return result


def fit_psychometric(strengths, successes, totals):
    c,k,n=[np.asarray(a,float) for a in (strengths,successes,totals)]
    mask=(c>0)&(n>0); c,k,n=c[mask],k[mask],n[mask]
    failure=dict(alpha_p=None,beta=None,status='insufficient_or_unbracketed')
    if c.size < 3 or np.any(k<0) or np.any(k>n): return failure
    observed=k/n
    if not (observed.min()<1-.5/np.e<observed.max()): return failure
    def loss(log_par):
        alpha,beta=np.exp(log_par)
        p=np.clip(1-.5*np.exp(-np.minimum((c/alpha)**beta,700)),1e-12,1-1e-12)
        return -float(np.sum(k*np.log(p)+(n-k)*np.log1p(-p)))
    fits=[minimize(loss,np.log([np.median(c),b]),method='L-BFGS-B',
                   bounds=[(np.log(.01),np.log(1000)),(np.log(.1),np.log(10))]) for b in [.5,1.,2.]]
    fit=min(fits,key=lambda f:f.fun); alpha,beta=np.exp(fit.x)
    if not fit.success or not c.min()<=alpha<=c.max(): return failure
    return dict(alpha_p=float(alpha),beta=float(beta),status='identified_in_tested_range')


def metadata_signature(metadata, include_strength=True):
    keys=['gamma_ee','gamma_ei','gamma_ie','gamma_ii','threshold','trial_len','BG_len',
          'input_amp','n_E','n_I','n_NSE','dt_ms','schema_version','protocol','source_sha256',
          'generator','decision_classifier','smoothing_exc_sigma_ms','smoothing_inh_sigma_ms',
          'analysis_source_sha256','generator_source_sha256','software_version']
    if include_strength: keys.append('evidence_strength')
    data={k:metadata.get(k,'UNKNOWN') for k in keys}
    data['top_down']=bool(metadata.get('top_down',False))
    if data['top_down']:
        data.update({k:metadata.get(k,'UNKNOWN') for k in ['S','R','n_Ctr']})
    data={k:float(v) if isinstance(v,(int,float,np.number)) and not isinstance(v,(bool,np.bool_)) else v
          for k,v in data.items()}
    return json.dumps(data,sort_keys=True,separators=(',',':'))
