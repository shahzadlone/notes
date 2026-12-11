"""Runs inside ONE experiment-owned Cube application container (itself in a microVM)."""
import hashlib, json, os, re, signal, subprocess, sys, time
from pathlib import Path

act, raw, site, *args = sys.argv[1:]; slot=int(raw)
assert 1 <= slot <= 50 and site in ('origin','new')
if os.geteuid()==0:
    os.setgroups([]); os.setgid(15001); os.setuid(15001)
assert os.getuid()==15001
home=Path('/home/bench'); os.environ.update(HOME=str(home), PI_CODING_AGENT_DIR=str(home/'.omp/agent'), PI_SKIP_VERSION_CHECK='1', OMP_SKIP_VERSION_CHECK='1', GIT_TERMINAL_PROMPT='0')
agent=home/'.omp/agent'; repo=home/('projects' if site=='origin' else 'new')/f'defradb{slot}'; root=Path('/opt/cube10'); pack=home/'portable-session.tar'; target=home/'restored-session-path'; pin='9ec3af48c07d655bb974ca1f13e332ce1df5bcb3'

def git(*argv): return subprocess.check_output(['git','-C',repo,*argv],text=True).strip()
def configure():
    agent.mkdir(parents=True,exist_ok=True); (agent/'models.yml').write_text((root/'models.yml').read_text().replace('127.0.0.1:28746','10.0.2.15:28745')); (agent/'config.yml').write_text('startup: {setupWizard: false, changelogMode: hidden}\n'); repo.parent.mkdir(parents=True,exist_ok=True)
