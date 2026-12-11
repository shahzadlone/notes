#!/usr/bin/env python3
"""Monitor host pressure while a *named owned* trial is active. Run inside its unit."""
import json, os, signal, sys, time
from pathlib import Path

out=Path(sys.argv[1]); parent=os.getppid(); cgroup=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::')[-1].lstrip('/')
if not cgroup.name.startswith('baylab-exp') or not cgroup.name.endswith('.service'): raise SystemExit('not inside an owned trial unit')

def swap():
    v=dict(line.split() for line in Path('/proc/vmstat').read_text().splitlines()); return int(v['pswpin'])+int(v['pswpout'])

last=swap(); prev=time.monotonic(); n=0
with out.open('a',buffering=1) as f:
    while os.getppid()==parent:
        t=time.monotonic(); current=swap(); delta=(current-last)*os.sysconf('SC_PAGE_SIZE')/(2**20*max(t-prev,.1)); last=current; prev=t
        full=next(line for line in Path('/proc/pressure/memory').read_text().splitlines() if line.startswith('full ')); psi=float(full.split()[1].split('=')[1]); avail=int(next(line for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:')).split()[1])/1024
        n=n+1 if psi>=3 or delta>=100 or avail<5120 else 0
        print(json.dumps(dict(t=time.time(),psi_full_avg10=psi,swap_MiB_s=round(delta,2),avail_MiB=int(avail),bad_samples=n)),file=f)
        if n>=4 or (n>=2 and (psi>=10 or avail<3072)):
            print('STOP: sustained host stalls, swap churn, or low available memory; terminating ONLY trial cgroup '+str(cgroup),file=f)
            # No waiting for sequential API stops while host is under sustained pressure. Next invocation reconciles exact registry objects and stopped/unclean disk state.
            for pid in (cgroup/'cgroup.procs').read_text().split():
                pid=int(pid)
                if pid!=os.getpid():
                    try: os.kill(pid,signal.SIGTERM)
                    except ProcessLookupError: pass
            break
        time.sleep(2)
