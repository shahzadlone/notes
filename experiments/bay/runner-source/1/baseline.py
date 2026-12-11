"""Run only inside a user resource-limited scope, after fetching the local model/50 clones.
BENCH_PILOT=1 uses one disposable project and a distinct HOME. No remote writes.
"""
import hashlib, json, os, shlex, shutil, subprocess, sys, time
from pathlib import Path
HERE=Path(__file__).resolve().parent; EXP=HERE.parent; sys.path.insert(0,str(EXP)); from cohort import run
pilot=os.getenv('BENCH_PILOT')=='1'; slots=[2] if pilot else list(range(1,26)); tag='pilot' if pilot else 'run'; out=HERE/tag; out.mkdir(exist_ok=False); private=HERE/'private'/tag; private.mkdir(parents=True,exist_ok=False); origin_home=private/'origin'; target_home=private/'destination'; omp=shutil.which('omp'); assert omp
revision='9ec3af48c07d655bb974ca1f13e332ce1df5bcb3'
projects=list(slots) if pilot else list(range(1,51)); cmds=[]
def record(argv):
    cmds.append(shlex.join(list(map(str,argv)))); (out/'operations.txt').write_text('\n'.join(cmds)+'\n'); return subprocess.check_output(argv,text=True).strip()
for i in projects:
    d=HERE/f'defradb{i}'; assert record(['git','-C',d,'rev-parse','HEAD'])==revision,(i,'revision mismatch')
for h in [origin_home,target_home]:
    dd=h/'.omp/agent'; dd.mkdir(parents=True); shutil.copyfile(EXP/'models.yml',dd/'models.yml')
    (dd/'config.yml').write_text('startup:\n  setupWizard: false\n  changelogMode: hidden\n')

def call(phase,base,home,ids=None,expected=1):
    manifest=[]; home=home.resolve(); agent=home/'.omp/agent';
    for i in slots:
        cwd=base/f'defradb{i}'; marker=f'bench-{i:02}-{phase}'
        prompt=(f'Fixture {marker}. Cargo.toml says edition = "2021"; rust-version = "1.100". What is the Rust edition? Reply only with the year.' if phase in ('first','fresh') else f'Fixture {marker}. What Rust edition did the previous turn report? Reply only with the year.')
        args=[omp,'--offline','--no-tools','--no-title','--no-skills','--no-rules','--no-extensions','--no-context-files','--no-lsp','--motion','none','--thinking','off','--model','bench/qwen','--system-prompt','Answer the user in one short sentence.']
        bucket=f'*defradb{i}*'; store=agent/'sessions'/bucket/'*.jsonl'
        if phase=='continued': args+=['--continue']
        if phase=='recovered':
            old=Path(ids[str(i)]['file']); archive=private/f'{i}.tar'
            def transfer(h,argv):
                return record(['/usr/bin/env','-i','PATH=/usr/bin:/bin',f'HOME={h}',f'PI_CODING_AGENT_DIR={h}/.omp/agent',omp,'session',*argv])
            transfer(origin_home,['pack',old,archive]); transferred=Path(transfer(home,['unpack',archive,'--cwd',cwd]).splitlines()[-1])
            if not transferred.is_file() or not transferred.is_relative_to(agent): raise ValueError('invalid transfer destination')
            args+=['--resume',str(transferred)]; store=transferred
        args.append(prompt)
        # Leave Herdr process identity alone, but use ONLY the experiment's agent state.
        argv=['/usr/bin/env',f'HOME={home}',f'PI_CODING_AGENT_DIR={agent}', 'PI_SKIP_VERSION_CHECK=1','OMP_SKIP_VERSION_CHECK=1',*args]
        manifest.append(dict(slot=i,cwd=str(cwd),command='exec '+shlex.join(argv),answer='2021',transcripts=str(store),turns=expected,turn_marker=marker))
    (out/(phase+'-manifest.json')).write_text(json.dumps(manifest,indent=2)+'\n'); return run(out/phase,manifest,180 if not pilot else 35)
first=call('first',HERE,origin_home)
if len(first['per_slot'])!=len(slots): raise SystemExit('first cohort did not persist all answers; inspect isolated evidence before retrying')
continued=call('continued',HERE,origin_home,expected=2)
if len(continued['per_slot'])!=len(slots): raise SystemExit('continue cohort incomplete')
newroot=(private/'new') if pilot else HERE/'new'; newroot.mkdir(exist_ok=False)
copy_start=time.monotonic();
fixtures={}
if not pilot:
    for i in projects:
        if i==1: continue  # supplied checkout, never modify
        cwd=HERE/f'defradb{i}'; note=cwd/'bench-private-note.txt'; staged=cwd/'bench-staged.txt'
        with note.open('x') as f: f.write(f'private note {i}\n')
        with staged.open('x') as f: f.write(f'staged fixture {i}\n')
        record(['git','-C',cwd,'add','--',staged.name])
        fixtures[i]=record(['git','-C',cwd,'status','--porcelain=v1'])
for i in projects:
    record(['cp','-a','--reflink=auto',HERE/f'defradb{i}',newroot/f'defradb{i}'])
    assert record(['git','-C',newroot/f'defradb{i}','rev-parse','HEAD'])==revision
    if i in fixtures:
        assert (newroot/f'defradb{i}/bench-private-note.txt').read_text()==f'private note {i}\n'
        assert record(['git','-C',newroot/f'defradb{i}','status','--porcelain=v1'])==fixtures[i]
copy_seconds=time.monotonic()-copy_start
fresh=call('fresh',newroot,target_home)
ids={str(k):v for k,v in continued['per_slot'].items()}; recovered=call('recovered',newroot,target_home,ids,3)
report={'revision':revision,'full_clones':len(projects),'active_slots':len(slots),'copy_seconds':round(copy_seconds,3),'same_id_after_continue':sum(v['id']==first['per_slot'][k]['id'] for k,v in continued['per_slot'].items()),'fresh_new_id':sum(v['id']!=first['per_slot'][k]['id'] for k,v in fresh['per_slot'].items()),'exact_id_after_recovery':sum(v['id']==first['per_slot'][k]['id'] for k,v in recovered['per_slot'].items()),'source_and_destination_allocated_kib_du':[record(['du','-sk',*[base/f'defradb{i}' for i in projects]]) for base in (HERE,newroot)]}; (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n'); print({k:v for k,v in report.items() if not k.startswith('source_and')})
