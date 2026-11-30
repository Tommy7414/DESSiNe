"""Build local macOS apps against measured inputs and verify ZIP round trips.

Run with the Python environment containing the pinned build dependencies.
Output bundles have ad-hoc integrity signatures, not Developer ID notarization.
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--apps',nargs='+',choices=['DM','EL'],default=['DM','EL'])
    args=parser.parse_args()
    if sys.platform!='darwin':parser.error('Build these bundles on macOS; use native builders for other systems.')
    root=Path(__file__).resolve().parents[1];out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    def measure():
        files=[p for p in (root/'src/dessine').rglob('*') if p.is_file() and '__pycache__' not in p.parts]
        files += list((root/'pyinstaller').glob('*.spec'))+[root/'pyinstaller/requirements-build.txt',root/'requirements.txt',root/'pyproject.toml']
        return {str(p.relative_to(root)):digest(p) for p in sorted(files)}
    state=dict(source_root=str(root),python=sys.executable,platform=platform.platform(),architecture=platform.machine(),
        started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),inputs_before=measure(),commands=[],
        signing_scope='ad-hoc bundle integrity only; no Developer ID or notarization claimed')
    env=dict(os.environ)
    for key in ['PYTHONPATH','PYTHONHOME']:env.pop(key,None)
    env.update(PYINSTALLER_CONFIG_DIR=str(out/'cache'),MPLCONFIGDIR='/tmp/dessine-final-build-mpl',
               XDG_CACHE_HOME='/tmp/dessine-final-build-cache',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    def run(argv,label):
        record=dict(argv=[str(x) for x in argv],label=label)
        with (out/(label+'.log')).open('w') as log:
            result=subprocess.run(record['argv'],cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT)
        record['exit_code']=result.returncode;state['commands'].append(record)
        (out/'build-state.json').write_text(json.dumps(state,indent=2)+'\n')
        if result.returncode:raise RuntimeError(f'{label} failed; see {out/(label+".log")}')
    try:
        for app in args.apps:
            bundle=out/'dist'/f'DESSiNe_{app}App.app'
            if bundle.exists():raise FileExistsError(f'Use a fresh build output directory: {bundle}')
            run([sys.executable,'-I','-m','PyInstaller','--clean','--noconfirm','--distpath',out/'dist',
                 '--workpath',out/'work'/app,root/f'pyinstaller/DESSiNe_{app}App.spec'],'build-'+app)
            run(['codesign','--verify','--deep','--strict','--verbose=2',bundle],'signature-'+app)
            release=out/'release';release.mkdir(exist_ok=True)
            archive=release/f'DESSiNe_{app}App-macos-{platform.machine()}-adhoc.zip'
            run(['ditto','-c','-k','--sequesterRsrc','--keepParent',bundle,archive],'archive-'+app)
            extracted=out/'roundtrip'/app;extracted.mkdir(parents=True,exist_ok=True)
            run(['ditto','-x','-k',archive,extracted],'extract-'+app)
            run(['codesign','--verify','--deep','--strict','--verbose=2',extracted/bundle.name],'roundtrip-signature-'+app)
        state['status']='complete'
    finally:
        state['inputs_after']=measure();state['inputs_unchanged']=state['inputs_before']==state['inputs_after']
        state['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        state['archive_sha256']={f.name:digest(f) for f in (out/'release').glob('*.zip')}
        (out/'build-state.json').write_text(json.dumps(state,indent=2)+'\n')
    if not state['inputs_unchanged']:raise RuntimeError('Source changed during build; do not use these artifacts.')
    print(json.dumps({k:v for k,v in state.items() if not k.startswith('inputs_')},indent=2))


if __name__=='__main__':main()
