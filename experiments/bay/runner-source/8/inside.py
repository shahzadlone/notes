"""Runs as bench in one NixOS microVM. Only read the private guest project and HOME."""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

op, slot, stage = sys.argv[1:4]
assert stage in ('first', 'continued', 'migrated') and 1 <= int(slot) <= 25
home = Path.home(); repo = home / f'defradb{int(slot)}'; os.chdir(repo)
marker = f'nix8-{int(slot):02d}-{stage}'; turn = ('first', 'continued', 'migrated').index(stage) + 1
agent = home / '.omp/agent'
manifest = (repo/'Cargo.toml').read_text()
edition = re.search(r'^edition\s*=\s*"(\d+)"', manifest, re.M)[1]
version = re.search(r'^rust-version\s*=\s*"([.\d]+)"', manifest, re.M)[1]
assert (edition, version) == ('2021', '1.100')
if op == 'start':
    prompt = (f'Fixture {marker}. Cargo.toml says edition = "{edition}"; rust-version = "{version}". What is the Rust edition? Reply only with the year.' if turn == 1 else f'Fixture {marker}. What Rust edition did the previous turn report? Reply only with the year.')
    os.environ.update(PI_CODING_AGENT_DIR=str(agent), PI_SKIP_VERSION_CHECK='1', OMP_SKIP_VERSION_CHECK='1')
    os.execv('/payload/omp', ['omp','--offline','--no-tools','--no-title','--no-skills','--no-rules','--no-extensions','--no-context-files','--no-lsp','--motion','none','--thinking','off','--model','bench/qwen','--system-prompt','Answer the user in one short sentence.', *(['--continue'] if turn > 1 else []),prompt])
assert op == 'prove'
def git(*args):
    return subprocess.check_output(['git',*args], text=True).strip()

def snapshot():
    for path in (agent/'sessions').glob('*/*.jsonl'):
        try:
            contents=path.read_text(); entries=[json.loads(l) for l in contents.splitlines() if l]
        except (FileNotFoundError, json.JSONDecodeError):
            continue
        header=next(e for e in entries if e['type']=='session')
        msgs=[e['message'] for e in entries if e['type']=='message']; users=[m for m in msgs if m['role']=='user']; replies=[m for m in msgs if m['role']=='assistant' and m.get('stopReason') not in ('error','aborted')]
        if len(users)!=turn or len(replies)!=turn or msgs[-1] is not replies[-1] or marker not in str(users[-1]['content']): continue
        assert header['cwd']==str(repo) and all(f'nix8-{int(slot):02d}-{s}' in str(u['content']) for u,s in zip(users,('first','continued','migrated')))
        live=[]
        for proc in Path('/proc').iterdir():
            if not proc.name.isdecimal(): continue
            try:
                if (proc/'cwd').resolve(strict=True)==repo and (proc/'exe').resolve(strict=True)==Path('/payload/omp'): live.append(int(proc.name))
            except (OSError, RuntimeError): pass
        assert live, 'no same-cwd live omp process'
        return dict(id=header['id'],path=str(path),transcript=contents,boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),live=live,head=git('rev-parse','HEAD'),status=git('status','--porcelain'),index=git('rev-parse',':README.md'),dirty=hashlib.sha256(Path('README.md').read_bytes()).hexdigest(),note=Path('.bench-note').read_text().strip())
    return None
end=time.monotonic()+240
while time.monotonic()<end:
    evidence=snapshot()
    if evidence:
        print(json.dumps(evidence),flush=True); break
    time.sleep(0.5)
else: raise SystemExit('no settled assistant turn with matching marker')
