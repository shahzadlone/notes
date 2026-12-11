"""Runs inside one project VM as user. No routing to the lab or external network."""
import base64
import hashlib
import http.server
import json
import os
import subprocess
import sys
from pathlib import Path

HOME = Path('/home/user')
REV = '9ec3af48c07d655bb974ca1f13e332ce1df5bcb3'


def run(*args, cwd=None):
    return subprocess.check_output(args, cwd=cwd)


def repo(slot, moved=False):
    return HOME / ('new' if moved else 'origin') / f'defradb{slot}'


def fixture(slot):
    d = repo(slot)
    d.parent.mkdir(exist_ok=True)
    run('git', 'clone', '--quiet', '--no-local', '/opt/bench/seed.gitbundle', str(d))
    run('git', 'checkout', '--quiet', '--detach', REV, cwd=d)
    run('git', 'remote', 'remove', 'origin', cwd=d)
    note = d / 'bench-staged.txt'
    note.write_text(f'project {slot} staged\n')
    run('git', 'add', '--', note.name, cwd=d)
    with (d / 'Cargo.toml').open('a') as dst:
        dst.write(f'\n# experiment 9 project {slot}\n')
    (d / 'bench-note.txt').write_text(f'project {slot} unpublished note\n')
    (d / 'bench-note-link').symlink_to('bench-note.txt')


def signature(slot, moved):
    d = repo(slot, moved)
    def git(*args):
        return run('git', *args, cwd=d)
    return {'slot': slot, 'head': git('rev-parse','HEAD').decode().strip(),
            'staged_sha256': hashlib.sha256(git('diff','--cached','--binary')).hexdigest(),
            'dirty_sha256': hashlib.sha256(git('diff','--binary')).hexdigest(),
            'note_sha256': hashlib.sha256((d/'bench-note.txt').read_bytes()).hexdigest(),
            'symlink_target': os.readlink(d/'bench-note-link'),
            'status': git('status','--porcelain=v1','--untracked-files=all').decode(),
            'tree': git('write-tree').decode().strip()}


def proof(slot, phase):
    moved = phase in ('fresh','recovered')
    d = repo(slot, moved)
    live = []
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            if (proc/'cwd').resolve(strict=True) == d and (proc/'exe').resolve(strict=True).name == 'omp':
                live.append(int(proc.name))
        except (OSError, RuntimeError):
            pass
    sessions = HOME/'.omp/agent/sessions'
    for p in sessions.glob('**/*.jsonl'):
        try:
            rows = [json.loads(l) for l in p.read_text().splitlines() if l]
        except (ValueError,OSError):
            continue
        h = next((o for o in rows if o['type']=='session'), {})
        msgs = [o['message'] for o in rows if o.get('type')=='message']
        turns = [str(m['content']) for m in msgs if m.get('role')=='user']
        if not turns or f'e9-{slot:02}-{phase}' not in turns[-1] or not msgs or msgs[-1].get('role')!='assistant':
            continue
        last = msgs[-1]
        if last.get('stopReason') in ('error','aborted') or not live:
            continue
        text = ' '.join(b.get('text','') for b in last['content'] if isinstance(b,dict) and b.get('type')=='text')
        return {'id':h['id'],'file':str(p),'header_cwd':h['cwd'],'actual_cwd':str(d),'live_pids':live,'turns':turns,'reply':text[:350],'correct':text.strip()=='2021'}
    return None


class Relay(http.server.BaseHTTPRequestHandler):
    # A fixed route and fixed destination on the operator side. No general proxy, no keys.
    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        if self.path != '/v1/chat/completions' or not 0 < length <= 1024*1024:
            self.send_error(400); return
        request = json.loads(self.rfile.read(length))
        if request.get('model') != 'qwen':
            self.send_error(403); return
        print(json.dumps({'request':request}), flush=True)
        result = json.loads(sys.stdin.readline())
        body = base64.b64decode(result['body'], validate=True)
        self.send_response(result['status']); self.send_header('Content-Type',result['type']); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass


if __name__=='__main__':
    op = sys.argv[1]
    if op == 'serve':
        with http.server.HTTPServer(('127.0.0.1',28746), Relay) as server:
            print('{"ready":true}',flush=True); server.serve_forever()
    elif op == 'init':
        fixture(int(sys.argv[2])); print(json.dumps(signature(int(sys.argv[2]),False)))
    elif op == 'signature':
        print(json.dumps(signature(int(sys.argv[2]),sys.argv[3]=='new')))
    elif op == 'proof':
        print(json.dumps(proof(int(sys.argv[2]),sys.argv[3])))
    else:
        raise SystemExit('unknown operation')
