import importlib
import numpy as np
import pytest


def report(): return importlib.import_module('dessine.validation.report')


def test_efficiency_uses_seconds_and_equal_coherence_weights():
    cells={0.:dict(mean_decision_ms=200,mean_capped_ms=800,n_requested=100,n_decided=100,n_correct=None)}
    for c,k in zip([3.2,6.4,12.8,25.6,51.2],[6369,7364,8610,9613,9970]):
        cells[c]=dict(n_correct=k,n_decided=10000,n_requested=10000,mean_capped_ms=800)
    result=report().efficiency_from_cells(cells)
    assert result['eta'] == pytest.approx(.5,rel=.02)
    assert result['deadline_correct_per_second'] == pytest.approx(1.04815)


def test_undefined_efficiency_is_explicit():
    assert report().efficiency_from_cells({})['eta'] is None


def test_unsupported_time_dynamics_never_count_as_reproduction():
    records=[dict(t_ms=np.arange(10.),delta=np.zeros(10),bg_ms=0,rt_ms=None,choice=0)]
    result=report().temporal_comparison({'unselective':records,'mapped_selective':records},bootstrap=5)
    assert result['status']=='insufficient_common_state_support'
    assert result['mechanism_reproduced'] is False


def test_time_step_equivalence_requires_bounds_not_nonsignificance():
    a=[dict(choice=1,rt_ms=100.) for _ in range(30)]
    same=report().timestep_equivalence(a,a,3.2,bootstrap=30)
    assert same['behavior_equivalent'] is True
    slow=[dict(choice=1,rt_ms=150.) for _ in range(30)]
    different=report().timestep_equivalence(a,slow,3.2,bootstrap=30)
    assert different['behavior_equivalent'] is False


def test_small_time_step_comparison_cannot_claim_equivalence():
    a=[dict(choice=1,rt_ms=100.) for _ in range(2)]
    assert report().timestep_equivalence(a,a,3.2,bootstrap=10)['status']=='insufficient_sample_size'


def test_binomial_interval_retains_uncertainty_at_zero_and_all_events():
    assert report()._binomial_interval(0,10)==pytest.approx([0.,.2775328],abs=1e-6)
    assert report()._binomial_interval(10,10)==pytest.approx([.7224672,1.],abs=1e-6)
    assert report()._binomial_interval(0,0)==(None,None)


def test_report_rejects_test_results_for_changed_sources(tmp_path):
    from dessine.validation.data_io import sha256_file
    from dessine.validation.report_documents import test_sources_match_current
    source=tmp_path/'src'/'model.py';source.parent.mkdir();source.write_text('version=1\n')
    run=dict(source_sha256={'src/model.py':sha256_file(source)})
    assert test_sources_match_current(run,tmp_path) is True
    example=tmp_path/'examples'/'batch.py';example.parent.mkdir();example.write_text('version=1\n')
    assert test_sources_match_current(run,tmp_path) is False
    run['source_sha256']['examples/batch.py']=sha256_file(example)
    assert test_sources_match_current(run,tmp_path) is True
    source.write_text('version=2\n')
    assert test_sources_match_current(run,tmp_path) is False
    assert test_sources_match_current({},tmp_path) is None


@pytest.mark.simulation
def test_actual_synaptic_weights_match_declared_ratio():
    import brian2 as b
    from dessine.core.network_set import build_network
    from dessine.validation.experiment import parameters
    p=parameters(1.25,'mapped_selective'); p.update(n_E=2,n_I=2,n_NSE=3)
    b.defaultclock.dt=.1*b.ms
    net,_,groups,syn,monitors=build_network(p,record_state=False,record_spikes=False)
    assert float(syn['S_iler_GABA'].g_GABA[0]/syn['S_ilel_GABA'].g_GABA[0])==pytest.approx(.7)
    assert float(syn['S_irel_GABA'].g_GABA[0]/syn['S_irer_GABA'].g_GABA[0])==pytest.approx(.7)
    for receptor in ['AMPA','NMDA']:
        attr='g_'+receptor
        left_same=float(getattr(syn['S_elil_'+receptor],attr)[0])
        right_same=float(getattr(syn['S_erir_'+receptor],attr)[0])
        left_cross=float(getattr(syn['S_elir_'+receptor],attr)[0])
        right_cross=float(getattr(syn['S_eril_'+receptor],attr)[0])
        assert left_cross/left_same==pytest.approx(.6)
        assert right_same==pytest.approx(left_same)
        assert right_cross==pytest.approx(left_cross)
    assert monitors['rate_IL'].source is groups['Inh_L']
    assert monitors['rate_IR'].source is groups['Inh_R']
    net.run(.1*b.ms)


