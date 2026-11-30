"""Compare packaged project bytecode/assets with a source snapshot (Python 3.11)."""
import argparse,hashlib,json,marshal,pathlib,sys,types
from PyInstaller.archive.readers import CArchiveReader
p=argparse.ArgumentParser();p.add_argument('bundle');p.add_argument('source_root');p.add_argument('output');a=p.parse_args()
bundle=pathlib.Path(a.bundle).resolve();root=pathlib.Path(a.source_root).resolve();out=pathlib.Path(a.output)
def normalize(code):
 return code.replace(co_filename='<source>',co_consts=tuple(normalize(v) if isinstance(v,types.CodeType) else v for v in code.co_consts))
r=CArchiveReader(str(bundle/'Contents/MacOS'/bundle.stem));z=r.open_embedded_archive('PYZ.pyz');records=[]
for name in sorted(z.toc):
 if name=='dessine' or name.startswith('dessine.'):
  source=root/'src'/pathlib.Path(*name.split('.'));source=source/'__init__.py' if source.is_dir() else source.with_suffix('.py')
  current=compile(source.read_bytes(),str(source),'exec',optimize=0)
  records.append({'module':name,'source':str(source.relative_to(root)),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'compiled_code_matches':normalize(z.extract(name))==normalize(current)})
entry=bundle.stem.replace('App','');source=root/f'src/dessine/apps/{entry}.py'
records.append({'module':entry,'source':str(source.relative_to(root)),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'compiled_code_matches':normalize(marshal.loads(r.extract(entry)))==normalize(compile(source.read_bytes(),str(source),'exec',optimize=0))})
assets=[]
for source in sorted((root/'src/dessine/assets').rglob('*')):
 if source.is_file() and source.suffix in {".ico", ".icns", ".PNG"}:
  rel=source.relative_to(root/'src');target=bundle/'Contents/Resources'/rel
  assets.append({'source':str(source.relative_to(root)),'bundle_path':str(target.relative_to(bundle)),'matches':target.is_file() and target.read_bytes()==source.read_bytes()})
checks={'native_qt_plugin':list((bundle/'Contents/Frameworks/PyQt5/Qt5/plugins/platforms').glob('libqcocoa.dylib'))!=[],'brian_numpy_template':(bundle/'Contents/Resources/brian2/codegen/runtime/numpy_rt/templates/stateupdate.py_').is_file(),'torch_absent':not (bundle/'Contents/Resources/torch').exists() and not (bundle/'Contents/Frameworks/torch').exists()}
result={'bundle':str(bundle),'source_root':str(root),'python':sys.version,'project_modules':records,'assets':assets,'resources':checks,'pass':all(r['compiled_code_matches'] for r in records) and all(r['matches'] for r in assets) and all(checks.values()),'scope':'All project modules present in archive, entry point and all declared image/icon assets; external package bytecode is not compared. Code filenames are normalized because PyInstaller strips build paths.'}
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));sys.exit(0 if result['pass'] else 1)
