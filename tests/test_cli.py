"""Exercise actual CLI I/O, not mocked report generation."""
import json
import os
from pathlib import Path
import pickle
import subprocess
import sys


def test_readonly_archive_to_report_end_to_end(tmp_path):
    from dessine.validation.data_io import sha256_file
    source=tmp_path/'originals';source.mkdir();output=tmp_path/'derived'
    original=source/'one.pkl'
    meta=dict(gamma_ee=1.25,gamma_ei=0,gamma_ie=0,gamma_ii=0,evidence_strength=0,
              threshold=60,trial_len=2000,BG_len=300,input_amp=.00156,num_trial=1,top_down=False)
    with original.open('wb') as f:pickle.dump(dict(metadata=meta,result_list={0:None}),f)
    checksum=sha256_file(original)
    env=dict(os.environ,PYTHONPATH=str(Path.cwd()/'src'),MPLBACKEND='Agg',OPENBLAS_NUM_THREADS='1')
    for command in ['audit','analyze','report']:
        run=subprocess.run([sys.executable,'-m','dessine.validation',command,'--source',str(source),'--output',str(output)],
                           env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=60)
        assert run.returncode==0,run.stdout
    assert sha256_file(original)==checksum
    manifest=json.loads((output/'evidence_manifest.json').read_text())
    assert manifest['original_files_verified']==1
    assert manifest['tests']['status']=='not_yet_recorded'
    analysis=json.loads((output/'derived'/'analysis.json').read_text())
    assert analysis['total_new_trials']==0
    assert analysis['efficiency_comparison']['efficiency_improvement_supported'] is False
    assert (output/'REPORT_zh.md').exists()
