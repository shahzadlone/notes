#!/usr/bin/env bash
# Run a command in a project-only host-side SBX installation. No sudo or host sockets.
# Separate writable stores and separate mount/PID namespaces for origin and new laptop.
set -euo pipefail
umask 077
root=$(cd "$(dirname "$0")/.." && pwd)
lab=$root/.lab/sbx
case ${1:?origin or new} in
  origin) run=$lab/origin;;
  new) run=$root/4/new/sbx;;
  *) exit 2;;
esac
shift
[[ $(id -u) != 0 ]]
mkdir -p "$run"/{home,config,cache,state,run,tmp,store,docker} "$lab/transfer"
pkg=$lab/pkg/usr
# Build /usr with the real system libraries and packaged helpers at their usual paths.
# Do not bind the host home, user runtime, /run, /tmp, shared keyring, or management socket.
b=(/usr/bin/bwrap --unshare-user --unshare-pid --unshare-uts --unshare-ipc --new-session --die-with-parent --clearenv
   --ro-bind /usr/bin /usr/bin --ro-bind /usr/lib /usr/lib --ro-bind /usr/share /usr/share
   --symlink bin /usr/sbin --symlink lib /usr/lib64 --symlink usr/bin /bin --symlink usr/bin /sbin
   --symlink usr/lib /lib --symlink usr/lib /lib64 --ro-bind "$pkg/libexec" /usr/libexec
   --ro-bind "$pkg/bin" /sbx-bin --dev /dev --dev-bind /dev/kvm /dev/kvm --proc /proc
   --ro-bind /sys/devices/system/cpu /sys/devices/system/cpu --tmpfs /run --tmpfs /tmp)
for i in passwd group nsswitch.conf services protocols os-release hosts resolv.conf ssl ca-certificates ld.so.cache; do
  [[ ! -e /etc/$i ]] || b+=(--ro-bind "$(realpath /etc/$i)" "/etc/$i")
done
if [[ $run == "$lab/origin" ]]; then b+=(--ro-bind "$lab/input" /input --ro-bind "$root/4/fixture.sh" /fixture.sh); fi
# The small exchange directory contains only explicit lab artifacts; no mount into an sbx guest.
b+=(--bind "$run" /local --bind "$lab/transfer" /transfer --chdir /local/home
    --setenv PATH /sbx-bin:/usr/libexec:/usr/bin --setenv HOME /local/home --setenv LANG C.UTF-8
    --setenv XDG_CONFIG_HOME /local/config --setenv XDG_STATE_HOME /local/state --setenv XDG_CACHE_HOME /local/cache
    --setenv XDG_RUNTIME_DIR /local/run --setenv TMPDIR /local/tmp --setenv SANDBOXES_STORAGE_ROOT /local/store
    --setenv DOCKER_CONFIG /local/docker --setenv DBUS_SESSION_BUS_ADDRESS unix:path=/local/run/no-secret-service
    --setenv BROWSER /usr/bin/false)
exec env -i PATH=/usr/bin "${b[@]}" "$@"
