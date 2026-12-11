#!/usr/bin/env bash
# Requires an authorized turn. Capture stdout+stderr with tee; pipeline must use pipefail.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
lab=$(cd "$here/../.lab/sbx" && pwd)
[[ ! -e $lab/origin && ! -e $lab/transfer/pilot.tar && ! -e $here/new/sbx ]] || { echo 'Refusing to reuse a trial store'; exit 2; }
unit=bay-sbx4-$(date +%s)-$$
echo "unit=$unit"
context(){ date --utc --iso-8601=ns; grep -E '^(MemAvailable|SwapTotal|SwapFree):' /proc/meminfo; cat /proc/loadavg /proc/pressure/memory; df -PB1 "$here"; }
context
"$here/input.sh"
set +e
systemd-run --user --collect --wait --pipe --unit "$unit" -p MemoryMax=3G -p MemorySwapMax=512M -p CPUQuota=200% -p TasksMax=384 -p RuntimeMaxSec=300 -p KillMode=control-group \
  /usr/bin/bash -s -- "$here" <<'UNIT'
set -uo pipefail
here=$1
cg=/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)
# Always leave a genuine create result, even when explicit local daemon startup fails.
"$here/isolated.sh" origin /usr/bin/bash -s <<'ORIGIN'
set -ux
clean(){ sbx --no-input daemon stop; }
trap clean EXIT
sbx --version
time timeout 55 sbx --no-input daemon start --detach --policy deny-all
time timeout 120 sbx --no-input create --name bay-sbx4-pilot --cpus 1 --memory 1g --skills off --static-mcp none --deny-network '**' shell
rc=$?; [[ $rc == 0 ]] || exit "$rc"
# A mountless write must be inside the container filesystem, not a host mount.
set -e
sbx --no-input run -d --name bay-sbx4-pilot
sbx exec bay-sbx4-pilot sh -ec 'test ! -e /transfer && test ! -e /input && test ! -e /local/store'
sbx cp /input/seed.bundle bay-sbx4-pilot:/tmp/bay-seed.bundle
sbx cp /fixture.sh bay-sbx4-pilot:/home/agent/bay-sbx4-fixture.sh
sbx exec bay-sbx4-pilot sh /home/agent/bay-sbx4-fixture.sh init
sbx stop bay-sbx4-pilot
sbx template save bay-sbx4-pilot bay-sbx4-pilot:v1 --output /transfer/pilot.tar
(cd /transfer && sha256sum pilot.tar > pilot.tar.sha256)
ORIGIN
rc=$?
if [[ $rc == 0 ]]; then
  "$here/isolated.sh" new /usr/bin/bash -sex <<'NEW'
trap 'sbx --no-input daemon stop' EXIT
cd /transfer; sha256sum -c pilot.tar.sha256
sbx --no-input daemon start --detach --policy deny-all
sbx template load /transfer/pilot.tar
sbx --no-input create --name bay-sbx4-restored --cpus 1 --memory 1g --skills off --static-mcp none --deny-network '**' --template bay-sbx4-pilot:v1 --pull never shell
sbx --no-input run -d --name bay-sbx4-restored
sbx exec bay-sbx4-restored sh /home/agent/bay-sbx4-fixture.sh verify
sbx stop bay-sbx4-restored
NEW
  rc=$?
fi
for f in cpu.stat memory.peak memory.events memory.swap.peak pids.peak io.stat; do printf '%s\n' "$f"; cat "$cg/$f" || :; done
exit "$rc"
UNIT
rc=$?
context
printf 'systemd-run exit=%s\n' "$rc"
# Collected unit and PID namespaces cannot leave a live project daemon behind.
systemctl --user show "$unit.service" -p LoadState -p ActiveState -p SubState -p MainPID || :
for d in "$lab/origin" "$lab/transfer" "$here/new/sbx"; do [[ ! -e $d ]] || du -B1 -s "$d"; done
exit "$rc"
