#!/usr/bin/env python3
"""Inside a project VM. Print only a completed response with this phase's nonce."""
import glob,json,os,sys,time
slot,phase=sys.argv[1:3]
marker=f'bench-{int(slot):02}-{phase}'
for _ in range(300):
    for filename in glob.glob('/work/home/.omp/agent/sessions/*/*.jsonl'):
        try:
            entries=[json.loads(line) for line in open(filename) if line.strip()]
        except (OSError,ValueError): continue
        header=next((e for e in entries if e.get('type')=='session'),{})
        messages=[e['message'] for e in entries if e.get('type')=='message' and 'message' in e]
        turns=[k for k,m in enumerate(messages) if m.get('role')=='user' and marker in str(m.get('content'))]
        if not turns: continue
        replies=[m for m in messages[turns[-1]+1:] if m.get('role')=='assistant' and m.get('stopReason') not in ('error','aborted')]
        if not replies: continue
        text=' '.join(b.get('text','') for b in replies[-1].get('content',[]) if b.get('type')=='text')
        pids=[]
        for d in glob.glob('/proc/[0-9]*/exe'):
            try:
                if os.readlink(d)=='/opt/bay/omp': pids.append(int(d.split('/')[2]))
            except OSError: pass
        print(json.dumps(dict(slot=int(slot),phase=phase,id=header.get('id'),cwd=header.get('cwd'),user_turns=sum(m.get('role')=='user' for m in messages),reply=text[:500],correct='2021' in text,pids=pids,boot_id=open('/proc/sys/kernel/random/boot_id').read().strip())))
        sys.exit(0)
    time.sleep(1)
sys.exit(1)
