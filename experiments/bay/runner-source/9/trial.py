"""Run only inside the dedicated Ubuntu lab after the #9 GO. One SDK context per private stack."""
import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import shlex
import shutil
import sys
import threading
import time
import http.client
import statistics
from pathlib import Path

from e2b import Sandbox, Template
from guest import REV
from panel import ROOT, local
sys.path.insert(0,'/root/bay/common'); import cohort

PILOT=os.environ['E9_PILOT']=='1'
TOTAL=range(1,2 if PILOT else 51); ACTIVE=range(1,2 if PILOT else 26)
STACK = None
STORE = None
objects = {}; rebound = {}; lock = threading.Lock()


def record(path, data):
    tmp = path.with_suffix(path.suffix+'.partial'); tmp.write_text(json.dumps(data,indent=2)+'\n'); tmp.replace(path)


def event(op, slot=None, **kv):
    with lock, (STACK/'events.jsonl').open('a') as out:
        print(json.dumps(dict(op=op,slot=slot,unix=time.time(),**kv)),file=out)


def command(s, text, seconds=180):
    return s.commands.run(text,user='user',timeout=seconds,request_timeout=seconds+10).stdout.strip()


def create(i):
    start=time.monotonic(); s=Sandbox.create('e9-fixture',timeout=3600,metadata={'experiment':'e9','slot':str(i)},secure=True,allow_internet_access=False,**local()); objects[i]=s
    with lock, (STACK/'owned.jsonl').open('a') as f:
        print(json.dumps({'slot':i,'id':s.sandbox_id}),file=f)
    event('created',i,id=s.sandbox_id,seconds=time.monotonic()-start); return s


def pause(i):
    start=time.monotonic(); s=objects[i]; s.pause(keep_memory=False,request_timeout=180); event('filesystem-pause',i,id=s.sandbox_id,seconds=time.monotonic()-start)


def resume(i):
    start=time.monotonic(); s=objects[i].connect(timeout=3600,request_timeout=140); objects[i]=s; event('cold-boot',i,id=s.sandbox_id,seconds=time.monotonic()-start); return s


def sample_scope(done):
    groups=dict(line.split('\t',1) for line in (STACK.parent/'service-cgroups.tsv').read_text().splitlines())
    groups['sandbox-subtree']='/e2b'
    groups['controller']=Path('/proc/self/cgroup').read_text().strip().split('::')[-1]
    def counters(relative):
        base=Path('/sys/fs/cgroup')/relative.lstrip('/')
        if not relative or relative=='/' or not base.is_dir():return None
        out={}
        for file in ('memory.current','memory.peak','pids.current','hugetlb.2MB.current','memory.swap.current'):
            try:out[file]=int((base/file).read_text())
            except FileNotFoundError:pass
        for file in ('cpu.stat','memory.events'):
            try:out[file]=dict((k,int(v)) for k,v in (s.split() for s in (base/file).read_text().splitlines()))
            except FileNotFoundError:pass
        try:
            io={}
            for dev in (base/'io.stat').read_text().splitlines():
                for kv in dev.split()[1:]:
                    k,v=kv.split('=');io[k]=io.get(k,0)+int(v)
            out['io.stat']=io
        except FileNotFoundError:pass
        return out
    with (STACK/'scope.jsonl').open('x',buffering=1) as f:
        while True:
            fields={'unix':time.time(),'disk_free_bytes':shutil.disk_usage(ROOT).free,'cgroups':{name:counters(path) for name,path in groups.items()}}
            for line in Path('/proc/meminfo').read_text().splitlines():
                k,vals=line.split(':',1)
                if k in ('MemAvailable','HugePages_Total','HugePages_Free','SwapFree'):fields[k]=int(vals.split()[0])
            f.write(json.dumps(fields)+'\n')
            if done.wait(2):return


def build():
    ctx=ROOT/'context'; tpl=Template(file_context_path=ctx).from_template('base').set_user('root').run_cmd('command -v git && command -v python3 && command -v tar && id user && install -d /opt/bench && install -d -m 0700 -o user -g user /home/user/.omp/agent')
    for src, dest, owner, mode in [('omp','/usr/local/bin/omp','root:root',0o755),('guest.py','/opt/bench/guest.py','root:root',0o644),('seed.gitbundle','/opt/bench/seed.gitbundle','root:root',0o644),('models.yml','/home/user/.omp/agent/models.yml','user:user',0o600),('config.yml','/home/user/.omp/agent/config.yml','user:user',0o600)]:
        tpl=tpl.copy(src,dest,user=owner,mode=mode)
    start=time.monotonic(); result=Template.build(tpl.set_user('user'),name='e9-fixture',cpu_count=1,memory_mb=int(os.environ['E9_GUEST_MB']),api_url=local()['api_url'],api_key=local()['api_key'],domain='localhost'); event('template-built',template_id=result.template_id,seconds=time.monotonic()-start)


def parallel(func, slots, workers=2):
    with cf.ThreadPoolExecutor(workers) as pool:
        return list(pool.map(func,slots))


