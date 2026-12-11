#!/usr/bin/env python3
"""Sample only the private QEMU and host-wide counters. Shutdown this lab on sustained pressure."""
import csv,os,sys,time,subprocess
from pathlib import Path
base=Path(__file__).resolve().parents[1]; pid=int((base/'.lab/nested/seed/qemu.pid').read_text()); d=Path(f'/proc/{pid}'); assert 'bay-project-lab' in (d/'cmdline').read_bytes().decode(errors='replace'); output=Path(sys.argv[1]); trigger=0; deadline=time.monotonic()+int(sys.argv[2]); starttime=(d/'stat').read_text().split()[21]
def vals(p): return {k:int(v.split()[0]) for k,v in (line.split(':',1) for line in p.read_text().splitlines() if ':' in line) if v.strip() and v.split()[0].isdigit()}
with output.open('x') as f:
    w=csv.writer(f); w.writerow(['epoch','host_available_kib','host_swap_used_kib','qemu_rss_kib','qemu_cpu_ticks','host_pswpin_pages','host_pswpout_pages','psi_full_avg10'])
    while d.exists() and time.monotonic()<deadline:
        try: s=(d/'stat').read_text().split(); assert s[21]==starttime; v=vals(d/'status'); m=vals(Path('/proc/meminfo')); vm=dict(l.split() for l in Path('/proc/vmstat').read_text().splitlines()); pressure=float(Path('/proc/pressure/memory').read_text().split('full avg10=')[1].split()[0]); w.writerow([round(time.time(),3),m['MemAvailable'],m['SwapTotal']-m['SwapFree'],v['VmRSS'],int(s[13])+int(s[14]),vm['pswpin'],vm['pswpout'],pressure]); f.flush()
        except (FileNotFoundError,KeyError): break  # proc fields disappear as owned QEMU becomes a zombie
        trigger=trigger+1 if m['MemAvailable']<5*1024**2 or pressure>3 else 0
        if trigger>=4:
            print('Admission guard: sustained <5GiB host availability or >3% full memory pressure; powering off owned lab.',flush=True); subprocess.run([str(base/'2/lab.sh'),'stop'],timeout=18); break
        time.sleep(2)
