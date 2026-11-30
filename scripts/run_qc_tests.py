"""Run the real suite and persist command, environment, timing and exit status."""
import argparse
import json
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import time

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',type=Path,default=None,help='Evidence directory (default: validation/latest)')
parser.add_argument('--test-deps',type=Path,help='Optional local test dependency directory; unnecessary after installing requirements-validation.txt')
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
output=(args.output or root/'validation'/'latest').resolve();output.mkdir(parents=True,exist_ok=True)
python_path=[str(root/'src')]
if args.test_deps:python_path.insert(0,str(args.test_deps.resolve()))
overrides=dict(PYTHONPATH=os.pathsep.join(python_path),
    PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',MPLBACKEND='Agg',MPLCONFIGDIR='/tmp/dessine-plan-mpl',
    QT_QPA_PLATFORM='offscreen',XDG_CACHE_HOME='/tmp/dessine-plan-cache',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
command=[sys.executable,'-m','pytest','-p','pytest_cov','--cov=dessine.core','--cov=dessine.validation',
    '--cov-branch',f'--cov-report=xml:{output}/coverage.xml',f'--cov-report=html:{output}/htmlcov',
    f'--junitxml={output}/tests_junit.xml']
def source_hashes():
    files=[p for folder in ['src','tests','examples','scripts'] for p in sorted((root/folder).rglob('*.py'))]
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}

run=dict(command=command,cwd=str(root),environment_overrides=overrides,started_unix=time.time(),source_sha256=source_hashes())
with (output/'tests-final.log').open('w') as log:
    result=subprocess.run(command,cwd=root,env=dict(os.environ,**overrides),stdout=log,stderr=subprocess.STDOUT)
run.update(exit_code=result.returncode,finished_unix=time.time(),source_unchanged_during_tests=run['source_sha256']==source_hashes())
run['verified_pass']=result.returncode==0 and run['source_unchanged_during_tests']
(output/'test_run.json').write_text(json.dumps(run,indent=2))
print(json.dumps(run,indent=2))
raise SystemExit(result.returncode or (0 if run['source_unchanged_during_tests'] else 1))
