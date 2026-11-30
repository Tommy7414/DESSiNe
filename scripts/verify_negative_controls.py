"""Prove numerical regression tests reject known defects in isolated copies.

Never edits the live simulator or any archived data. Run from the repo root.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',type=Path,default=root/'validation/latest/negative-controls')
parser.add_argument('--test-deps',type=Path,help='Optional local pytest dependency directory')
args=parser.parse_args()
output=args.output.resolve();output.mkdir(parents=True,exist_ok=True)
mutations=[
    ('omit_state_bin_width','cumulative_trapezoid(-v[run], x[run], initial=0.)','np.cumsum(-v[run])','test_harmonic_potential_has_correct_sign_and_scale'),
    ('reverse_potential_sign','cumulative_trapezoid(-v[run], x[run], initial=0.)','cumulative_trapezoid(v[run], x[run], initial=0.)','test_harmonic_potential_has_correct_sign_and_scale'),
    ('omit_background_subtraction','when-float(bg_ms)','when','test_decision_uses_times_and_excludes_background'),
]
results=[]
with tempfile.TemporaryDirectory(prefix='dessine-negative-controls-') as temporary:
    for name,before,after,test in mutations:
        dest=Path(temporary)/name/'src'
        for file in (root/'src').rglob('*.py'):
            target=dest/file.relative_to(root/'src');target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(file,target)
        file=dest/'dessine'/'core'/'validation_analysis.py';text=file.read_text()
        if text.count(before)!=1:raise RuntimeError(f'Mutation target changed: {name}')
        file.write_text(text.replace(before,after))
        paths=[str(dest)]
        if args.test_deps:paths.append(str(args.test_deps.resolve()))
        env=dict(os.environ,PYTHONPATH=os.pathsep.join(paths),PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
        command=[sys.executable,'-m','pytest','-q','--override-ini',f'pythonpath={dest}',
                 f'tests/test_numerical_analysis.py::{test}']
        process=subprocess.run(command,cwd=root,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (output/f'negative_control_{name}.txt').write_text(process.stdout)
        rejected=process.returncode==1 and 'AssertionError' in process.stdout and 'failed' in process.stdout and 'ModuleNotFoundError' not in process.stdout
        results.append(dict(defect=name,exit_code=process.returncode,rejected_by_assertion=rejected,test=test))
(output/'negative_controls.json').write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))
raise SystemExit(0 if all(r['rejected_by_assertion'] for r in results) else 1)
