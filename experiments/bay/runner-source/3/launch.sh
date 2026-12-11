#!/usr/bin/env bash
# Use only after the preceding numbered experiment has stopped. Distinct unit/home per trial.
set -eu
n=${1:?3 or 5}; [[ $n = 3 || $n = 5 ]]; exp=$(cd "$(dirname "$0")/.." && pwd)
mem=${GUEST_MEM_MIB:-576}; stamp=$(date +%s); u=baylab-exp$n-$stamp
mkdir -p "$exp/$n/observations" "$exp/$n/t"; chmod 700 "$exp/$n/t"
printf '%s\n' "$u" >>"$exp/$n/observations/units.txt"
set -x
systemd-run --user --unit="$u" --collect --wait --pipe --property=MemoryMax=18G --property=MemoryHigh=16G --property=MemorySwapMax=0 --property=TasksMax=8192 --property=CPUQuota=800% --property=Nice=5 --property=TimeoutStopSec=15 --working-directory="$exp/$n" /usr/bin/env -i PATH=/usr/bin:/bin LANG=C.UTF-8 HOME="$exp/$n/h$n" GUEST_MEM_MIB="$mem" RAYON_NUM_THREADS=2 TOKIO_WORKER_THREADS=2 python3 "$exp/3/trial.py" "$n" 2>&1 | tee "$exp/$n/observations/driver-$stamp.log"
exit "${PIPESTATUS[0]}"
