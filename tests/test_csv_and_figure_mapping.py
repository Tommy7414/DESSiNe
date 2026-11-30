"""Portable trial exports and honest links between figures and available evidence."""
import csv
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def example_module():
    spec = importlib.util.spec_from_file_location('dessine_csv_example', ROOT/'examples/batch_simulation.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_csv_export_preserves_choices_time_origin_metadata_and_timeouts(tmp_path):
    example = example_module()
    metadata = dict(schema_version=2, evidence_strength=3.2, BG_len=300.,
                    trial_len=2000., threshold=60., gamma_ee=1.25,
                    gamma_ei=0., gamma_ie=0., gamma_ii=0., n_E=60, n_I=50,
                    n_NSE=280, top_down=False, generator='core_batch', protocol='example-protocol')
    # Independent hand-checked crossings: 350-300=50; 475-300=175 ms.
    trials = {7: [1, 0, 350., None], 12: [0, 1, None, 475.], 18: None}
    path = tmp_path/'trials.csv'
    example.export_trials_csv(path, [('source.pkl', trials, metadata)], seed_value=11)
    with path.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    assert [row['trial_id'] for row in rows] == ['7', '12', '18']
    assert [row['choice'] for row in rows] == ['right', 'left', 'no_decision']
    assert [row['rt_ms'] for row in rows] == ['50.0', '175.0', '']
    assert [row['crossing_time_ms'] for row in rows] == ['350.0', '475.0', '']
    for row in rows:
        assert row['evidence_strength_percent'] == '3.2'
        assert row['source_file'] == 'source.pkl'
        assert row['seed'] == '11'
        assert row['seed_scope'] == 'one stream for the whole example batch'
        assert row['schema_version'] == '2'
        assert row['generator'] == 'core_batch'
        assert row['protocol'] == 'example-protocol'
        assert json.loads(row['metadata_json']) == metadata
    assert trials[7][2] == 350. and trials[18] is None
    assert metadata['BG_len'] == 300.


def test_figure_mapping_separates_image_evidence_from_unverified_data():
    document = json.loads((ROOT/'docs/figure_data_mapping.json').read_text())
    figures = document['figures']
    assert {row['figure_number'] for row in figures} == {7, 8, 9, 10, 11}
    required = {'source_files', 'simulation_protocol', 'parameters', 'trial_count',
                'software_version', 'analysis_settings', 'data_status', 'author_action'}
    for row in figures:
        assert required <= row.keys()
        assert row['source_image']['file']
        assert len(row['source_image']['sha256']) == 64
        if row['data_status'] == 'verified':
            assert row['source_files']
            assert row['simulation_protocol'] and row['software_version']
            assert all(source['sha256'] and source['location'] for source in row['source_files'])
        else:
            # A matching title/parameter cohort is not proof of a source PKL.
            assert row['data_status'] == 'awaiting_author'
            assert row['source_files'] == []
            assert row['author_action']
