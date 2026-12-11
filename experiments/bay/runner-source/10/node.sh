#!/usr/bin/env bash
# Host controller. No host shares, inherited SSH configuration, TAP, bridge, privileged host process, or guest root reuse.
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd); lab=$here/../.lab/nested
action=${1:?init/start/ssh/setup/forward/stop}
phase=${2:?origin, new, sourcepilot or rescue}; case $phase in origin) node=$here/private/origin; port=29510;; new) node=$here/new/node; port=29511;; rescue) node=$here/private/rescue; port=29512;; sourcepilot) node=$here/private/sourcepilot; port=29513;; *) exit 2;; esac
shift 2 || exit 2
q=$lab/root; base=$lab/cloud/ubuntu-24.04-minimal-cloudimg-amd64.img; kernel=$q/usr/share/qemu
img() { LD_LIBRARY_PATH=$q/usr/lib QEMU_MODULE_DIR=$q/usr/lib/qemu "$q/usr/bin/qemu-img" "$@"; }
remote=(ssh -F /dev/null -i "$node/id" -p "$port" -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$node/known" -o GlobalKnownHostsFile=/dev/null -o ForwardAgent=no -o IdentitiesOnly=yes -o BatchMode=yes -o ConnectTimeout=4 -o LogLevel=ERROR)
case $action in
 init)
  test "${CUBE_GO:-}" = 10; mkdir -p -- "$(dirname "$node")"; mkdir -- "$node"; cd "$node"
  ssh-keygen -qt ed25519 -N '' -C "cube-10-$phase-only" -f id
  printf 'instance-id: cube10-%s\nlocal-hostname: cube10-%s\n' "$phase" "$phase" > meta-data
  printf '#cloud-config\ndisable_root: false\nssh_pwauth: false\nusers:\n  - name: root\n    lock_passwd: true\n    ssh_authorized_keys:\n      - %s\n' "$(cat id.pub)" > user-data
  truncate -s 4M seed.vfat; mkfs.vfat -n CIDATA seed.vfat >/dev/null; mcopy -i seed.vfat user-data meta-data ::/
  img create -f qcow2 -F qcow2 -b "$(realpath "$base")" root.qcow2 112G; img create -f qcow2 xfs.qcow2 112G
  if [[ $phase = rescue ]]; then
    test ! -e "$here/private/origin/pid"
    for d in root xfs; do img create -f qcow2 -F qcow2 -b "$here/private/origin/$d.qcow2" "source-$d.qcow2"; done
  fi
  ;;
 start)
  test "${CUBE_GO:-}" = 10; ram=${CUBE_RAM_MIB:?set approved machine size in MiB}; if [[ $phase = rescue ]]; then (( ram >= 2048 && ram <= 3072 )); else (( ram >= 8192 && ram <= 24576 )); fi; (( $(awk '/MemAvailable:/{print int($2/1024)}' /proc/meminfo) >= ram+4096 )); [[ ! -s $node/pid || ! -e /proc/$(cat "$node/pid") ]]
  awk '/^full / {split($2,a,"="); if (a[2] >= 2.0) {print "Laptop PSI gate: full avg10=" a[2] "%"; exit 1}}' /proc/pressure/memory
  test $(df --output=avail -B1 "$node" | tail -1) -gt $((65*1024**3)); cd "$node"
  extra=()
  if [[ $phase = rescue ]]; then
    for d in root xfs; do extra+=(-drive "file=$node/source-$d.qcow2,if=none,id=src$d,format=qcow2,cache=none" -device "virtio-blk-pci,drive=src$d,serial=cube10-saved-$d"); done
  fi
  LD_LIBRARY_PATH=$q/usr/lib QEMU_MODULE_DIR=$q/usr/lib/qemu "$here/../2/qemu-exec.py" "$q/usr/bin/qemu-system-x86_64" \
    -name "cube10-$phase" -machine q35,accel=kvm -cpu host -smp "${CUBE_CPUS:-8}" -m "${ram}M" -L "$kernel" -nodefaults -no-user-config \
    -display none -serial "file:$node/console.log" -monitor none -qmp "unix:$node/monitor.sock,server=on,wait=off" \
    -debugcon "file:$node/bios.log" -global isa-debugcon.iobase=0x402 \
    -drive "file=$node/root.qcow2,if=none,id=cuberoot,format=qcow2,cache=none,discard=unmap" -device virtio-blk-pci,drive=cuberoot,serial=cube10-root,bootindex=1 \
    -drive "file=$node/xfs.qcow2,if=none,id=cubexfs,format=qcow2,cache=none,discard=unmap" -device virtio-blk-pci,drive=cubexfs,serial=cube10-xfs \
    -drive "file=$node/seed.vfat,if=none,id=cubeseed,format=raw,readonly=on" -device virtio-blk-pci,drive=cubeseed \
    "${extra[@]}" \
    -netdev "user,id=n0,hostfwd=tcp:127.0.0.1:$port-:22" -device virtio-net-pci,netdev=n0,romfile= -device virtio-rng-pci \
    -device virtio-balloon-pci,free-page-reporting=on -pidfile "$node/pid" -daemonize
  ;;
 ssh) exec "${remote[@]}" root@127.0.0.1 "$@";;
 forward) exec "${remote[@]}" -o ExitOnForwardFailure=yes -R 127.0.0.1:28746:127.0.0.1:28746 -N root@127.0.0.1;;
 setup)
  test "${CUBE_GO:-}" = 10; remote+=(root@127.0.0.1); "${remote[@]}" "test \"\$(hostname)\" = cube10-$phase && cloud-init status --wait && mkdir -m700 -p /root/cube10/inputs"
  # Send only declared files. Do not copy a home, ssh key, agent settings or credential store.
  send() { "${remote[@]}" "cat > /root/cube10/inputs/$2" < "$1"; }
  send "$lab/cube/cube-sandbox-one-click-v0.9.0-amd64.tar.gz" cube.tgz
