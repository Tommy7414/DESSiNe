"""Bounded native Qt launch, window enumeration and cleanup. No simulation is run."""
import argparse, ctypes, datetime, json, os, pathlib, signal, subprocess, time
p=argparse.ArgumentParser(); p.add_argument('bundle'); p.add_argument('output'); a=p.parse_args()
bundle=pathlib.Path(a.bundle).resolve(); out=pathlib.Path(a.output); out.mkdir(parents=True,exist_ok=True)
exe=bundle/'Contents/MacOS'/bundle.stem
cf=ctypes.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation'); cg=ctypes.CDLL('/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics')
cg.CGWindowListCopyWindowInfo.restype=ctypes.c_void_p; cg.CGWindowListCopyWindowInfo.argtypes=[ctypes.c_uint,ctypes.c_uint]
cf.CFArrayGetCount.argtypes=[ctypes.c_void_p]; cf.CFArrayGetCount.restype=ctypes.c_long
cf.CFArrayGetValueAtIndex.argtypes=[ctypes.c_void_p,ctypes.c_long]; cf.CFArrayGetValueAtIndex.restype=ctypes.c_void_p
cf.CFStringCreateWithCString.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_uint]; cf.CFStringCreateWithCString.restype=ctypes.c_void_p
cf.CFDictionaryGetValue.argtypes=[ctypes.c_void_p,ctypes.c_void_p]; cf.CFDictionaryGetValue.restype=ctypes.c_void_p
cf.CFNumberGetValue.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_void_p]; cf.CFNumberGetValue.restype=ctypes.c_bool
cf.CFRelease.argtypes=[ctypes.c_void_p]
def number(d,key):
    k=cf.CFStringCreateWithCString(None,key.encode(),0x08000100)
    v=cf.CFDictionaryGetValue(d,k); cf.CFRelease(k)
    if not v: return None
    n=ctypes.c_longlong(); cf.CFNumberGetValue(v,4,ctypes.byref(n)); return n.value

def windows(pid):
    a=cg.CGWindowListCopyWindowInfo(0,0)
    if not a: return {'available':False,'matching':[]}
    result=[]
    for i in range(cf.CFArrayGetCount(a)):
        d=cf.CFArrayGetValueAtIndex(a,i)
        if number(d,'kCGWindowOwnerPID')==pid:
            result.append({key:number(d,key) for key in ['kCGWindowOwnerPID','kCGWindowNumber','kCGWindowLayer']})
    cf.CFRelease(a);return {'available':True,'matching':result}
env=os.environ.copy()
for key in ['PYTHONPATH','PYTHONHOME','QT_QPA_PLATFORM','MPLBACKEND','QT_PLUGIN_PATH','QT_QPA_PLATFORM_PLUGIN_PATH']:env.pop(key,None)
env['MPLCONFIGDIR']='/tmp/dessine-reviewer23-native-mpl';env['XDG_CACHE_HOME']='/tmp/dessine-reviewer23-native-cache'
record={'bundle':str(bundle),'argv':[str(exe)],'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'launch_method':'direct bundle executable, native Cocoa Qt; separate from Finder/Gatekeeper test','environment_removed':['PYTHONPATH','PYTHONHOME','QT_QPA_PLATFORM','MPLBACKEND','QT_PLUGIN_PATH','QT_QPA_PLATFORM_PLUGIN_PATH']}
with (out/'stdout-stderr.log').open('w') as log:
    proc=subprocess.Popen([str(exe)],cwd='/tmp',env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    record['pid']=proc.pid
    try:
        for i in range(20):
            time.sleep(1)
            record['exit_before_cleanup']=proc.poll(); record['window_observation']=windows(proc.pid)
            if proc.poll() is not None or record['window_observation']['matching']:break
    finally:
        record['running_before_cleanup']=proc.poll() is None
        if proc.poll() is None:
            os.killpg(proc.pid,signal.SIGTERM)
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=5)
        record['final_exit_code']=proc.returncode;record['cleanup_complete']=proc.poll() is not None
record['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
(out/'launch.json').write_text(json.dumps(record,indent=2));print(json.dumps(record,indent=2))
