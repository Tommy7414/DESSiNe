import importlib
import numpy as np
import pytest


def sim(): return importlib.import_module('dessine.validation.simulation')


def test_prefix_smoothing_does_not_use_future_data():
    r=np.zeros(1000); l=np.zeros(1000)
    r[500:]=100
    d=sim().online_decision_from_raw(r,l,dt_ms=.1,bg_ms=0,threshold=60)
    assert d['choice']==1 and 49<=d['decision_time_ms']<=60
    r[700:]=0
    assert sim().online_decision_from_raw(r,l,.1,0,60)['decision_time_ms']==d['decision_time_ms']


@pytest.mark.simulation
def test_actual_model_repeatable_and_no_decision_trace_retained():
    params=dict(n_E=2,n_I=2,n_NSE=4,gamma_ee=1.25,gamma_ei=0,gamma_ie=0,
                gamma_ii=0,top_down=False,S=0,R=0,n_Ctr=2)
    a=sim().simulate_trial(params,seed=11,dt_ms=.1,bg_ms=10,stimulus_ms=20,
                           post_ms=5,strength=3.2,threshold=499)
    b=sim().simulate_trial(params,seed=11,dt_ms=.1,bg_ms=10,stimulus_ms=20,
                           post_ms=5,strength=3.2,threshold=499)
    np.testing.assert_array_equal(a['rate_right'],b['rate_right'])
    assert a['choice']==0 and len(a['t_ms'])==350
    assert a['finite_state'] and a['dt_ms']==.1


@pytest.mark.simulation
def test_seed_reproduction_is_independent_of_previous_configuration():
    params=dict(n_E=2,n_I=2,n_NSE=4,gamma_ee=1.25,gamma_ei=0,gamma_ie=0,
                gamma_ii=0,top_down=False,S=0,R=0,n_Ctr=2)
    args=dict(seed=19,dt_ms=.1,bg_ms=50,stimulus_ms=100,post_ms=5,strength=3.2,threshold=499)
    a=sim().simulate_trial(params,**args)
    sim().simulate_trial(dict(params,gamma_ei=.5),**args)
    b=sim().simulate_trial(params,**args)
    assert np.any(a['raw_rate_ir']>0)
    np.testing.assert_array_equal(a['raw_rate_ir'],b['raw_rate_ir'])
    np.testing.assert_array_equal(a['raw_rate_right'],b['raw_rate_right'])


@pytest.mark.simulation
def test_real_neuron_equation_euler_error_halves():
    from brian2 import Network, ms, start_scope, defaultclock
    from dessine.core.network_set import init_parameters,define_equations,create_neuron_groups
    errors=[]
    for dt in [.1,.05]:
        start_scope(); defaultclock.dt=dt*ms
        groups=create_neuron_groups(init_parameters(n_E=1,n_I=1,n_NSE=1),define_equations())
        g=groups['E_L']; g.v=-.06; g.I=0
        Network(g).run(10*ms)
        exact=-.07+.01*np.exp(-.5)
        errors.append(abs(float(g.v[0])-exact))
    defaultclock.dt=.1*ms
    assert errors[0]<1e-5 and .45<errors[1]/errors[0]<.55
