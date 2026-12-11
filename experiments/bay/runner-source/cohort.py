"""Measure one live Herdr cohort; no API calls to any pre-existing server.

python3 cohort.py NEW_RESULTS_DIR MANIFEST.json [--timeout 180]
Manifest is a trusted operator list of {slot,cwd,command,answer}; baseline may specify
transcripts (absolute glob), turns, turn_marker, or a backend can set proof_file to a
new externally verified sentinel. A pane-only match is explicitly weaker evidence.
"""
import argparse, concurrent.futures, csv, glob, json, os, re, shutil, statistics, subprocess, sys, tempfile, threading, time
from pathlib import Path

HERE=Path(__file__).resolve().parent

def proc_stats():
    mi={k:int(v.split()[0]) for k,v in (l.split(':',1) for l in Path('/proc/meminfo').read_text().splitlines())}
    ticks=[int(x) for x in Path('/proc/stat').read_text().splitlines()[0].split()[1:9]]
    cg=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::')[-1].lstrip('/')
    def field(file, key=None):
        try:
            txt=(cg/file).read_text(); return int(txt) if key is None else int(dict(l.split() for l in txt.splitlines())[key])
        except (OSError,ValueError,KeyError): return None
    io={}
    try:
        for l in (cg/'io.stat').read_text().splitlines():
            for kv in l.split()[1:]:
                k,v=kv.split('='); io[k]=io.get(k,0)+int(v)
    except OSError: pass
    return dict(t=time.monotonic(),mem_available_kib=mi['MemAvailable'],swap_used_kib=mi['SwapTotal']-mi['SwapFree'],load1=os.getloadavg()[0],host_ticks=sum(ticks),host_idle_ticks=ticks[3]+ticks[4],cgroup_memory=field('memory.current'),cgroup_cpu_usec=field('cpu.stat','usage_usec'),cgroup_pids=field('pids.current'),cgroup_oom_kill=field('memory.events','oom_kill'),cgroup_rbytes=io.get('rbytes'),cgroup_wbytes=io.get('wbytes'),disk_free=shutil.disk_usage(HERE).free)

def descendants(pid):
    """Return kernel-confirmed children of this private server only, not host sessions."""
    result = []; seen = {pid}; pending = [pid]
    while pending:
        target = Path('/proc')/str(pending.pop())
        try:
            for children in (target/'task').glob('*/children'):
                for word in children.read_text().split():
                    child=int(word)
                    if child in seen: continue
                    seen.add(child); pending.append(child)
                    try:
                        q=Path('/proc')/word
                        result.append((child, str((q/'exe').readlink()), str((q/'cwd').readlink())))
                    except OSError: pass
        except OSError: pass
    return result

def proof(row):
    if row.get('proof_file'): return {'type':'sentinel'} if Path(row['proof_file']).is_file() else None
    for name in glob.glob(row['transcripts']):
        try: entries=[json.loads(l) for l in Path(name).read_text().splitlines() if l.strip()]
        except (OSError, ValueError): continue
        header=next((e for e in entries if e.get('type')=='session'),{})
        msgs=[e['message'] for e in entries if e.get('type')=='message' and 'message' in e]; users=[m for m in msgs if m.get('role')=='user']; replies=[m for m in msgs if m.get('role')=='assistant' and m.get('stopReason') not in ('error','aborted')]
        if not users or not replies or len(replies)<row.get('turns',1) or row.get('turn_marker','') not in str(users[-1].get('content')): continue
        if msgs.index(replies[-1])<msgs.index(users[-1]): continue
        text=' '.join(b.get('text','') for b in replies[-1].get('content',[]) if isinstance(b,dict) and b.get('type')=='text')
        return {'type':'assistant','correct':row.get('answer','') in text,'id':header.get('id'),'header_cwd':header.get('cwd'),'file':name,'reply':text[:350],'turns':len(replies)}
    return None