def test_bootstrap_duplicates_do_not_create_distinct_trial_support():
    v,count=report()._potential_from_counts(np.ones((10,2)),np.ones((10,2)),source_ids=np.zeros(10))
    assert np.all(count==1) and np.all(np.isnan(v))


def test_shrunken_state_domain_cannot_pass_precision_target():
    x=np.linspace(-10,10,201)
    assert report()._nrmse(x[90:111],x[90:111]**2,x,x*x) is None


def test_matched_seed_bootstrap_preserves_identical_paired_effect():
    cells={}
    for c,k in zip([0.,3.2,6.4,12.8,25.6,51.2],[25,30,35,40,47,50]):
        cells[c]=[dict(choice=1 if i<k else -1,rt_ms=100.+i*5,batch=i%3,seed=100+i) for i in range(50)]
    other={c:[dict(r) for r in rows] for c,rows in cells.items()}
    result=report()._bootstrap_efficiency({'unselective':cells,'mapped_selective':other},repetitions=20)
    assert result['eta_ratio_ci95']==pytest.approx([1.,1.])
    assert result['deadline_utility_ratio_ci95']==pytest.approx([1.,1.])


def test_single_completed_round_cannot_claim_efficiency_improvement():
    cells={c:[dict(choice=1,rt_ms=100.,batch=i,seed=100+i) for i in range(3)]
           for c in [0.,3.2,6.4,12.8,25.6,51.2]}
    result=report()._bootstrap_efficiency({'unselective':cells,'mapped_selective':cells},repetitions=5)
    assert result['status']=='insufficient_replication'
    assert result['efficiency_improvement_supported'] is False


def test_failed_numerical_state_check_blocks_scientific_success():
    cells={c:[dict(choice=1,rt_ms=100.,batch=0,seed=i,valid=(i!=0)) for i in range(5)]
           for c in [0.,3.2,6.4,12.8,25.6,51.2]}
    result=report()._bootstrap_efficiency({'unselective':cells,'mapped_selective':cells},repetitions=5)
    assert result['status']=='invalid_simulation_state'
    assert result['efficiency_improvement_supported'] is False


def test_unidentified_resamples_are_not_discarded_from_eta_interval():
    cells={}
    for c,k in zip([0.,3.2,6.4,12.8,25.6,51.2],[15,21,28,30,30,30]):
        cells[c]=[dict(choice=1 if i<k else -1,rt_ms=100.+i*5,batch=i%3,seed=100+i) for i in range(30)]
    result=report()._bootstrap_efficiency({'unselective':cells,'mapped_selective':cells},repetitions=60)
    assert 0<result['identified_eta_replicates']<60
    assert result['eta_ratio_ci95'] is None


@pytest.mark.simulation
def test_real_synapse_decay_euler_error_halves():
    import brian2 as b
    from dessine.core.network_set import build_network,init_parameters
    errors=[]
    for dt in [.1,.05]:
        b.defaultclock.dt=dt*b.ms
        net,_,_,syn,_=build_network(init_parameters(n_E=2,n_I=1,n_NSE=1),record_state=False,record_spikes=False)
        for obj in net.objects:
            if isinstance(obj,b.PoissonInput):obj.active=False
        target=syn['S_elel_AMPA'];target.s_AMPA=.001
        net.run(2*b.ms)
        errors.append(abs(float(target.s_AMPA[0])-.001*np.exp(-1)))
    b.defaultclock.dt=.1*b.ms
    assert errors[0]<1e-5 and .45<errors[1]/errors[0]<.55
