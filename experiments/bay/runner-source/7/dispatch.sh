#!/bin/bash
# Own worker process. Only Main or #6 writes the release word after #6 shutdown.
set -euo pipefail
repo=$(cd "$(dirname "$0")/../.." && pwd); cd "$repo"; fifo=experiments/.lab/nested/seed/release-7; [[ -p $fifo ]] || mkfifo -m 600 "$fifo"; read -r go < "$fifo"; [[ $go == GO ]] || exit 2
lab=experiments/2/lab.sh; e=experiments/7/evidence; mkdir -p "$e"
# A clean external boot allows #7 to use its own capacity decision; the lab has no other live trial.
if [[ -s experiments/.lab/nested/seed/qemu.pid ]]; then p=$(cat experiments/.lab/nested/seed/qemu.pid); if [[ -e /proc/$p ]]; then "$lab" stop; timeout 100 pidwait -p "$p" || [[ ! -e /proc/$p ]]; fi; fi
experiments/2/control.sh 7 boot; experiments/2/control.sh 7 watch guarded 3500 > "$e/guard.log" 2>&1 & guard=$!
for _ in $(seq 65); do "$lab" ssh true 2>/dev/null && break; sleep 1; done; "$lab" ssh 'test "$(hostname)" = bay-lab; df -h /; free -m; stat /dev/kvm; systemctl stop docker.socket docker.service containerd.service incus.socket incus.service 2>/dev/null || :; virsh --version' | tee "$e/environment.txt"
"$lab" forward & forward=$!; trap 'kill "$forward" 2>/dev/null || :; wait "$forward" 2>/dev/null || :' EXIT
experiments/7/run.sh; experiments/2/summarize.py 7 > "$e/summary.txt"
p=$(cat experiments/.lab/nested/seed/qemu.pid); "$lab" stop; timeout 100 pidwait -p "$p" || [[ ! -e /proc/$p ]]; wait "$guard" || :
experiments/2/offline-copy.sh 7; (cd experiments/7; grep -E '^[0-9a-f]{64} ' evidence/cleanup.log | sha256sum -c -); experiments/2/summarize.py 7 > "$e/summary.txt"
