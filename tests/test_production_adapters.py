import numpy as np
import pytest


def test_production_performance_includes_left_choice_and_subtracts_background():
    from dessine.core.functions import calculate_performance
    trials={0:[1,0,400,None],1:[0,1,None,600],2:None}
    assert calculate_performance(trials,BG_len=300)==(.5,200.,100.)


def test_production_energy_plot_uses_physical_bin_width_and_no_rt_fallback():
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from dessine.core.functions import plot_energy_landscapes_on_figure
    # x(t) grows at 1 Hz/ms, so U(x)=-x (with U(0)=0).
    t=np.arange(0,50,.1); x=t-20
    rr=np.maximum(x,0)+100; rl=rr-x
    trial=[1,0,49.,None,t,x,rr,rl,rl,rl]
    fig,ax=plt.subplots()
    plot_energy_landscapes_on_figure({0:trial},fig,ax,[],True,lim=15)
    line=ax.lines[0]; xx,uu=line.get_xdata(),line.get_ydata()
    mask=np.isfinite(uu)
    np.testing.assert_allclose(uu[mask],-xx[mask],atol=.11)
    fig2,ax2=plt.subplots()
    with pytest.warns(RuntimeWarning, match='no fallback'):
        plot_energy_landscapes_on_figure({0:trial},fig2,ax2,[(100,200)],False,lim=15)
    assert len(ax2.lines)==0
    plt.close('all')


def test_rejected_bilateral_threshold_does_not_extend_stimulus(monkeypatch):
    from types import SimpleNamespace
    from brian2 import ms,Hz
    from dessine.core import functions
    class Network:
        elapsed=0.
        def store(self,*a):pass
        def restore(self,*a):self.elapsed=0.
        def run(self,duration):self.elapsed+=float(duration/ms)
    net=Network()
    class Rate:
        @property
        def t(self):return np.arange(int(round(net.elapsed*10)))*.1*ms
        def smooth_rate(self,**kwargs):return np.full(len(self.t),80.)*Hz
    groups={name:SimpleNamespace(I=0) for name in ['E_L','E_R','NSE','Inh_L','Inh_R']}
    monitors={'rate_EL':Rate(),'rate_ER':Rate()}
    monkeypatch.setattr(functions,'build_network',lambda p:(net,None,groups,None,monitors))
    result=functions.DataGeneration({},num_trial=1,BG_len=0,trial_len=20)
    assert result[0]=={0:None} and net.elapsed==20.


def test_batch_rt_uses_timestamp_at_nondefault_sample_interval(monkeypatch):
    from types import SimpleNamespace
    from brian2 import ms,Hz
    from dessine.core import functions
    class Network:
        elapsed=0.
        def store(self,*a):pass
        def restore(self,*a):self.elapsed=0.
        def run(self,duration):self.elapsed+=float(duration/ms)
    net=Network()
    class Rate:
        def __init__(self,right=False):self.right=right
        @property
        def t(self):return np.arange(int(round(net.elapsed*2)))*.5*ms
        def smooth_rate(self,**kwargs):return np.where((self.t/ms>=350)&self.right,70.,0.)*Hz
    groups={name:SimpleNamespace(I=0) for name in ['E_L','E_R','NSE','Inh_L','Inh_R']}
    monitors={name:Rate(name=='rate_ER') for name in ['rate_EL','rate_ER','rate_IL','rate_IR']}
    monkeypatch.setattr(functions,'build_network',lambda p:(net,None,groups,None,monitors))
    result=functions.DataGeneration({},num_trial=1,BG_len=300,trial_len=100)
    assert result[0][0][2]==pytest.approx(350.)
    assert result[2]==pytest.approx([350.])


def test_multistrength_pipeline_preserves_metadata_time_origin(tmp_path):
    import pickle
    from dessine.core.functions import full_analysis_pipeline
    paths={}
    for strength in [3.2,6.4]:
        file=tmp_path/f'{strength}.pkl'
        with file.open('wb') as f:
            pickle.dump(dict(metadata=dict(evidence_strength=strength,BG_len=300),
                result_list={0:[1,0,400.,None,np.arange(500.),np.ones(500),np.ones(500),np.zeros(500),np.zeros(500),np.zeros(500)]}),f)
        paths[strength]=[file]
    result=full_analysis_pipeline(paths,[1.])
    assert result[1]['strength3.2']['Avg_ER_Reaction_Time']==100.


