"""Independent fixtures catch wrong units, omitted dx, wrong signs and lost trials."""
import importlib
import numpy as np
import pytest


def analysis():
    return importlib.import_module('dessine.core.validation_analysis')


def test_percentage_is_scaled_once():
    right, left = analysis().stimulus_amplitudes(2.0, 25.0)
    assert (right, left) == (2.5, 1.5)


def test_nonfinite_and_out_of_range_evidence_rejected():
    for value in [np.nan, np.inf, 101, -101]:
        with pytest.raises(ValueError):
            analysis().stimulus_amplitudes(1, value)


def test_decision_uses_times_and_excludes_background():
    t = np.arange(0, 500, .5)
    r = np.zeros(t.size); l = np.zeros(t.size)
    r[t < 100] = 100
    l[(t >= 350) & (t < 370)] = 70
    d = analysis().detect_decision(t, r, l, threshold=60, bg_ms=300)
    assert d['choice'] == -1
    assert d['time_absolute_ms'] == 350
    assert d['decision_time_ms'] == 50


def test_competing_crossings_do_not_become_right_choice():
    t = np.arange(100.)
    rate = np.full(100, 80.)
    assert analysis().detect_decision(t, rate, rate, 60, 0)['choice'] == 0


def test_both_choice_times_and_timeouts_are_counted():
    records = [dict(choice=1, rt_ms=100.), dict(choice=-1, rt_ms=300.),
               dict(choice=0, rt_ms=None)]
    s = analysis().summarize_records(records, strength=3.2, deadline_ms=2000)
    assert s['n_requested'] == 3 and s['n_decided'] == 2
    assert s['p_right_given_decision'] == .5
    assert s['mean_decision_ms'] == 200
    assert s['mean_capped_ms'] == 800
    assert s['correct_per_second'] == pytest.approx(1/2.4)


def test_zero_evidence_accuracy_and_empty_rt_are_undefined():
    s = analysis().summarize_records([dict(choice=0, rt_ms=None)], 0, 2000)
    assert s['accuracy_given_decision'] is None
    assert s['mean_decision_ms'] is None
    assert s['mean_capped_ms'] == 2000


@pytest.mark.parametrize('step', [.05, .1, .2])
def test_harmonic_potential_has_correct_sign_and_scale(step):
    x = np.arange(-3, 3 + step/2, step)
    u = analysis().integrate_potential(x, -2*x)
    np.testing.assert_allclose(u, x*x, atol=.011)


def test_double_well_has_three_correctly_classified_roots():
    x = np.linspace(-1.5, 1.5, 301)
    roots = analysis().drift_roots(x, x-x**3)
    assert [r['x'] for r in roots] == pytest.approx([-1., 0., 1.], abs=.02)
    assert [r['stable'] for r in roots] == [True, False, True]


def test_unsupported_bins_are_not_integrated_across():
    x = np.arange(-2., 2.1, .1)
    v = -x; v[25] = np.nan
    u = analysis().integrate_potential(x, v)
    assert np.all(np.isnan(u[25:]))
    assert np.isfinite(u[20])


def test_drift_counts_distinct_trials_and_normalizes_lag():
    rec = [dict(t_ms=np.arange(21.), delta=np.arange(21.), bg_ms=0, rt_ms=None, choice=0)]
    s = analysis().drift_statistics(rec, lag_ms=10, bin_width=1, bounds=(-.5, 20.5), min_trials=1)
    assert s['drift'][0] == pytest.approx(1.)
    assert s['trial_counts'][0] == 1
    unsupported = analysis().drift_statistics(rec, lag_ms=10, bin_width=1, bounds=(-.5,20.5), min_trials=2)
    assert not np.any(np.isfinite(unsupported['drift']))


def test_rt_window_out_of_range_is_not_replaced_by_absolute_window():
    rec = [dict(t_ms=np.arange(301.), delta=np.arange(301.), bg_ms=0, rt_ms=250, choice=1)]
    s = analysis().drift_statistics(rec, window_ms=(100,200), alignment='decision', min_trials=1)
    assert s['n_contributing_trials'] == 0
    assert s['n_skipped_windows'] == 1


def test_finite_lag_ou_reference_is_not_instantaneous_drift():
    x=np.linspace(-2,2,101); k=.01; lag=20.
    v=x*np.expm1(-k*lag)/lag
    u=analysis().integrate_potential(x,v)
    want=-np.expm1(-.2)/40*x*x
    np.testing.assert_allclose(u,want,atol=1e-10)
    assert not np.allclose(u,k*x*x/2,rtol=.01)


def test_weibull_threshold_matches_hand_computed_curve():
    c=np.array([3.2,6.4,12.8,25.6,51.2]); n=np.full(5,10000)
    successes=np.array([6369,7364,8610,9613,9970])
    fit=analysis().fit_psychometric(c,successes,n)
    assert fit['alpha_p'] == pytest.approx(10.,rel=.01)
    assert fit['beta'] == pytest.approx(1.,rel=.02)


def test_unidentifiable_psychometric_is_not_reported_as_success():
    fit=analysis().fit_psychometric([3.2,6.4,12.8],[10,10,10],[10,10,10])
    assert fit['alpha_p'] is None


def test_metadata_signature_separates_different_background_and_sizes():
    base=dict(gamma_ee=1.25,gamma_ei=0,gamma_ie=0,gamma_ii=0,evidence_strength=0,BG_len=300)
    assert analysis().metadata_signature(base) != analysis().metadata_signature(dict(base,BG_len=200))
    assert analysis().metadata_signature(base) != analysis().metadata_signature(dict(base,n_E=60))


def test_numeric_metadata_types_do_not_split_identical_cohorts():
    assert analysis().metadata_signature(dict(gamma_ei=0)) == analysis().metadata_signature(dict(gamma_ei=0.))
