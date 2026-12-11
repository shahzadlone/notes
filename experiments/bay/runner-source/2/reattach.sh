#!/bin/bash
# Named trial block devices outlive processes but not the L1 reboot. Reconstitute from explicit manifest.
set -eu; [[ $(hostname) == bay-lab ]]; stage=${1:-origin}; [[ $stage =~ ^(origin|new)$ ]]; cd /var/lib/bay2
for i in $(seq 50); do
  name=bay2-$stage-$i; file=$PWD/$stage/disks/defradb$i.raw; test -f "$file"; dev=$(losetup -j "$file" -n -O NAME | head -1)
  if [[ -z $dev ]]; then dev=$(losetup -f --show "$file"); fi
  [[ $(losetup -n -O BACK-FILE "$dev") = "$file" ]]; printf '%s\n' "$dev" > "$stage/devices/$i"; old=$(incus config device get "$name" project source)
  if [[ $old != "$dev" ]]; then incus config device set "$name" project source="$dev"; fi
done
/root/bay/common/network.sh 2 start
systemctl set-property --runtime incus.service MemoryHigh=16G
incus profile set bay2-profile boot.autostart=false
