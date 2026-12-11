#!/usr/bin/env bash
# Inside bay-lab. No VM launch. Debian 13 Linux Containers image + project tools.
set -Eeuo pipefail
[[ $(hostname) == bay-lab ]]; cd /root/bay
mkdir -p base/mnt; test ! -e base/ready
[[ -s base/login ]] || ssh-keygen -q -t ed25519 -N '' -C bay-private-inner -f base/login
cp --sparse=always incus/disk.qcow2 base/disk.qcow2
modprobe nbd nbds_max=64 max_part=16
dev=$(for d in /sys/class/block/nbd[0-9]*; do [[ ${d##*/} =~ ^nbd[0-9]+$ && ! -s $d/pid ]] && { echo /dev/${d##*/}; break; }; done)
qemu-nbd -c "$dev" -f qcow2 base/disk.qcow2; udevadm settle
root=$(lsblk -rpno NAME,FSTYPE "$dev" | awk '$2=="ext4"{print $1;exit}'); test -b "$root"
m=$PWD/base/mnt; trap 'for t in dev proc sys; do mountpoint -q "$m/$t" && umount -R "$m/$t" || :; done; mountpoint -q "$m" && umount "$m" || :; qemu-nbd -d "$dev"' EXIT
mount "$root" "$m"; lsblk -f "$dev"; df -h "$m"
for t in dev proc sys; do mount --rbind "/$t" "$m/$t"; mount --make-rslave "$m/$t"; done
mv "$m/etc/resolv.conf" "$m/etc/resolv.conf.bay-save"; cp -L /etc/resolv.conf "$m/etc/resolv.conf"
printf '#!/bin/sh\nexit 101\n' > "$m/usr/sbin/policy-rc.d"; chmod +x "$m/usr/sbin/policy-rc.d"
chroot "$m" sh -ec 'export DEBIAN_FRONTEND=noninteractive; apt-get update; apt-get install -y --no-install-recommends openssh-server ca-certificates git python3 iproute2; apt-get clean; rm -rf /var/lib/apt/lists/*'
rm "$m/usr/sbin/policy-rc.d" "$m/etc/resolv.conf"; mv "$m/etc/resolv.conf.bay-save" "$m/etc/resolv.conf"
install -Dm644 base/login.pub "$m/root/.ssh/authorized_keys"; chmod 700 "$m/root/.ssh"; chmod 600 "$m/root/.ssh/authorized_keys"; rm -f "$m"/etc/ssh/ssh_host_*; printf '[Unit]\nBefore=ssh.service\n[Service]\nType=oneshot\nExecStart=/usr/bin/ssh-keygen -A\n[Install]\nWantedBy=multi-user.target\n' > "$m/etc/systemd/system/bay-ssh-keygen.service"; systemctl --root="$m" enable bay-ssh-keygen ssh.service
mkdir -p "$m/opt/bay"; cp common/{omp,models.yml,slot.sh,proof.py} "$m/opt/bay/"; chmod 755 "$m/opt/bay"/{omp,slot.sh,proof.py}
printf 'LABEL=BAYDATA /work ext4 defaults,nofail,x-systemd.device-timeout=5s 0 0\n' >> "$m/etc/fstab"; mkdir -p "$m/work"; truncate -s0 "$m/etc/machine-id"; sync; touch base/ready
