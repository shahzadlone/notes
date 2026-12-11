#!/usr/bin/env bash
# Called only after the measured migration completed; do not signal GO until this returns.
set -euo pipefail; cd "$(dirname "$0")"; umask 077
D=$(cd ../.lab/nested && pwd); lab=../2/lab.sh; export LD_LIBRARY_PATH="$D/root/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
wait_for_lab() { for _ in $(seq 1 45); do "$lab" ssh true 2>/dev/null && return; sleep 1; done; return 1; }
stop_lab() { local p; p=$(cat "$D/seed/qemu.pid"); "$lab" stop; timeout 75 pidwait -p "$p" || [[ ! -e /proc/$p ]]; }
# Check every known stage left zero QEMU children and the matching unit is no longer active.
"$lab" ssh 'set -eu; cd /root/bay/nix8; python3 -c '\''import json; from pathlib import Path; p=json.load(open("evidence/migrated/verified.json")); assert len(p)==25 and all(set(v["live"]) & set(v["second_live"]) for v in p.values()); assert not list(Path("new/instances").glob("*/control.sock"))'\''; for u in bay-nix8-controller bay-nix8-copy bay-nix8-first bay-nix8-continued bay-nix8-migrated; do ! systemctl is-active --quiet "$u.service" || exit 1; done; for u in bay-nix8-bld1 bay-nix8-bld2; do if id "$u" >/dev/null 2>&1; then test "$(id -gn "$u")" = bay-nix8-build; userdel "$u"; fi; done; if getent group bay-nix8-build >/dev/null; then groupdel bay-nix8-build; fi; sync -f .'
mkdir -p private/evidence
"$lab" ssh 'cd /root/bay/nix8; tar -cf - evidence inputs.sha256' | tar -C private -xf -
python3 summarize.py private/evidence > summary.json
stop_lab
img="$D/cloud/lab.qcow2"; q="$D/root/usr/bin/qemu-img"; size=$("$q" info --output=json "$img" | jq -r '."virtual-size"'); [[ $size == $((224*1024**3)) ]]; "$q" resize "$img" 288G
# A low-RAM L1 for cold archival avoids filling a 16–18 GiB outer with its file cache.
NESTED_MEM=3G "$lab" start offline; wait_for_lab
./retain.sh
stop_lab
available=$(awk '/^MemAvailable:/{print int($2/1024)}' /proc/meminfo); psi=$(awk '/^full/{print $2}' /proc/pressure/memory); cap=$(((available-5120)/1024)); if (( cap>18 )); then cap=18; fi
((cap>=16)); awk -v psi="${psi#avg10=}" 'BEGIN { exit (psi>=1) }' || { echo "host full PSI $psi, review before #9"; exit 1; }
printf 'cold host %s MiB available; PSI %s; #9 L1 %s GiB\n' "$available" "$psi" "$cap"
systemd-run --user --unit=bay9-handoff-outer --collect -p Type=forking -p "PIDFile=$D/seed/qemu.pid" --setenv="NESTED_MEM=${cap}G" "$(realpath "$lab")" start online; wait_for_lab
"$lab" ssh 'set -eu; growpart /dev/vda 1 || test "$(cat /sys/class/block/vda1/size)" -gt 600000000; resize2fs /dev/vda1; date -u +%FT%TZ; uname -srvmo; df -B1 /; grep MemAvailable /proc/meminfo; test -z "$(ss -ltnH "sport = :28746")"; for u in bay-nix8-controller bay-nix8-copy bay-nix8-first bay-nix8-continued bay-nix8-migrated; do printf "%s: " "$u"; systemctl is-active "$u.service" || :; done; curl -sS --max-time 6 --output /dev/null --write-out "registry HTTPS: %{http_code}\n" https://registry-1.docker.io/v2/'
