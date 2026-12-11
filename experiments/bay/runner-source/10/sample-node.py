"""Sample and protect only the #10 QEMU. PSI and swap activity are whole-laptop safety signals, not guest attribution."""
import json, os, select, signal, sys, time
from pathlib import Path

pid=int(sys.argv[1]); node=Path(sys.argv[2]).resolve(); p=Path('/proc')/str(pid); fd=os.pidfd_open(pid); cmd=(p/'cmdline').read_bytes().split(b'\0')
assert any(v.startswith(f'file={node}/root.qcow2,'.encode()) for v in cmd) and any(v.startswith(b'cube10-') for v in cmd)
stat=(p/'stat').read_text().rsplit(')',1)[1].split(); identity=stat[19]; poll=select.poll(); poll.register(fd,select.POLLIN); last=None; since=None

def fields(file,keys): return {k:int(v.strip().split()[0]) for k,v in (l.split(':',1) for l in file.read_text().splitlines()) if k in keys}
try:
    while True:
        stats=(p/'stat').read_text().rsplit(')',1)[1].split()
        if stats[19]!=identity or stats[0]=='Z': break
        now=time.monotonic(); status=fields(p/'status',('VmRSS','VmHWM','VmSwap','Threads')); io={k:int(v) for k,v in (l.split(':',1) for l in (p/'io').read_text().splitlines())}; host=fields(Path('/proc/meminfo'),('MemAvailable','SwapFree','SwapTotal')); vm={k:int(v) for k,v in (l.split() for l in Path('/proc/vmstat').read_text().splitlines()) if k in ('pswpin','pswpout')}; psi=float(Path('/proc/pressure/memory').read_text().split('full avg10=')[1].split()[0]); pages=sum(vm.values()); rate=0 if last is None else (pages-last[1])*os.sysconf('SC_PAGE_SIZE')/(now-last[0])/2**20; last=(now,pages)
        disks={f.name:{'bytes':f.stat().st_size,'allocated':f.stat().st_blocks*512} for f in (node/'root.qcow2',node/'xfs.qcow2')}; reason='';
        if psi>=6: reason='full memory PSI avg10 >=6%'
        elif rate>=40: reason='swap in+out >=40 MiB/s'
        elif host['MemAvailable']<=4*1024**2: reason='host available <=4 GiB'
        if reason: since=now if since is None else since
        else: since=None
        tripped=since is not None and now-since>=3; print(json.dumps(dict(utc=time.time(),monotonic=now,pid=pid,cpu_sec=(int(stats[11])+int(stats[12]))/os.sysconf('SC_CLK_TCK'),status=status,io=io,host=host,disks=disks,swap_pages=vm,swap_io_MiB_s=rate,psi_full_avg10=psi,guard=reason if tripped else None)),flush=True)
        if tripped:
            print(f'Cube outer resource gate: {reason} sustained >=3s; sending TERM only to verified #10 QEMU via pidfd',file=sys.stderr,flush=True); signal.pidfd_send_signal(fd,signal.SIGTERM)
            if not poll.poll(8000): signal.pidfd_send_signal(fd,signal.SIGKILL)
            if not poll.poll(10000): raise SystemExit('Guard could not confirm QEMU exit')
            raise SystemExit(75)
        if poll.poll(1000): break
except (FileNotFoundError,ProcessLookupError): pass
finally: os.close(fd)
