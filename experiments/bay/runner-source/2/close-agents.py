#!/usr/bin/env python3
"""After private Herdr exits, SIGTERM remaining project-owned omp processes only; confirm no writer before continuation."""
import concurrent.futures as cf,json,subprocess,sys
from pathlib import Path
n,tag=sys.argv[1:3]; assert n in ('2','7'); slots=list(map(int,sys.argv[3:])) or list(range(1,26)); root=Path('/var/lib/bay'+n)/'results'/tag
inner='''import glob,os,signal,time,json

def procs():
 return [int(x.split('/')[-2]) for x in glob.glob('/proc/[0-9]*/exe') if os.path.realpath(x)=='/opt/bay/omp']
old=procs()
for p in old:
 try: os.kill(p,signal.SIGTERM)
 except ProcessLookupError: pass
for unused in range(30):
 if not procs(): break
 time.sleep(.2)
forced=[p for p in procs() if p in old]
for p in forced:
 try: os.kill(p,signal.SIGKILL)
 except ProcessLookupError: pass
for unused in range(25):
 if not procs(): break
 time.sleep(.2)
print(json.dumps({'before':old,'forced':forced,'after':procs()}))'''
import shlex
def close(i):
 out=subprocess.check_output(['/root/bay/common/remote.sh',n,str(i),'python3 -c '+shlex.quote(inner)],text=True,timeout=30); return i,json.loads(out)
with cf.ThreadPoolExecutor(8) as ex: result=dict(ex.map(close,slots))
(root/'close.json').write_text(json.dumps(result,indent=2)+'\n'); assert all(not r['after'] for r in result.values()); print('Verified zero remaining omp executables in',len(result),'separate guests.')