# Public archive: use an explicitly provisioned executable, never the operator's HOME.
: "${BAY_BENCH_OMP:?set BAY_BENCH_OMP to an absolute path ending in /omp}"
[[ $BAY_BENCH_OMP == /*/omp && -f $BAY_BENCH_OMP && -x $BAY_BENCH_OMP ]] || exit 2
  send "$lab/cloud/seed.gitbundle" seed.bundle; send "$BAY_BENCH_OMP" omp; send "$here/../.lab/bin/herdr" herdr
  send "$here/../cohort.py" cohort.py; send "$here/../models.yml" models.yml; send "$here/upstream/image-digests.tsv" image-digests.tsv
  send "$here/upstream/images.sha256" images.sha256
  "${remote[@]}" "mkdir -m700 /root/cube10/inputs/oci"; for image in "$here/private/oci/images/"*.tar; do send "$image" "oci/${image##*/}"; done
  for f in install-node.sh template.sh guest.py run.py; do send "$here/$f" "$f"; done
  "${remote[@]}" "cd /root/cube10/inputs && bash install-node.sh $phase"
  ;;
 stop)
  pid=$(cat "$node/pid"); [[ $pid =~ ^[0-9]+$ ]]; tr '\0' '\n' < "/proc/$pid/cmdline" | grep -F "file=$node/root.qcow2," >/dev/null
  [[ $(tr '\0' '\n' < "/proc/$pid/cmdline" | grep -Fx "cube10-$phase") = "cube10-$phase" ]]
  "${remote[@]}" root@127.0.0.1 "test \"\$(hostname)\" = cube10-$phase && systemctl poweroff" || [[ $? == 255 ]]
  # pidfd remains attached to this QEMU even if its numeric PID is reused.
  python3 - "$pid" "$node" <<'PY'
import os,select,signal,sys
from pathlib import Path
pid=int(sys.argv[1]); node=Path(sys.argv[2]).resolve()
try: fd=os.pidfd_open(pid)
except ProcessLookupError: raise SystemExit(0)
try:
    if not any(x.startswith(f'file={node}/root.qcow2,'.encode()) for x in (Path('/proc')/str(pid)/'cmdline').read_bytes().split(b'\0')): raise SystemExit(0)
    q=select.poll(); q.register(fd,select.POLLIN)
    if not q.poll(35000):
        print('Guest poweroff did not finish; terminating only this identified outer QEMU',file=sys.stderr)
        signal.pidfd_send_signal(fd,signal.SIGTERM)
        if not q.poll(12000): raise SystemExit('Outer QEMU termination unconfirmed')
finally: os.close(fd)
PY
  ;;
 *) exit 2;;
esac
