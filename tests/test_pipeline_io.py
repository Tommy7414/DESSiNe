import importlib
import pickle
import numpy as np
import pytest


def io():
    return importlib.import_module('dessine.validation.data_io')


def test_output_cannot_be_inside_readonly_source(tmp_path):
    source=tmp_path/'source'; source.mkdir()
    with pytest.raises(ValueError):
        io().check_output_directory(source/'results',source)
    with pytest.raises(ValueError):
        io().check_output_directory(tmp_path,source)


def test_legacy_rt_is_absolute_ms_not_index_guess():
    t=np.arange(0,500,.5); r=np.zeros(t.size); r[t>=350]=70
    trial=[1,0,350.,None,t,r,r,np.zeros(t.size),np.zeros(t.size+10),np.zeros(t.size+10)]
    meta=dict(BG_len=300,trial_len=2000,threshold=60)
    rec=io().legacy_record(trial,meta)
    assert rec['rt_ms']==50
    assert rec['valid'] and rec['inhibitory_tail_trimmed']
    assert len(rec['rate_ir'])==len(t)


def test_none_trial_remains_a_timeout():
    rec=io().legacy_record(None,dict(BG_len=300,trial_len=2000))
    assert rec['choice']==0 and rec['rt_ms'] is None and rec['t_ms'] is None


def test_save_load_preserves_no_decision_trajectory(tmp_path):
    t=np.arange(10.)
    rec=dict(choice=0,rt_ms=None,t_ms=t,delta=t,rate_right=t,rate_left=t,
             rate_ir=t,rate_il=t,bg_ms=0,valid=True)
    p=tmp_path/'trial.npz'
    io().save_trial(p,rec,dict(seed=7,protocol='fixed_stimulus'))
    got,meta=io().load_trial(p)
    np.testing.assert_array_equal(got['t_ms'],t)
    assert got['choice']==0 and got['rt_ms'] is None and meta['seed']==7


def test_merge_rejects_changed_gamma_and_never_loses_overlapping_keys(tmp_path):
    from dessine.core.functions import load_and_merge_data_with_metadata
    meta=dict(gamma_ee=1.25,gamma_ei=0,gamma_ie=0,gamma_ii=0,evidence_strength=0)
    files=[]
    for i in range(2):
        path=tmp_path/f'{i}.pkl'; files.append(path)
        with path.open('wb') as f: pickle.dump(dict(metadata=meta,result_list={j:None for j in range(101)}),f)
    merged,_=load_and_merge_data_with_metadata(files)
    assert len(merged)==202
    with files[1].open('wb') as f: pickle.dump(dict(metadata=dict(meta,gamma_ie=.5),result_list={0:None}),f)
    with pytest.raises(ValueError): load_and_merge_data_with_metadata(files)


def test_different_generators_and_smoothing_are_incompatible():
    from dessine.core.validation_analysis import metadata_signature
    assert metadata_signature(dict(generator='core_batch',smoothing_exc_sigma_ms=10)) != metadata_signature(dict(generator='gui_EL_live',smoothing_exc_sigma_ms=30))


def test_control_population_size_is_saved_and_separates_groups():
    from dessine.core.validation_analysis import metadata_signature
    a=io().protocol_metadata(dict(top_down=True,n_Ctr=25))
    b=io().protocol_metadata(dict(top_down=True,n_Ctr=50))
    assert a['n_Ctr']==25 and b['n_Ctr']==50
    assert metadata_signature(dict(a,top_down=True))!=metadata_signature(dict(b,top_down=True))


def test_packaged_source_absence_does_not_break_saving(monkeypatch,tmp_path):
    module=io()
    monkeypatch.setattr(module,'__file__',str(tmp_path/'bundle/dessine/validation/data_io.py'))
    meta=module.protocol_metadata(dict(n_E=60,n_I=50,n_NSE=280))
    assert meta['source_sha256'] is None
    assert meta['source_identity_status']=='unavailable_packaged_source'


def test_packaged_results_record_version_and_group_versions_separately(tmp_path, monkeypatch):
    from dessine import __version__
    from dessine.core.validation_analysis import metadata_signature
    module = io()
    monkeypatch.setattr(module, '__file__', str(tmp_path / 'bundle/dessine/validation/data_io.py'))
    meta = module.protocol_metadata(dict(n_E=60, n_I=50, n_NSE=280))
    assert meta['source_identity_status'] == 'unavailable_packaged_source'
    assert meta['software_version'] == __version__
    assert metadata_signature(meta) != metadata_signature(dict(meta, software_version='older-revision'))
