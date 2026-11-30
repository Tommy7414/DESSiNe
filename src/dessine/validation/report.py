"""Quantitative evidence with explicit undefined/unsupported scientific outcomes."""
from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
import numpy as np
from dessine.core.validation_analysis import (fit_psychometric,summarize_records,
    metadata_signature,drift_statistics,integrate_potential,drift_roots)
from .data_io import write_json,load_trial,json_ready


def _binomial_interval(success,n,z=1.959963984540054):
    """Wilson bounds for a displayed binomial fraction, including 0/n and n/n."""
    if not n:return (None,None)
    p=success/n;den=1+z*z/n;mid=(p+z*z/(2*n))/den
    radius=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return (max(0.,float(mid-radius)),min(1.,float(mid+radius)))


def efficiency_from_cells(cells):
    strengths=sorted(c for c in cells if c>0)
    fit=fit_psychometric(strengths,[cells[c]['n_correct'] for c in strengths],
                         [cells[c]['n_decided'] for c in strengths])
    zero=cells.get(0.,{}); t0=zero.get('mean_decision_ms')
    eta=1/(fit['alpha_p']*t0/1000) if fit['alpha_p'] is not None and t0 and t0>0 else None
    expected=[3.2,6.4,12.8,25.6,51.2]
    utility=None
    if all(c in cells and cells[c]['n_requested']>0 for c in expected):
        pc=np.mean([cells[c]['n_correct']/cells[c]['n_requested'] for c in expected])
        cost=np.mean([cells[c]['mean_capped_ms']/1000 for c in expected])
        utility=float(pc/cost) if cost>0 else None
    return dict(**fit,alpha_rt_seconds=t0/1000 if t0 is not None else None,
                alpha_rt_capped_seconds=zero.get('mean_capped_ms')/1000 if zero.get('mean_capped_ms') is not None else None,
                eta=eta,eta_units='(percent evidence * second)^-1',deadline_correct_per_second=utility)


def _potential_from_counts(sums,counts,min_trials=10,source_ids=None):
    ss=sums.sum(axis=0); cc=counts.sum(axis=0)
    unique_counts=counts if source_ids is None else counts[np.unique(source_ids,return_index=True)[1]]
    contributing=(unique_counts>0).sum(axis=0)
    v=np.divide(ss,cc,out=np.full(cc.shape,np.nan),where=(cc>0)&(contributing>=min_trials))
    return v,contributing


def _nrmse(x,u,ref_x,ref_u):
    good=np.isfinite(u); rg=np.isfinite(ref_u)
    if good.sum()<10 or rg.sum()<10:return None
    coverage=np.count_nonzero(rg&(ref_x>=x[good].min())&(ref_x<=x[good].max()))/rg.sum()
    if coverage<.8:return None
    eligible=good&(x>=ref_x[rg].min())&(x<=ref_x[rg].max())
    if eligible.sum()<10:return None
    reference=np.interp(x[eligible],ref_x[rg],ref_u[rg])
    scale=float(np.ptp(reference))
    if scale<=1e-12:return None
    return float(np.sqrt(np.mean((u[eligible]-reference)**2))/scale)


def _coalesce_groups(groups):
    merged={}
    for group in groups:
        signature=metadata_signature(group['metadata']); ident=hashlib.sha256(signature.encode()).hexdigest()[:12]
        if ident not in merged:
            merged[ident]=dict(group,id=ident,signature=signature,records=[],files=[],cache_files=[])
        dest=merged[ident]
        for k in ['records','files','cache_files']:dest[k].extend(group[k])
    for group in merged.values():
        m=group['metadata'];group['summary']=summarize_records(group['records'],m['evidence_strength'],m['trial_len'])
    return list(merged.values())


