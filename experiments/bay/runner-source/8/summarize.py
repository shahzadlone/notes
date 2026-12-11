"""Read own prior phases only. Emit compact evidence; never publish raw conversation logs."""
import csv
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

root=Path(sys.argv[1]); report={}; summary={'stages':report}; enrollment=root/'enrolled.tsv'
if enrollment.exists():
    with enrollment.open() as f: rows=list(csv.DictReader(f,delimiter='\t'))
    summary['registered']=len(rows); summary['distinct_slots']=len({r['slot'] for r in rows}); summary['registered_commits']=sorted({r['commit'] for r in rows})
    original=[r for r in rows if len(r['git_objects'])==40]
    if original: summary.update(timed_original_enrollments=len(original),original_enrollment_seconds=(int(original[-1]['setup_end_ns'])-int(original[0]['setup_start_ns']))/1e9)
    summary['post_crash_verified_slots']=len(rows)-len(original)

def js(path,default): return json.loads(path.read_text()) if path.is_file() else default
for stage in ('first','continued','migrated'):
    folder=root/stage
    if not folder.is_dir(): continue
    herdr=js(folder/'herdr/summary.json',{}); proofs=js(folder/'verified.json',{}); ready=js(folder/'ready.json',{}); stopped=js(folder/'shutdown.json',{})
    h={k:v for k,v in herdr.items() if k!='per_slot'}; values=sorted(float(r['ready_seconds']) for r in ready.values()); first=js(root/'first/verified.json',{}); fields=('head','status','index','dirty','note','path')
    h.update(registered_ready=len(ready),unique_boot_ids=len({r['boot_id'] for r in ready.values()}),live_omp_with_project_cwd=len([p for p in proofs.values() if p['live']]),unique_conversation_ids=len({p['id'] for p in proofs.values()}),same_id_as_first=sum(p['id']==first.get(i,{}).get('id') for i,p in proofs.items()),same_fixture_as_first=sum(all(p[k]==first.get(i,{}).get(k) for k in fields) for i,p in proofs.items()),clean_shutdowns=sum(not r.get('forced') and not r.get('already_exited') and r.get('socket_removed') and r['exit']==0 for r in stopped.values()))
    if 'wall_seconds' in h: h['herdr_wall_seconds']=h.pop('wall_seconds')
    h['session_slot_digest']=hashlib.sha256(json.dumps(sorted((int(i),p['id']) for i,p in proofs.items())).encode()).hexdigest()
    h['common_barrier_live_slots']=sum(bool(set(p['live']) & set(p.get('second_live',[]))) for p in proofs.values())
    h.update(js(folder/'elapsed.json',{})); h['cgroup_after']=js(folder/'cgroup-end.json',{}); h['preflight']=js(folder/'preflight.json',{})
    if values: h.update(p50_ssh_ready_s=statistics.median(values),p95_ssh_ready_s=values[math.ceil(.95*len(values))-1])
    report[stage]=h
cold=root/'cold-copy.tsv'
if cold.exists():
    with cold.open() as f: rows=list(csv.DictReader(f,delimiter='\t'))
    summary['copied_disks']=len(rows)
    summary['active_disk_copy_and_hash_seconds']=sum(int(r['end_ns'])-int(r['start_ns']) for r in rows)/1e9
    if rows: summary.update(copied_apparent_bytes=sum(int(r['apparent_bytes']) for r in rows),copied_allocated_bytes=sum(512*int(r['allocated_blocks']) for r in rows),disk_copy_and_dual_hash_wall_seconds=(int(rows[-1]['end_ns'])-int(rows[0]['start_ns']))/1e9)
print(json.dumps(summary,indent=2))
