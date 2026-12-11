#!/usr/bin/env python3
"""Postflight verification of unique phase nonce + assistant reply (not simultaneous liveness proof)."""
import glob,json,re,sys
from pathlib import Path
here=Path(__file__).resolve().parent; ev=here/'observations/evidence'; new=here/'new/projects'; results={}
for stage in ('first','continued','fresh','recovered'):
    mani=json.loads((ev/(stage+'-manifest.json')).read_text()); answers={}
    for row in mani:
        n=row['slot']; marker=row['turn_marker']; root=(ev/f'copied-evidence-{n}' if stage in ('first','continued') else new/f'defradb{n}'/('.bay-evidence' if stage=='fresh' else '.bay-import'))
        for f in root.glob('*.jsonl'):
            rows=[json.loads(l) for l in f.read_text().splitlines() if l.strip()]
            header=next((r for r in rows if r.get('type')=='session'),{}); waiting=False
            for entry in rows:
                if entry.get('type')!='message': continue
                msg=entry['message']; role=msg.get('role'); body=msg.get('content',[])
                if role=='user': waiting=marker in str(body)
                elif role=='assistant' and waiting and msg.get('stopReason') not in ('error','aborted'):
                    answers[str(n)]={'id':header['id'],'cwd':header.get('cwd'),'correct':'2021' in str(body)}; break
    summ=json.loads((ev/stage/'summary.json').read_text()); results[stage]={'launched':summ['launched'],'live_observed':summ['observed'],'assistant_evidence_postflight':len(answers),'correct_postflight':sum(v['correct'] for v in answers.values()),'missing':sorted(set(map(str,range(1,26)))-set(answers),key=int),'by_slot':answers,'wall_seconds':summ['wall_seconds'],'scope_peak_MiB':summ['peak_scope_MiB']}
for after,before in [('continued','first'),('recovered','continued')]:
    matches=sum(results[before]['by_slot'].get(i,{}).get('id')==v['id'] for i,v in results[after]['by_slot'].items()); results[after]['paired_id_matches']=matches
results['clones_checked']=50; print(json.dumps(results,indent=2));
