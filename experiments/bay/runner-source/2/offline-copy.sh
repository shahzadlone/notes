#!/bin/bash
# Selectively export lab files through read-only UNIX NBD with L1 stopped. No host FUSE or NBD kernel mount.
set -euo pipefail
repo=$(cd "$(dirname "$0")/../.." && pwd); n=$1; [[ $n =~ ^(2|7)$ ]]; D=$repo/experiments/.lab/nested; dest=$repo/experiments/$n/new
[[ ! -s $D/seed/qemu.pid ]] || { p=$(cat "$D/seed/qemu.pid"); [[ ! -e /proc/$p ]] || { echo 'L1 is not stopped' >&2; exit 1; }; }
umask 077; mkdir -p "$dest"; chmod 700 "$dest"; tmp=$(mktemp -d "$D/seed/r.XXXX"); export LD_LIBRARY_PATH="$D/root/usr/lib" QEMU_MODULE_DIR="$D/root/usr/lib/qemu" PYTHONPATH="$D/root/usr/lib/python3.14/site-packages:$D/tsk"; cd "$tmp"
"$D/root/usr/bin/qemu-nbd" --read-only -f qcow2 --socket="$tmp/s" --fork --pid-file="$tmp/pid" "$D/cloud/lab.qcow2"; trap 'p=$(cat "$tmp/pid" 2>/dev/null) && kill "$p" 2>/dev/null || :; rm -f "$tmp/s" "$tmp/pid"; rmdir "$tmp"' EXIT
/usr/bin/python3 "$repo/experiments/2/extract.py" "$tmp/s" "$n" "$dest"; du -sk "$dest"/*
