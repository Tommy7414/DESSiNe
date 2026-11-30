"""Read-only macOS bundle diagnostics; never changes signing or quarantine."""
import argparse, datetime, json, os, pathlib, plistlib, subprocess
p = argparse.ArgumentParser(); p.add_argument("bundle"); p.add_argument("output"); a=p.parse_args()
bundle=pathlib.Path(a.bundle).resolve(); output=pathlib.Path(a.output); output.mkdir(parents=True, exist_ok=True)
records=[]
def run(label, argv, timeout=20):
    started=datetime.datetime.now(datetime.timezone.utc).isoformat()
    try:
        r=subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout)
        result={"exit_code":r.returncode,"output":r.stdout}
    except subprocess.TimeoutExpired as e:
        result={"exit_code":None,"timeout_seconds":timeout,"output":str(e.stdout or "")}
    (output/(label+".log")).write_text(result["output"])
    records.append({"label":label,"argv":argv,"started_utc":started,**result})
info=plistlib.loads((bundle/"Contents/Info.plist").read_bytes()); exe=bundle/"Contents/MacOS"/info["CFBundleExecutable"]
run("system",["sw_vers"]); run("info",["plutil","-p",str(bundle/"Contents/Info.plist")]); run("architecture",["file",str(exe)])
run("signature-detail",["codesign","-d","--verbose=4",str(bundle)])
run("signature-verify",["codesign","--verify","--deep","--strict","--verbose=4",str(bundle)])
run("gatekeeper",["spctl","--assess","--type","execute","--verbose=4",str(bundle)])
run("distribution-policy",["syspolicy_check","distribution",str(bundle)])
run("stapler",["xcrun","stapler","validate",str(bundle)])
run("quarantine",["xattr","-p","com.apple.quarantine",str(bundle)])
links=[]; broken=[]; count=0; total=0
for base, dirs, files in os.walk(bundle, followlinks=False):
    for name in dirs+files:
        path=pathlib.Path(base)/name
        if path.is_symlink():
            target=os.readlink(path); links.append({"path":str(path.relative_to(bundle)),"target":target})
            if not path.exists(): broken.append(str(path.relative_to(bundle)))
        elif path.is_file(): count+=1; total+=path.stat().st_size
summary={"bundle":str(bundle),"checked_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"info":info,"file_count":count,"size_bytes":total,"symlink_count":len(links),"broken_symlinks":broken,"commands":records}
(output/"symlinks.json").write_text(json.dumps(links,indent=2))
(output/"assessment.json").write_text(json.dumps(summary,indent=2))
print(json.dumps({k:v for k,v in summary.items() if k not in ("commands","info")}))
for r in records: print(r["label"],r["exit_code"],r["output"][:1200])
