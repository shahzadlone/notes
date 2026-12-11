#!/usr/bin/env bash
# Local-only control, no host shares or sockets. Run from any cwd.
set -euo pipefail
BASE=$(cd "$(dirname "$0")/../.lab/nested" && pwd)
cd "$BASE"
export LD_LIBRARY_PATH="$BASE/root/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export QEMU_MODULE_DIR="$BASE/root/usr/lib/qemu"
qemu=$BASE/root/usr/bin/qemu-system-x86_64
img=$BASE/root/usr/bin/qemu-img
image=ubuntu-24.04-minimal-cloudimg-amd64.img
port=${NESTED_PORT:-29481}
sshargs=(-i "$BASE/seed/id" -p "$port" -o StrictHostKeyChecking=accept-new -o BatchMode=yes -o UserKnownHostsFile="$BASE/seed/known" -o GlobalKnownHostsFile=/dev/null -o ConnectTimeout=4 -o ForwardAgent=no -o IdentitiesOnly=yes)
case ${1:-} in
init)
  umask 077
  test ! -e cloud/lab.qcow2
  ssh-keygen -q -t ed25519 -N '' -C 'ephemeral project lab only' -f seed/id
  printf 'instance-id: bay-lab-001\nlocal-hostname: bay-lab\n' > seed/meta-data
  printf '#cloud-config\ndisable_root: false\nssh_pwauth: false\nusers:\n  - name: root\n    lock_passwd: true\n    ssh_authorized_keys:\n      - %s\n' "$(cat seed/id.pub)" > seed/user-data
  truncate -s 4M seed/seed.vfat; mkfs.vfat -n CIDATA seed/seed.vfat >/dev/null; mcopy -i seed/seed.vfat seed/{user-data,meta-data} ::/
  "$img" create -f qcow2 -F qcow2 -b "$BASE/cloud/$image" cloud/lab.qcow2 160G
  ;;
start)
  net=; [[ ${2:-online} == offline ]] && net=,restrict=on
  exec "$BASE/../../2/qemu-exec.py" "$qemu" -name bay-project-lab -machine q35,accel=kvm -cpu host -smp "${NESTED_CPUS:-8}" -m "${NESTED_MEM:-12G}" -L "$BASE/root/usr/share/qemu" -nodefaults -no-user-config -display none -serial file:log/console -monitor none -drive file=cloud/lab.qcow2,if=virtio,format=qcow2,cache=none,discard=unmap -drive file=seed/seed.vfat,if=virtio,format=raw,readonly=on -netdev "user,id=n0,hostfwd=tcp:127.0.0.1:$port-:22$net" -device virtio-net-pci,netdev=n0,romfile= -device virtio-rng-pci -device virtio-balloon-pci,free-page-reporting=on -pidfile "$BASE/seed/qemu.pid" -daemonize
  ;;
ssh) shift; exec ssh "${sshargs[@]}" root@127.0.0.1 "$@";;
forward) exec ssh "${sshargs[@]}" -o ExitOnForwardFailure=yes -R 127.0.0.1:28746:127.0.0.1:28746 -N root@127.0.0.1;;
stop) exec ssh "${sshargs[@]}" root@127.0.0.1 systemctl poweroff;;
*) echo 'init | start [offline] | ssh [command] | forward | stop' >&2; exit 2;;
esac
