#!/usr/bin/env python3
"""Avoid synchronous transparent-hugepage compaction for this QEMU process only."""
import ctypes,os,sys
libc=ctypes.CDLL(None,use_errno=True)
if libc.prctl(41,1,0,0,0)!=0: raise OSError(ctypes.get_errno(),'PR_SET_THP_DISABLE')
os.execv(sys.argv[1],sys.argv[1:])
