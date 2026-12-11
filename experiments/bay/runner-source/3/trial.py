#!/usr/bin/env python3
"""Run under an owned systemd unit. Check guest identity/transcripts independently of Herdr paint."""
import concurrent.futures as cf
import json, os, shlex, signal, statistics, subprocess as sp, sys, time
from pathlib import Path

b = int(sys.argv[1]); assert b in (3,5)
exp = Path(__file__).resolve().parents[1]; out = exp / str(b); raw = out/'observations'; raw.mkdir(exist_ok=True)
backend = exp/'3/backend.sh'; epoch = time.monotonic(); writer = (raw/'timings.jsonl').open('a', buffering=1)
phase = 'old'; model = None; alive = set(); cg = Path('/sys/fs/cgroup') / Path('/proc/self/cgroup').read_text().strip().split('::')[-1].lstrip('/')
assert int((cg/'memory.max').read_text()) <= 19 * 1024**3, 'run in lab cgroup'

def note(**data):
    writer.write(json.dumps({'elapsed':round(time.monotonic()-epoch,3), **data})+'\n')

def vital(tag):
    obj={'phase':phase, 'tag':tag, 'alive':len(alive), 'at':time.time()}
    for f in ['memory.current','memory.peak','memory.events','memory.stat','memory.swap.current','cpu.stat','io.stat','pids.current']:
        obj[f]=(cg/f).read_text().strip() if (cg/f).exists() else None
    obj['meminfo']=Path('/proc/meminfo').read_text(); obj['load']=Path('/proc/loadavg').read_text().strip()
    with (raw/'vitals.jsonl').open('a') as fp: print(json.dumps(obj),file=fp)

def run(slot, action, *args, timeout=180, required=True, output=False):
    cmd=[str(backend),str(b),phase,action,str(slot),*map(str,args)]
    start=time.monotonic(); path=raw/f'{phase}-{slot}-{action}.log'
    with path.open('ab') as log:
        log.write(('$ '+shlex.join(cmd)+'\n').encode()); log.flush()
        p=sp.run(cmd, stdout=sp.PIPE if output else log, stderr=log,timeout=timeout)
        if output: log.write(p.stdout)
    note(slot=slot,phase=phase,action=action,seconds=round(time.monotonic()-start,3),returncode=p.returncode,log=path.name)
    if p.returncode and required: raise RuntimeError(f'{slot} {action}: {path}')
    if not p.returncode:
        if action in {'create','start','import'}: alive.add(slot)
        if action=='stop': alive.discard(slot)
    return p.stdout if output else p.returncode

def pool(fn, slots, n=2):
    with cf.ThreadPoolExecutor(n) as ex: return list(ex.map(fn,slots))

def headroom():
    mem=dict(line.split(':',1) for line in Path('/proc/meminfo').read_text().splitlines())
    return int(mem['MemAvailable'].split()[0])*1024

def checkpoint(slot, stage):
    run(slot, 'exec','/usr/local/bin/inside','verify',slot,b)
    cmd='find "$HOME/.omp/agent/sessions" -type f -name "*.jsonl" | while IFS= read -r f; do printf "\\n***FILE:%s\\n" "$f"; cat "$f"; done'
    rows=run(slot,'exec','sh','-c',cmd,output=True).decode(errors='replace')
    (raw/f'{stage}-{slot}-transcript.txt').write_text(rows)
    ids=[]; roles=[]; ans=[]; problems=[]
    for line in rows.splitlines():
        try: rec=json.loads(line)
        except ValueError: continue
        if rec.get('type')=='session': ids.append(rec.get('id'))
        if rec.get('type')=='message':
            msg=rec['message']; roles.append(msg.get('role'))
            if msg.get('role')=='assistant':
                ans.append(msg.get('content')); problems.append(msg.get('errorMessage'))
    note(slot=slot,phase=phase,stage=stage,session_ids=ids,roles=roles,assistant_content=ans,assistant_errors=problems)

def start(slot):
    if headroom()<5*1024**3: raise RuntimeError('host below required 5 GiB available reserve')
    run(slot,'start'); run(slot,'bridge')

