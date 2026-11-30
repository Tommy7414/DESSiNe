import importlib
import numpy as np


def replay():return importlib.import_module('dessine.validation.alignment_audit').legacy_window_selection


def test_original_policy_falls_back_to_absolute_time():
    got=replay()(np.arange(1000.),np.zeros(1000),800.,(650,850))
    assert got['alignment']=='absolute_fallback'
    assert got['increments']==200


def test_original_policy_uses_rt_when_actual_data_support_it():
    got=replay()(np.arange(2000.),np.zeros(2000),500.,(650,850))
    assert got['alignment']=='decision'
    assert got['increments']==200


def test_unsupported_absolute_fallback_is_skipped():
    got=replay()(np.arange(1000.),np.zeros(1000),800.,(1100,1200))
    assert got['alignment']=='skipped' and got['increments']==0
