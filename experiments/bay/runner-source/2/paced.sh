#!/bin/bash
# Admission-conscious: boot few at a time; all 25 remain up for the simultaneous agent phase.
set -euo pipefail
[[ $(hostname) == bay-lab && $1 =~ ^(2|7)$ && $2 =~ ^(origin|new)$ ]]; n=$1; stage=$2; end=${3:-25}; first=${4:-1}; group=${5:-4}; c=/root/bay/common; drv=$c/incus.sh; [[ $n == 2 ]] || drv=$c/libvirt.sh
ready() { for _ in $(seq 60); do "$c/remote.sh" "$n" "$1" /opt/bay/slot.sh inspect "$1" "10.77.$n.1" 2>/dev/null && return 0; sleep 1; done; echo "slot $1 not SSH-ready" >&2; return 1; }
for ((base=first;base<=end;base+=group)); do
  pids=(); hi=$((base+group-1)); ((hi<=end)) || hi=$end
  for ((i=base;i<=hi;i++)); do "$drv" start "$stage" "$i"; ready "$i" & pids+=("$!"); done
  for p in "${pids[@]}"; do wait "$p"; done
  awk '/MemAvailable:/{print "L1 available KiB: " $2}' /proc/meminfo
done