def cohort(stage, slots):
    global phase
    spec=[]; turns={'fresh':1,'continue':2,'migrated':3}[stage]
    for slot in slots:
        cmd=shlex.join([str(backend),str(b),phase,'interact',str(slot),stage]); expected='2021' if stage!='continue' else f'bay-{b}-{slot}'
        delay=f'sleep {(slot-1)*3}; ' if b==5 else ''
        spec.append(dict(slot=slot,cwd=str(out),command=delay+'exec '+cmd,answer=expected,turns=turns,transcripts=str(raw/f'{stage}-live-{slot}.jsonl')))
    manifest=raw/f'{stage}.json'; manifest.write_text(json.dumps(spec,indent=2))
    vital(stage+'-before-herdr'); begin=time.monotonic()
    cmd=[sys.executable,str(exp/'cohort.py'),str(raw/(stage+'-herdr')),str(manifest)]
    with (raw/f'{stage}-cohort.log').open('w') as f:
        print('$ '+shlex.join(cmd),file=f,flush=True)
        proc=sp.Popen(cmd,stdout=f,stderr=f,env={**os.environ,'TMPDIR':'/tmp'}); pending=set(slots)
        def observe(i):
            cmd='f=$(ls -t "$HOME"/.omp/agent/sessions/*/*.jsonl 2>/dev/null | head -1); test -n "$f" && cat "$f"'
            data=run(i,'exec','sh','-c',cmd,output=True,required=False,timeout=12)
            rows=[]
            for line in data.splitlines():
                try: rows.append(json.loads(line))
                except ValueError: pass
            replies=[r['message'] for r in rows if r.get('type')=='message' and r['message'].get('role')=='assistant' and r['message'].get('stopReason') not in ('error','aborted')]
            if len(replies)<turns: return None
            live=run(i,'exec','sh','-c','for p in /proc/[0-9]*; do e=$(readlink "$p/exe") || continue; case "$e" in */omp) printf "%s %s %s\\n" "$p" "$e" "$(readlink "$p/cwd")";; esac; done',output=True,required=False)
            (raw/f'{stage}-{i}-live-cwds.txt').write_bytes(live)
            proof=raw/f'{stage}-live-{i}.jsonl'; temp=proof.with_suffix('.tmp')
            temp.write_text(''.join(json.dumps(r)+'\n' for r in rows)); temp.replace(proof); return i
        while proc.poll() is None and pending:
            pending.difference_update(pool(observe,sorted(pending),n=4))
            if pending: time.sleep(2)
        proc.wait(timeout=240)
    note(stage=stage,cohort_exit=proc.returncode,seconds=round(time.monotonic()-begin,3)); vital(stage+'-after-herdr')
    pool(lambda i:checkpoint(i,stage),slots)

def enroll(slot):
    run(slot,'create'); run(slot,'init'); run(slot,'exec','/usr/local/bin/inside','verify',slot,b); run(slot,'stop')

def restore(slot):
    run(slot,'import'); run(slot,'exec','/usr/local/bin/inside','verify',slot,b); run(slot,'stop')

guard=sp.Popen([sys.executable,str(exp/'3/guard.py'),str(raw/'pressure.jsonl')])
try:
    vital('baseline'); assert headroom()>5*1024**3
    if b==3:
        model=sp.Popen([backend,'3','old','model','0']); sock=out/'model.sock'
        for _ in range(100):
            if sock.is_socket(): break
            if model.poll() is not None: raise RuntimeError('model bridge exited')
            time.sleep(.05)
    slots=list(range(1,51))
    if (out/'reuse-enrolled').exists():
        completed={r['slot'] for line in (raw/'timings.jsonl').read_text().splitlines() if (r:=json.loads(line)).get('action')=='init' and r.get('returncode')==0}
        pool(enroll,[i for i in slots if i not in completed]); vital('50-stopped')
    else:
        run(0,'template',timeout=240)
        run(0,'create'); run(0,'init'); run(0,'bridge'); vital('pilot-boot')
        run(0,'exec','/usr/local/bin/inside','print',0,b,timeout=135,required=False)
        if b==3: run(0,'stats',required=False)
        run(0,'exec','sh','-ec','cat /proc/meminfo /proc/net/route; test ! -S /var/run/docker.sock; test ! -e "$1"; ls -a "$HOME/.omp/agent"', 'sh',str(out/'observations/units.txt'))
        checkpoint(0,'pilot'); vital('pilot-agent'); run(0,'stop'); run(0,'rm')
        pool(enroll,slots); vital('50-stopped')
    for name in (out/'m',) if b==3 else (out/'h5/.terra',):
        if name.is_dir(): note(storage=str(name),phase='enrolled',allocated=sp.check_output(['du','-sB1',name],text=True).split()[0],apparent=sp.check_output(['du','-sb',name],text=True).split()[0])
    # 25 x small pre-sized VMs, not 25 default 4 GiB guests. Retain a hard unit cap and host reserve throughout.
    active=[]
    for slot in slots[:25]:
        if headroom()<5*1024**3: note(capacity_gate='MemAvailable below 5 GiB',at_slot=slot); break
        start(slot); active.append(slot)
    vital('cohort-boot'); cohort('fresh',active); pool(lambda i:run(i,'stop'),active); vital('fresh-stopped')
    pool(start,active); cohort('continue',active); pool(lambda i:run(i,'stop'),active); vital('continued-stopped')
    pool(lambda i:run(i,'export',timeout=360),slots); vital('exported')
    phase='new'; run(0,'empty')
    need_import=slots
    if b==3:
        model.terminate(); model.wait(timeout=5)
        model=sp.Popen([backend,'3','new','model','0'])
        for _ in range(100):
            if (out/'new/model.sock').is_socket(): break
            if model.poll() is not None: raise RuntimeError('destination model bridge exited')
            time.sleep(.05)
        rc=run(1,'import',required=False)
        if rc: run(0,'image',timeout=240)
        else:
            run(1,'exec','/usr/local/bin/inside','verify',1,b); run(1,'stop'); need_import=slots[1:]
    pool(restore,need_import); vital('50-restored-stopped')
    pool(start,active); cohort('migrated',active); pool(lambda i:run(i,'stop'),active); vital('migrated-stopped')
finally:
    for slot in sorted(alive): run(slot,'stop',required=False)
    run(0,'list',required=False); vital('shutdown')
    if model:
        model.terminate(); model.wait(timeout=5)
    guard.terminate(); guard.wait(timeout=5)
    writer.close()