def marker(stage): return f'bench-cube10-{slot:02}-{stage}'
def fingerprint():
    rev=git('rev-parse','HEAD'); assert rev==pin and not (repo/'.git/objects/info/alternates').exists(); assert git('remote','get-url','origin')=='https://github.com/sourcenetwork/defradb.rs'; assert (repo/'cube10-note.txt').read_text()==f'private note {slot:02}\n'; assert git('show',':cube10-stage.txt')==f'index version {slot:02}'; assert (repo/'cube10-stage.txt').read_text()==f'unstaged version {slot:02}\n'; return {'commit':rev,'origin':git('remote','get-url','origin'),'status':git('status','--porcelain=v1'),'index':git('write-tree'),'dirty':hashlib.sha256((repo/'cube10-stage.txt').read_bytes()).hexdigest(),'note':hashlib.sha256((repo/'cube10-note.txt').read_bytes()).hexdigest(),'cwd':str(repo),'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'kernel':os.uname().release}
def procs():
    results=[]
    for p in Path('/proc').glob('[0-9]*'):
        try:
            if p.stat().st_uid!=15001 or os.path.realpath(p/'exe')!='/usr/local/bin/omp': continue
            results.append({'pid':int(p.name),'cwd':os.readlink(p/'cwd'),'args':(p/'cmdline').read_bytes().decode(errors='replace').split('\0')[:3]})
        except (FileNotFoundError,PermissionError,ProcessLookupError): continue
    return results

def transcript(stage):
    files=list((agent/'sessions').glob('*/*.jsonl'))
    for f in files:
        try: rows=[json.loads(l) for l in f.read_text().splitlines() if l.strip()]
        except (FileNotFoundError,json.JSONDecodeError): continue
        if not rows: continue
        msgs=[e['message'] for e in rows if e.get('type')=='message']; users=[i for i,m in enumerate(msgs) if m['role']=='user']; answers=[i for i,m in enumerate(msgs) if m['role']=='assistant' and m.get('stopReason') not in ('error','aborted')]
        if not users or not answers or marker(stage) not in str(msgs[users[-1]].get('content')) or answers[-1]<=users[-1]: continue
        required={'first':['first'],'continued':['first','continued'],'fresh':['fresh'],'recovered':['first','continued','recovered'],'salvaged':['first','salvaged'],'reclosed':['first','salvaged','reclosed']}[stage]
        stages=[m for m in required if any(marker(m) in str(msgs[i].get('content')) for i in users)]; assert stages==required
        h=next(e for e in rows if e['type']=='session'); text=' '.join(b['text'] for b in msgs[answers[-1]]['content'] if b.get('type')=='text'); return f,dict(slot=slot,stage=stage,id=h['id'],header_cwd=h.get('cwd'),file=str(f),answer=text,correct=bool(re.search(r'\b2021\b',text)),users=len(users),assistant_turns=len(answers),live=procs(),fingerprint=fingerprint())
    return None

if act=='init':
    configure(); assert not repo.exists()
    subprocess.run(['git','-c','core.hooksPath=/dev/null','clone','--no-local','--no-checkout','--template=',root/'seed.bundle',repo],check=True)
    # The seeded bundle advertises HEAD, not a branch. Make a real usable local branch at the advertised commit.
    git('fetch','--quiet','origin','HEAD'); git('checkout','-q','-B','cube10-project','FETCH_HEAD'); git('remote','set-url','origin','https://github.com/sourcenetwork/defradb.rs')
    assert not git('status','--porcelain'); (repo/'cube10-note.txt').write_text(f'private note {slot:02}\n'); (repo/'cube10-stage.txt').write_text(f'index version {slot:02}\n'); git('add','-f','cube10-stage.txt'); (repo/'cube10-stage.txt').write_text(f'unstaged version {slot:02}\n'); print(json.dumps(fingerprint()))
elif act=='import':
    assert site=='new' and not repo.exists(); configure(); assert not list((agent/'sessions').glob('*/*.jsonl')); subprocess.run(['tar','-xpf','-','-C',repo.parent],check=True); print(json.dumps(fingerprint()))
elif act=='restore-session':
    assert not pack.exists() and not target.exists(); pack.write_bytes(sys.stdin.buffer.read()); this=Path(subprocess.check_output(['omp','session','unpack',pack,'--cwd',repo],text=True).strip().splitlines()[-1]); assert this.is_file() and this.is_relative_to(agent); target.write_text(str(this)); print(hashlib.sha256(pack.read_bytes()).hexdigest())
elif act=='turn':
    imp=target.read_text() if args in (['recovered'],['salvaged']) else ''
    (home/(args[0]+'.started')).write_text(str(time.monotonic()))
    stage,=args; os.chdir(repo); manifest=(repo/'Cargo.toml').read_text(); ed=re.search(r'^edition\s*=\s*"(\d+)"',manifest,re.M)[1]; rv=re.search(r'^rust-version\s*=\s*"([^"]+)"',manifest,re.M)[1]; assert ed=='2021' and rv=='1.100'; follow={'first':[], 'continued':['--continue'], 'fresh':['--continue'], 'reclosed':['--continue'], 'salvaged':['--resume',str(imp)], 'recovered':['--resume',str(imp)]}[stage]; question=f'Cargo.toml says edition = "{ed}"; rust-version = "{rv}". What is the Rust edition?' if stage in ('first','fresh') else 'What Rust edition did the previous turn report?'; prompt=f'Fixture {marker(stage)}. {question} Reply only with the year.'; exe='/usr/local/bin/omp'; os.execv(exe,[exe,'--offline','--no-tools','--no-title','--no-skills','--no-rules','--no-extensions','--no-context-files','--no-lsp','--motion','none','--thinking','off','--model','bench/qwen','--system-prompt','Answer the user in one short sentence.',*follow,prompt])
elif act=='proof':
    stage,=args; end=time.monotonic()+225
    while time.monotonic()<end:
        res=transcript(stage)
        if res:
            file,proof=res; assert any(p['cwd']==str(repo) for p in proof['live']), 'transcript but no interactive omp in this guest repo'; proof['turn_to_observed_seconds']=time.monotonic()-float((home/(stage+'.started')).read_text()); print(json.dumps(proof)); break
        time.sleep(.75)
    else: raise SystemExit('no persisted matching assistant turn')
elif act=='pack':
    stage,=args; assert not procs() and not pack.exists(); f,_=transcript(stage); subprocess.run(['omp','session','pack',f,pack],stdout=sys.stderr,check=True); sys.stdout.buffer.write(pack.read_bytes())
elif act=='live':
    processes=procs(); assert any(p['cwd']==str(repo) for p in processes); print(json.dumps({'id_at_guest':slot,'checked_utc':time.time(),'processes':processes}))
elif act=='stop':
    before=procs()
    for sig in (signal.SIGTERM,signal.SIGKILL):
        for p in procs():
            try: os.kill(p['pid'],sig)
            except ProcessLookupError: pass
        deadline=time.monotonic()+4
        while procs() and time.monotonic()<deadline: time.sleep(.1)
    assert not procs(); print(json.dumps({'before':before,'after':procs()}))
elif act=='export':
    assert not procs(); fingerprint(); os.execvp('tar',['tar','-cpf','-','-C',str(repo.parent),repo.name])
elif act=='fingerprint': print(json.dumps(fingerprint()))
else: raise ValueError(act)
