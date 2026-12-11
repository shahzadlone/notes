#!/usr/bin/env python3
"""Summarize evidence after a stopped #3/#5 run. No runtime calls."""
import json,sys
from pathlib import Path
p=Path(__file__).resolve().parents[1]/sys.argv[1]; raw=p/'observations'
ev=[json.loads(line) for line in (raw/'timings.jsonl').read_text().splitlines() if line.strip()]
vt=[json.loads(line) for line in (raw/'vitals.jsonl').read_text().splitlines() if line.strip()]
summary={'backend':p.name,'target':{'projects':50,'active':25},'measurements':{}}
for place,action in [('old','init'),('new','import'),('old','export')]:
    ok={r['slot'] for r in ev if r.get('phase')==place and r.get('action')==action and r.get('returncode')==0 and r.get('slot',0)>0}
    summary[place+'_'+action+'_slots']=len(ok)
stages={}
for stage in ('fresh','continue','migrated'):
    file=raw/(stage+'-herdr')/'summary.json'
    if not file.exists(): continue
    r=json.loads(file.read_text()); stages[stage]=r.get('per_slot',{})
    cwd_count=0
    for path in raw.glob(stage+'-*-live-cwds.txt'):
        i=path.name.split('-')[-3]; cwd_count+=any(l.split()[-1].endswith('/workspaces/defradb'+i) for l in path.read_text().splitlines() if l.split())
    summary['measurements'][stage]={k:v for k,v in r.items() if k!='per_slot'}
    summary['measurements'][stage]['verified_guest_omp_cwds']=cwd_count
for stage in ('continue','migrated'):
    summary[stage+'_matching_origin_ids']=sum(bool(row.get('id')) and row['id']==stages.get('fresh',{}).get(i,{}).get('id') for i,row in stages.get(stage,{}).items())
summary['elapsed_seconds']=max((r.get('elapsed',0) for r in ev),default=None)
summary['max_cgroup_memory_peak_mib']=round(max((int(s['memory.peak']) for s in vt),default=0)/2**20,2)
summary['unit_memory_events_end']=vt[-1]['memory.events'] if vt else None
summary['failed_steps']=[{k:r.get(k) for k in ('phase','slot','action','returncode','log')} for r in ev if r.get('returncode',0)!=0 and r.get('action')!='exec']
summary['full_lifecycle_demonstrated']=all(summary[k]==50 for k in ('old_init_slots','new_import_slots','old_export_slots')) and all(summary[k]==25 for k in ('continue_matching_origin_ids','migrated_matching_origin_ids')) and all(summary['measurements'].get(s,{}).get('verified_guest_omp_cwds')==25 for s in ('fresh','continue','migrated'))
print(json.dumps(summary,indent=2)); (p/'result.json').write_text(json.dumps(summary,indent=2)+'\n')
