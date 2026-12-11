#!/bin/bash
set -euo pipefail
[[ $(hostname) == bay-lab ]]; cd /root/bay; test -f base/ready; test ! -f base/sealed
modprobe nbd nbds_max=64 max_part=16; dev=$(for d in /sys/class/block/nbd[0-9]*; do [[ ${d##*/} =~ ^nbd[0-9]+$ && ! -s $d/pid ]] && { echo /dev/${d##*/}; break; }; done)
qemu-nbd -c "$dev" -f qcow2 base/disk.qcow2; udevadm settle; root=$(lsblk -rpno NAME,FSTYPE "$dev"|awk '$2=="ext4"{print $1;exit}'); test -b "$root"; mount "$root" base/mnt; trap 'umount base/mnt; qemu-nbd -d "$dev"' EXIT
printf '[Match]\nName=en* eth*\n[Network]\nDHCP=ipv4\nLinkLocalAddressing=no\n[DHCPv4]\nClientIdentifier=mac\n' > base/mnt/etc/systemd/network/10-bay.network
# An ext4 swap file is inside each private COW root, not in the portable project volume.
dd if=/dev/zero of=base/mnt/bay.swap bs=1M count=384 status=none; chmod 600 base/mnt/bay.swap; mkswap base/mnt/bay.swap; echo '/bay.swap none swap sw 0 0' >> base/mnt/etc/fstab
cp common/{slot.sh,proof.py} base/mnt/opt/bay; sync; touch base/sealed
