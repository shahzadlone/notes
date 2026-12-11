#!/usr/bin/env python3
"""Run from L1, after booting the named slots. First answers, simultaneous alive check, then private Herdr stop."""
import concurrent.futures as cf,json,os,shlex,subprocess,sys,threading,time
from pathlib import Path
common=Path('/root/bay/common'); sys.path.insert(0,str(common)); from cohort import run
n,phase,tag=sys.argv[1:4]; slots=list(map(int,sys.argv[4:])) or list(range(1,26))
assert n in ('2','7') and phase in ('first','continued','restored') and all(1<=s<=50 for s in slots)
root=Path('/var/lib/bay'+n); result=root/'results'/tag; result.mkdir(parents=True,exist_ok=False); remote=str(common/'remote.sh'); os.environ['BENCH_HERDR']=str(common/'herdr')
def capture(slot,*cmd,timeout=45):
    p=subprocess.run([remote,n,str(slot),*cmd],text=True,capture_output=True,timeout=timeout)
    if p.returncode: raise RuntimeError(f'{slot}: {p.stderr[-600:]}')
    return p.stdout.strip()
entries=[]
for i in slots:
    args=[remote,n,str(i),'--tty','/opt/bay/slot.sh',phase,str(i),'10.77.'+n+'.1']; entries.append(dict(slot=i,cwd=str(root),command='exec '+shlex.join(args),proof_file=str(result/f'{i}.ok')))
(result/'manifest.json').write_text(json.dumps(entries,indent=2)+'\n'); errors={}
def watch():
    with cf.ThreadPoolExecutor(len(slots)) as pool:
        futs={pool.submit(capture,i,'python3','/opt/bay/proof.py',str(i),phase,timeout=310):i for i in slots}; count=0
        for f in cf.as_completed(futs):
            slot=futs[f]
            try:
                record=json.loads(f.result()); assert record['phase']==phase and record['slot']==slot; (result/f'{slot}.json').write_text(json.dumps(record)+'\n'); count+=1
                if count<len(slots): (result/f'{slot}.ok').touch(); continue
                # Keep the last terminal open until we have checked every active project's foreground cwd.
                def living(i):
                    cmd=f'''python3 -c 'import glob,os; paths=glob.glob("/proc/[0-9]*"); print(" ".join(p.split("/")[-1] for p in paths if os.path.realpath(p+"/exe")=="/opt/bay/omp" and os.path.realpath(p+"/cwd")=="/work/defradb{i}"))' '''
                    record=capture(i,f'cd /work/defradb{i} && test "$(tail -1 Cargo.toml)" = "# disposable trial slot {i}" && test "$(cat bay-note.txt)" = "bay note slot {i}" && {cmd}',timeout=30)
                    return (i,record)
                begin=time.time(); live=dict(pool.map(living,slots)); crossing=time.time(); again=dict(pool.map(living,slots)); stable=sum(bool(set(live[i].split()) & set(again[i].split())) for i in slots); (result/'live.json').write_text(json.dumps({'started':begin,'common_instant':crossing,'finished':time.time(),'pids_before':live,'pids_after':again,'stable_live_projects':stable})+'\n'); (result/f'{slot}.ok').touch()
            except Exception as e: errors[slot]=str(e)
    (result/'observer-errors.json').write_text(json.dumps(errors,indent=2)+'\n')
t=threading.Thread(target=watch); t.start(); summary=run(result/'herdr',entries,325); t.join(); print(json.dumps({k:v for k,v in summary.items() if k!='per_slot'}),flush=True)
raise SystemExit(int(summary['observed']!=len(slots) or bool(errors)))
