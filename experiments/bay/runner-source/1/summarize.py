"""Render the baseline evidence without opening any personal session store."""
import csv, json, math, sys
from pathlib import Path
P=Path(__file__).resolve().parent
run=P/(sys.argv[1] if len(sys.argv)>1 else 'run')
def percentile(xs,p): return sorted(xs)[math.ceil(p*len(xs))-1]
# Collection used epoch seconds followed by an unpadded field. The first ten
# digits are Unix seconds; discard fractional digits rather than guessing.
with (P/'clone-times.tsv').open() as f: clones=[(int(i),int(s[:10]),int(e[:10]),int(rc)) for i,s,e,rc in csv.reader(f,delimiter='\t')]
secs=[e-s for _,s,e,rc in clones if rc==0]
print(f'Public Git: {len(secs)}/{len(clones)} newly completed; user supplied #1. Wall span {max(c[2] for c in clones)-min(c[1] for c in clones)}s; per-clone median {percentile(secs,.5)}s, p95 {percentile(secs,.95)}s (whole seconds).')
print('\n| Stage | Accepted commands | Repo cwd live together | Answer records | Correct answer | Wait p50 / p95 s | Wall s | Peak scope MiB | Scope CPU s | Host busy % | Min host available MiB | Scope OOM kills |')
print('|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
for phase in ('first','continued','fresh','recovered'):
    path=run/phase
    if not (path/'summary.json').exists(): continue
    r=json.loads((path/'summary.json').read_text()); arr=json.loads((path/'live-omp.json').read_text()) if (path/'live-omp.json').exists() else []; manifest=json.loads((run/(phase+'-manifest.json')).read_text()); matches=len({v['cwd'] for v in arr} & {v['cwd'] for v in manifest}); ms=list(csv.DictReader((path/'metrics.csv').open())); oom=int(ms[-1]['cgroup_oom_kill'])-int(ms[0]['cgroup_oom_kill']); print(f"| {phase} | {r['launched']} | {matches} | {r['observed']} | {r['correct_assistant_replies']} | {r['p50_observed_seconds']} / {r['p95_observed_seconds']} | {r['wall_seconds']} | {r['peak_scope_MiB']} | {r['scope_cpu_seconds']:.1f} | {r['host_busy_pct']} | {r['min_host_available_MiB']} | {oom} |")
if (run/'summary.json').exists():
    s=json.loads((run/'summary.json').read_text()); print('\n'+', '.join(f'{k}: {v}' for k,v in s.items() if not k.startswith('source_and'))+'.'); print('`du -sk` totals, source and destination (GiB): '+', '.join(f'{sum(int(l.split()[0]) for l in t.splitlines())/1024**2:.3f}' for t in s['source_and_destination_allocated_kib_du'])+'. These are per-tree allocated block counts, not unique Btrfs physical bytes.')
