"""Summarize completed observations only. Missing utterances/stages yield null percentiles."""
import json, math, statistics, sys
from pathlib import Path
base=Path(__file__).resolve().parent; obs=base/'observations'
def rows(p): return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []
def stats(x):
    v=sorted(x); return {'n':len(v),'p50':round(statistics.median(v),3) if v else None,'p95_nearest_rank':round(v[math.ceil(.95*len(v))-1],3) if v else None,'max':round(max(v),3) if v else None}
def report(run,host):
    ev=rows(run/'events.jsonl'); times={}; stages={}
    for r in ev:
        if r['event']=='completed': times.setdefault(r['phase'],[]).append(r['wall'])
    for stage in ('first','continued','fresh','recovered'):
        path=run/(stage+'-proofs'); proofs=[]; unreadable=[]
        for f in path.glob('[0-9]*.json'):
            try: proofs.append(json.loads(f.read_text()))
            except (UnicodeDecodeError,json.JSONDecodeError): unreadable.append(f.name)
        census=next((e for e in ev if e['event']=='concurrent-census' and e['phase']==stage),{}); summary=run/stage/'summary.json'; su=json.loads(summary.read_text()) if summary.exists() else {}; stages[stage]=dict(persisted=len(proofs),distinct_ids=len({p['id'] for p in proofs}),unreadable=unreadable,correct=sum(p['correct'] for p in proofs),verified_distinct_guest_cwds=len({(p['slot'],p['fingerprint']['cwd']) for p in proofs if any(o['cwd']==p['fingerprint']['cwd'] for o in p['live'])}),census=census.get('observed'),guest_to_reply_s=stats([p['turn_to_observed_seconds'] for p in proofs]),herdr_wave_s=su.get('wall_seconds'),herdr_socket_closed=su.get('socket_removed_on_stop'))
    samples=sum((rows(p) for p in host),[]); end=ev[-1]['time'] if ev else 0
    if ev and not any(e['event'] in ('finished','residual') for e in ev):
        end=next((s['utc'] for s in samples if s.get('guard') and s['utc']>end),end)
    samples=[s for s in samples if ev and ev[0]['time']-1<=s['utc']<=end+1]; samples.sort(key=lambda s:s['utc']); h=None
    if samples:
        a,b=samples[0],samples[-1]; h=dict(samples=len(samples),span_s=round(b['utc']-a['utc'],3),outer_qemu_peak_sample_rss_mib=round(max(s['status']['VmRSS'] for s in samples)/1024,1),cpu_s=round(b['cpu_sec']-a['cpu_sec'],3),read_bytes=b['io']['read_bytes']-a['io']['read_bytes'],write_bytes=b['io']['write_bytes']-a['io']['write_bytes'],min_laptop_available_mib=min(s['host']['MemAvailable'] for s in samples)//1024,peak_full_psi=max(s['psi_full_avg10'] for s in samples),swapin_pages=b['swap_pages']['pswpin']-a['swap_pages']['pswpin'],swapout_pages=b['swap_pages']['pswpout']-a['swap_pages']['pswpout'],guards=[s.get('guard') for s in samples if s.get('guard')])
    return {'elapsed_s':round(ev[-1]['seconds']-ev[0]['seconds'],3) if ev else None,'unique_sandbox_ids':len({r['id'] for r in ev if r['event']=='sandbox'}),'clones_verified':len({r['slot'] for r in ev if r['event']=='enrollment'}),'operation_s':{k:stats(v) for k,v in times.items()},'stages':stages,'outer_scope':h,'failures':[r for r in ev if r['event'] in ('failed','cleanup-error','cleanup-unverified')],'matched_deletes':sum(r['event']=='delete-requested' for r in ev),'paused_retained':sum(r['event']=='preserved-after-failure' for r in ev),'residual_count':next((len(r['list']) for r in reversed(ev) if r['event']=='residual'),None),'finished':any(r['event']=='finished' for r in ev)}
result={}
for loc in ('origin','sourcepilot','new'):
    host=list(obs.glob(loc+'-laptop*.jsonl'))
    for tag in ('pilot','first-enrollment','run','migration-pilot'):
        path=obs/loc/tag
        if path.exists(): result[loc+'/'+tag]=report(path,host)
print(json.dumps(result,indent=2))
