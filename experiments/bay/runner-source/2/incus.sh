#!/bin/bash
# Inside bay-lab; all names are explicitly owned. Ops accept one slot or act on backend setup.
set -euo pipefail
[[ $(hostname) == bay-lab ]]; op=$1; stage=${2:-origin}; i=${3:-1}; [[ $stage =~ ^(origin|new)$ && $i =~ ^[0-9]+$ && $i -ge 1 && $i -le 50 ]]; cd /var/lib/bay2
name="bay2-$stage-$i"; profile=bay2-profile; pool=bay2pool; file=$PWD/$stage/disks/defradb$i.raw
case $op in
setup)
  incus storage create "$pool" btrfs size=76GiB
  incus network create baybr2 ipv4.address=10.77.2.1/24 ipv4.nat=false ipv4.routing=false ipv6.address=none
  incus profile create "$profile"; incus profile device add "$profile" root disk path=/ pool=$pool size=10GiB; incus profile device add "$profile" eth0 nic network=baybr2 name=eth0 security.port_isolation=true
  incus profile set "$profile" limits.cpu=1 limits.memory="${BAY_VM_MEMORY:-576MiB}" security.secureboot=false boot.autostart=false
  incus image import /root/bay/incus/incus.tar.xz /root/bay/base/disk.qcow2 --alias bay2-base;;
define)
  [[ -f $file ]]; mkdir -p "$stage/devices"; dev=$(losetup -f --show "$file"); echo "$dev" > "$stage/devices/$i"
  if [[ $stage == origin ]]; then incus init bay2-base "$name" --vm -p "$profile"; else incus import "$PWD/new/exports/$i.tar.zst" "$name" -s "$pool"; fi
  if [[ $stage == origin ]]; then incus config device override "$name" eth0 ipv4.address="10.77.2.$((50+i))"; else incus config device set "$name" eth0 ipv4.address="10.77.2.$((50+i))"; fi
  incus config device add "$name" project disk source="$dev";;
start) incus start "$name";;
stop) incus stop "$name" --timeout 45;;
export)
  mkdir -p new/exports; incus config device remove "$name" project; incus export "$name" "$PWD/new/exports/$i.tar.zst" --compression zstd --optimized-storage;;
remove)
  incus delete "$name"; dev=$(cat "$stage/devices/$i"); [[ $(losetup -n -O BACK-FILE "$dev") = "$file" ]]; losetup -d "$dev";;
cleanup)
  incus profile delete "$profile"; incus image delete bay2-base; incus network delete baybr2; incus storage delete "$pool";;
esac
