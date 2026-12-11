#!/usr/bin/env python3
"""Summarize exported evidence beside the requested numbered experiment."""
import csv,json,statistics,sys
from pathlib import Path
exp=Path(__file__).resolve().parents[1]/sys.argv[1]; evidence=exp/'evidence'; waves={}; ids={}
for p in sorted((evidence/'results').glob('*/herdr/summary.json')):
    data=json.loads(p.read_text()); d=p.parents[1]; rows=[json.loads(x.read_text()) for x in sorted(d.glob('[0-9]*.json'))]; ident={r['slot']:r['id'] for r in rows}; ids[d.name]=ident; live=d/'live.json'; tty=json.loads(live.read_text()) if live.exists() else {}
    waves[d.name]={k:data[k] for k in ('requested','launched','observed','wall_seconds','p50_observed_seconds','p95_observed_seconds','host_busy_pct','min_host_available_MiB','socket_removed_on_stop')}; waves[d.name].update(distinct_kernels=len({r['boot_id'] for r in rows}),non_error_assistant_replies=len(rows),correct_editions=sum(r['correct'] for r in rows),distinct_session_ids=len(set(ident.values())),simultaneous_correct_cwds=tty.get('stable_live_projects'),header_cwds_correct=sum(r['cwd']==f'/work/defradb{r["slot"]}' for r in rows),distinct_turn_counts=sorted({r['user_turns'] for r in rows}))
for tag in ('continued','restored'):
    if tag in ids and 'first' in ids: waves[tag]['matching_first_ids']=sum(ids['first'].get(k)==v for k,v in ids[tag].items())
host=[]
for f in evidence.glob('host-*.csv'):
    with f.open() as h: samples=list(csv.DictReader(h))
    if samples:
        host.append(dict(log=f.name,min_host_available_mib=min(int(r['host_available_kib']) for r in samples)//1024,peak_lab_qemu_rss_mib=max(int(r['qemu_rss_kib']) for r in samples)//1024,swapout_pages=int(samples[-1]['host_pswpout_pages'])-int(samples[0]['host_pswpout_pages']),peak_full_memory_psi=max(float(r['psi_full_avg10']) for r in samples)))
summary={'measurement_scope':'Herdr and L2 inner guests inside L1; wave host fields are L1-wide; host csv covers outer QEMU and whole laptop separately. Proof-file response times include observer latency. Cold copy same machine, not hardware portability.','waves':waves,'host':host}; (evidence/'ledger.json').write_text(json.dumps(summary,indent=2)+'\n'); print(json.dumps(summary,indent=2))
