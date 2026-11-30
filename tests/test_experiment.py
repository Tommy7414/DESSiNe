import importlib
import numpy as np


def experiment(): return importlib.import_module('dessine.validation.experiment')


def test_plan_uses_fresh_seeds_and_balanced_confirmation():
    plan=experiment().confirmation_jobs(1.25,trials_per_seed=2)
    assert len(plan)==72
    cells={}
    for job in plan:
        key=(job['condition'],job['strength'],job['batch'])
        cells[key]=cells.get(key,0)+1
    assert len(cells)==36 and set(cells.values())=={2}
    assert min(j['seed'] for j in plan)>1000
    assert {j['params']['gamma_ie'] for j in plan}=={0.,np.sqrt(.7)-1}


def test_expired_budget_never_submits_a_trial(tmp_path):
    result=experiment().run_jobs(experiment().confirmation_jobs(1.25,1),tmp_path,deadline_monotonic=0,workers=1)
    assert result['completed']==0 and result['status']=='budget_exhausted'
    assert not list(tmp_path.rglob('*.npz'))


def test_source_tree_is_not_modified_by_audit(tmp_path):
    import pickle
    from dessine.validation.data_io import sha256_file
    audit=importlib.import_module('dessine.validation.audit')
    source=tmp_path/'source'; source.mkdir(); out=tmp_path/'out'
    f=source/'trial.pkl'; meta=dict(gamma_ee=1.25,gamma_ei=0,gamma_ie=0,gamma_ii=0,
        evidence_strength=0,BG_len=300,trial_len=2000,threshold=60,input_amp=.00156)
    with f.open('wb') as stream: pickle.dump(dict(metadata=meta,result_list={0:None}),stream)
    before=sha256_file(f); result=audit.audit_legacy(source,out)
    assert sha256_file(f)==before and result['total_trials']==1
    assert result['source_integrity_verified']


def test_restart_preserves_original_global_deadline(tmp_path):
    import time
    first=experiment().initialize_budget(tmp_path,12,2,10)
    again=experiment().initialize_budget(tmp_path,12,2,10)
    assert again['started_unix']==first['started_unix']
    assert again['deadline_unix']==first['deadline_unix']
    assert again['deadline_unix']-again['started_unix']==43200


def test_worker_shutdown_does_not_wait_for_long_running_job():
    import multiprocessing,time
    process=multiprocessing.get_context('spawn').Process(target=time.sleep,args=(30,))
    process.start();start=time.monotonic()
    experiment().stop_workers([process],force=True)
    assert not process.is_alive() and time.monotonic()-start<3


def test_audit_rejects_missing_declared_trials(tmp_path):
    import pickle,pytest
    audit=importlib.import_module('dessine.validation.audit')
    source=tmp_path/'source';source.mkdir()
    with (source/'x.pkl').open('wb') as f:pickle.dump(dict(metadata=dict(num_trial=2),result_list={0:None}),f)
    with pytest.raises(ValueError,match='Declared trial count'):
        audit.audit_legacy(source,tmp_path/'out')


def test_finished_expired_experiment_status_survives_resume(tmp_path):
    import json,time
    info=experiment().initialize_budget(tmp_path,12,2,10)
    info.update(started_unix=time.time()-50000,deadline_unix=time.time()-1000,
                status='finished_with_recorded_sample_counts',pilot=[{'previous':'preserved'}],
                runtime_identity=experiment().runtime_identity())
    (tmp_path/'experiment.json').write_text(json.dumps(info))
    result=experiment().run_experiment(tmp_path)
    assert result['status']=='finished_with_recorded_sample_counts'
    assert result['pilot']==[{'previous':'preserved'}]
