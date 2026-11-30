"""Check recorded claims without changing source code, data or test outcomes."""
from pathlib import Path
import datetime
import hashlib
import json
import xml.etree.ElementTree as ET

import numpy as np

from dessine.validation.report_documents import test_sources_match_current

P = Path(__file__).resolve().parent
ROOT = P.parents[2]


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for part in iter(lambda: f.read(1024 * 1024), b''):
            h.update(part)
    return h.hexdigest()


def main():
    run = json.loads((P / 'test_run_current.json').read_text())
    cases = ET.parse(P / 'tests-current.xml').findall('.//testcase')
    assert run['exit_code'] == 0 and run['source_unchanged_during_tests']
    assert test_sources_match_current(run, ROOT) is True
    assert len(cases) == 87
    assert not any(c.find(x) is not None for c in cases for x in ['error', 'failure', 'skipped'])
    fixed = json.loads((P / 'fixed_event_summary.json').read_text())
    assert fixed['status'] == 'complete' and fixed['completed'] == 4
    with np.load(P / 'fixed_input_counts.npz') as data:
        input_hashes = {k: hashlib.sha256(data[k].tobytes()).hexdigest() for k in data.files}
        input_counts = {k: int(data[k].sum()) for k in data.files}
    identity = fixed['results'][0]['runtime_identity']
    for r in fixed['results']:
        assert r['input_sha256'] == input_hashes and r['input_count'] == input_counts
        assert r['finite_state'] and r['runtime_identity'] == identity
        f = P / f"fixed_{r['condition']}_dt{r['dt_ms']}.npz"
        with np.load(f) as rates:
            assert all(np.isfinite(rates[k]).all() for k in rates.files)
    for name, digest in identity.items():
        assert sha(ROOT / 'src/dessine' / name) == digest
    original = json.loads((P / 'original_integrity_recheck.json').read_text())
    assert original['files'] == 85 and original['all_unchanged']
    extra = json.loads((P / 'extra_pkl_audit.json').read_text())
    assert len(extra) == 31
    assert all(sha(r['path']) == r['sha256'] for r in extra)
    mandatory = ['REVIEWER1_REPLY_SHORT.txt', 'REVIEWER1_REPLY.md', 'SUPPLEMENT.md',
                 'QC_REPLACEMENT.tex', 'METHOD_ESTIMATOR_REPLACEMENT.tex', 'NETWORK_SCOPE_INSERT.tex',
                 'FIGURE9_11_NOTES.md', 'SAMPLING.md', 'tests-current.log', 'tests-current.xml',
                 'coverage-current.xml', 'validation_behavior.png', 'validation_landscape_sampling.png',
                 'validation_window_support.png']
    assert all((P / name).stat().st_size > 0 for name in mandatory)
    coverage = ET.parse(P / 'coverage-current.xml').getroot().attrib
    artifacts = {f.name: sha(f) for f in sorted(P.iterdir())
                 if f.is_file() and f.name != 'evidence_manifest.json'}
    result = dict(checked_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  local_tests=dict(passed=len(cases), failures=0, errors=0, skipped=0,
                                   source_unchanged_during_tests=True, tested_sources_match_current=True),
                  coverage=dict(scope='dessine.core and dessine.validation; not full GUI coverage',
                                line_rate=float(coverage['line-rate']), branch_rate=float(coverage['branch-rate'])),
                  fixed_event_probe=dict(completed=4, seeds=1, identical_input_arrays=True,
                                         finite_final_states_and_recorded_rates=True,
                                         convergence_established=False, runtime_identity=identity),
                  original_archive_unchanged=85, additional_original_pkls_unchanged=31,
                  remote_numerical_ci_pass_verified=False,
                  original_model_quantitative_replication_established=False,
                  manuscript_edits_applied_to_author_source=False, artifact_sha256=artifacts)
    (P / 'evidence_manifest.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'artifact_sha256'}, indent=2))


if __name__ == '__main__':
    main()
