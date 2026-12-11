"""Personal host: read-only global counters. Stop only named #8 units in the disposable lab."""
import json
import os
import subprocess as sp
import time
from pathlib import Path

lab='../2/lab.sh'; unit='bay-nix8-controller'; page=os.sysconf('SC_PAGE_SIZE')

def sample():
    mem=int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))/1024
    psi=float(next(l.split()[1].split('=')[1] for l in Path('/proc/pressure/memory').read_text().splitlines() if l.startswith('full ')))
    swap=sum(int(l.split()[1]) for l in Path('/proc/vmstat').read_text().splitlines() if l.startswith(('pswpin ','pswpout ')))
    return time.monotonic(),mem,psi,swap

def stop_owned():
    return sp.run([lab,'ssh',"for u in bay-nix8-copy bay-nix8-first bay-nix8-continued bay-nix8-migrated bay-nix8-controller; do if systemctl is-active --quiet \"$u.service\"; then systemctl kill --kill-whom=all --signal=KILL \"$u.service\"; fi; done"],timeout=30).returncode

start,mem,psi,swap=sample()
entry=os.environ.get('NIX8_ENTRY','run.sh'); assert entry in ('run.sh','recover.sh','remaining.sh first','remaining.sh continued','remaining.sh migrated')
tag=str(time.time_ns()) if entry!='run.sh' else ''
tag=('-'+tag) if tag else ''
with open(f'host-pressure{tag}.jsonl','x',buffering=1) as monitor, open(f'execution{tag}.log','x') as output:
    def emit(**fields): print(json.dumps(dict(utc=time.time(),**fields)),file=monitor)
    emit(initial_mib=mem,full_avg10=psi)
    if mem<5120 or psi>=5: raise SystemExit('Host pressure unsafe before build/launch; see host-pressure.jsonl')
    command='cd /root/bay/nix8; exec systemd-run --pipe --wait --collect --unit=bay-nix8-controller -p KillMode=control-group --working-directory="$PWD" --setenv=NIX8_GO=8 ./'+entry
    runner=sp.Popen([lab,'ssh',command],stdout=output,stderr=sp.STDOUT)
    consecutive=0; last=start; last_swap=swap
    try:
        while True:
            try: rc=runner.wait(timeout=2); break
            except sp.TimeoutExpired: pass
            now,mem,psi,swap=sample(); rate=(swap-last_swap)*page/(now-last)/2**20; last,last_swap=now,swap
            stressed=(mem<5120 or psi>=5 or rate>=32); consecutive=consecutive+1 if stressed else 0
            emit(t=round(now-start,2),available_mib=round(mem,1),full_avg10=psi,swap_io_mib_s=round(rate,2),stressed=consecutive)
            if mem<3072 or consecutive>=3:
                rc=stop_owned(); emit(stopped_for_pressure=True,remote_stop_exit=rc); runner.wait(timeout=30); raise SystemExit(75)
    except BaseException:
        if runner.poll() is None: stop_owned(); runner.wait(timeout=30)
        raise
    emit(controller_exit=rc); raise SystemExit(rc)
