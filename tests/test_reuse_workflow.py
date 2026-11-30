"""Public example, emitted schema and conservative file compatibility."""
import csv
import json
import os
import pickle
from pathlib import Path
import subprocess
import sys

import pytest


@pytest.mark.simulation
def test_executable_example_smoke(tmp_path):
    root = Path(__file__).resolve().parents[1]
    # The example has no CLI; execute its real main with a reduced smoke setup.
    code = (
        "import runpy; "
        f"example=runpy.run_path({str(root/'examples/batch_simulation.py')!r}); "
        "from dessine.core.network_set import init_parameters; "
        f"example['main'](output_dir={str(tmp_path/'demo')!r}, "
        "params=init_parameters(n_E=2,n_I=2,n_NSE=4,n_Ctr=2,gamma_ee=1.25), "
        "num_trial=1,strength_list=[0.,3.2],bg_len=50.,trial_len=30.,threshold=499.)"
    )
    env = dict(os.environ, MPLBACKEND='Agg', PYTHONPATH=str(root/'src'))
    completed = subprocess.run([sys.executable, '-c', code], cwd=root, env=env,
                               capture_output=True, text=True, timeout=180)
    assert completed.returncode == 0, completed.stdout+'\n'+completed.stderr
    output = tmp_path/'demo'
    summary = json.loads((output/'summary.json').read_text())
    assert summary['seed'] == 20261129
    assert len(summary['conditions']) == 2
    for row in summary['conditions']:
        assert row['n_requested'] == 1
        assert row['p_right_given_decision'] is None
        assert row['mean_decision_ms'] is None
        assert row['no_decision_fraction'] == 1.
    for name in ['performance_rt.png', 'energy_landscape.png']:
        assert (output/name).read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
    paths = list(output.glob('*.pkl'))
    assert len(paths) == 2
    for path in paths:
        with path.open('rb') as f:
            payload = pickle.load(f)
        assert payload['metadata']['schema_version'] == 2
        assert payload['result_list'] == {0: None}
    with (output/'trials.csv').open(newline='') as stream:
        exported = list(csv.DictReader(stream))
    assert len(exported) == 2
    assert all(row['choice'] == 'no_decision' and row['rt_ms'] == '' for row in exported)
    assert {float(row['evidence_strength_percent']) for row in exported} == {0., 3.2}
    assert {row['source_file'] for row in exported} == {path.name for path in paths}


@pytest.mark.parametrize('top_down', [False, True])
def test_public_writer_emits_documented_v2_metadata(tmp_path, top_down):
    from dessine.core.functions import save_result_with_metadata
    from dessine.core.network_set import init_parameters
    from dessine.validation.data_io import protocol_metadata
    params = init_parameters(top_down=top_down, n_Ctr=25, S=.3, R=1.)
    path = tmp_path/'batch.pkl'
    save_result_with_metadata(path, params, 3.2, 1, 60., 2000., 300., .00156, {0: None})
    with path.open('rb') as f:
        payload = pickle.load(f)
    meta = payload['metadata']
    required = {
        'gamma_ee', 'gamma_ei', 'gamma_ie', 'gamma_ii', 'evidence_strength',
        'num_trial', 'threshold', 'trial_len', 'BG_len', 'input_amp', 'timestamp',
        'top_down', 'schema_version', 'software_version', 'generator', 'protocol', 'decision_classifier',
        'smoothing_exc_sigma_ms', 'smoothing_inh_sigma_ms', 'dt_ms',
        'decision_time_origin', 'n_E', 'n_I', 'n_NSE', 'n_Ctr', 'source_sha256',
        'analysis_source_sha256', 'generator_source_sha256', 'source_identity_status',
    }
    assert set(meta) == required | ({'S', 'R'} if top_down else set())
    assert meta['schema_version'] == 2
    from dessine import __version__
    assert meta['software_version'] == __version__
    assert meta['evidence_strength'] == 3.2
    assert meta['decision_time_origin'] == 'simulation_start_ms'
    assert (meta['n_E'], meta['n_I'], meta['n_NSE'], meta['n_Ctr']) == (60, 50, 280, 25)
    assert meta['smoothing_exc_sigma_ms'] == 10.
    assert meta['smoothing_inh_sigma_ms'] == 30.
    gui_meta = protocol_metadata(params, 'gui_EL_live')
    assert gui_meta['schema_version'] == 2
    assert gui_meta['protocol'] != meta['protocol']


@pytest.mark.parametrize('changed', [
    {'n_E': 61}, {'BG_len': 200}, {'gamma_ie': .2},
    {'top_down': True, 'S': .3, 'R': 1., 'n_Ctr': 25},
    {'generator': 'gui_EL_live', 'protocol': 'decision_triggered_EL_500ms_post'},
    {'smoothing_exc_sigma_ms': 30.}, {'generator_source_sha256': 'different-source'},
])
def test_loader_rejects_incompatible_v2_batches(tmp_path, changed):
    from dessine.core.functions import load_and_merge_data_with_metadata
    from dessine.validation.data_io import protocol_metadata
    base = dict(gamma_ee=1.25, gamma_ei=0., gamma_ie=0., gamma_ii=0.,
                evidence_strength=3.2, threshold=60., trial_len=2000., BG_len=300.,
                input_amp=.00156, top_down=False, num_trial=1)
    base.update(protocol_metadata(dict(n_E=60, n_I=50, n_NSE=280)))
    paths = [tmp_path/'a.pkl', tmp_path/'b.pkl']
    for path, meta in zip(paths, [base, dict(base, **changed)]):
        with path.open('wb') as f:
            pickle.dump(dict(metadata=meta, result_list={0: None}), f)
    with pytest.raises(ValueError, match='Metadata mismatch'):
        load_and_merge_data_with_metadata(paths)


def test_independent_batches_merge_without_splitting_by_provenance(tmp_path):
    from dessine.core.functions import load_and_merge_data_with_metadata
    from dessine.core.validation_analysis import metadata_signature
    from dessine.validation.data_io import protocol_metadata
    base = dict(gamma_ee=1.25, gamma_ei=0., gamma_ie=0., gamma_ii=0.,
                evidence_strength=3.2, threshold=60., trial_len=2000., BG_len=300.,
                input_amp=.00156, top_down=False, num_trial=2)
    base.update(protocol_metadata(dict(n_E=60, n_I=50, n_NSE=280)))
    other = dict(base, timestamp='different-run', seed=2, num_trial=3)
    assert metadata_signature(base) == metadata_signature(other)
    assert metadata_signature(base, include_strength=False) == metadata_signature(
        dict(base, evidence_strength=6.4), include_strength=False)
    assert metadata_signature(base) != metadata_signature(dict(base, evidence_strength=6.4))
    paths = [tmp_path/'a.pkl', tmp_path/'b.pkl']
    for path, meta, n in zip(paths, [base, other], [2, 3]):
        with path.open('wb') as f:
            pickle.dump(dict(metadata=meta, result_list={i: None for i in range(n)}), f)
    before = [path.read_bytes() for path in paths]
    merged, meta = load_and_merge_data_with_metadata(paths)
    assert len(merged) == 5
    assert list(merged.values()) == [None]*5
    assert meta['num_trial'] == 2  # Original first-file metadata, not a merged total.
    assert [path.read_bytes() for path in paths] == before
