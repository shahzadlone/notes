#!/usr/bin/env python3
"""Inside disposable QEMU guest, as bay6. Distinct source/destination launch registries."""
import concurrent.futures as cf
import glob, json, os, shlex, shutil, subprocess as sp, sys, time
from pathlib import Path
base=Path('/srv/bay6'); old=base/'old'; new=base/'new'; out=old/'evidence'; out.mkdir(exist_ok=True)
exe=str(base/'agents-sandbox'); rev='9ec3af48c07d655bb974ca1f13e332ce1df5bcb3'; phase=old
attempt=str(int(time.time()))

def env(p):
    h=p/'home'; return dict(HOME=str(h),PATH='/usr/local/bin:/usr/bin:/bin',LANG='C.UTF-8',XDG_CONFIG_HOME=str(h/'.config'),XDG_STATE_HOME=str(h/'.local/state'),XDG_DATA_HOME=str(h/'.local/share'),XDG_CACHE_HOME=str(h/'.cache'),AGENTS_SANDBOX_PROVISION_HOST_CONFIG='false')

def repo(i): return phase/'projects'/f'defradb{i}'
def run(cmd, cwd, log, check=True, timeout=600):
    t=time.monotonic()
    with (out/(log+'.log')).open('ab') as f:
        f.write(('$ cd '+shlex.quote(str(cwd))+' && '+shlex.join(list(map(str,cmd)))+'\n').encode()); f.flush(); p=sp.run(cmd,cwd=cwd,env=env(phase),stdout=f,stderr=f,timeout=timeout)
    with (out/'times.jsonl').open('a') as f: print(json.dumps(dict(stage=phase.name,log=log,rc=p.returncode,seconds=round(time.monotonic()-t,3))),file=f)
    if check and p.returncode: raise RuntimeError(f'{log} returned {p.returncode}')
    return p.returncode

def clone(i):
    if not (repo(i)/'.git').exists(): run(['git','clone',str(base/'seed.bundle'),str(repo(i))],phase,'clone-'+str(i))
    run(['git','remote','set-url','origin','https://github.com/sourcenetwork/defradb.rs'],repo(i),'clone-'+str(i))
    assert sp.check_output(['git','rev-parse','HEAD'],cwd=repo(i)).decode().strip()==rev
    (repo(i)/'.bench-local').write_text(f'bay-6-{i}\n')

def a(i,verb,*args): return run([exe,verb,*args],repo(i),f'{phase.name}-{verb}-{i}',check=False)

def stop(i): return a(i,'stop','--agent','oh-my-pi')

def launch_args(i, stage):
    marker=f'bay-6-{attempt}-{i}-{stage}'
    opts=['--offline','--no-tools','--no-context-files','--no-rules','--no-extensions','--no-title','--no-skills','--no-lsp','--thinking','off','--model','bench/qwen','--system-prompt','Answer the user in one short sentence.']
    extra=['--continue'] if stage=='continued' else []
    if stage=='recovered': extra=['--resume','/workspace/.bay-import/'+next((repo(i)/'.bay-import').glob('*.jsonl')).name]
    prompt=f'Fixture {marker}. Cargo.toml says edition = "2021" and rust-version = "1.100". What is the edition? Reply only with the year.' if stage in ('first','fresh') else f'Fixture {marker}. What Rust edition did the first message describe? Reply only with the year.'
    return [exe,'run','--no-rebuild','--agent','oh-my-pi','--open-links=false','--notify','off','--',*opts,*extra,prompt]

def cohort(stage,slots):
    manifest=[]; turns={'first':1,'continued':2,'fresh':1,'recovered':3}[stage]
    for i in slots:
        gl=repo(i)/('.bay-import' if stage=='recovered' else '.bay-evidence')/'*.jsonl'
        argv=['env',*(k+'='+v for k,v in env(phase).items()),*launch_args(i,stage)]
        manifest.append(dict(slot=i,cwd=str(repo(i)),command=f'sleep {(i-1)*5}; exec '+shlex.join(argv),transcripts=str(gl),turn_marker=f'bay-6-{attempt}-{i}-{stage}',turns=turns,answer='2021'))
    mani=out/(stage+'-manifest.json'); mani.write_text(json.dumps(manifest,indent=2)); cmd=[sys.executable,str(base/'cohort.py'),str(out/stage),str(mani),'--timeout','300']
    with (out/(stage+'-controller.log')).open('w') as f: sp.run(cmd,stdout=f,stderr=f,timeout=400,env={**env(phase),'BENCH_HERDR':str(base/'herdr')})
    with cf.ThreadPoolExecutor(2) as ex: list(ex.map(stop,slots))
    return json.loads((out/stage/'summary.json').read_text())

allslots=list(range(1,51)); active=allslots[:25]
with cf.ThreadPoolExecutor(2) as ex: list(ex.map(clone,allslots))
try:
    a(1,'doctor'); a(1,'config','agent','--agent','oh-my-pi'); a(1,'config','home')
    rc=a(1,'build','--agent','oh-my-pi','--agent-version','19.4.11')
    if rc:
        # An independent real launch establishes whether the build failure is also a launch gate.
        a(1,'run','--agent','oh-my-pi','--agent-version','19.4.11','--','--version')
        raise RuntimeError('pilot runner image build failed')
    trial=[*launch_args(1,'first')[:-1],'-p','The Rust edition is 2021; which edition?']; run(trial,repo(1),'pilot-print',check=False,timeout=240); stop(1)
    # First cohort must not continue the pilot's conversation; it launches without --continue.
    # Warm writes independent of concurrent starts; no concurrent Docker builds against an exhausted VM.
    for i in active[1:]:
        if a(i,'build','--agent','oh-my-pi','--agent-version','19.4.11'): raise RuntimeError(f'runner build failed: {i}')
    first=cohort('first',active); continued=cohort('continued',active)
    # Preserve workspace, exclude only the intentional evidence copy before testing repo-only mobility.
    for i in allslots:
        run(['cp','-a','--reflink=auto',str(repo(i)),str(new/'projects')],phase,f'copy-{i}')
        ev=new/'projects'/repo(i).name/'.bay-evidence';
        if ev.exists(): ev.rename(out/f'copied-evidence-{i}')
    phase=new
    for i in active:
        if a(i,'build','--agent','oh-my-pi','--agent-version','19.4.11'): raise RuntimeError(f'new runner build failed: {i}')
    fresh=cohort('fresh',active)
    recoverable=[]
    for i in active:
        ev=continued.get('per_slot',{}).get(str(i),{}); path=ev.get('file');
        if path and Path(path).is_file():
            d=repo(i)/'.bay-import'; d.mkdir(); shutil.copy2(path,d); recoverable.append(i)
    recovered=cohort('recovered',recoverable) if recoverable else {}
    (out/'results.json').write_text(json.dumps({'clones':50,'requested':25,'ids_preserved_on_continue':sum(continued['per_slot'][s]['id']==v['id'] for s,v in first['per_slot'].items() if s in continued['per_slot']), 'restored_ids':sum(recovered['per_slot'][s]['id']==v['id'] for s,v in continued['per_slot'].items() if s in recovered.get('per_slot',{}))},indent=2))
finally:
    run([exe,'list','--running','--format','json'],repo(1),'remaining-vms',check=False)
    run([exe,'df','--format','json'],repo(1),'disk-usage',check=False)
