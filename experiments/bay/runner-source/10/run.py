"""Inside fresh, dedicated Cube control VM, after #10 GO. Uses only the loopback lifecycle API."""
import concurrent.futures as cf
import hashlib, json, os, re, shlex, shutil, socket, subprocess as sp, sys, threading, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
import cohort
import http.server,secrets

base=Path('/root/cube10'); node=sys.argv[1]; assert node in ('origin','new','sourcepilot') and socket.gethostname()==f'cube10-{node}' and os.getuid()==0
mode=sys.argv[2:] or ['run']; pilot=mode==['pilot']; single=mode==['migration-pilot']; assert mode in (['run'],['pilot'],['migration-pilot']) and (not pilot or node=='origin') and (not single or node in ('sourcepilot','new')); loc='origin' if node=='sourcepilot' else node
label=mode[0]; out=base/'evidence'/label; out.mkdir(exist_ok=False); archive=base/('pilot-transfer' if pilot else ('single-transfer' if single else 'transfer')); archive.mkdir(mode=0o700,exist_ok=(loc=='new')); active=range(1,2 if pilot or single else 26); all_slots=range(1,2 if pilot or single else 51); ids={}; start=time.monotonic(); lock=threading.Lock(); ns=f'cube10-{node}-{label}'; history={}; os.environ['BENCH_HERDR']='/usr/local/bin/herdr'; os.environ['BENCH_PATH']='/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin'; template=(base/'template-id').read_text().strip(); assert re.fullmatch(r'tpl-[\w-]+',template)

def note(kind,**data):
    with lock, (out/'events.jsonl').open('a') as f: print(json.dumps({'time':time.time(),'seconds':round(time.monotonic()-start,3),'event':kind,**data}),file=f)
def save(p,obj): p.write_text(json.dumps(obj,indent=2)+'\n')
def pool(fn,slots,n=3):
    with cf.ThreadPoolExecutor(n) as ex: return list(ex.map(fn,slots))
def api(method,path,data=None):
    req=urllib.request.Request('http://127.0.0.1:3000'+path,data=None if data is None else json.dumps(data).encode(),method=method,headers={'Content-type':'application/json','X-API-Key':'e2b_000000'})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=180) as r: b=r.read(); return json.loads(b) if b else None
    except urllib.error.HTTPError as e: raise RuntimeError(f'{method} {path}: HTTP {e.code}: {e.read(900).decode(errors="replace")}') from None

def owned(slot):
    sid=ids[slot]; obj=api('GET',f'/sandboxes/{sid}'); assert obj['metadata'].get('experiment')==ns and obj['metadata'].get('slot')==str(slot); return sid

def step(slot,name,fn):
    mark=time.monotonic()
    try: value=fn()
    except Exception as e: note('failed',slot=slot,phase=name,error=str(e),wall=time.monotonic()-mark); raise
    note('completed',slot=slot,phase=name,wall=time.monotonic()-mark); return value

def available(): return int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:')))//1024

def guard():
    if available()<1450 or shutil.disk_usage('/data/cubelet').free<4*2**30: raise RuntimeError('unsafe outer reserve: '+str(available())+' MiB free')