def run(target,rows,timeout):
    target=Path(target).resolve(); target.mkdir(parents=True,exist_ok=False)
    if not 1<=len(rows)<=25 or len({r['slot'] for r in rows})!=len(rows): raise ValueError('invalid cohort')
    # Herdr puts a nested AF_UNIX socket here; arbitrary inherited TMPDIR can
    # exceed Linux's 108-byte sun_path. mkdtemp creates a unique 0700 domain.
    binary=os.environ.get('BENCH_HERDR',str(HERE/'.lab/bin/herdr')); private=Path(tempfile.mkdtemp(prefix='bayterm-',dir='/tmp')); home=private/'home'; home.mkdir(); config=private/'conf'; rt=private/'run'; rt.mkdir(mode=0o700)
    env={'HOME':str(home),'PATH':os.environ.get('BENCH_PATH','/usr/bin:/bin'),'XDG_CONFIG_HOME':str(config),'XDG_RUNTIME_DIR':str(rt),'XDG_STATE_HOME':str(private/'state'),'TERM':'xterm-256color','LANG':'C.UTF-8','SHELL':'/bin/bash','HERDR_DISABLE_SOUND':'1'}
    cmd=[binary,'--session','bench']; sock=config/'herdr/sessions/bench/herdr.sock'; log=open(target/'server.log','w'); server=subprocess.Popen([*cmd,'server'],env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=log)
    def cli(*args, text=True):
        return subprocess.check_output([*cmd,*args],env=env,text=text,timeout=8,stderr=subprocess.STDOUT)
    panes={}; starts={}; observed={}; rows_by_slot={r['slot']:r for r in rows}; metrics=[]; screens=target/'screens'; screens.mkdir(); stop=threading.Event()
    def sampler():
        while not stop.is_set():
            sample=proc_stats()
            sample['live_local_omp']=sum(Path(exe).name=='omp' for _,exe,_ in descendants(server.pid))
            metrics.append(sample); stop.wait(0.5)
    thread=threading.Thread(target=sampler); thread.start(); begin=time.monotonic(); error=None
    try:
        for _ in range(100):
            if sock.is_socket(): break
            if server.poll() is not None: raise RuntimeError('private Herdr failed to start')
            time.sleep(.05)
        else: raise RuntimeError('private socket never appeared')
        for r in rows:
            w=json.loads(cli('workspace','create','--cwd',r['cwd'],'--label',f"bay-{r['slot']}",'--no-focus'))['result']; panes[r['slot']]=w['root_pane']['pane_id']
        def launch(r):
            slot=r['slot']; starts[slot]=time.monotonic(); cli('pane','run',panes[slot],r['command'])
        with concurrent.futures.ThreadPoolExecutor(8) as ex: list(ex.map(launch,rows))
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline and len(observed)<len(rows):
            for slot,pane in panes.items():
                if slot in observed: continue
                r=rows_by_slot[slot]; ev=None
                if 'transcripts' in r or 'proof_file' in r: ev=proof(r)
                elif r.get('answer'):
                    screen=cli('pane','read',pane,'--format','text','--lines','30'); ev={'type':'pane-match-unverified'} if r['answer'] in screen else None
                if ev: observed[slot]={**ev,'seconds':round(time.monotonic()-starts[slot],3)}
            if len(observed)<len(rows): time.sleep(.65)
        snapshot=descendants(server.pid)
        (target/'live-omp.json').write_text(json.dumps([{'pid':p,'cwd':cwd} for p,exe,cwd in snapshot if Path(exe).name=='omp'],indent=2)+'\n')
        for slot,pane in panes.items():
            raw=cli('pane','read',pane,'--format','text','--lines','45'); (screens/f'{slot}.txt').write_text(raw)
    except Exception as e:
        error=repr(e)
    finally:
        if server.poll() is None and sock.is_socket():
            try: cli('server','stop')
            except Exception: server.terminate()
        try: server.wait(10)
        except subprocess.TimeoutExpired: server.kill(); server.wait()
        stop.set(); thread.join(); metrics.append({**proc_stats(),'live_local_omp':0}); log.close()
        removed=not sock.exists(); shutil.rmtree(private)
    with open(target/'metrics.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(metrics[0])); w.writeheader(); w.writerows(metrics)
    a,b=metrics[0],metrics[-1]; elapsed=b['t']-a['t']; peak=max((m['cgroup_memory'] or 0) for m in metrics); usable=sorted(v['seconds'] for v in observed.values()); ticks=b['host_ticks']-a['host_ticks'];
    result={'requested':len(rows),'launched':len(starts),'observed':len(observed),'correct_assistant_replies':sum(v.get('correct',False) for v in observed.values()),'per_slot':observed,'timeout_seconds':timeout,'wall_seconds':round(elapsed,3),'p50_observed_seconds':statistics.median(usable) if usable else None,'p95_observed_seconds':usable[(95*len(usable)+99)//100-1] if usable else None,'peak_scope_MiB':round(peak/2**20,1),'scope_cpu_seconds':(b['cgroup_cpu_usec']-a['cgroup_cpu_usec'])/1e6 if a['cgroup_cpu_usec'] is not None else None,'host_busy_pct':round(100*(1-(b['host_idle_ticks']-a['host_idle_ticks'])/ticks),2) if ticks else None,'min_host_available_MiB':min(x['mem_available_kib'] for x in metrics)//1024,'socket_removed_on_stop':removed,'server_exit':server.returncode,'error':error}; (target/'summary.json').write_text(json.dumps(result,indent=2)+'\n'); print(target, {k:v for k,v in result.items() if k!='per_slot'},flush=True); return result

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('dir'); p.add_argument('manifest'); p.add_argument('--timeout',type=int,default=180); args=p.parse_args(); result=run(args.dir,json.loads(Path(args.manifest).read_text()),args.timeout); sys.exit(int(bool(result['error']) or result['observed']!=result['requested']))
