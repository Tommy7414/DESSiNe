"""Record native PyInstaller builds against measured source inputs."""
import argparse,datetime,hashlib,json,os,pathlib,subprocess,sys
p=argparse.ArgumentParser();p.add_argument('source_root');p.add_argument('python');p.add_argument('output');p.add_argument('--apps',nargs='+',default=['DM','EL'],choices=['DM','EL']);a=p.parse_args()
root=pathlib.Path(a.source_root).resolve();out=pathlib.Path(a.output).resolve();out.mkdir(parents=True,exist_ok=True)
def measure():
 paths=[p for p in (root/'src').rglob('*') if p.is_file() and '__pycache__' not in p.parts]+list((root/'pyinstaller').glob('*'))+[root/'requirements.txt',root/'pyproject.toml']
 return [{'path':str(p.relative_to(root)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'size_bytes':p.stat().st_size} for p in sorted(paths) if p.is_file()]
state={'source_root':str(root),'python':a.python,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'inputs_before':measure(),'commands':[]}
env=os.environ.copy()
for k in ['PYTHONPATH','PYTHONHOME']:env.pop(k,None)
env.update(PYINSTALLER_CONFIG_DIR='/tmp/dessine-reviewer23-pyinstaller-cache617',MPLCONFIGDIR='/tmp/dessine-reviewer23-mpl',XDG_CACHE_HOME='/tmp/dessine-reviewer23-cache')
state['environment_controls']={k:env[k] for k in ['PYINSTALLER_CONFIG_DIR','MPLCONFIGDIR','XDG_CACHE_HOME']}
for app in a.apps:
 argv=[a.python,'-I','-m','PyInstaller','--clean','--noconfirm','--distpath',str(out/'dist'),'--workpath',str(out/'work'/app),str(root/f'pyinstaller/DESSiNe_{app}App.spec')]
 command={'argv':argv,'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'log':f'build-{app}.log','cwd':str(root)}
 with (out/command['log']).open('w') as log:command['exit_code']=subprocess.run(argv,cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
 command['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();state['commands'].append(command)
 (out/'build-state.json').write_text(json.dumps(state,indent=2))
 if command['exit_code']:break
state['inputs_after']=measure();state['inputs_unchanged']=state['inputs_before']==state['inputs_after'];state['build_commands_passed']=all(c['exit_code']==0 for c in state['commands']) and len(state['commands'])==len(a.apps)
state['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
(out/'build-state.json').write_text(json.dumps(state,indent=2));print(json.dumps({k:v for k,v in state.items() if not k.startswith('inputs_')},indent=2));sys.exit(0 if state['build_commands_passed'] and state['inputs_unchanged'] else 1)