asset_tokens={}
class Assets(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        p=asset_tokens.get(self.path)
        if p is None: self.send_error(404); return
        self.send_response(200); self.send_header('Content-Length',str(p.stat().st_size)); self.end_headers()
        with p.open('rb') as f: shutil.copyfileobj(f,self.wfile)
def ingest(slot,verb,p):
    key='/'+secrets.token_urlsafe(32); asset_tokens[key]=p
    code='import shutil,subprocess,sys,urllib.request; r=urllib.request.urlopen(sys.argv[1],timeout=60); p=subprocess.Popen(sys.argv[2:],stdin=subprocess.PIPE); shutil.copyfileobj(r,p.stdin); p.stdin.close(); sys.exit(p.wait())'
    try:
        args=cmd(slot,verb); i=args.index(ids[slot]); return sp.check_output(['cubecli','exec',ids[slot],'python3','-c',code,'http://10.0.2.15:28744'+key,*args[i+1:]],timeout=220)
    finally: del asset_tokens[key]
def create(slot):
    guard(); req={'templateID':template,'timeout':86400,'metadata':{'experiment':ns,'slot':str(slot),'requestId':f'{ns}-{slot}'},'allow_internet_access':False,'network':{'allowOut':['10.0.2.15:28745:tcp']+(['10.0.2.15:28744:tcp'] if loc=='new' else []),'denyOut':['0.0.0.0/0'],'allowPublicTraffic':False}}; res=api('POST','/sandboxes',req); sid=res['sandboxID']; assert re.fullmatch(r'[a-zA-Z0-9_-]+',sid)
    with lock: ids[slot]=sid; save(out/'owned.json',ids)
    info=api('GET',f'/sandboxes/{sid}'); assert info['metadata']['experiment']==ns; note('sandbox',slot=slot,id=sid,template=template,reported_state=info['state'])
def state(slot,expected):
    sid=owned(slot); deadline=time.monotonic()+120
    while time.monotonic()<deadline:
        info=api('GET',f'/sandboxes/{sid}'); actual=info['state'];
        if actual==expected: return
        time.sleep(.5)
    raise RuntimeError(f'{sid}: expected {expected}, got {actual}')
def pause(slot): api('POST',f'/sandboxes/{owned(slot)}/pause'); state(slot,'paused')
def resume(slot): guard(); api('POST',f'/sandboxes/{owned(slot)}/resume',{'timeout':86400}); state(slot,'running')
def cmd(slot,verb,*args,tty=False): return ['cubecli','exec',*(['-it'] if tty else ['-i'] if verb in ('import','restore-session') else []),ids[slot],'python3','/opt/cube10/guest.py',verb,str(slot),loc,*args]
def guest(slot,verb,*args,stdin=None,stdout=sp.PIPE,timeout=260):
    r=sp.run(cmd(slot,verb,*args),stdin=stdin or sp.DEVNULL,stdout=stdout,stderr=sp.PIPE,timeout=timeout); assert r.returncode==0,(verb,slot,r.returncode,r.stderr[-900:]); return r.stdout

def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def enroll(slot):
    step(slot,'create',lambda:create(slot)); state(slot,'running')
    if loc=='origin': fingerprint=json.loads(step(slot,'clone',lambda:guest(slot,'init')))
    else:
        p=archive/f'repo-{slot}.tar'; assert sha(p)==expected['archives'][str(slot)]['repo'];
        fingerprint=json.loads(step(slot,'import',lambda:ingest(slot,'import',p)))
        orig=expected['fingerprints'][str(slot)]; assert all(fingerprint[k]==orig[k] for k in ('commit','origin','status','index','dirty','note'))
    note('enrollment',slot=slot,fingerprint=fingerprint); fingerprints[slot]=fingerprint; step(slot,'pause',lambda:pause(slot))

def wave(stage):
    dir=out/(stage+'-proofs'); dir.mkdir(); rows=[]
    for slot in active:
        rows.append(dict(slot=slot,cwd=str(dir),command='exec '+shlex.join(cmd(slot,'turn',stage,tty=True)),proof_file=str(dir/f'{slot}.ready')))
    save(out/(stage+'-manifest.json'),rows); collection={}; reasons={}
    def verify(slot):
        try:
            info=json.loads(guest(slot,'proof',stage)); assert info['fingerprint']['commit']==fingerprints[slot]['commit']; collection[slot]=info; save(dir/f'{slot}.json',info)
        except Exception as e: reasons[slot]=str(e)
    with cf.ThreadPoolExecutor(1) as bg:
        def collect():
            pool(verify,active,25)
            live=pool(lambda i:json.loads(guest(i,'live')),sorted(collection),10)
            note('concurrent-census',phase=stage,observed=len(collection),running_ids=[ids[k] for k in collection],live=live,failures=reasons)
            for slot in collection: (dir/f'{slot}.ready').touch()
        task=bg.submit(collect); result=cohort.run(out/stage,rows,245); task.result()
    stopinfo=pool(lambda i:json.loads(guest(i,'stop')),active,5); save(dir/'stopped.json',stopinfo); history[stage]=collection
    assert len(collection)==len(active) and not result['error'] and len(set(p['id'] for p in collection.values()))==len(active), f'{stage}: incomplete persisted assistant/identity evidence'; assert result['server_exit']==0 and result['socket_removed_on_stop'];
    if stage in ('continued','recovered'):
        old=history['first'] if loc=='origin' else {int(k):v for k,v in expected['sessions'].items()}; assert all(p['id']==old[k]['id'] and p['users']>old[k]['users'] for k,p in collection.items());
    if stage=='fresh': assert all(p['id']!=expected['sessions'][str(k)]['id'] for k,p in collection.items())
    assert all(p['header_cwd']==p['fingerprint']['cwd'] and any(proc['cwd']==p['header_cwd'] for proc in p['live']) for p in collection.values()); note('wave',phase=stage,matching_turns=len(collection),correct=sum(v['correct'] for v in collection.values()))

def export(slot):
    if slot>25: step(slot,'resume-export',lambda:resume(slot))
    p=archive/f'repo-{slot}.tar';
    with p.open('xb') as f: step(slot,'export-repo',lambda:guest(slot,'export',stdout=f))
    d={'repo':sha(p),'repo_bytes':p.stat().st_size};
    if slot<=25:
        p=archive/f'session-{slot}.tar';
        with p.open('xb') as f: step(slot,'pack-session',lambda:guest(slot,'pack','continued',stdout=f))
        d.update(session=sha(p),session_bytes=p.stat().st_size)
    archives[slot]=d; step(slot,'pause-exported',lambda:pause(slot))

def restore(slot):
    p=archive/f'session-{slot}.tar'; digest=sha(p); assert digest==expected['archives'][str(slot)]['session'];
    assert ingest(slot,'restore-session',p).decode().strip()==digest

def sampler(done):
    with (out/'outer-samples.jsonl').open('w',buffering=1) as f:
        while not done.is_set():
            s=cohort.proc_stats(); s['node_meminfo']={line.split(':')[0]:int(line.split()[1]) for line in Path('/proc/meminfo').read_text().splitlines() if line.split(':')[0] in ('MemAvailable','Cached','MemFree','MemTotal','SwapFree','SwapTotal')}; s['disk']=shutil.disk_usage('/data/cubelet')._asdict(); print(json.dumps(s),file=f); done.wait(1)

expected=json.loads((archive/'manifest.json').read_text()) if loc=='new' else None; fingerprints={}; archives={}; done=threading.Event(); t=threading.Thread(target=sampler,args=(done,)); t.start(); relay=None
completed=False
assets=None
try:
    if loc=='new':
        assets=http.server.ThreadingHTTPServer(('10.0.2.15',28744),Assets); threading.Thread(target=assets.serve_forever,daemon=True).start()
    relay=sp.Popen(['socat','TCP4-LISTEN:28745,bind=10.0.2.15,reuseaddr,fork','TCP4:127.0.0.1:28746']);
    with urllib.request.urlopen('http://127.0.0.1:28746/v1/models',timeout=5) as r: assert any(x['id']=='qwen' for x in json.load(r)['data'])
    pool(enroll,all_slots,2); assert len(set(ids.values()))==len(all_slots); pool(lambda i:step(i,'resume',lambda:resume(i)),active,2); wave('first' if loc=='origin' else 'fresh'); pool(lambda i:step(i,'pause-between',lambda:pause(i)),active,2); pool(lambda i:step(i,'reopen',lambda:resume(i)),active,2)
    if loc=='new': pool(restore,active,3)
    wave('continued' if loc=='origin' else 'recovered')
    if loc=='origin' and not pilot:
        pool(export,all_slots,2); save(archive/'manifest.json',{'fingerprints':fingerprints,'sessions':history['continued'],'archives':archives})
    else: pool(lambda i:step(i,'pause-recovered',lambda:pause(i)),active,2)
    note('finished',cohort=len(active),registrations=len(all_slots),pilot=pilot)
    completed=True
finally:
    if assets: assets.shutdown(); assets.server_close()
    done.set(); t.join();
    if relay: relay.terminate(); relay.wait(timeout=8)
    for slot in sorted(ids):
        try:
            sid=owned(slot)
            if not completed and not pilot and slot in fingerprints:
                if api('GET',f'/sandboxes/{sid}')['state']=='running': guest(slot,'stop'); pause(slot)
                note('preserved-after-failure',slot=slot,id=sid)
            else:
                api('DELETE',f'/sandboxes/{sid}'); note('delete-requested',slot=slot,id=sid)
        except Exception as e: note('cleanup-error',slot=slot,error=str(e))
    try: note('residual',list=api('GET','/v2/sandboxes?'+urllib.parse.urlencode({'metadata':f'experiment={ns}','state':'running,paused','limit':100})))
    except Exception as e: note('cleanup-unverified',error=str(e))
