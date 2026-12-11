#!/usr/bin/env bash
# Only when NestedLab has handed over its disposable Ubuntu machine for #4.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
ctl=$here/../2/lab.sh
deb=$here/../.lab/sbx/DockerSandboxes-linux-amd64-ubuntu2404.deb
name=bay-sbx4-noble
remote=/var/tmp/$name.deb
work=/var/lib/$name
unit=$name-$(date +%s)
# Refuse to clobber preexisting users, state, or package installation.
"$ctl" ssh "set -eu; test \"\$(. /etc/os-release; echo \"\$ID:\$VERSION_ID\")\" = ubuntu:24.04; test ! -e $work; test ! -e $work-new; test ! -e $remote; test ! -e /var/tmp/$name-export.tar; if id $name >/dev/null 2>&1 || id $name-new >/dev/null 2>&1 || dpkg -s docker-sbx >/dev/null 2>&1; then exit 2; fi; test -c /dev/kvm; umask 077; cat > $remote; echo 3c21d2aa7303861ae0a6b11d2237f823275ef7b7a6e0fc71893bf54ec1519e87'  '$remote | sha256sum -c -" < "$deb"
"$ctl" ssh "set -eu; test ! -e $remote.seed; umask 077; cat > $remote.seed" < "$here/../.lab/sbx/input/seed.bundle"
"$ctl" ssh "set -eu; test ! -e $remote.fixture; umask 077; cat > $remote.fixture" < "$here/fixture.sh"
"$ctl" ssh bash -s -- "$name" "$remote" "$work" "$unit" <<'NOBLE'
set -euo pipefail
name=$1 remote=$2 work=$3 unit=$4
cleanup(){
  systemctl stop "$unit.service" 2>/dev/null || :
  systemctl stop "$unit-new.service" 2>/dev/null || :
  if id "$name-new" >/dev/null 2>&1; then userdel -r "$name-new"; fi
  if id "$name" >/dev/null 2>&1; then userdel -r "$name"; fi
  rm -f "$remote.seed" "$remote.fixture"
  if dpkg -s docker-sbx >/dev/null 2>&1; then dpkg --purge docker-sbx; fi
  rm -f "$remote"
  systemctl show "$unit.service" -p ActiveState -p MainPID -p SubState || :
}
trap cleanup EXIT
cat /etc/os-release; uname -smr; ls -l /dev/kvm
# Install only the one digest-verified package in the lab, not on the laptop.
dpkg -i "$remote"
useradd -m -d "$work" -G kvm -s /bin/bash "$name"
chmod 700 "$work"
install -o "$name" -g "$(id -gn "$name")" -d -m700 "$work/run"
install -m0644 "$remote.seed" "$work/seed.bundle"
install -m0644 "$remote.fixture" "$work/fixture.sh"
set +e
systemd-run --quiet --collect --wait --pipe --unit="$unit" -p User="$name" -p SupplementaryGroups=kvm -p CPUQuota=200% -p TasksMax=384 -p MemoryMax=3G -p RuntimeMaxSec=300 -p KillMode=control-group -p PrivateTmp=yes -p ProtectHome=yes \
  /usr/bin/env -i HOME="$work" PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin LANG=C.UTF-8 XDG_RUNTIME_DIR="$work/run" SANDBOXES_STORAGE_ROOT="$work/store" DBUS_SESSION_BUS_ADDRESS="unix:path=$work/run/no-secret-service" BROWSER=/bin/false /bin/bash -s <<'PILOT'
set -ux
cd "$HOME"; id; sbx --version; [[ -r /dev/kvm && -w /dev/kvm ]] || exit 1
cg=/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)
finish(){ sbx --no-input daemon stop; for f in cpu.stat memory.peak memory.events pids.peak io.stat; do printf '%s\n' "$f"; cat "$cg/$f"; done; }; trap finish EXIT
TIMEFORMAT='real=%3R user=%3U sys=%3S'; date -u --iso-8601=ns
time timeout 55 sbx --no-input daemon start --detach --policy deny-all
time timeout 120 sbx --no-input create --name bay-sbx4-pilot --cpus 1 --memory 1g --skills off --static-mcp none --deny-network '**' shell
rc=$?; [[ $rc == 0 ]] || exit "$rc"
# If accepted, exercise stop and export while this trial owns the guest account.
set -e
sbx --no-input run -d --name bay-sbx4-pilot
sbx cp "$HOME/seed.bundle" bay-sbx4-pilot:/tmp/bay-seed.bundle
sbx cp "$HOME/fixture.sh" bay-sbx4-pilot:/home/agent/bay-sbx4-fixture.sh
sbx exec bay-sbx4-pilot sh /home/agent/bay-sbx4-fixture.sh init
sbx stop bay-sbx4-pilot
sbx template save bay-sbx4-pilot bay-sbx4-pilot:v1 --output "$HOME/pilot.tar"
sha256sum "$HOME/pilot.tar"
PILOT
rc=$?
set -e
if [[ $rc == 0 ]]; then
  # Distinct OS identity and home: destination cannot read the retained, stopped source.
  useradd -m -d "$work-new" -G kvm -s /bin/bash "$name-new"
  install -o "$name-new" -g "$(id -gn "$name-new")" -d -m700 "$work-new/run"
  install -m0444 "$work/pilot.tar" "/var/tmp/$name-export.tar"
  test "$(sha256sum < "$work/pilot.tar")" = "$(sha256sum < "/var/tmp/$name-export.tar")"
  systemd-run --quiet --collect --wait --pipe --unit="$unit-new" -p User="$name-new" -p SupplementaryGroups=kvm -p CPUQuota=200% -p TasksMax=384 -p MemoryMax=3G -p RuntimeMaxSec=300 -p KillMode=control-group -p ProtectHome=yes \
    /usr/bin/env -i HOME="$work-new" PATH=/usr/sbin:/usr/bin:/sbin:/bin XDG_RUNTIME_DIR="$work-new/run" SANDBOXES_STORAGE_ROOT="$work-new/store" DBUS_SESSION_BUS_ADDRESS="unix:path=$work-new/run/no-secret-service" BROWSER=/bin/false /bin/bash -s -- "$work" "/var/tmp/$name-export.tar" <<'RESTORE'
set -eux
cd "$HOME"; [[ ! -r $1/pilot.tar ]]; trap 'sbx --no-input daemon stop' EXIT
sbx --no-input daemon start --detach --policy deny-all
sbx template load "$2"
sbx --no-input create --name bay-sbx4-restored --cpus 1 --memory 1g --skills off --static-mcp none --deny-network '**' --template bay-sbx4-pilot:v1 --pull never shell
sbx --no-input run -d --name bay-sbx4-restored
sbx exec bay-sbx4-restored sh /home/agent/bay-sbx4-fixture.sh verify
sbx stop bay-sbx4-restored
RESTORE
fi
exit "$rc"
NOBLE
mkdir -p "$here/new"
"$ctl" ssh "cat /var/tmp/$name-export.tar" > "$here/new/noble-pilot.tar"
sha256sum "$here/new/noble-pilot.tar"
"$ctl" ssh "rm -f /var/tmp/$name-export.tar"
