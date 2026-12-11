#!/usr/bin/env python3
"""Read named experiment files from a shut-down qcow2 through a UNIX NBD socket, without mounting. Supports only ordinary ext4 files."""
import hashlib,os,sys
from pathlib import Path
import nbd,pytsk3 as t
sock,n,dest=sys.argv[1:]; assert n in ('2','7'); dest=Path(dest); part=2099200*512
client=nbd.NBD(); client.connect_unix(sock)
class Image(t.Img_Info):
    def __init__(self): super().__init__(url='',type=t.TSK_IMG_TYPE_EXTERNAL)
    def get_size(self): return client.get_size()
    def read(self,offset,size): return bytes(client.pread(size,offset))
    def close(self): pass
image=Image(); fs=t.FS_Info(image,offset=part); block=fs.info.block_size
names=[f'disks/defradb{i}.raw' for i in range(1,51)]
if n=='2': names += [f'exports/{i}.tar.zst' for i in range(1,51)]
else: names += ['base.qcow2']+[f'{sub}/{i}.{suffix}' for sub,suffix in [('roots','qcow2'),('domains','xml'),('nvram','fd')] for i in range(1,51)]
for name in names:
    src=fs.open('/var/lib/bay'+n+'/new/'+name); size=src.info.meta.size; dst=dest/name; dst.parent.mkdir(parents=True,exist_ok=True); tmp=dst.with_suffix(dst.suffix+'.partial')
    with tmp.open('wb') as out:
        if size<=1024*1024: out.write(src.read_random(0,size))
        else:
            attrs=[a for a in src if a.info.type==t.TSK_FS_ATTR_TYPE_DEFAULT]; assert len(attrs)==1,(name,len(attrs)); runs=list(attrs[0]); assert runs,(name,'no extents')
            for run in runs:
                if run.flags & t.TSK_FS_ATTR_RUN_FLAG_SPARSE: continue
                if run.flags & t.TSK_FS_ATTR_RUN_FLAG_FILLER:
                    # TSK represents an extent-map gap with addr=0/FILLER. No physical blocks to copy.
                    assert run.addr==0 and not any(src.read_random(run.offset*block,min(block,size-run.offset*block))),name
                    continue
                assert run.addr>0,(name,run.addr,run.flags)
                off=run.offset*block; length=min(size-off,run.len*block); out.seek(off); src_off=part+run.addr*block
                while length>0:
                    chunk=min(4*1024*1024,length); buf=client.pread((chunk+511)//512*512,src_off); out.write(memoryview(buf)[:chunk]); src_off+=chunk; length-=chunk
            out.truncate(size)
    os.replace(tmp,dst)
    print(name,size,flush=True)
client.shutdown()