@pytest.mark.parametrize('winner', ['ER', 'EL'])
@pytest.mark.parametrize('dt_ms', [.1, .5])
def test_batch_aligns_inhibition_to_original_excitatory_prefix(monkeypatch, winner, dt_ms):
    from types import SimpleNamespace
    from brian2 import ms, Hz
    from dessine.core import functions

    # Controlled rates isolate recording/decision timing from stochastic spikes.
    class Network:
        elapsed = 0.
        def __init__(self): self.runs = []
        def store(self, *args): pass
        def restore(self, *args): self.elapsed = 0.
        def run(self, duration):
            self.runs.append((float(duration/ms), groups['E_L'].I, groups['E_R'].I))
            self.elapsed += float(duration/ms)

    net = Network()

    class Rate:
        def __init__(self, side): self.side = side
        @property
        def t(self):
            return np.arange(int(round(net.elapsed/dt_ms)))*dt_ms*ms
        def smooth_rate(self, **kwargs):
            t = self.t/ms
            assert float(kwargs['width']/ms) == (30. if self.side in ('IL', 'IR') else 10.)
            if self.side in ('IL', 'IR'):
                level = (10. if self.side == 'IL' else 20.) + (100. if net.elapsed > 360. else 0.)
                return np.full(len(t), level)*Hz
            if self.side == winner:
                # Additional samples change the final smoothed crossing.
                crossing = 340. if net.elapsed > 360. else 350.
                return np.where(t >= crossing, 70., 0.)*Hz
            return np.where(t >= 500., 90., 0.)*Hz

    groups = {name: SimpleNamespace(I=0) for name in ['E_L', 'E_R', 'NSE', 'Inh_L', 'Inh_R']}
    monitors = {'rate_'+side: Rate(side) for side in ['ER', 'EL', 'IL', 'IR']}
    monkeypatch.setattr(functions, 'build_network', lambda p: (net, None, groups, None, monitors))
    result = functions.DataGeneration({}, num_trial=1, BG_len=300, trial_len=100)
    trial = result[0][0]
    right = winner == 'ER'
    assert trial[:4] == ([1, 0, 350., None] if right else [0, 1, None, 350.])
    assert result[2 if right else 1] == [350.]
    assert result[3].tolist() == [0]
    # Decision observed at 360 ms, then 150 ms stimulus + 200 ms post-stimulus.
    assert net.elapsed == pytest.approx(710.)
    assert net.runs[-2:] == [(150., .00156, .00156), (200., 0., 0.)]
    assert [len(a) for a in trial[4:]] == [int(round(360./dt_ms))]*6
    times, delta, rr, rl, il, ir = map(np.asarray, trial[4:])
    assert times[0] == 0.
    assert times[-1] == pytest.approx(360.-dt_ms)
    winning_rate = rr if right else rl
    assert times[np.flatnonzero(winning_rate >= 60)[0]] == pytest.approx(350.)
    assert rr[-1] == (70. if right else 0.)
    assert rl[-1] == (0. if right else 70.)
    np.testing.assert_allclose(delta, rr-rl)
    np.testing.assert_array_equal(il, np.full(len(times), 110.))
    np.testing.assert_array_equal(ir, np.full(len(times), 120.))


@pytest.mark.simulation
def test_real_batch_retains_aligned_original_excitatory_prefix(monkeypatch):
    import brian2 as b
    from dessine.core import functions
    from dessine.core.network_set import init_parameters

    previous_dt = b.defaultclock.dt
    try:
        b.defaultclock.dt = .1*b.ms
        b.seed(73)
        params = init_parameters(n_E=2, n_I=2, n_NSE=4, n_Ctr=2, gamma_ee=1.25)
        snapshots = []
        original_detect = functions.detect_decision
        def capture_prefix(times, rr, rl, *args):
            decision = original_detect(times, rr, rl, *args)
            if decision['choice']:
                snapshots.append(tuple(np.array(a, copy=True) for a in [times, rr, rl]))
            return decision
        monkeypatch.setattr(functions, 'detect_decision', capture_prefix)
        trial = functions.DataGeneration(params, num_trial=1, evidence_strength=100,
                               threshold=30, trial_len=200, BG_len=50, input_amp=.02)[0][0]
        assert trial is not None
        times, delta, rr, rl, il, ir = map(np.asarray, trial[4:])
        assert all(len(a) == len(times) for a in [delta, rr, rl, il, ir])
        assert len(snapshots) == 1
        for saved, online in zip([times, rr, rl], snapshots[0]):
            np.testing.assert_array_equal(saved, online)
        assert np.diff(times) == pytest.approx(np.full(len(times)-1, .1))
        np.testing.assert_allclose(delta, rr-rl)
    finally:
        b.defaultclock.dt = previous_dt
