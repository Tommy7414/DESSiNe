"""The published worked example must run without downloading the raw LFS data."""
import json
import os
from pathlib import Path
import subprocess
import sys


def test_cached_publication_workflow_without_simulation(tmp_path):
    root=Path(__file__).resolve().parents[1]
    env=dict(os.environ,MPLBACKEND='Agg')
    result=subprocess.run([sys.executable,str(root/'examples/publication_figures.py'),
          '--output',str(tmp_path)],cwd=root,env=env,capture_output=True,text=True,timeout=90)
    assert result.returncode==0,result.stdout+result.stderr
    record=json.loads((tmp_path/'generation.json').read_text())
    assert record['mode']=='replot supplied estimates' and record['simulation_run'] is False
    assert record['figures']==[8,9,10,11]
    for number in [8,9,10,11]:
        for suffix in ['png','pdf']:
            assert (tmp_path/f'Figure{number}.{suffix}').stat().st_size>1000
