"""Exercise old release packaging and link-preserving packaging on a real app."""
import argparse,datetime,hashlib,json,os,pathlib,stat,subprocess,zipfile
p=argparse.ArgumentParser();p.add_argument('bundle');p.add_argument('output');p.add_argument('--reproduce-old',action='store_true');a=p.parse_args()
bundle=pathlib.Path(a.bundle).resolve();out=pathlib.Path(a.output).resolve();out.mkdir(parents=True,exist_ok=True)
results=[]
def run(label,argv):
 r=subprocess.run(argv,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=120);(out/(label+'.log')).write_text(r.stdout);result={'label':label,'argv':argv,'exit_code':r.returncode,'output_log':label+'.log'};results.append(result);return r.returncode

def links(p):
 result={}
 for base,dirs,files in os.walk(p,followlinks=False):
  for n in dirs+files:
   q=pathlib.Path(base)/n
   if q.is_symlink():result[str(q.relative_to(p))]=os.readlink(q)
 return result
original_links=links(bundle)
run('original-codesign',['codesign','--verify','--deep','--strict','--verbose=2',str(bundle)])
for method in (['old-zipfile','ditto'] if a.reproduce_old else ['ditto']):
 archive=out/(bundle.stem+'-'+method+'.zip')
 if method=='old-zipfile':
  with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
   for q in bundle.rglob('*'):
    if q.is_file():z.write(q,q.relative_to(bundle.parent))
 else:run('ditto-archive',['ditto','-c','-k','--sequesterRsrc','--keepParent',str(bundle),str(archive)])
 target=out/(method+'-extracted');target.mkdir(exist_ok=True)
 run(method+'-extract',['ditto','-x','-k',str(archive),str(target)])
 rc=run(method+'-codesign',['codesign','--verify','--deep','--strict','--verbose=2',str(target/bundle.name)])
 extracted_links=links(target/bundle.name)
 with zipfile.ZipFile(archive) as z:link_count=sum(stat.S_ISLNK(i.external_attr>>16) for i in z.infolist())
 results.append({'method':method,'archive':str(archive),'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'size_bytes':archive.stat().st_size,'zip_symlink_count':link_count,'original_symlink_count':len(original_links),'extracted_symlink_count':len(extracted_links),'links_identical':original_links==extracted_links,'strict_signature_exit':rc})
(out/'archive-check.json').write_text(json.dumps({'checked_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'bundle':str(bundle),'results':results},indent=2));print(json.dumps(results,indent=2))
