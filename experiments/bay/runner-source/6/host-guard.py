#!/usr/bin/env python3
"""Guard #6's exclusively handed-off guest, under load or installation. No host-wide signal."""
import json,os,signal,subprocess as sp,sys,time
from pathlib import Path
here=Path(__file__).resolve().parent; lab=here.parent/'.lab/nested'; pid=int((lab/'seed/qemu.pid').read_text()); proc=Path('/proc')/str(pid); fd=os.pidfd_open(pid); parent=os.getppid()
if not os.path.samefile(proc/'exe',lab/'root/usr/bin/qemu-system-x86_64') or b'bay-project-lab' not in (proc/'cmdline').read_bytes().split(b'\0'): raise SystemExit('not exclusively owned QEMU identity')
last=None; count=0
with (here/'observations/host-pressure.jsonl').open('a',buffering=1) as f:
    while os.getppid()==parent:
        psi=float(Path('/proc/pressure/memory').read_text().splitlines()[1].split()[1].split('=')[1]); avail=int(next(l for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')).split()[1])/1024
        v=dict(l.split() for l in Path('/proc/vmstat').read_text().splitlines()); sw=int(v['pswpin'])+int(v['pswpout']); t=time.monotonic(); rate=(sw-last[1])*os.sysconf('SC_PAGE_SIZE')/(2**20*(t-last[0])) if last else 0; last=(t,sw)
        count=count+1 if psi>=3 or avail<5120 or rate>=100 else 0
        print(json.dumps(dict(t=time.time(),psi_full_avg10=psi,avail_MiB=int(avail),swap_MiB_s=round(rate,2),bad_samples=count)),file=f)
        if count>=4 or (count>=2 and (psi>=10 or avail<3072)):
            print('protective shutdown: stopping exclusive nested lab and #6 unit only',file=f)
            try: sp.run([here.parent/'2/lab.sh','ssh','systemctl stop bay6-driver; systemctl poweroff'],timeout=8)
            except sp.TimeoutExpired: pass
            try: signal.pidfd_send_signal(fd,signal.SIGTERM)
            except ProcessLookupError: pass
            break
        time.sleep(2)
