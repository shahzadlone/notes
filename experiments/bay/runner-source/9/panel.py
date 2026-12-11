"""One Herdr pane, one secure E2B PTY. The generated stack key stays outside the guest."""
import base64
import http.client
import json
import os
import select
import shlex
import sys
import termios
import threading
import time
import tty
from pathlib import Path

ROOT = Path('/root/bay/e9')


def local():
    # Never fall back to the SDK's E2B Cloud defaults. Only an isolated local installation.
    if os.getuid() != 0 or Path('/etc/hostname').read_text().strip() != 'bay-lab':
        raise RuntimeError('requires the disposable root lab')
    key = (ROOT/'key').read_text().strip()
    if not key.startswith('e2b_'):
        raise RuntimeError('missing per-install team key')
    return dict(api_key=key, api_url='http://127.0.0.1:3000', sandbox_url='http://127.0.0.1:3002', domain='localhost')


def main(path):
    started = time.monotonic()
    # Herdr starts this executable in a private HOME; trust only our own job file.
    from e2b import Sandbox, PtySize
    job = json.loads(path.read_text())
    i, phase = job['slot'], job['phase']
    sandbox = Sandbox.connect(job['sandbox_id'], timeout=3600, **local())
    relay = sandbox.commands.run('exec python3 /opt/bench/guest.py serve', user='user', background=True, stdin=True, timeout=360)
    ready = threading.Event(); remainder = ''; forwarded = 0

    def output(chunk):
        nonlocal remainder, forwarded
        remainder += chunk
        while '\n' in remainder:
            line, remainder = remainder.split('\n',1); msg = json.loads(line)
            if msg.get('ready'):
                ready.set(); continue
            req = msg['request']; forwarded += 1
            if forwarded > 4 or req.get('model') != 'qwen':
                raise ValueError('fixed-model relay request limit')
            start = time.monotonic()
            conn = http.client.HTTPConnection('127.0.0.1',28746,timeout=150)
            try:
                conn.request('POST','/v1/chat/completions',json.dumps(req).encode(),{'Content-Type':'application/json'})
                response = conn.getresponse(); body = response.read(2**20+1)
                if len(body)>2**20:
                    raise RuntimeError('model response exceeds byte budget')
                result = {'status':response.status,'type':response.getheader('Content-Type','text/event-stream'),'body':base64.b64encode(body).decode()}
                relay.send_stdin(json.dumps(result)+'\n')
                with path.with_suffix('.inference.jsonl').open('a') as f:
                    print(json.dumps({'status':response.status,'seconds':round(time.monotonic()-start,3),'bytes':len(body)}),file=f)
            finally:
                conn.close()

    threading.Thread(target=lambda:relay.wait(on_stdout=output),daemon=True).start()
    if not ready.wait(25):
        raise RuntimeError('in-guest loopback relay did not become ready')
    prompt = (f'Fixture e9-{i:02}-{phase}. Cargo.toml says edition = "2021"; rust-version = "1.100". What is the Rust edition? Reply only with the year.' if phase in ('first','fresh') else f'Fixture e9-{i:02}-{phase}. What Rust edition did the previous turn report? Reply only with the year.')
    cwd = f'/home/user/{"new" if phase in ("fresh","recovered") else "origin"}/defradb{i}'
    pty = sandbox.pty.create(PtySize(rows=32, cols=110), user='user', cwd=cwd, timeout=360)
    ready_seconds = time.monotonic()-started
    path.with_suffix('.process.json').write_text(json.dumps({'pty_pid':pty.pid,'relay_pid':relay.pid,'sandbox':sandbox.sandbox_id,'cwd':cwd,'ready_unix':time.time()}))
    args = ['/usr/local/bin/omp','--offline','--no-tools','--no-title','--no-skills','--no-rules','--no-extensions','--no-context-files','--no-lsp','--motion','none','--thinking','off','--model','bench/qwen','--system-prompt','Answer the user in one short sentence.']
    if phase=='continued': args.append('--continue')
    if phase=='recovered': args.extend(['--resume',job['rebound']])
    argv = ['env','-i','HOME=/home/user','USER=user','PATH=/usr/local/bin:/usr/bin:/bin','LANG=C.UTF-8','TERM=xterm-256color','PI_CODING_AGENT_DIR=/home/user/.omp/agent','OMP_SKIP_VERSION_CHECK=1','PI_SKIP_VERSION_CHECK=1',*args,prompt]
    submitted = time.monotonic()
    sandbox.pty.send_stdin(pty.pid,('cd -- '+shlex.quote(cwd)+' && exec '+shlex.join(argv)+'\n').encode())
    stop = threading.Event()

    def prove():
        while not stop.wait(1.5):
            result = sandbox.commands.run(f'python3 /opt/bench/guest.py proof {i} {phase}',user='user',timeout=20)
            ev = json.loads(result.stdout)
            if ev:
                if pty.pid not in ev['live_pids']:
                    continue
                ev.update(sandbox=sandbox.sandbox_id,unix=time.time(),pty_pid=pty.pid,ready_seconds=ready_seconds,answer_seconds=time.monotonic()-started,submit_to_answer_seconds=time.monotonic()-submitted)
                dest = path.with_suffix('.proof.json'); tmp = dest.with_suffix('.tmp'); tmp.write_text(json.dumps(ev)); tmp.replace(dest); return

    def stream_pty():
        try:
            pty.wait(on_pty=lambda data: os.write(1,data))
        finally:
            stop.set()

    threading.Thread(target=prove,daemon=True).start(); threading.Thread(target=stream_pty,daemon=True).start()
    previous = termios.tcgetattr(0)
    try:
        tty.setraw(0)
        while not stop.is_set():
            if select.select([0],[],[],.5)[0]:
                data = os.read(0,2048)
                if not data: break
                sandbox.pty.send_stdin(pty.pid,data)
    finally:
        termios.tcsetattr(0,termios.TCSANOW,previous); stop.set(); relay.kill(); pty.kill()

if __name__=='__main__':
    main(Path(sys.argv[1]))