def await_limits():
    if PILOT:return
    # The service caches the installation's team limits for five minutes.
    deadline = int((STACK.parent/'limit-change.epoch').read_text())+301
    time.sleep(max(0,deadline-time.time()))


def wave(phase):
    directory=STACK/phase; directory.mkdir(); rows=[]
    for i in ACTIVE:
        job=directory/f'{i}.json'; record(job,{'slot':i,'phase':phase,'sandbox_id':objects[i].sandbox_id,'rebound':rebound.get(i)})
        rows.append(dict(slot=i,cwd=str(directory),command='exec '+shlex.join([sys.executable,str(ROOT/'panel.py'),str(job)]),proof_file=str(directory/f'{i}.verified')))
    # Take a fresh kernel/process + transcript observation in every guest while all
    # Herdr panes are still open, then release cohort.run's completion barrier.
    def barrier():
        deadline=time.monotonic()+320
        while time.monotonic()<deadline:
            if all((directory/f'{i}.proof.json').exists() for i in ACTIVE): break
            time.sleep(.5)
        else:return
        def inspect(i):
            p=json.loads(command(objects[i],f'python3 /opt/bench/guest.py proof {i} {phase}',30))
            expected=json.loads((directory/f'{i}.process.json').read_text())['pty_pid']
            if not p or expected not in p['live_pids']: raise RuntimeError(f'no live project PTY agent: {i}')
            return dict(slot=i,id=objects[i].sandbox_id,unix=time.time(),pids=p['live_pids'],cwd=p['actual_cwd'])
        start=time.time(); live=parallel(inspect,ACTIVE,8)
        if len({r['id'] for r in live})!=len(ACTIVE): raise RuntimeError('nonprivate sandbox IDs')
        record(directory/'live-wave.json',{'window_start':start,'window_end':time.time(),'projects':live})
        for i in ACTIVE:(directory/f'{i}.verified').touch(exist_ok=False)
    th=threading.Thread(target=barrier,daemon=True); th.start(); result=cohort.run(directory/'terminal',rows,340); th.join(timeout=5)
    if result['error'] or result['observed']!=len(ACTIVE): raise RuntimeError(f'{phase} did not complete all {len(ACTIVE)}; no partial wave extrapolation')
    ev={i:json.loads((directory/f'{i}.proof.json').read_text()) for i in ACTIVE}
    def timing(field):
        vals=sorted(p[field] for p in ev.values()); return {'median':statistics.median(vals),'p95_nearest_rank':vals[(95*len(vals)+99)//100-1]}
    record(directory/'outcomes.json',{'correct':sum(p['correct'] for p in ev.values()),'ready_seconds':timing('ready_seconds'),'answer_seconds':timing('answer_seconds'),'submit_to_answer_seconds':timing('submit_to_answer_seconds'),'projects':{str(i):{'id':p['id'],'correct':p['correct'],'turn_count':len(p['turns']),'reply':p['reply']} for i,p in ev.items()}}); return ev


def export(i):
    s=objects[i]; d=f'defradb{i}'; dest=STORE/f'{d}.tar.gz'; start=time.monotonic()
    # Cold-booted after filesystem-only pause: no agent writer is revived.
    sha=command(s,f'set -eu; ! pgrep -x omp >/dev/null; cd /home/user/origin; tar -czf /tmp/e9-project.tar.gz -- {d}; sha256sum /tmp/e9-project.tar.gz',300).split()[0]
    h=hashlib.sha256()
    with dest.open('xb') as f,s.files.read('/tmp/e9-project.tar.gz',format='stream',user='user',request_timeout=300) as src:
        for chunk in src:f.write(chunk);h.update(chunk)
    if h.hexdigest()!=sha: raise ValueError(f'project {i} export integrity')
    (STORE/f'{d}.sha256').write_text(sha+'\n'); event('repo-export',i,bytes=dest.stat().st_size,sha256=sha,seconds=time.monotonic()-start)


def origin():
    def enroll(i):
        s=create(i); sig=json.loads(command(s,f'python3 /opt/bench/guest.py init {i}')); assert sig['head']==REV
        record(STORE/f'{i}.signature.json',sig); pause(i)
    # Enroll idle projects first and bound the number starting at once to two.
    parallel(enroll,[i for i in TOTAL if i not in ACTIVE]+list(ACTIVE)); await_limits(); parallel(resume,ACTIVE)
    first=wave('first'); parallel(pause,ACTIVE,1); parallel(resume,ACTIVE); cont=wave('continued'); parallel(pause,ACTIVE,1)
    for i in ACTIVE:
        assert cont[i]['id']==first[i]['id'] and len(cont[i]['turns'])==2 and f'e9-{i:02}-first' in cont[i]['turns'][0]
    record(STORE/'sessions.json',{i:p['id'] for i,p in cont.items()})
    def save(i):
        s=resume(i)
        if i in ACTIVE:
            command(s,'env PI_CODING_AGENT_DIR=/home/user/.omp/agent /usr/local/bin/omp session pack '+shlex.quote(cont[i]['file'])+' /tmp/e9-session.tar')
            transcript=bytes(s.files.read('/tmp/e9-session.tar',format='bytes',user='user')); (STORE/f'{i}.session.tar').write_bytes(transcript)
            (STORE/f'{i}.session.sha256').write_text(hashlib.sha256(transcript).hexdigest()+'\n')
        if i==1:
            snap=s.create_snapshot(request_timeout=180); record(STORE/'snapshot.json',{'snapshot_id':snap.snapshot_id});event('native-snapshot',i,id=snap.snapshot_id)
        export(i); pause(i)
    parallel(save,TOTAL,1)


def destination():
    # This is a freshly seeded control plane (source stopped and purged by lab.sh).
    snapshot=json.loads((STORE/'snapshot.json').read_text())['snapshot_id']
    conn=http.client.HTTPConnection('127.0.0.1',3000,timeout=150)
    try:
        conn.request('POST','/sandboxes',json.dumps({'templateID':snapshot,'timeout':120,'allow_internet_access':False,'secure':True,'metadata':{'experiment':'e9-portability-probe'}}),{'Content-Type':'application/json','X-API-Key':local()['api_key']})
        resp=conn.getresponse(); status=resp.status; data=json.loads(resp.read())
    finally:conn.close()
    if status==201:
        s=Sandbox.connect(data['sandboxID'],**local())
        try:
            matches=json.loads(command(s,'python3 /opt/bench/guest.py signature 1 origin'))==json.loads((STORE/'1.signature.json').read_text())
            event('foreign-snapshot-create-succeeded',id=s.sandbox_id,source_fixture_matches=matches)
            if not matches:raise RuntimeError('native restore returned the wrong project')
        finally:s.kill()
    else:
        event('foreign-snapshot-api-result',http=status,reason=str(data.get('message',''))[:240],not_found=status==404)
        if status in (401,403) or status>=500:raise RuntimeError(f'new stack did not resolve the snapshot probe: HTTP {status}')
    def restore(i):
        s=create(i); d=f'defradb{i}'; arc=STORE/f'{d}.tar.gz'; want=(STORE/f'{d}.sha256').read_text().strip()
        with arc.open('rb') as f:s.files.write('/tmp/e9-import.tar.gz',f,user='user',request_timeout=300)
        sig=json.loads(command(s,f'set -eu; cd /home/user; test ! -e new; mkdir -m 700 new; printf "%s  /tmp/e9-import.tar.gz\\n" {want} | sha256sum -c --status; tar -xzf /tmp/e9-import.tar.gz -C new; test -z "$(find .omp -name "*.jsonl" -print -quit)"; rm -- /tmp/e9-import.tar.gz; python3 /opt/bench/guest.py signature {i} new'))
        assert sig==json.loads((STORE/f'{i}.signature.json').read_text()); event('repo-only-verified-no-session',i); pause(i)
    parallel(restore,TOTAL); await_limits(); parallel(resume,ACTIVE); fresh=wave('fresh'); parallel(pause,ACTIVE,1); parallel(resume,ACTIVE)
    ids=json.loads((STORE/'sessions.json').read_text()); assert all(p['id']!=ids[str(i)] for i,p in fresh.items())
    def import_session(i):
        data=(STORE/f'{i}.session.tar').read_bytes(); assert hashlib.sha256(data).hexdigest()==(STORE/f'{i}.session.sha256').read_text().strip()
        s=objects[i]; s.files.write('/tmp/e9-session.tar',data,user='user')
        p=command(s,f'env PI_CODING_AGENT_DIR=/home/user/.omp/agent /usr/local/bin/omp session unpack /tmp/e9-session.tar --cwd /home/user/new/defradb{i}').splitlines()[-1].strip()
        if not p.startswith('/home/user/.omp/agent/sessions/') or not p.endswith('.jsonl'): raise RuntimeError(f'unexpected session unpack location for project {i}')
        rebound[i]=p
    parallel(import_session,ACTIVE); restored=wave('recovered')
    for i,p in restored.items():assert p['id']==ids[str(i)] and len(p['turns'])==3 and all(f'e9-{i:02}-{phase}' in turn for phase,turn in zip(('first','continued','recovered'),p['turns']))
    parallel(pause,ACTIVE,1); event('restored-all',count=len(ACTIVE))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('side',choices=['origin','new']);args=parser.parse_args(); local(); os.umask(0o077)
    os.environ['BENCH_HERDR']='/root/bay/common/herdr'; STACK=ROOT/args.side/'run'; STACK.mkdir(parents=True,exist_ok=False); STORE=ROOT/args.side/'exports'; STORE.mkdir(exist_ok=args.side=='new')
    done=threading.Event(); sampler=threading.Thread(target=sample_scope,args=(done,),daemon=True);sampler.start()
    try:
        build(); (origin if args.side=='origin' else destination)()
        record(STACK/'completed.json',{'side':args.side,'projects':len(TOTAL),'live_wave':len(ACTIVE),'finished':time.time()})
    finally:
        done.set();sampler.join(5)
