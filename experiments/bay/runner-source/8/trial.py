"""Launch exactly 25 owned QEMU children; perform a single measured stage, then stop all."""
import concurrent.futures as cf
import json
import os
import shlex
import subprocess as sp
import sys
import threading
import time
from pathlib import Path

ROOT = Path('/root/bay/nix8'); assert ROOT.samefile('.') and os.environ['NIX8_GO']=='8'
sys.path.insert(0,'/root/bay/common'); import cohort
stage, runner = sys.argv[1:3]; assert stage in ('first','continued','migrated') and runner.startswith('/nix/store/')
new = stage=='migrated'; base = ROOT/('new/instances' if new else 'origin'); keys = ROOT/('new/ssh' if new else 'ssh')
out = ROOT/'evidence'/stage; out.mkdir(); captures=out/'captures'; captures.mkdir()
slots = list(range(1,26)); live={}; starts={}; readiness={}
first_sweep=threading.Barrier(25,timeout=180); second_sweep=threading.Barrier(25,timeout=30)
def save(file,value):
    (out/file).write_text(json.dumps(value,indent=2)+'\n')
def available():
    return int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))//1024

def memory_budget():
    mi=dict((s.split(':')[0],int(s.split()[1])//1024) for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith(('MemAvailable:', 'MemTotal:')))
    return {'available_mib':mi['MemAvailable'],'total_mib':mi['MemTotal'],'required_mib':25*(512+32)+768}

def cgroup():
    cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::')[-1].lstrip('/')
    return {k:(cg/k).read_text().strip() for k in ('cpu.stat','memory.current','memory.peak','memory.events','io.stat','pids.peak') if (cg/k).exists()}

def ssh(i, flags=()):
    return ['ssh','-F','/dev/null','-i',str(keys/'controller'),'-o',f'UserKnownHostsFile={keys}/known_hosts','-o','GlobalKnownHostsFile=/dev/null','-o','StrictHostKeyChecking=yes','-o','BatchMode=yes','-o','IdentitiesOnly=yes','-o','ForwardAgent=no','-o','ConnectTimeout=3','-o','LogLevel=ERROR','-p',str(30800+i),*flags,'bench@127.0.0.1']

def boot(i):
    d=base/f'{i:02}'; sock=d/'control.sock'; assert d.is_dir() and not sock.exists()
    starts[i]=time.monotonic(); net=f'user,id=n0,restrict=on,ipv6=off,hostfwd=tcp:127.0.0.1:{30800+i}-10.0.2.15:22'
    with (out/f'console-{i:02}.log').open('wb') as log:
        proc=sp.Popen(['setpriv','--reuid=nobody','--regid=nogroup','--groups','kvm',runner+'/bin/microvm-run','-netdev',net,'-device','virtio-net-device,netdev=n0'],cwd=d,stdin=sp.DEVNULL,stdout=log,stderr=sp.STDOUT)
    live[i]=proc
    deadline=starts[i]+160
    while time.monotonic()<deadline:
        if proc.poll() is not None: raise RuntimeError(f'guest {i} exited {proc.returncode}; see console')
        probe=sp.run([*ssh(i),'cat /proc/sys/kernel/random/boot_id'],capture_output=True,text=True,timeout=8)
        if probe.returncode==0:
            readiness[i]={'pid':proc.pid,'boot_id':probe.stdout.strip(),'ready_seconds':round(time.monotonic()-starts[i],3)}; return
        time.sleep(.5)
    raise TimeoutError(f'guest {i} failed SSH readiness')

def stop(i):
    p=live[i]; cleanup={'pid':p.pid,'already_exited':p.poll() is not None}
    if p.poll() is None:
        try:
            r=sp.run([runner+'/bin/microvm-shutdown'],cwd=base/f'{i:02}',capture_output=True,timeout=55,text=True); cleanup['shutdown_status']=r.returncode; p.wait(timeout=12)
        except sp.TimeoutExpired:
            cleanup['forced']=True; p.terminate()
            try: p.wait(timeout=10)
            except sp.TimeoutExpired: p.kill(); p.wait(timeout=8)
    cleanup['exit']=p.returncode; cleanup['socket_removed']=not (base/f'{i:02}'/'control.sock').exists(); return i,cleanup

def prove(i):
    log=out/f'proof-{i:02}.err'; remote=f'python3 /payload/inside.py prove {i} {stage}'
    with log.open('w') as errors:
        proc=sp.run([*ssh(i),remote],stderr=errors,stdout=sp.PIPE,text=True,timeout=260,check=True)
    data=json.loads(proc.stdout); contents=data.pop('transcript'); temp=captures/f'{i}.tmp'; temp.write_text(contents)
    if stage=='migrated':
        # Only slot 25 holds its evidence back from Herdr until both sweeps finish.
        # Every same-boot, same-PID agent exists on both sides of one common instant.
        if i!=25: temp.replace(captures/f'{i}.jsonl')
        data['before_barrier_ns']=time.monotonic_ns(); first_sweep.wait()
        with log.open('a') as errors:
            again=json.loads(sp.check_output([*ssh(i),remote],stderr=errors,text=True,timeout=25))
        assert again['boot_id']==data['boot_id'] and set(again['live']).intersection(data['live'])
        data['second_live']=again['live']; data['after_barrier_ns']=time.monotonic_ns(); second_sweep.wait()
    if temp.exists(): temp.replace(captures/f'{i}.jsonl')
    return i,data

budget=memory_budget()
save('preflight.json',{**budget,'runner':runner,'stage':stage,'utc':time.time(),'cgroup_start':cgroup()})
if budget['available_mib']<budget['required_mib']: raise SystemExit(f'insufficient safe outer memory before launch: {budget}')
os.environ['BENCH_HERDR']='/root/bay/common/herdr'
begin=time.monotonic(); errors=[]
try:
    with cf.ThreadPoolExecutor(2) as pool: list(pool.map(boot,slots))
    assert len({r['boot_id'] for r in readiness.values()})==25
    manifest=[]; turns=('first','continued','migrated').index(stage)+1
    for i in slots:
        flags=['-tt','-o','ExitOnForwardFailure=yes','-R','127.0.0.1:28746:127.0.0.1:28746']; remote=f'exec python3 /payload/inside.py start {i} {stage}'
        manifest.append(dict(slot=i,cwd=str(base/f'{i:02}'),command='exec '+shlex.join([*ssh(i,flags),remote]),answer='2021',transcripts=str(captures/f'{i}.jsonl'),turns=turns,turn_marker=f'nix8-{i:02}-{stage}'))
    save('manifest.json',manifest)
    with cf.ThreadPoolExecutor(25) as pool:
        futures=[pool.submit(prove,i) for i in slots]; result=cohort.run(out/'herdr',manifest,240); proofs={}
        for f in cf.as_completed(futures):
            try:
                i,data=f.result(); proofs[i]=data
            except Exception as exc: errors.append(str(exc))
    save('verified.json',proofs)
    assert not result['error'] and len(proofs)==result['observed']==25, (result['error'],len(proofs),result['observed'],errors)
    assert len({p['id'] for p in proofs.values()})==25
    for i,p in proofs.items():
        assert p['head']=='9ec3af48c07d655bb974ca1f13e332ce1df5bcb3' and p['note']==f'nix8-{i:02}' and 'MM README.md' in p['status'] and '?? .bench-note' in p['status']
        assert p['boot_id']==readiness[i]['boot_id']
    if stage!='first':
        original=json.loads((ROOT/'evidence/first/verified.json').read_text()); fields=('id','head','status','index','dirty','note','path'); assert all(all(p[k]==original[str(i)][k] for k in fields) and p['boot_id']!=original[str(i)]['boot_id'] for i,p in proofs.items())
finally:
    save('ready.json',readiness); save('stage-errors.json',errors)
    with cf.ThreadPoolExecutor(25) as pool: stopped=dict(pool.map(stop,list(live)))
    save('cgroup-end.json',cgroup())
    save('shutdown.json',stopped); save('elapsed.json',{'wall_seconds':time.monotonic()-begin,'outer_available_mib':available()})
    if any(p.get('forced') or p.get('already_exited') or not p['socket_removed'] or p['exit']!=0 for p in stopped.values()): raise RuntimeError('unclean shutdown; refuse cold export')
