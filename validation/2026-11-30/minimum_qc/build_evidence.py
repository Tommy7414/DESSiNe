"""Read-only summaries of existing validation; no resampling or model changes."""
from pathlib import Path
import hashlib
import json
import math
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OLD=ROOT/'validation/2026-11-29'


def write(name,value):
    (HERE/name).write_text(json.dumps(value,indent=2,ensure_ascii=False))


def number(v):return 'NA' if v is None else f'{v:.4f}'


def summarize():
    analysis=json.loads((OLD/'derived/analysis.json').read_text())
    sampling=[];sensitivity=[]
    for group in analysis['legacy_stability']:
        m=group['metadata'];label=f"EI={m['gamma_ei']}, IE={m['gamma_ie']}, BG={m['BG_len']}"
        for row in group['sampling']:
            sampling.append(dict(cohort=label,cohort_requested=group['n_requested'],**row))
        settings=group['settings'];arrays=[]
        for s in settings:
            factor=int(round(s['bin_width']/.1))
            with np.load(OLD/'derived'/f"legacy_{group['id']}_lag{s['lag_ms']}_bin{factor}.npz") as z:
                arrays.append({k:z[k].copy() for k in ['x','drift','potential']})
        ref=arrays[3];valid=np.isfinite(ref['potential']);x=ref['x'][valid]
        if not len(x):continue
        # Only contiguous potential support is interpolated; no unsupported gaps.
        common=np.ones(len(x),bool)
        for z in arrays:
            ok=np.isfinite(z['potential']);xx=z['x'][ok]
            common &= (x>=xx.min())&(x<=xx.max()) if len(xx) else False
        x=x[common]
        if len(x)<10:continue
        values=[]
        for z in arrays:
            ok=np.isfinite(z['potential'])
            values.append((np.interp(x,z['x'][ok],z['potential'][ok]),
                           np.interp(x,z['x'][ok],z['drift'][ok])))
        ref_u,ref_v=values[3]
        for s,(u,v) in zip(settings,values):
            scale=float(np.dot(ref_u,u)/np.dot(ref_u,ref_u)) if np.dot(ref_u,ref_u)>0 else None
            shape_error=float(np.sqrt(np.mean((u-scale*ref_u)**2))/np.ptp(u)) if scale is not None and np.ptp(u)>0 else None
            slopes={}
            for radius in [2.,5.]:
                local=(x>=-radius)&(x<=radius)
                slopes[str(radius)]=float(np.polyfit(x[local],v[local],1)[0]) if local.sum()>=5 else None
            # This is a descriptive bin agreement, not a probability or a pass gate.
            agreement=float(np.mean(np.sign(v)==np.sign(ref_v)))
            sensitivity.append(dict(cohort=label,lag_ms=s['lag_ms'],bin_width=s['bin_width'],
                supported_domain_hz=s['supported_domain_hz'],comparison_domain_hz=[float(x.min()),float(x.max())],
                reference_domain_coverage=float(len(x)/valid.sum()),potential_scale_vs_reference=scale,
                shape_nrmse_after_unconstrained_scale_fit=shape_error,drift_sign_agreement=agreement,
                central_drift_slopes_per_ms=slopes,
                interpretation='Descriptive common-domain comparison. No new acceptance threshold. Positive slope locally repels; negative slope locally restores; projection is not proven autonomous.'))
    write('sampling_table.json',sampling);write('landscape_sensitivity.json',sensitivity)
    text=['# Existing-data sampling audit','',
        'No new bootstrap was run. Values below are extracted from the saved analysis.json. NA is not zero.',
        'The existing practical gate is >=160/200 valid replicates and q95 NRMSE <=0.20; a replicate needs >=80% finite-reference domain support.',
        'The full-cohort reference is finite and overlaps the subsets. This is not an independent convergence proof.','',
        '| Cohort | Requested subset | Valid/200 | Median NRMSE | q95 NRMSE | Existing gate |',
        '|---|---:|---:|---:|---:|---|']
    for r in sampling:text.append(f"| {r['cohort']} | {r['n_requested']} | {r['valid_replicates']} | {number(r['median_nrmse'])} | {number(r['q95_nrmse'])} | {'met' if r['precision_target_met'] else 'not met'} |")
    text += ['', 'The q95 of the 5 or 37 usable replicates is conditional on support; it cannot rescue a failed validity gate.',
        'N=200 for EI=IE=0.5 samples from a 200-trial finite reference; favorable errors do not establish population-level convergence.',
        '', '## Scale, geometry, drift and domain','',
        'Scale is the through-origin least-squares multiplier relative to lag=20 ms/bin=0.1 Hz on a shared contiguous state domain. Shape error removes that multiplier. Negative multipliers are reported, not accepted as shape preservation. Drift-sign agreement and local slopes are descriptive, not new tests.',
        '', '| Cohort | Lag ms | Bin Hz | Scale | Shape NRMSE | Drift sign agreement | Slope ±2 Hz | Slope ±5 Hz | Supported domain Hz |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---|']
    for r in sensitivity:text.append(f"| {r['cohort']} | {r['lag_ms']} | {r['bin_width']} | {number(r['potential_scale_vs_reference'])} | {number(r['shape_nrmse_after_unconstrained_scale_fit'])} | {number(r['drift_sign_agreement'])} | {number(r['central_drift_slopes_per_ms']['2.0'])} | {number(r['central_drift_slopes_per_ms']['5.0'])} | {r['supported_domain_hz']} |")
    (HERE/'SAMPLING.md').write_text('\n'.join(text)+'\n')
    rows=[]
    for v in [-.07,-.055,-.05]:
        current=1/(1+.001*math.exp(-.062*v)/3.57)
        # Explicitly separate unit conversion from the different printed brackets.
        same_algebra_mV_mM=1/(1+math.exp(-.062*(1000*v))/3.57)
        printed_wang_lo=1/(1+math.exp(-.062*(1000*v)/3.57))
        rows.append(dict(raw_v=v,assumed_physical_mV=1000*v,current_factor=current,
            same_code_algebra_with_mV_and_1mM=same_algebra_mV_mM,
            printed_Wang2013_Lo2015_equation_factor=printed_wang_lo))
    write('nmda_units.json',dict(model_voltage_declaration='v : 1; numeric rest/reset/threshold -0.07/-0.055/-0.05',
        current_formula='1/(1+0.001*exp(-0.062*v)/3.57)',
        printed_reference_formula='1/(1+Mg_mM*exp(-0.062*V_mV/3.57))',
        voltage_physical_calibration_is_assumed_for_comparison_not_author_confirmed=True,
        references=['https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0062379',
                    'https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0062379.e008&type=thumbnail',
                    'https://pmc.ncbi.nlm.nih.gov/articles/PMC4512247/'],rows=rows,
        conclusion='Current implementation is not algebraically identical to the displayed paper equation. Both the raw-value unit convention and the placement of 3.57 need explicit author confirmation; no formula is changed.'))
    audit=json.loads((OLD/'legacy_audit.json').read_text());extra=json.loads((HERE/'extra_pkl_audit.json').read_text())
    write('bsi_availability.json',dict(known_audit_files=len(audit['manifest']),known_top_down_files=sum(bool(r['metadata'].get('top_down')) for r in audit['manifest']),
        additional_files=len(extra),additional_with_metadata=sum(bool(r.get('has_metadata')) for r in extra),
        additional_top_down_files=sum(bool(r.get('metadata',{}).get('top_down')) for r in extra),
        additional_without_metadata=[r['path'] for r in extra if not r.get('has_metadata')],
        additional_originals_unchanged=all(r['unchanged'] for r in extra),
        scope='The workspace and supplied DESSiNe_main_source tree, excluding virtual-environment package test data. No claim about other disks or user-held datasets.',
        bsi_behavior_benchmark='not evaluated; no eligible identified historical BSI cohort found',
        implementation_note='Ctr1/3 AMPA and Ctr2/4 GABA project directly to E_L/E_R, a feedforward arrangement; not the Wang feedback pathway. Both on_pre state increment and current expression contain g, making per-event current proportional to g squared. Nominal S/R are not directly physiological input-current strength/ratio.'))
    from dessine.validation.report_documents import test_sources_match_current
    test=json.loads((OLD/'test_run.json').read_text())
    write('source_check.json',dict(previous_test_exit=test['exit_code'],previous_test_source_unchanged=test['source_unchanged_during_tests'],
        previous_tests_match_current_source=test_sources_match_current(test,ROOT),
        primary_source_hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'src/dessine/core/network_set.py',ROOT/'src/dessine/core/validation_analysis.py',ROOT/'src/dessine/validation/simulation.py']}))
    assert all(r['precision_target_met']==(r['valid_replicates']>=160 and r['q95_nrmse'] is not None and r['q95_nrmse']<=.2) for r in sampling)
    for r in sensitivity:
        if r['lag_ms']==20. and r['bin_width']==.1:
            assert abs(r['potential_scale_vs_reference']-1)<1e-10 and r['shape_nrmse_after_unconstrained_scale_fit']<1e-10
    print('Existing sampling extracted; scale/shape/domain separated; NMDA/BSI source diagnostics saved.')


if __name__=='__main__':summarize()
