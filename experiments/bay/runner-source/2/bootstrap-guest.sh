#!/usr/bin/env bash
# Run inside the disposable Ubuntu lab only: lab.sh ssh 'bash -s' < bootstrap-guest.sh
set -euo pipefail
[ "$(hostname)" = bay-lab ] && [ "$(id -u)" = 0 ]
export DEBIAN_FRONTEND=noninteractive
# In minimal cloud images apt's default may be HTTP; use HTTPS repositories.
sed -i 's|http://\([^ ]*ubuntu.com\)|https://\1|g' /etc/apt/sources.list.d/ubuntu.sources
apt-get -o Acquire::Retries=2 update
apt-get install -y --no-install-recommends ca-certificates curl git gpg iptables rsync e2fsprogs iproute2 python3-venv socat jq xfsprogs btrfs-progs openssh-client qemu-system-x86 qemu-utils libvirt-daemon-system libvirt-clients ovmf cloud-image-utils mtools dosfstools docker.io docker-compose-v2 nix-bin dnsmasq-base linux-modules-extra-$(uname -r)
# Upstream Incus distribution key; pin fingerprint before trusting apt metadata.
curl -fsSL https://pkgs.zabbly.com/key.asc -o /etc/apt/keyrings/zabbly.asc
[ "$(gpg --show-keys --with-colons /etc/apt/keyrings/zabbly.asc | awk -F: '$1=="fpr"{print $10;exit}')" = 4EFC590696CB15B87C73A3AD82CC8797C838DCFD ]
printf 'deb [arch=amd64 signed-by=/etc/apt/keyrings/zabbly.asc] https://pkgs.zabbly.com/incus/stable noble main\n' > /etc/apt/sources.list.d/incus-zabbly.list
apt-get update; apt-get -y install --no-install-recommends incus
# Keep unused backends idle until their assigned turn.
systemctl stop docker.socket docker.service containerd.service libvirtd.socket libvirtd.service virtlogd.socket virtlogd.service || :
stat /dev/kvm /dev/net/tun; incus version; qemu-system-x86_64 --version; docker --version; docker compose version; nix --version
