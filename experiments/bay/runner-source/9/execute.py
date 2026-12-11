"""Local-only measured #9. Run with --go-after-8 only upon explicit release by Main."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import time

import signal
import threading
import select
HERE=Path(__file__).resolve().parent; LAB=HERE.parent/'2/lab.sh'; BASE=HERE.parent/'.lab/nested'; REMOTE='/root/bay/e9'
ARTIFACTS=['backend.sh','trial.py','guest.py','panel.py','wheels.sha256','firecracker.sha256','artifacts.sha256','private/wheels','private/bin/firecracker','private/installer/.env','private/installer/compose.yaml','private/artifacts','private/images']


def remote(cmd,**kw):return subprocess.run([LAB,'ssh',cmd],check=True,**kw)


def identity():
    pid=int((BASE/'seed/qemu.pid').read_text()); p=Path('/proc')/str(pid); cmd=(p/'cmdline').read_bytes().split(b'\0')
    exe=(p/'exe').resolve(); assert exe==(BASE/'root/usr/bin/qemu-system-x86_64').resolve() and b'bay-project-lab' in cmd and b'cloud/lab.qcow2' in b' '.join(cmd)
    return p


def sample(p):
    mi={k:int(v.split()[0]) for k,v in (line.split(':',1) for line in Path('/proc/meminfo').read_text().splitlines())}
    stat=(p/'stat').read_text().rsplit(')',1)[1].split(); status=(p/'status').read_text().splitlines(); rss=int(next(l.split()[1] for l in status if l.startswith('VmRSS:')))
    io=dict(line.split(': ') for line in (p/'io').read_text().splitlines()); pressure=Path('/proc/pressure/memory').read_text().splitlines()
    vm={k:int(v) for k,v in (l.split() for l in Path('/proc/vmstat').read_text().splitlines()) if k in ('pswpin','pswpout')}
    return dict(unix=time.time(),host_available_kib=mi['MemAvailable'],host_swap_used_kib=mi['SwapTotal']-mi['SwapFree'],host_swapin_pages=vm['pswpin'],host_swapout_pages=vm['pswpout'],qemu_rss_kib=rss,qemu_user_ticks=int(stat[11]),qemu_sys_ticks=int(stat[12]),qemu_rbytes=int(io['read_bytes']),qemu_wbytes=int(io['write_bytes']),host_full_psi10=float(pressure[1].split()[1].split('=')[1]),host_disk_bytes=shutil.disk_usage(HERE).free)


def stage(recover):
    marker='e9-'+hashlib.sha256((HERE/'installer.sha256').read_bytes()).hexdigest()
    gate=f'test -f {REMOTE}/owns-stack && test ! -d {REMOTE}/origin/run' if recover else f'test ! -e {REMOTE}/owns-stack'
    existing=remote(f'test "$(hostname)" = bay-lab && if test -e {REMOTE}; then test "$(cat {REMOTE}/owner)" = {marker} && {gate} && test -f {REMOTE}/private/images/catalog.tsv && echo owned; else umask 077 && mkdir {REMOTE} && echo {marker} >{REMOTE}/owner; fi',capture_output=True,text=True).stdout.strip()
    files=ARTIFACTS[:4] if existing=='owned' else ARTIFACTS
    with subprocess.Popen(['tar','-C',HERE,'-cf','-',*files],stdout=subprocess.PIPE) as source:
        remote(f'test "$(cat {REMOTE}/owner)" = {marker} && cd {REMOTE} && umask 077 && tar -xf -',stdin=source.stdout); source.stdout.close(); assert source.wait()==0
    if not recover:remote(f'cd {REMOTE} && E9_AUTHORIZED=after-8 ./backend.sh stage origin')


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--go-after-8',action='store_true',required=True); parser.add_argument('--shape',choices=['full512','pilot384','pilot512','pilot768','full384'],default='full512'); parser.add_argument('--recover-pilot-start',action='store_true');args=parser.parse_args();os.umask(0o077)
    if args.recover_pilot_start and not args.shape.startswith('pilot'):parser.error('recovery applies only to interrupted pilot provisioning')
    p=identity(); evidence=HERE/'private'/('attempt-'+str(time.time_ns())); evidence.mkdir(); context=sample(p)
    available=int(remote("awk '/MemTotal:/ {print $2}' /proc/meminfo",capture_output=True,text=True).stdout)
    (evidence/'baseline.json').write_text(json.dumps(dict(context,guest_memtotal_kib=available),indent=2))
    # Reclaimable RSS is counted once. Include QEMU overhead, leave >=5 GiB for other host users.
    pool_mib={'full512':12800,'full384':9600}.get(args.shape,2048)
    if context['host_available_kib']+context['qemu_rss_kib'] < available+int(5.5*1024*1024) or context['host_available_kib']<5*1024*1024 or available<(pool_mib+4096)*1024:
        raise SystemExit('capacity guard: cannot reserve 6,400 hugepages, control plane, and distinct host reserve')
    if context['host_full_psi10']>2:raise SystemExit('initial full-memory PSI already high')
    done=threading.Event(); state=['stage']; fd=os.pidfd_open(int(p.name))
    def watchdog():
        prev=context; consecutive=0
        with (evidence/'physical.csv').open('x',buffering=1) as out:
            w=csv.DictWriter(out,fieldnames=['phase','swap_traffic_MiB_s',*context]);w.writeheader()
            while not done.wait(1):
                try:row=sample(p)
                except FileNotFoundError:return
                rate=sum(row[k]-prev[k] for k in ('host_swapin_pages','host_swapout_pages'))*os.sysconf('SC_PAGE_SIZE')/2**20/max(.001,row['unix']-prev['unix'])
                prev=row;consecutive=consecutive+1 if rate>8 else 0
                w.writerow({'phase':state[0],'swap_traffic_MiB_s':rate,**row})
                if row['host_available_kib']<5*1024*1024 or row['host_full_psi10']>2 or consecutive>=3 or row['host_swap_used_kib']>context['host_swap_used_kib']+1024*1024:
                    (evidence/'emergency.json').write_text(json.dumps(dict(row,phase=state[0],swap_traffic_MiB_s=rate),indent=2))
                    # #8 has handed over exclusive use of this outer; releasing only
                    # the controller cgroup does not free KVM guest hugepages.
                    try:subprocess.run([LAB,'stop'],timeout=6,check=False,capture_output=True)
                    except subprocess.TimeoutExpired:pass
                    if not select.select([fd],[],[],6)[0]:signal.pidfd_send_signal(fd,signal.SIGTERM)
                    return
    guard=threading.Thread(target=watchdog);guard.start()
    try:perform(evidence,state,args.shape,args.recover_pilot_start)
    finally:
        try:
            if not (evidence/'emergency.json').exists() and args.shape!='pilot512':
                remote(f'if test -f {REMOTE}/backend.sh; then cd {REMOTE} && E9_AUTHORIZED=after-8 ./backend.sh finish origin; fi')
        finally:
            done.set();guard.join();os.close(fd)


def perform(evidence,state,shape,recover):
    stage(recover); remote("curl -fsS --max-time 3 http://127.0.0.1:28746/v1/models >/dev/null")
    with (evidence/'operator.jsonl').open('x',buffering=1) as out:
        def execphase(op,side,limit):
            cmd=f'cd {REMOTE} && systemd-run --quiet --wait --pipe --collect --unit=e9-{op}-{side} --working-directory={REMOTE} -p CPUQuota=700% -p TasksMax=4096 -p RuntimeMaxSec={limit} --setenv=E9_AUTHORIZED=after-8 --setenv=E9_SHAPE={shape} ./backend.sh {op} {side}'
            state[0]=f'{side}-{op}';started=time.time()
            with (evidence/f'{side}-{op}.log').open('x') as log:
                proc=subprocess.run([LAB,'ssh',cmd],stdout=log,stderr=subprocess.STDOUT,timeout=limit+30)
            print(json.dumps(dict(phase=state[0],started=started,finished=time.time(),rc=proc.returncode)),file=out)
            if proc.returncode:raise RuntimeError(f'{side}-{op} exited {proc.returncode}: {log.name}')
            if op=='run':remote(f'test -s {REMOTE}/{side}/run/completed.json')
        for side in ('origin','new'):
            try:
                execphase('recover' if recover and side=='origin' else 'start',side,1500); execphase('run',side,7200)
                if side=='origin':
                    # Persist the checked cold export before stopping any control-plane service.
                    remote(f'cd {REMOTE} && test ! -e new && mkdir -m 700 new && cp -a --reflink=auto origin/exports new/exports')
                    dest=(evidence/'pilot-new') if shape.startswith('pilot') else (HERE/'new');dest.mkdir()
                    with subprocess.Popen([LAB,'ssh',f'cd {REMOTE}/new && tar -cf - exports'],stdout=subprocess.PIPE) as proc:
                        subprocess.run(['tar','-C',dest,'-xf','-'],stdin=proc.stdout,check=True);proc.stdout.close();assert proc.wait()==0
            finally:
                if (evidence/'emergency.json').exists():raise RuntimeError('physical pressure guard powered down the dedicated outer; stack cleanup not verified')
                with (evidence/f'{side}-evidence.tgz').open('wb') as f:
                    remote(f'cd {REMOTE} && if test -d {side}/run; then tar -czf - {side}/run; fi',stdout=f)
                owns=remote(f'if test -e {REMOTE}/owns-stack; then cut -d" " -f1 {REMOTE}/owns-stack; fi',text=True,capture_output=True).stdout.strip()
                if owns==f'e9{side}' and not (side=='new' and shape=='pilot512'):
                    execphase('stop',side,360)
    print('Finished; private evidence:',evidence)

if __name__=='__main__':main()
