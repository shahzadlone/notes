"""Stage the public Qwen GGUF in parallel; verify each range and final upstream digest."""
import concurrent.futures as cf
import hashlib
from pathlib import Path
import os
import subprocess

root = Path(__file__).resolve().parent / '.lab/cache'
root.mkdir(parents=True, exist_ok=True)
size = 491400064
sha = '1d9614638d18024d0fbb36575a15f1302a3adf044df10345688ec4f6e1c4ff32'
file = 'qwen2.5-coder-0.5b-instruct-q4_k_m.gguf'
urls = [f'https://modelscope.cn/models/Qwen/Qwen2.5-Coder-0.5B-Instruct-GGUF/resolve/master/{file}', f'https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B-Instruct-GGUF/resolve/main/{file}']
block = 4 * 1024 * 1024
out = root / 'qwen-verified.gguf'
if out.exists():
    with out.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != sha: raise SystemExit('Existing model failed verification')
    raise SystemExit(0)
parts = root/'model-parts'; parts.mkdir(exist_ok=True)
def fetch(i):
    a, b = i*block, min(size, (i+1)*block)-1
    p = parts/str(i)
    if p.exists() and p.stat().st_size == b-a+1: return p
    for attempt in range(4):
        r = subprocess.run(['curl','-fsSL','--connect-timeout','10','--max-time','110','--range',f'{a}-{b}',urls[attempt%2]+f'?part={i}', '-o',str(p)+'.partial','-w','%{http_code}'],capture_output=True)
        temp = Path(str(p)+'.partial')
        if r.returncode == 0 and r.stdout == b'206' and temp.stat().st_size == b-a+1:
            os.replace(temp,p); return p
    raise RuntimeError(f'Unable to download part {i}')
with cf.ThreadPoolExecutor(20) as pool:
    paths = list(pool.map(fetch,range((size+block-1)//block)))
h = hashlib.sha256(); tmp = out.with_suffix('.partial')
with tmp.open('wb') as dst:
    for path in paths:
        with path.open('rb') as src:
            while data := src.read(1024*1024): dst.write(data); h.update(data)
if h.hexdigest()!=sha: raise SystemExit('Model digest mismatch')
os.replace(tmp,out); print(sha, out)
