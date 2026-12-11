#!/bin/bash
# Cold L1 only, after #7's archive checks; grant signed-download WAN on L1 for #8.
set -euo pipefail
cd "$(dirname "$0")/../.."; D=$PWD/experiments/.lab/nested; lab=experiments/2/lab.sh
[[ ! -s $D/seed/qemu.pid ]] || { p=$(cat "$D/seed/qemu.pid"); [[ ! -e /proc/$p ]]; }
export LD_LIBRARY_PATH="$D/root/usr/lib"; img=$D/cloud/lab.qcow2; old=$("$D/root/usr/bin/qemu-img" info --output=json "$img"|jq -r '."virtual-size"'); if [[ $old == $((160*1024**3)) ]]; then "$D/root/usr/bin/qemu-img" resize "$img" 224G; else [[ $old == $((224*1024**3)) ]]; fi
avail=$(awk '/MemAvailable:/{print int($2/1024)}' /proc/meminfo); cap=$(((avail-5120)/1024)); (( cap>18 )) && cap=18; (( cap>=16 )); echo "post-#7 host available $avail MiB; L1 $cap GiB / 224 GiB sparse disk"; NESTED_MEM=${cap}G "$lab" start online
for _ in $(seq 60); do "$lab" ssh true 2>/dev/null && break; sleep 1; done
"$lab" ssh 'set -eu; [ "$(hostname)" = bay-lab ]; growpart /dev/vda 1 || [ "$(cat /sys/class/block/vda1/size)" -gt 400000000 ]; resize2fs /dev/vda1; df -B1 /; grep MemAvailable /proc/meminfo; [ "$(df --output=avail -B1 /|tail -1)" -gt 64424509440 ]; [ "$(awk "/MemAvailable:/{print \$2}" /proc/meminfo)" -gt 14712832 ]; virsh list --all --name | grep -E "^bay7-" && exit 1 || :'