def legacy_stability(groups,output,bootstrap=200):
    output=Path(output); output.mkdir(exist_ok=True); rng=np.random.default_rng(813)
    summaries=[]
    for group in groups:
        if not group['cache_files']:continue
        ss=[];cc=[];blocks=[];offset=0
        for file in group['cache_files']:
            with np.load(file) as z:
                ss.append(z['sums']);cc.append(z['counts']);blocks.append(np.arange(offset,offset+len(z['sums'])))
                offset+=len(z['sums'])
        sums=np.concatenate(ss);counts=np.concatenate(cc);n=len(sums)
        x=-40+(np.arange(800)+.5)*.1
        v,tc=_potential_from_counts(sums[:,1],counts[:,1]);reference=integrate_potential(x,v)
        np.savez_compressed(output/f"legacy_landscape_{group['id']}.npz",x=x,drift=v,potential=reference,trial_counts=tc)
        settings=[]
        for lag_index,lag in enumerate([10.,20.,40.]):
            for factor in [1,2,4]:
                s=sums[:,lag_index].reshape(n,-1,factor).sum(axis=2)
                c=counts[:,lag_index].reshape(n,-1,factor).sum(axis=2)
                xx=-40+(np.arange(800//factor)+.5)*.1*factor
                vv,nt=_potential_from_counts(s,c);u=integrate_potential(xx,vv)
                valid=np.isfinite(u)
                domain=[float(xx[valid].min()),float(xx[valid].max())] if valid.any() else None
                settings.append(dict(lag_ms=lag,bin_width=.1*factor,n_supported_bins=int(valid.sum()),supported_domain_hz=domain,
                    nrmse_against_20ms_0p1Hz=_nrmse(xx,u,x,reference),roots=drift_roots(xx,vv)))
                np.savez_compressed(output/f"legacy_{group['id']}_lag{lag}_bin{factor}.npz",x=xx,drift=vv,potential=u,trial_counts=nt)
        sampling=[]
        for size in [50,100,200]:
            if n<size:continue
            errors=[];decided=[]
            for _ in range(bootstrap):
                # Resample whole historical files, then trials within selected files.
                indices=[]
                while len(indices)<size:
                    block=blocks[int(rng.integers(len(blocks)))]
                    indices.extend(rng.choice(block,size=len(block),replace=True).tolist())
                indices=np.asarray(indices[:size]);sv,nt=_potential_from_counts(sums[indices,1],counts[indices,1],source_ids=indices)
                error=_nrmse(x,integrate_potential(x,sv),x,reference)
                if error is not None:errors.append(error)
                decided.append(int(np.any(counts[indices,1]>0,axis=1).sum()))
            sampling.append(dict(n_requested=size,bootstrap_replicates=bootstrap,valid_replicates=len(errors),
                median_contributing_trials=float(np.median(decided)),
                median_nrmse=float(np.median(errors)) if errors else None,
                q95_nrmse=float(np.quantile(errors,.95)) if errors else None,
                precision_target_met=bool(len(errors)>=bootstrap*.8 and np.quantile(errors,.95)<=.2)))
        summaries.append(dict(id=group['id'],metadata=group['metadata'],n_requested=n,n_recorded_trajectories=int(np.any(counts[:,1]>0,axis=1).sum()),
            reference='All available trials from this historical cohort; finite reference, overlapping subsets, not ground truth; errors require >=80% reference-domain coverage',
            settings=settings,sampling=sampling))
    return summaries


def temporal_comparison(by_condition,bootstrap=200):
    conditions=['unselective','mapped_selective'];windows=[(0.,200.),(800.,1000.)]
    stats={}
    for condition in conditions:
        stats[condition]=[drift_statistics(by_condition.get(condition,[]),window_ms=w,bounds=(-15.,15.),
            min_trials=10,return_per_trial=True) for w in windows]
    mask=np.ones(300,dtype=bool)
    for sets in stats.values():
        for s in sets:mask &= np.isfinite(s['drift'])
    mask &= mask[::-1]
    result=dict(status='insufficient_common_state_support',mechanism_reproduced=False,
                common_symmetric_bins=int(mask.sum()),minimum_distinct_trials_per_bin=10,
                windows_ms=windows,stats=stats,contrast=None,contrast_ci95=None,
                interpretation='Projected drift proxy, not identification of the reduced-model attractor mechanism')
    if mask.sum()<20:return result
    def contrast(pooled):
        return float((pooled[1][1]-pooled[1][0])-(pooled[0][1]-pooled[0][0]))
    avg=[[s['drift'][mask].mean() for s in stats[c]] for c in conditions]
    result['contrast']=contrast(avg)
    rng=np.random.default_rng(612);values=[]
    for _ in range(bootstrap):
        indices=_paired_indices({c:by_condition[c] for c in conditions},rng)
        avg=[]
        for condition in conditions:
            idx=indices[condition]
            row=[]
            for s in stats[condition]:
                sums=s['per_trial_sums'][idx].sum(axis=0); counts=s['per_trial_counts'][idx].sum(axis=0)
                if np.any(counts[mask]==0):break
                row.append(np.mean(sums[mask]/counts[mask]))
            if len(row)!=2:break
            avg.append(row)
        if len(avg)==2:values.append(contrast(avg))
    if len(values)>=bootstrap*.8:
        interval=np.quantile(values,[.025,.975]);result['contrast_ci95']=interval
        result['status']='late_bias_proxy_supported' if interval[0]>0 else 'late_bias_proxy_not_supported'
    else:result['status']='bootstrap_support_insufficient'
    return result


def _paired_indices(by_condition,rng):
    maps={c:{(r.get('batch',0),r.get('seed',i)):i for i,r in enumerate(rows)} for c,rows in by_condition.items()}
    keys=list(next(iter(maps.values())))
    if any(set(m)!=set(keys) for m in maps.values()):raise ValueError('Matched conditions must have identical seed identities')
    strata=defaultdict(list)
    for key in keys:strata[key[0]].append(key)
    selected=[]
    for block in strata.values():selected.extend(block[i] for i in rng.integers(len(block),size=len(block)))
    return {c:np.array([m[key] for key in selected],dtype=int) for c,m in maps.items()}


def _bootstrap_efficiency(by_condition,repetitions=200):
    if any(not rec.get('valid',True) for cells in by_condition.values() for rows in cells.values() for rec in rows):
        return dict(status='invalid_simulation_state',eta_ratio_ci95=None,deadline_utility_ratio_ci95=None,
                    efficiency_improvement_supported=False)
    for cells in by_condition.values():
        for records in cells.values():
            strata=defaultdict(int)
            for rec in records:strata[rec.get('batch',0)]+=1
            if not strata or min(strata.values())<5:
                return dict(status='insufficient_replication',minimum_trials_per_batch=5,
                    eta_ratio_ci95=None,deadline_utility_ratio_ci95=None,efficiency_improvement_supported=False)
    points={c:efficiency_from_cells({s:summarize_records(rows,s) for s,rows in cells.items()})
            for c,cells in by_condition.items()}
    point_eta_identified=all(p['eta'] is not None for p in points.values())
    rng=np.random.default_rng(194);ratios=[];utilities=[]
    for _ in range(repetitions):
        sampled={c:{} for c in by_condition}
        strengths=set.intersection(*[set(cells) for cells in by_condition.values()])
        for strength in strengths:
            paired={c:cells[strength] for c,cells in by_condition.items()}
            indices=_paired_indices(paired,rng)
            for c,rows in paired.items():sampled[c][strength]=[rows[i] for i in indices[c]]
        estimates={}
        for condition,cells in sampled.items():
            summaries={}
            for strength,records in cells.items():
                # Preserve independent seed-batch strata in the held-out experiment.
                summaries[strength]=summarize_records(records,strength)
            estimates[condition]=efficiency_from_cells(summaries)
        u=estimates.get('unselective',{});s=estimates.get('mapped_selective',{})
        if u.get('eta') and s.get('eta'):ratios.append(s['eta']/u['eta'])
        if u.get('deadline_correct_per_second') and s.get('deadline_correct_per_second') is not None:
            utilities.append(s['deadline_correct_per_second']/u['deadline_correct_per_second'])
    # Dropping unidentifiable fits would give a conditional, truncated interval.
    # Retain the fixed draw count and withhold an unconditional eta claim instead.
    ci=np.quantile(ratios,[.025,.975]).tolist() if point_eta_identified and len(ratios)==repetitions else None
    uci=np.quantile(utilities,[.025,.975]).tolist() if len(utilities)==repetitions else None
    return dict(repetitions=repetitions,bootstrap_seed=194,identified_eta_replicates=len(ratios),eta_ratio_ci95=ci,
                eta_interval_status='identified_all_resamples' if ci is not None else 'unresolved_identification',
                deadline_utility_ratio_ci95=uci,efficiency_improvement_supported=bool(ci and uci and ci[0]>1 and uci[0]>1))


def timestep_equivalence(coarse_records,fine_records,strength,bootstrap=200):
    """Practical equivalence uses bounds, never a nonsignificant difference.

    Wilson component intervals prevent zero observed events from creating a
    spuriously zero-width bootstrap confidence interval on probabilities.
    """
    bounds=dict(accuracy_absolute=.10,timeout_absolute=.10,mean_rt_ratio=[.8,1.25])
    result=dict(status='insufficient_sample_size',behavior_equivalent=False,bounds=bounds,
                n_coarse=len(coarse_records),n_fine=len(fine_records))
    if min(len(coarse_records),len(fine_records))<20:return result
    a=summarize_records(coarse_records,strength);b=summarize_records(fine_records,strength)
    def wilson(success,n,z=1.6448536269514722):
        if not n:return (0.,1.)
        p=success/n;den=1+z*z/n;mid=(p+z*z/(2*n))/den
        radius=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
        return (mid-radius,mid+radius)
    def difference(k1,n1,k2,n2):
        lo1,hi1=wilson(k1,n1);lo2,hi2=wilson(k2,n2)
        return [lo2-hi1,hi2-lo1]
    key='n_correct' if strength else 'n_right'
    accuracy_ci=difference(a[key],a['n_decided'],b[key],b['n_decided'])
    timeout_ci=difference(a['n_no_decision'],a['n_requested'],b['n_no_decision'],b['n_requested'])
    rng=np.random.default_rng(91);ratios=[]
    for _ in range(bootstrap):
        aa=[coarse_records[i] for i in rng.integers(len(coarse_records),size=len(coarse_records))]
        bb=[fine_records[i] for i in rng.integers(len(fine_records),size=len(fine_records))]
        ma=summarize_records(aa,strength)['mean_decision_ms'];mb=summarize_records(bb,strength)['mean_decision_ms']
        if ma and mb is not None:ratios.append(mb/ma)
    rt_ci=np.quantile(ratios,[.05,.95]).tolist() if len(ratios)>=bootstrap*.8 else None
    equivalent=bool(accuracy_ci[0]>=-.1 and accuracy_ci[1]<=.1 and timeout_ci[0]>=-.1 and timeout_ci[1]<=.1
                    and rt_ci and rt_ci[0]>=.8 and rt_ci[1]<=1.25)
    result.update(status='practical_behavior_equivalence_supported' if equivalent else 'equivalence_not_established',
                  behavior_equivalent=equivalent,accuracy_difference_ci90=accuracy_ci,
                  timeout_difference_ci90=timeout_ci,mean_rt_ratio_ci90=rt_ci)
    return result


def _write_csv(path,rows):
    if not rows:return
    keys=list(dict.fromkeys(k for row in rows for k in row))
    with Path(path).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(json_ready(rows))


def analyze(output):
    output=Path(output); derived=output/'derived';derived.mkdir(exist_ok=True)
    audit=json.loads((output/'legacy_audit.json').read_text());groups=_coalesce_groups(audit['groups'])
    old_rows=[];old_models=defaultdict(dict)
    for group in groups:
        m=group['metadata'];row={k:m.get(k) for k in ['gamma_ee','gamma_ei','gamma_ie','gamma_ii','evidence_strength','BG_len','threshold']}
        row.update(group['summary']);row.update(cohort_id=group['id'],files=len(group['files']))
        old_rows.append(row);old_models[metadata_signature(m,False)][float(m['evidence_strength'])]=group['summary']
    _write_csv(derived/'legacy_behavior.csv',old_rows)
    old_eff=[dict(configuration=json.loads(key),**efficiency_from_cells(cells)) for key,cells in old_models.items()]
    stability=legacy_stability(groups,derived)
    new_rows=[];primary=defaultdict(lambda:defaultdict(list));sensitivity=defaultdict(lambda:defaultdict(list));all_new=[]
    experiment_path=output/'new_simulations'/'experiment.json'
    experiment=json.loads(experiment_path.read_text()) if experiment_path.exists() else {}
    for path in sorted((output/'new_simulations'/'trials').glob('*.npz')):
        record,meta=load_trial(path);record.update(batch=meta['batch'],repeat=meta['repeat'],seed=meta['seed'])
        if meta.get('runtime_identity')!=experiment.get('runtime_identity') or meta.get('protocol')!='fixed_stimulus_2000ms_plus_200ms_post':
            raise ValueError(f'Cannot pool checkpoint with a different runtime or protocol: {path}')
        if meta['phase'] in ('confirmation','dt_sensitivity'):
            from .experiment import parameters
            expected_dt=.1 if meta['phase']=='confirmation' else .05
            if meta['dt_ms']!=expected_dt or meta['params']!=parameters(experiment['selected_ee'],meta['condition']):
                raise ValueError(f'Cannot pool incompatible parameter/step configuration: {path}')
        all_new.append((record,meta))
        if meta['phase']=='confirmation':primary[meta['condition']][meta['strength']].append(record)
        elif meta['phase']=='dt_sensitivity':sensitivity[meta['condition']][meta['strength']].append(record)
    # Exclude a partially completed final round from the primary balanced comparison.
    expected=[(c,s,b) for c in ['unselective','mapped_selective'] for s in [0.,3.2,6.4,12.8,25.6,51.2] for b in range(3)]
    repeats=[]
    for c,s,b in expected:repeats.append({r['repeat'] for r in primary[c][s] if r['batch']==b})
    complete_rounds=set.intersection(*repeats) if repeats else set()
    for cells in primary.values():
        for strength in cells:cells[strength]=[r for r in cells[strength] if r['repeat'] in complete_rounds]
    new_eff={}
    for condition,cells in primary.items():
        summaries={}
        for strength,records in sorted(cells.items()):
            if not records:continue
            summaries[strength]=summarize_records(records,strength)
            new_rows.append(dict(condition=condition,evidence_strength=strength,dt_ms=.1,**summaries[strength]))
        new_eff[condition]=efficiency_from_cells(summaries)
    comparison=_bootstrap_efficiency(primary) if complete_rounds else dict(efficiency_improvement_supported=False,status='no_complete_confirmation_round')
    temporal=temporal_comparison({c:primary[c][3.2] for c in ['unselective','mapped_selective']})
    zero_landscapes={c:drift_statistics(cells[0.],window_ms=(0,2000),bounds=(-40.,40.),min_trials=10)
                     for c,cells in primary.items()} if complete_rounds else {}
    step_comparisons=[]
    for condition,cells in sensitivity.items():
        for strength,records in cells.items():
            base=primary[condition][strength]
            fine=summarize_records(records,strength);coarse=summarize_records(base,strength)
            new_rows.append(dict(condition=condition,evidence_strength=strength,dt_ms=.05,**fine))
            entry=dict(condition=condition,strength=strength,coarse=coarse,fine=fine,
                       **timestep_equivalence(base,records,strength))
            entry['design_note']='Budget-limited descriptive sensitivity. The scheduled probability-interval precision is insufficient for the prespecified equivalence bounds; no whole-network equivalence claim is expected.'
            if base and records:
                entry['timeout_difference']=fine['no_decision_fraction']-coarse['no_decision_fraction']
                if fine['mean_decision_ms'] and coarse['mean_decision_ms']:entry['mean_rt_ratio']=fine['mean_decision_ms']/coarse['mean_decision_ms']
            step_comparisons.append(entry)
    _write_csv(derived/'new_behavior.csv',new_rows)
    result=dict(legacy_behavior=old_rows,legacy_efficiency=old_eff,legacy_stability=stability,
        new_behavior=new_rows,new_efficiency=new_eff,confirmation_complete_rounds=sorted(complete_rounds),
        efficiency_comparison=comparison,temporal=temporal,new_zero_landscapes=zero_landscapes,timestep_comparisons=step_comparisons,
        total_new_trials=len(all_new),finite_state_trials=sum(r['finite_state'] for r,_ in all_new),
        historical_limitations=audit['limitations'])
    # Keep only summary temporal statistics in JSON; per-trial arrays stay in raw checkpoints.
    serial=dict(result);serial['temporal']=dict(temporal)
    serial['temporal']['stats']={c:[{k:v for k,v in s.items() if not k.startswith('per_trial')} for s in sets] for c,sets in temporal['stats'].items()}
    write_json(derived/'analysis.json',serial)
    _plot_results(result,primary,derived)
    return serial


def _plot_results(result,primary,output):
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size':10,'svg.fonttype':'none'})
    def save(fig,name):
        fig.savefig(output/f'{name}.png',dpi=180,bbox_inches='tight')
        fig.savefig(output/f'{name}.svg',bbox_inches='tight');plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(12,3.5))
    for ei,ie in [(0,0),(1.25,1.25),(1.25,0)]:
        rows=[r for r in result['legacy_behavior'] if r['gamma_ei']==ei and r['gamma_ie']==ie and r['BG_len']==300]
        rows.sort(key=lambda r:r['evidence_strength'])
        xx=[r['evidence_strength'] for r in rows];label=f'gamma EI={ei}, IE={ie}'
        axes[0].plot(xx,[r['accuracy_given_decision'] if r['evidence_strength'] else np.nan for r in rows],'o-',label=label)
        axes[1].plot(xx,[r['mean_decision_ms'] for r in rows],'o-')
        axes[2].plot(xx,[r['no_decision_fraction'] for r in rows],'o-')
    for ax,y in zip(axes,['Accuracy | decided (nonzero evidence)','Decision time | decided (ms)','No-decision fraction']):
        ax.set(xlabel='Evidence (%)',ylabel=y);ax.grid(alpha=.25)
    axes[0].legend(fontsize=8);fig.suptitle('Archived data reanalysis — both choices; stimulus-relative time; unknown historical seeds')
    fig.tight_layout();save(fig,'legacy_behavior')
    fig,axes=plt.subplots(1,2,figsize=(10,3.7))
    for entry in result['legacy_stability']:
        m=entry['metadata']
        if m['BG_len']!=300:continue
        with np.load(output/f"legacy_landscape_{entry['id']}.npz") as z:
            axes[0].plot(z['x'],z['potential'],label=f"EI={m['gamma_ei']}, IE={m['gamma_ie']}; {entry['n_recorded_trajectories']}/{entry['n_requested']} contributing/requested")
        rows=entry['sampling']
        axes[1].plot([r['n_requested'] for r in rows],
                     [r['q95_nrmse'] if r['valid_replicates']>=.8*r['bootstrap_replicates'] else np.nan for r in rows],'o-')
    axes[0].set(xlabel='E_R - E_L (Hz)',ylabel='Effective U (Hz²/ms); U(0)=0');axes[0].legend(fontsize=7)
    axes[1].set(xlabel='Requested trials per bootstrap subset',ylabel='95th percentile NRMSE\nvs finite full reference')
    axes[1].axhline(.2,color='gray',linestyle='--',label='Practical precision target');axes[1].legend(fontsize=7)
    for ax in axes:ax.grid(alpha=.25)
    fig.suptitle('Pre-decision archived trajectories; unsupported bins remain gaps')
    fig.text(.55,.005,'Sampling points omitted when <80% of bootstrap replicates have sufficient state support.',fontsize=7)
    fig.tight_layout(rect=(0,.04,1,1));save(fig,'legacy_stability')
    if not result['confirmation_complete_rounds']:return
    fig,axes=plt.subplots(1,3,figsize=(12,3.5))
    for condition,cells in primary.items():
        sums=[(c,summarize_records(rs,c)) for c,rs in sorted(cells.items()) if rs]
        xx=[c for c,s in sums]
        positive=[(c,s) for c,s in sums if c and s['n_decided']]
        for ax,rows,numerator,denominator,key in [
                (axes[0],positive,'n_correct','n_decided','accuracy_given_decision'),
                (axes[2],sums,'n_no_decision','n_requested','no_decision_fraction')]:
            fractions=np.array([s[key] for c,s in rows],float)
            intervals=np.array([_binomial_interval(s[numerator],s[denominator]) for c,s in rows],float).T
            if rows:
                ax.errorbar([c for c,s in rows],fractions,
                    yerr=np.maximum(0,np.vstack((fractions-intervals[0],intervals[1]-fractions))),
                    fmt='o-',capsize=3,label=condition)
        decided=[(c,s) for c,s in sums if s['n_decided']]
        axes[1].errorbar([c for c,s in decided],[s['mean_decision_ms'] for c,s in decided],
            yerr=[s['std_decision_ms'] for c,s in decided],fmt='o-',capsize=3)
    for ax,y in zip(axes,['Accuracy | decided','Decision time | decided (ms)','No-decision fraction']):ax.set(xlabel='Evidence (%)',ylabel=y);ax.grid(alpha=.25)
    axes[0].set_ylim(-.03,1.03);axes[2].set_ylim(-.03,1.03)
    axes[0].legend(fontsize=8);fig.suptitle('Held-out fixed-stimulus confirmation; complete balanced rounds only')
    fig.text(.5,.005,'Fractions: Wilson 95% intervals. Decision time: mean ± SD (descriptive).',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.04,1,1));save(fig,'new_behavior')
    fig,axes=plt.subplots(1,2,figsize=(10,3.7))
    for condition,stats in result['new_zero_landscapes'].items():
        axes[0].plot(stats['x'],stats['drift'],label=condition)
        axes[1].plot(stats['x'],stats['potential'],label=condition)
        np.savez_compressed(output/f'zero_landscape_{condition}.npz',**{k:stats[k] for k in ['x','drift','potential','counts','trial_counts']})
    axes[0].set(xlabel='E_R - E_L (Hz)',ylabel='Finite-lag drift (Hz/ms)')
    axes[1].set(xlabel='E_R - E_L (Hz)',ylabel='Effective U (Hz²/ms); U(0)=0')
    for index,ax in enumerate(axes):
        ax.set_xlim(-40,40);ax.grid(alpha=.25);ax.legend(fontsize=8)
        key='drift' if index==0 else 'potential'
        if not any(np.isfinite(stats[key]).any() for stats in result['new_zero_landscapes'].values()):
            ax.text(.5,.5,'Insufficient supported state bins',transform=ax.transAxes,ha='center')
    fig.suptitle('Zero evidence — full stimulus trajectories including timeouts; supported bins only')
    fig.tight_layout();save(fig,'new_zero_landscapes')
    fig,axes=plt.subplots(1,2,figsize=(11,3.7))
    for condition_index,(condition,cells) in enumerate(primary.items()):
        rows=cells[3.2]
        if not rows:continue
        color=['tab:blue','tab:orange'][condition_index]
        time=rows[0]['t_ms']-300
        # Brian2's zero-padded Gaussian smoother has 2-sigma support (I:60 ms).
        # Omit those recording edges so padding cannot look like neural relaxation.
        interior=(time>=time[0]+60)&(time<=time[-1]-60)
        for side,style in [('right','-'),('left','--')]:
            axes[0].plot(time[interior],np.mean([r['rate_'+side] for r in rows],axis=0)[interior],color=color,linestyle=style,label=condition+' E_'+side)
        for side,style in [('ir','-'),('il','--')]:
            axes[1].plot(time[interior],np.mean([r['rate_'+side] for r in rows],axis=0)[interior],color=color,linestyle=style,label=condition+' '+side.upper())
    for ax in axes:
        ax.axvline(0,color='gray',linestyle=':');ax.axvline(2000,color='gray',linestyle=':')
        ax.set(xlabel='Time from stimulus onset (ms)',ylabel='Population mean rate (Hz)');ax.grid(alpha=.25);ax.legend(fontsize=7)
    fig.suptitle('Population dynamics at 3.2% evidence — all balanced held-out trials, including timeouts')
    fig.text(.5,.005,'The first/last 60 ms of the recording are omitted to remove Gaussian-padding edge effects.',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.04,1,1));save(fig,'population_dynamics')
    fig,axes=plt.subplots(1,2,figsize=(9,3.5))
    for condition,cells in primary.items():
        for ax,strength in zip(axes,[0.,3.2]):
            rs=cells[strength];values=np.sort([r['rt_ms'] if r['choice'] else 2000. for r in rs])
            ax.step(values,np.arange(1,len(values)+1)/len(values),where='post',label=condition)
            ax.set(xlabel='Capped decision time (ms)',ylabel='Cumulative fraction',title=f'{strength}% evidence');ax.grid(alpha=.25)
    axes[0].legend(fontsize=8);fig.suptitle('Timeouts remain at the 2000-ms deadline');fig.tight_layout();save(fig,'rt_distributions')
    fig,axes=plt.subplots(1,2,figsize=(9,3.5))
    for ax,condition in zip(axes,['unselective','mapped_selective']):
        for window,stat in zip(['0–200 ms','800–1000 ms'],result['temporal']['stats'][condition]):
            ax.plot(stat['x'],stat['drift'],label=window)
        ax.set(title=condition,xlabel='E_R - E_L (Hz)',ylabel='Finite-lag drift (Hz/ms)',xlim=(-15,15));ax.legend(fontsize=8);ax.grid(alpha=.25)
        if not any(np.isfinite(stat['drift']).any() for stat in result['temporal']['stats'][condition]):
            ax.text(.5,.5,'Insufficient supported state bins',transform=ax.transAxes,ha='center')
    fig.suptitle('Stimulus-locked drift; each bin requires >=10 distinct trials')
    fig.text(.5,.005,f"Contrast: {result['temporal']['status']}; common symmetric bins={result['temporal']['common_symmetric_bins']} (minimum 20)",ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.06,1,1));save(fig,'temporal_drift')


def create_report(output):
    from .report_documents import create_documents
    return create_documents(Path(output))
