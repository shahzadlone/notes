"""Offline exporter inside dedicated rescue VM. Reads original disks only through throwaway overlays."""
import hashlib,json,os,re,socket,subprocess as sp,time
from pathlib import Path
assert socket.gethostname()=='cube10-rescue'; start=time.monotonic(); src=Path('/mnt/cube-root/root/cube10'); out=Path('/mnt/archive/transfer'); out.mkdir(mode=0o700); files=next(Path('/mnt/cube-xfs/storage/xfs/objects/volumes').glob('*build-rootfs')); m=Path('/mnt/slot'); m.mkdir(exist_ok=True)
ids=json.loads((src/'evidence/run/owned.json').read_text()); ev=[json.loads(l) for l in (src/'evidence/run/events.jsonl').read_text().splitlines()]; expected={str(e['slot']):e['fingerprint'] for e in ev if e['event']=='enrollment'}; assert len(expected)==50; result={'fingerprints':{},'archives':{},'sessions':{},'session_evidence':{},'export_mode':'crash-stopped node; project bytes and actual persisted omp sessions'}
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
layers=sorted(files.glob('sb-*-rootfs-gen0'))+sorted(files.glob('tpl-snap-*-rootfs')); packer=src/'inputs/omp'; env=dict(os.environ,HOME='/root/clean-omp-home',PI_CODING_AGENT_DIR='/root/clean-omp-home/agent',OMP_SKIP_VERSION_CHECK='1',PI_SKIP_VERSION_CHECK='1'); Path(env['PI_CODING_AGENT_DIR']).mkdir(parents=True,mode=0o700,exist_ok=True)
for layer in layers:
    is_live=layer.name.startswith('sb-'); key=next((k for k,v in ids.items() if layer.name==f'sb-{v}-rootfs-gen0'),layer.name); sp.run(['mount','-o','loop',layer,m],check=True); sp.run(['mount','-o','remount,ro',m],check=True)
    try:
        roots=list(m.glob('disk/*/upper/home/bench/projects/defradb*')); assert len(roots)==1;(repo,)=roots; key=repo.name.removeprefix('defradb'); assert key in expected; home=repo.parent.parent
        is_live=layer.name.startswith('sb-')
        if is_live: assert layer.name=='sb-'+ids[key]+'-rootfs-gen0'
        fp=expected[key]; info=result['archives'].setdefault(key,{})
        if 'repo' not in info:
            try:
                assert (repo/'.git').is_dir() and not (repo/'.git/objects/info/alternates').exists(); assert sha(repo/'cube10-note.txt')==fp['note'] and sha(repo/'cube10-stage.txt')==fp['dirty']; path=out/f'repo-{key}.tar'; sp.run(['tar','-C',repo.parent,'-cf',path,repo.name],check=True); info.update(repo=sha(path),repo_bytes=path.stat().st_size,cold_layer=layer.name); result['fingerprints'][key]=fp
            except (AssertionError,OSError,sp.CalledProcessError) as e:
                print('project not exportable from this layer',key,str(e),flush=True)
        if not is_live: continue
        session=list((home/'.omp/agent/sessions').glob('*/*.jsonl')); assert len(session)<=1
        if session:
            f=session[0]; rows=[]
            for line in f.read_text(errors='replace').splitlines():
                try: rows.append(json.loads(line))
                except json.JSONDecodeError: break
            header=next((r for r in rows if r.get('type')=='session'),None); msgs=[r['message'] for r in rows if r.get('type')=='message']; users=[i for i,v in enumerate(msgs) if v['role']=='user']; turns=[i for i,v in enumerate(msgs) if v['role']=='assistant' and v.get('stopReason') not in ('aborted','error')]
            if not header or not users:
                result['session_evidence'][key]={'incomplete_file_bytes':f.stat().st_size,'reason':'no persisted session header or user message after journal recovery'}; continue
            assert header['cwd']==fp['cwd'] and f'bench-cube10-{int(key):02}-first' in str(msgs[users[-1]]); text=' '.join(b['text'] for b in msgs[turns[-1]].get('content',[]) if b.get('type')=='text') if turns and turns[-1]>users[-1] else ''; detail={'id':header['id'],'header_cwd':header['cwd'],'users':len(users),'assistant_turns':len(turns),'answer':text,'correct':bool(re.search(r'\b2021\b',text))}; result['session_evidence'][key]=detail; target=out/f'session-{key}.tar'; sp.run([packer,'session','pack',f,target],check=True,env=env,stdout=sp.DEVNULL); info.update(session=sha(target),session_bytes=target.stat().st_size); result['sessions'][key]=detail
        print(json.dumps({'slot':key,'archive':info,'seconds':round(time.monotonic()-start,3)}),flush=True)
    except (OSError,sp.CalledProcessError) as e:
        print('read failure',key,str(e),flush=True)
        result['session_evidence'][key]={'cold_read_error':str(e)}; print('unrecoverable current layer',key,str(e),flush=True)
    finally: sp.run(['umount',m],check=True)
result['missing_repos']=sorted(set(expected)-set(result['fingerprints']),key=int); (out/'manifest.json').write_text(json.dumps(result,indent=2)+'\n'); print('Completed read:',len(result['fingerprints']),'exported clones and',len(result['sessions']),'sessions',flush=True)
